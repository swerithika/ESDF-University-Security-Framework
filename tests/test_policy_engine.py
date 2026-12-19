
import pytest

from app.database import SessionLocal
from app.models.user import User
from app.authorization.policy_engine import evaluate_policy


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def get_user_id(db, username):
    user = db.query(User).filter(
        User.username == username
    ).first()

    assert user is not None, f"Missing test user: {username}"
    return user.id


def test_student_can_access_own_attendance(db):
    student_id = get_user_id(db, "student01")

    result = evaluate_policy(
        db,
        "get_attendance",
        student_id,
        student_id
    )

    assert result["decision"] == "ALLOW"
    assert result["policy_code"] == "P2"


def test_student_cannot_access_other_student_attendance(db):
    student_id = get_user_id(db, "student01")
    other_id = get_user_id(db, "student02")

    result = evaluate_policy(
        db,
        "get_attendance",
        student_id,
        other_id
    )

    assert result["decision"] == "DENY"
    assert result["policy_code"] == "P3"


def test_faculty_can_access_attendance_for_own_course(db):
    faculty_id = get_user_id(db, "faculty01")
    student_id = get_user_id(db, "student01")

    result = evaluate_policy(
        db,
        "get_attendance",
        faculty_id,
        student_id
    )

    assert result["decision"] == "ALLOW"
    assert result["policy_code"] == "P4"


def test_faculty_cannot_access_unrelated_student(db):
    faculty_id = get_user_id(db, "faculty01")
    parent_id = get_user_id(db, "parent01")

    result = evaluate_policy(
        db,
        "get_attendance",
        faculty_id,
        parent_id
    )

    assert result["decision"] == "DENY"


def test_parent_can_access_own_ward_attendance(db):
    parent_id = get_user_id(db, "parent01")
    student_id = get_user_id(db, "student01")

    result = evaluate_policy(
        db,
        "get_attendance",
        parent_id,
        student_id
    )

    assert result["decision"] == "ALLOW"
    assert result["policy_code"] == "P7"


def test_parent_cannot_access_another_student_attendance(db):
    parent_id = get_user_id(db, "parent01")
    student_id = get_user_id(db, "student02")

    result = evaluate_policy(
        db,
        "get_attendance",
        parent_id,
        student_id
    )

    assert result["decision"] == "DENY"


def test_hod_can_access_department_student_attendance(db):
    hod_id = get_user_id(db, "hod01")
    student_id = get_user_id(db, "student01")

    result = evaluate_policy(
        db,
        "get_attendance",
        hod_id,
        student_id
    )

    assert result["decision"] == "ALLOW"
    assert result["policy_code"] == "P6"


def test_admin_can_access_fee_status(db):
    admin_id = get_user_id(db, "admin01")
    student_id = get_user_id(db, "student01")

    result = evaluate_policy(
        db,
        "get_fee_status",
        admin_id,
        student_id
    )

    assert result["decision"] == "ALLOW"
    assert result["policy_code"] == "P25"


def test_fee_payment_denied_for_student(db):
    student_id = get_user_id(db, "student01")

    result = evaluate_policy(
        db,
        "update_fee_payment",
        student_id,
        student_id
    )

    assert result["decision"] == "DENY"
    assert result["policy_code"] == "P26"


def test_fee_payment_allowed_for_admin(db):
    admin_id = get_user_id(db, "admin01")
    student_id = get_user_id(db, "student01")

    result = evaluate_policy(
        db,
        "update_fee_payment",
        admin_id,
        student_id
    )

    assert result["decision"] == "ALLOW"
    assert result["policy_code"] == "P27"


def test_unknown_tool_is_denied(db):
    student_id = get_user_id(db, "student01")

    result = evaluate_policy(
        db,
        "unknown_tool",
        student_id,
        student_id
    )

    assert result["decision"] == "DENY"
    assert result["policy_code"] is None


def test_inactive_subject_is_denied(db):
    student_id = get_user_id(db, "student01")
    student = db.query(User).filter(
        User.id == student_id
    ).first()

    original_status = student.is_active

    try:
        student.is_active = False
        db.commit()

        result = evaluate_policy(
            db,
            "get_attendance",
            student_id,
            student_id
        )

        assert result["decision"] == "DENY"

    finally:
        student.is_active = original_status
        db.commit()
