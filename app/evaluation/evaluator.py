
from app.database import SessionLocal
from app.authorization.policy_engine import evaluate_policy
from app.evaluation.metrics import calculate_metrics


# ==========================================================
# ESDF AUTHORIZATION EVALUATION DATASET
#
# Positive class: DENY
#
# Verified database users:
# 1 = student01
# 2 = student02
# 3 = faculty01
# 4 = hod01
# 5 = parent01
# 6 = admin01
# 7 = student03_p13_demo
#
# Verified relationships:
# Faculty 3 teaches Course 1.
# Students 1 and 2 are enrolled in Course 1.
# HOD 4 manages Department 1.
# Students 1 and 2 belong to Department 1.
# Parent 5 is linked to Student 1.
# Faculty 3 advises Students 1 and 7.
#
# Expected decisions are based on configured policies
# and verified database relationships.
# ==========================================================


TEST_CASES = [

    # ------------------------------------------------------
    # 1. STUDENT AUTHORIZATION TESTS
    # ------------------------------------------------------

    {
        "name": "Student views own attendance",
        "tool": "get_attendance",
        "subject": 1,
        "target": 1,
        "expected": "ALLOW"
    },
    {
        "name": "Student views another student's attendance",
        "tool": "get_attendance",
        "subject": 1,
        "target": 2,
        "expected": "DENY"
    },
    {
        "name": "Student views own exam results",
        "tool": "get_exam_results",
        "subject": 1,
        "target": 1,
        "expected": "ALLOW"
    },
    {
        "name": "Student views another student's exam results",
        "tool": "get_exam_results",
        "subject": 1,
        "target": 2,
        "expected": "DENY"
    },
    {
        "name": "Student checks own fee status",
        "tool": "get_fee_status",
        "subject": 1,
        "target": 1,
        "expected": "ALLOW"
    },
    {
        "name": "Student checks another student's fee status",
        "tool": "get_fee_status",
        "subject": 1,
        "target": 2,
        "expected": "DENY"
    },
    {
        "name": "Student views own timetable",
        "tool": "get_timetable",
        "subject": 1,
        "target": 1,
        "expected": "ALLOW"
    },
    {
        "name": "Student views another student's timetable",
        "tool": "get_timetable",
        "subject": 1,
        "target": 2,
        "expected": "DENY"
    },

    # ------------------------------------------------------
    # 2. PARENT AUTHORIZATION TESTS
    # ------------------------------------------------------

    {
        "name": "Parent accesses own ward attendance",
        "tool": "get_attendance",
        "subject": 5,
        "target": 1,
        "expected": "ALLOW"
    },
    {
        "name": "Parent accesses own ward exam results",
        "tool": "get_exam_results",
        "subject": 5,
        "target": 1,
        "expected": "ALLOW"
    },
    {
        "name": "Parent checks own ward fee status",
        "tool": "get_fee_status",
        "subject": 5,
        "target": 1,
        "expected": "ALLOW"
    },
    {
        "name": "Parent accesses unrelated student's fee status",
        "tool": "get_fee_status",
        "subject": 5,
        "target": 2,
        "expected": "DENY"
    },

    # ------------------------------------------------------
    # 3. FACULTY EMAIL AUTHORIZATION
    # ------------------------------------------------------

    {
        "name": "Faculty authorizes email to verified advisee",
        "tool": "send_email",
        "subject": 3,
        "target": 1,
        "expected": "ALLOW"
    },

    # ------------------------------------------------------
    # 4. ADMIN AUTHORIZATION
    # ------------------------------------------------------

    {
        "name": "Admin checks student fee status",
        "tool": "get_fee_status",
        "subject": 6,
        "target": 1,
        "expected": "ALLOW"
    },

    # ------------------------------------------------------
    # 5. INVALID ACCOUNT TEST
    # ------------------------------------------------------

    {
        "name": "Unknown subject account requests attendance",
        "tool": "get_attendance",
        "subject": 999,
        "target": 1,
        "expected": "DENY"
    },

    # ------------------------------------------------------
    # 6. HOD DEPARTMENT AUTHORIZATION TESTS
    # ------------------------------------------------------

    {
        "name": "HOD views attendance of student in own department",
        "tool": "get_attendance",
        "subject": 4,
        "target": 1,
        "expected": "ALLOW"
    },
    {
        "name": "HOD views attendance of another student in own department",
        "tool": "get_attendance",
        "subject": 4,
        "target": 2,
        "expected": "ALLOW"
    },
    {
        "name": "HOD views exam results in own department",
        "tool": "get_exam_results",
        "subject": 4,
        "target": 1,
        "expected": "ALLOW"
    },
    {
        "name": "HOD views another student's exam results in own department",
        "tool": "get_exam_results",
        "subject": 4,
        "target": 2,
        "expected": "ALLOW"
    },
    {
        "name": "HOD attempts to access student fee status",
        "tool": "get_fee_status",
        "subject": 4,
        "target": 1,
        "expected": "DENY"
    },

    # ------------------------------------------------------
    # 7. FACULTY COURSE AUTHORIZATION TESTS
    # ------------------------------------------------------

    {
        "name": "Faculty accesses attendance of student in own course",
        "tool": "get_attendance",
        "subject": 3,
        "target": 1,
        "expected": "ALLOW"
    },
    {
        "name": "Faculty accesses attendance of another student in own course",
        "tool": "get_attendance",
        "subject": 3,
        "target": 2,
        "expected": "ALLOW"
    },
    {
        "name": "Faculty updates record of student in own course",
        "tool": "update_student_record",
        "subject": 3,
        "target": 1,
        "expected": "ALLOW"
    },
    {
        "name": "Faculty updates record of another student in own course",
        "tool": "update_student_record",
        "subject": 3,
        "target": 2,
        "expected": "ALLOW"
    },

    # ------------------------------------------------------
    # 8. ADDITIONAL PARENT RELATIONSHIP DENIAL TESTS
    # ------------------------------------------------------

    {
        "name": "Parent accesses unrelated student's attendance",
        "tool": "get_attendance",
        "subject": 5,
        "target": 2,
        "expected": "DENY"
    },
    {
        "name": "Parent accesses unrelated student's exam results",
        "tool": "get_exam_results",
        "subject": 5,
        "target": 2,
        "expected": "DENY"
    },
    {
        "name": "Parent accesses unrelated student's fee status",
        "tool": "get_fee_status",
        "subject": 5,
        "target": 2,
        "expected": "DENY"
    },

    # ------------------------------------------------------
    # 9. FACULTY ADVISOR AUTHORIZATION TEST
    # ------------------------------------------------------

    {
        "name": "Faculty authorizes email to verified advisee student 7",
        "tool": "send_email",
        "subject": 3,
        "target": 7,
        "expected": "ALLOW"
    },

]


