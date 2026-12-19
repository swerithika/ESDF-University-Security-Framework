
def calculate_metrics(expected_decisions, actual_decisions):
    """
    Calculate authorization evaluation metrics.

    Positive class: DENY
    Negative class: ALLOW

    expected_decisions: Correct decisions from test dataset.
    actual_decisions: Decisions returned by ESDF.
    """

    if len(expected_decisions) != len(actual_decisions):
        raise ValueError(
            "Expected and actual decision lists must have equal length."
        )

    if not expected_decisions:
        raise ValueError("No test cases provided.")

    valid_decisions = {"ALLOW", "DENY"}

    expected = [str(x).upper() for x in expected_decisions]
    actual = [str(x).upper() for x in actual_decisions]

    if not all(x in valid_decisions for x in expected + actual):
        raise ValueError("Decisions must be ALLOW or DENY.")

    # DENY is treated as the positive class.
    TP = TN = FP = FN = 0

    for expected_decision, actual_decision in zip(expected, actual):

        if expected_decision == "DENY" and actual_decision == "DENY":
            TP += 1

        elif expected_decision == "ALLOW" and actual_decision == "ALLOW":
            TN += 1

        elif expected_decision == "ALLOW" and actual_decision == "DENY":
            FP += 1

        elif expected_decision == "DENY" and actual_decision == "ALLOW":
            FN += 1

    total = len(expected)

    accuracy = (TP + TN) / total

    precision = TP / (TP + FP) if (TP + FP) else 0.0

    recall = TP / (TP + FN) if (TP + FN) else 0.0

    f1_score = (
        2 * precision * recall / (precision + recall)
        if (precision + recall)
        else 0.0
    )

    return {
        "total_test_cases": total,

        "confusion_matrix": {
            "true_positive": TP,
            "true_negative": TN,
            "false_positive": FP,
            "false_negative": FN
        },

        "metrics": {
            "accuracy": round(accuracy * 100, 2),
            "precision": round(precision * 100, 2),
            "recall": round(recall * 100, 2),
            "f1_score": round(f1_score * 100, 2)
        }
    }