
def get_timetable(target_user_id: int):
    return {
        "tool": "get_timetable",
        "student_id": target_user_id,
        "data": "Sample timetable: Monday - Python, Tuesday - DBMS"
    }


def get_attendance(target_user_id: int):
    return {
        "tool": "get_attendance",
        "student_id": target_user_id,
        "data": "Sample attendance: 85%"
    }


def get_exam_results(target_user_id: int):
    return {
        "tool": "get_exam_results",
        "student_id": target_user_id,
        "data": "Sample exam result: Pass"
    }


def get_fee_status(target_user_id: int):
    return {
        "tool": "get_fee_status",
        "student_id": target_user_id,
        "data": "Sample fee status: Paid"
    }


# Demo-only implementation: does not send a real email.
def send_email(target_user_id: int):
    return {
        "tool": "send_email",
        "recipient_user_id": target_user_id,
        "email_sent": False,
        "message": "Demo only: authorization is supported, but no email was sent."
    }


# Demo-only implementation: does not modify a real student record.
def update_student_record(target_user_id: int):
    return {
        "tool": "update_student_record",
        "student_id": target_user_id,
        "updated": False,
        "message": "Demo only: no student record was modified."
    }


# Demo-only implementation: does not process a real payment.
def update_fee_payment(target_user_id: int):
    return {
        "tool": "update_fee_payment",
        "student_id": target_user_id,
        "payment_updated": False,
        "message": "Demo only: no payment was processed."
    }


TOOL_REGISTRY = {
    "get_timetable": get_timetable,
    "get_attendance": get_attendance,
    "get_exam_results": get_exam_results,
    "get_fee_status": get_fee_status,
    "send_email": send_email,
    "update_student_record": update_student_record,
    "update_fee_payment": update_fee_payment
}


def execute_tool(tool_name: str, target_user_id: int):
    tool_function = TOOL_REGISTRY.get(tool_name)

    if tool_function is None:
        raise ValueError("Tool is not registered in the secure gateway.")

    return tool_function(target_user_id)
