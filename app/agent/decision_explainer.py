
import httpx

OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "llama3.2:1b"

TOOL_NAMES = {
    "get_attendance": "attendance records",
    "get_timetable": "class timetable",
    "get_exam_results": "exam results",
    "get_fee_status": "fee information",
    "send_email": "sending an email",
    "update_student_record": "updating a student record",
    "update_fee_payment": "updating a fee payment"
}


def create_fallback_explanation(
    decision,
    tool_name,
    policy_code,
    reason
):
    resource = TOOL_NAMES.get(
        tool_name,
        tool_name.replace("_", " ")
    )

    reason_text = str(reason or "").strip()

    policy_text = (
        f" The applicable policy is {policy_code}."
        if policy_code else ""
    )

    if decision == "ALLOW":
        explanation = (
            f"Your request was approved. "
            f"The university access rules allow this request "
            f"for {resource}."
            f"{policy_text} "
            f"ESDF permitted the request."
        )
    else:
        explanation = (
            f"Your request was denied. "
            f"The university access rules did not allow this "
            f"request for {resource}."
            f"{policy_text} "
            f"The requested operation was not executed by ESDF. "
        )

    if reason_text:
        explanation += f" Reason recorded by ESDF: {reason_text}"

    return explanation


def explain_decision(
    decision,
    tool_name,
    policy_code,
    reason,
    result=None
):
    """
    Explain an already-finalized ESDF authorization decision.

    IMPORTANT:
    This function only explains the decision.
    It never authorizes, denies, or executes a tool.
    """

    decision = str(decision or "").upper().strip()

    if decision not in ("ALLOW", "DENY"):
        return (
            "ESDF could not provide an explanation "
            "because the decision is invalid."
        )

    fallback = create_fallback_explanation(
        decision,
        tool_name,
        policy_code,
        reason
    )

    resource = TOOL_NAMES.get(
        tool_name,
        str(tool_name).replace("_", " ")
    )

    expected_start = (
        "Your request was approved."
        if decision == "ALLOW"
        else "Your request was denied."
    )

    prompt = f"""
You are the ESDF student-friendly policy explanation assistant.

Your job is ONLY to explain an authorization decision that has
already been finalized by the ESDF policy engine.

You MUST NOT change, question, or override the decision.

Explain the result to a university student who has no technical
knowledge of cybersecurity.

Use simple, friendly English.

FINAL ESDF DECISION: {decision}
TOOL REQUESTED: {resource}
POLICY CODE: {policy_code}
POLICY ENGINE REASON: {reason}
TOOL RESULT: {result}

Instructions:

1. Start your response with exactly:
   "{expected_start}"

2. Explain what the policy engine's recorded reason means
   in everyday language.

3. Explain why the university access rule applies to this request,
   using only the facts provided above.

4. Explain what the decision means for the student.

5. Do not invent university rules, relationships, user details,
   or policy conditions.

6. Do not merely repeat the policy code.

7. Avoid technical words unless you explain them simply.

8. If the recorded reason does not provide enough information,
   clearly say that the system's recorded reason does not provide
   further details. Do not guess.

9. If the decision is DENY, never say that the requested operation
   was completed or that information was retrieved.

10. Keep the response between 3 and 6 short sentences.

Return only the explanation.
"""

    try:
        response = httpx.post(
            OLLAMA_URL,
            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.2
                }
            },
            timeout=60
        )

        response.raise_for_status()

        data = response.json()
        explanation = str(data.get("response", "")).strip()

        if not explanation:
            return fallback

        if not explanation.startswith(expected_start):
            return fallback

        lowered = explanation.lower()

        if decision == "DENY":
            forbidden_phrases = [
                "your request was approved",
                "access was permitted",
                "the request was successful",
                "the information was retrieved"
            ]

            if any(phrase in lowered for phrase in forbidden_phrases):
                return fallback

        if decision == "ALLOW":
            forbidden_phrases = [
                "your request was denied",
                "access was blocked",
                "access was denied",
                "the operation was not executed"
            ]

            if any(phrase in lowered for phrase in forbidden_phrases):
                return fallback

        return explanation

    except (
        httpx.HTTPError,
        ValueError,
        KeyError,
        TypeError
    ):
        return fallback
