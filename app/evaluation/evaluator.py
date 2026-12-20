
from app.database import SessionLocal
from app.models.evaluation import EvaluationTestCase
from app.authorization.policy_engine import evaluate_policy
from app.evaluation.metrics import calculate_metrics


def run_evaluation():
    """
    Evaluate admin-created test cases against current active policies.

    Expected decisions are independently provided by the admin.
    Evaluation does not execute university tools.
    """

    db = SessionLocal()

    try:
        test_cases = (
            db.query(EvaluationTestCase)
            .filter(EvaluationTestCase.is_active.is_(True))
            .order_by(EvaluationTestCase.id.asc())
            .all()
        )

        if not test_cases:
            raise ValueError(
                "No active evaluation test cases found. "
                "Ask an administrator to create test cases first."
            )

        expected_decisions = []
        actual_decisions = []
        test_results = []

        passed = 0
        failed = 0

        for test in test_cases:

            result = evaluate_policy(
                db=db,
                tool_name=test.tool_name,
                subject_user_id=test.subject_user_id,
                target_user_id=test.target_user_id
            )

            expected = test.expected_decision.upper()
            actual = result["decision"].upper()

            expected_decisions.append(expected)
            actual_decisions.append(actual)

            is_passed = expected == actual

            if is_passed:
                passed += 1
            else:
                failed += 1

            test_results.append({
                "test_case_id": test.id,
                "name": test.name,
                "tool_name": test.tool_name,
                "subject_user_id": test.subject_user_id,
                "target_user_id": test.target_user_id,
                "expected_decision": expected,
                "actual_decision": actual,
                "policy_code": result.get("policy_code"),
                "reason": result.get("reason"),
                "status": "PASS" if is_passed else "FAIL"
            })

        evaluation = calculate_metrics(
            expected_decisions,
            actual_decisions
        )

        evaluation["passed"] = passed
        evaluation["failed"] = failed
        evaluation["test_results"] = test_results

        return evaluation

    finally:
        db.close()


if __name__ == "__main__":
    results = run_evaluation()

    print("\nESDF DYNAMIC EVALUATION")
    print("=" * 55)
    print("Total test cases:", results["total_test_cases"])
    print("Passed:", results["passed"])
    print("Failed:", results["failed"])

    print("\nPerformance metrics:")
    for name, value in results["metrics"].items():
        print(f"{name}: {value}%")

    print("\nConfusion matrix:")
    for name, value in results["confusion_matrix"].items():
        print(f"{name}: {value}")

    print("\nIndividual test results:")
    for test in results["test_results"]:
        print(
            f'{test["name"]}: '
            f'{test["expected_decision"]} / '
            f'{test["actual_decision"]} - {test["status"]}'
        )
