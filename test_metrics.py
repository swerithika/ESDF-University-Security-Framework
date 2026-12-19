
from app.evaluation.metrics import calculate_metrics

expected = [
    "DENY", "DENY", "DENY", "DENY",
    "ALLOW", "ALLOW", "ALLOW", "ALLOW"
]

actual = [
    "DENY", "DENY", "ALLOW", "DENY",
    "ALLOW", "ALLOW", "DENY", "ALLOW"
]

results = calculate_metrics(expected, actual)

print("\nESDF EVALUATION RESULTS")
print("-----------------------")
print(results)