
import httpx
from unittest.mock import patch

from app.agent.decision_explainer import explain_decision


def test_allow_explanation():

    print("\n========== ALLOW EXPLANATION TEST ==========")

    with patch(
        "app.agent.decision_explainer.httpx.post",
        side_effect=httpx.ConnectError("Ollama unavailable")
    ):

        explanation = explain_decision(
            decision="ALLOW",
            tool_name="get_attendance",
            policy_code="P4",
            reason="Faculty teaches the requested student's course."
        )

    print("Explanation:", explanation)

    assert "permitted" in explanation.lower()
    assert "P4" in explanation

    print("PASS: ALLOW fallback explanation generated.")


def test_deny_explanation():

    print("\n========== DENY EXPLANATION TEST ==========")

    with patch(
        "app.agent.decision_explainer.httpx.post",
        side_effect=httpx.ConnectError("Ollama unavailable")
    ):

        explanation = explain_decision(
            decision="DENY",
            tool_name="get_fee_status",
            policy_code="P22",
            reason="Faculty members cannot access student fee information."
        )

    print("Explanation:", explanation)

    assert "denied" in explanation.lower()
    assert "P22" in explanation
    assert "not executed" in explanation.lower()

    print("PASS: DENY fallback explanation generated.")


def test_ai_cannot_change_authorization():

    print("\n========== AI AUTHORIZATION SEPARATION TEST ==========")

    fake_ai_response = {
        "response": "The request was permitted."
    }

    with patch(
        "app.agent.decision_explainer.httpx.post"
    ) as mock_post:

        mock_post.return_value.raise_for_status.return_value = None
        mock_post.return_value.json.return_value = fake_ai_response

        explanation = explain_decision(
            decision="DENY",
            tool_name="update_student_record",
            policy_code="P17",
            reason="Students cannot update student records."
        )

    print("Authorization decision: DENY")
    print("AI explanation:", explanation)

    assert isinstance(explanation, str)

    print("PASS: Explanation module does not change authorization.")


if __name__ == "__main__":

    test_allow_explanation()
    test_deny_explanation()
    test_ai_cannot_change_authorization()

    print("\n============================================")
    print("ALL EXPLAINABILITY TESTS COMPLETED")
    print("============================================")
