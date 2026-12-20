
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
    reason,
    requester=None,
    requester_role=None,
    target=None
):
    resource = TOOL_NAMES.get(
        tool_name,
        str(tool_name or "requested operation").replace("_", " ")
    )

    decision = str(decision).upper()
    requester = requester or "The requesting user"
    target = target or "the requested user"

    if requester == target:
        access_context = (
            f"{requester} requested their own {resource}."
        )
    else:
        access_context = (
            f"{requester} requested {resource} belonging to {target}."
        )

    role_context = (
        f" The requester's role is {requester_role}."
        if requester_role else ""
    )

    policy_context = (
        f" Policy {policy_code} matched."
        if policy_code else
        " No matching active policy was found."
    )

    reason_text = str(reason or "").strip()

    if decision == "ALLOW":
        explanation = (
            f"Your request was approved. "
            f"{access_context}"
            f"{role_context}"
            f"{policy_context} "
            f"ESDF permitted the requested operation."
        )
    else:
        explanation = (
            f"Your request was denied. "
            f"{access_context}"
            f"{role_context}"
            f"{policy_context} "
            f"ESDF blocked the operation, so the requested "
            f"tool was not executed."
        )

    if reason_text:
        explanation += f" Recorded reason: {reason_text}"

    return explanation


def explain_decision(
    decision,
    tool_name,
    policy_code,
    reason,
    result=None,
    requester=None,
    requester_role=None,
    target=None
):
    """
    Explain an already-finalized ESDF decision.

    This function cannot authorize, deny, or execute tools.
    The policy engine remains the only authorization authority.
    """

    decision = str(decision or "").upper().strip()

    if decision not in ("ALLOW", "DENY"):
        return (
            "ESDF could not provide an explanation "
            "because the decision is invalid."
        )

    fallback = create_fallback_explanation(
        decision=decision,
        tool_name=tool_name,
        policy_code=policy_code,
        reason=reason,
        requester=requester,
        requester_role=requester_role,
        target=target
    )

    expected_start = (
        "Your request was approved."
        if decision == "ALLOW"
        else "Your request was denied."
    )

    resource = TOOL_NAMES.get(
        tool_name,
        str(tool_name).replace("_", " ")
    )

    prompt = f"""
You are the ESDF explanation assistant.

Your ONLY job is to explain a decision already made by
the ESDF policy engine.

Never change or override the decision.

Use simple English and short sentences.

VERIFIED REQUEST INFORMATION:
Requester: {requester or "Not provided"}
Requester role: {requester_role or "Not provided"}
Target user: {target or "Not provided"}
Requested tool: {resource}
Final decision: {decision}
Matched policy: {policy_code or "No matching policy"}
Recorded reason: {reason or "No additional reason"}
Tool result: {result if decision == "ALLOW" else "Not executed"}

STRICT RULES:

1. Start exactly with: "{expected_start}"

2. Correctly identify who requested the information
   and whose information was requested, if provided.

3. Explain the actual recorded decision and policy.

4. Never invent relationships, permissions, or university rules.

5. Never claim that information was retrieved when the
   decision is DENY.

6. Never claim that a denied operation was executed.

7. Never claim that a permitted operation was denied.

8. If details are missing, say they were not provided.

9. Explain that the policy engine, not the AI,
   made the authorization decision.

10. Use 3 to 5 short sentences.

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
                    "temperature": 0.1
                }
            },
            timeout=30
        )

        response.raise_for_status()

        data = response.json()
        explanation = str(data.get("response", "")).strip()

        if not explanation.startswith(expected_start):
            return fallback

        lowered = explanation.lower()

        if decision == "DENY":
            forbidden = [
                "your request was approved",
                "access was permitted",
                "the request was successful",
                "the information was retrieved",
                "the operation was completed"
            ]
        else:
            forbidden = [
                "your request was denied",
                "access was blocked",
                "access was denied",
                "the operation was not executed"
            ]

        if any(phrase in lowered for phrase in forbidden):
            return fallback

        return explanation

    except (
        httpx.HTTPError,
        ValueError,
        KeyError,
        TypeError
    ):
        return fallback