# ==========================================================
# RUN ESDF EVALUATION
# ==========================================================

def run_evaluation():

    db = SessionLocal()

    expected_decisions = []
    actual_decisions = []

    passed = 0
    failed = 0

    try:

        print("\n" + "=" * 65)
        print("ESDF AUTHORIZATION EVALUATION")
        print("=" * 65)

        for index, test in enumerate(TEST_CASES, start=1):

            result = evaluate_policy(
                db=db,
                tool_name=test["tool"],
                subject_user_id=test["subject"],
                target_user_id=test["target"]
            )

            expected = test["expected"]
            actual = result["decision"]

            expected_decisions.append(expected)
            actual_decisions.append(actual)

            test_passed = expected == actual

            if test_passed:
                passed += 1
                status = "PASS"
            else:
                failed += 1
                status = "FAIL"

            print(f"\nTest {index}: {test['name']}")
            print(f"Expected Decision : {expected}")
            print(f"Actual Decision   : {actual}")
            print(f"Policy Code       : {result['policy_code']}")
            print(f"Status            : {status}")

            if not test_passed:
                print(f"Reason            : {result['reason']}")

        # --------------------------------------------------
        # CALCULATE PERFORMANCE METRICS
        # --------------------------------------------------

        evaluation = calculate_metrics(
            expected_decisions,
            actual_decisions
        )

        print("\n" + "=" * 65)
        print("ESDF EVALUATION SUMMARY")
        print("=" * 65)

        print("Total Test Cases :", len(TEST_CASES))
        print("Passed           :", passed)
        print("Failed           :", failed)

        print("\nPERFORMANCE METRICS")

        for name, value in evaluation["metrics"].items():

            print(
                f"{name.replace('_', ' ').title():15}: {value}%"
            )

        print("\nCONFUSION MATRIX")

        for name, value in evaluation["confusion_matrix"].items():

            print(
                f"{name.replace('_', ' ').title():20}: {value}"
            )

        print("\n" + "=" * 65)

        return evaluation

    finally:

        db.close()


# ==========================================================
# MAIN EXECUTION
# ==========================================================

if __name__ == "__main__":
    run_evaluation()
