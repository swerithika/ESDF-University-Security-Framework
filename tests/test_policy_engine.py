
import pytest
from unittest.mock import MagicMock
from types import SimpleNamespace

from app.database import SessionLocal
from app.models.user import User
from app.models.policy import Policy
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
        db, "get_attendance", student_id, student_id
    )

    assert result["decision"] == "ALLOW"
    assert result["policy_code"] == "P2"


def test_student_cannot_access_other_student_attendance(db):
    student_id = get_user_id(db, "student01")
    other_id = get_user_id(db, "student02")

    result = evaluate_policy(
        db, "get_attendance", student_id, other_id
    )

    assert result["decision"] == "DENY"
    assert result["policy_code"] == "P3"


def test_faculty_can_access_attendance_for_own_course(db):
    faculty_id = get_user_id(db, "faculty01")
    student_id = get_user_id(db, "student01")

    result = evaluate_policy(
        db, "get_attendance", faculty_id, student_id
    )

    assert result["decision"] == "ALLOW"
    assert result["policy_code"] == "P4"


def test_faculty_cannot_access_unrelated_student(db):
    faculty_id = get_user_id(db, "faculty01")
    parent_id = get_user_id(db, "parent01")

    result = evaluate_policy(
        db, "get_attendance", faculty_id, parent_id
    )

    assert result["decision"] == "DENY"


def test_parent_can_access_own_ward_attendance(db):
    parent_id = get_user_id(db, "parent01")
    student_id = get_user_id(db, "student01")

    result = evaluate_policy(
        db, "get_attendance", parent_id, student_id
    )

    assert result["decision"] == "ALLOW"
    assert result["policy_code"] == "P7"


def test_parent_cannot_access_another_student_attendance(db):
    parent_id = get_user_id(db, "parent01")
    student_id = get_user_id(db, "student02")

    result = evaluate_policy(
        db, "get_attendance", parent_id, student_id
    )

    assert result["decision"] == "DENY"


def test_hod_can_access_department_student_attendance(db):
    hod_id = get_user_id(db, "hod01")
    student_id = get_user_id(db, "student01")

    result = evaluate_policy(
        db, "get_attendance", hod_id, student_id
    )

    assert result["decision"] == "ALLOW"
    assert result["policy_code"] == "P6"


def test_admin_can_access_fee_status(db):
    admin_id = get_user_id(db, "admin01")
    student_id = get_user_id(db, "student01")

    result = evaluate_policy(
        db, "get_fee_status", admin_id, student_id
    )

    assert result["decision"] == "ALLOW"
    assert result["policy_code"] == "P25"


def test_fee_payment_denied_for_student(db):
    student_id = get_user_id(db, "student01")

    result = evaluate_policy(
        db, "update_fee_payment", student_id, student_id
    )

    assert result["decision"] == "DENY"
    assert result["policy_code"] == "P26"


def test_fee_payment_allowed_for_admin(db):
    admin_id = get_user_id(db, "admin01")
    student_id = get_user_id(db, "student01")

    result = evaluate_policy(
        db, "update_fee_payment", admin_id, student_id
    )

    assert result["decision"] == "ALLOW"
    assert result["policy_code"] == "P27"


def test_unknown_tool_is_denied(db):
    student_id = get_user_id(db, "student01")

    result = evaluate_policy(
        db, "unknown_tool", student_id, student_id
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
            db, "get_attendance", student_id, student_id
        )

        assert result["decision"] == "DENY"

    finally:
        student.is_active = original_status
        db.commit()


# ==========================================================
# ISOLATED CONFLICT-RESOLUTION TESTS
# These tests use mocked database responses.
# They do not insert or modify Supabase policies.
# ==========================================================

def run_isolated_policy_test(policies):
    subject = SimpleNamespace(
        id=1,
        role="student",
        is_active=True
    )

    target = SimpleNamespace(
        id=1,
        role="student",
        is_active=True
    )

    mock_db = MagicMock()

    user_query = MagicMock()
    user_query.filter.return_value.first.side_effect = [
        subject,
        target
    ]

    policy_query = MagicMock()
    policy_query.filter.return_value.all.return_value = policies

    def query_side_effect(model):
        if model is User:
            return user_query

        if model is Policy:
            return policy_query

        raise AssertionError(f"Unexpected model: {model}")

    mock_db.query.side_effect = query_side_effect

    return evaluate_policy(
        mock_db,
        "test_conflict_tool",
        1,
        1
    )


def make_test_policy(code, effect, priority, specificity):
    return SimpleNamespace(
        policy_code=code,
        tool_name="test_conflict_tool",
        subject_role="student",
        relationship_type=None,
        relationship_operator=None,
        target_rule="self",
        effect=effect,
        priority=priority,
        specificity=specificity
    )


def test_higher_specificity_wins_when_priority_is_equal():
    policies = [
        make_test_policy("TEST_LOW", "DENY", 5, "LOW"),
        make_test_policy("TEST_HIGH", "ALLOW", 5, "HIGH")
    ]

    result = run_isolated_policy_test(policies)

    assert result["decision"] == "ALLOW"
    assert result["policy_code"] == "TEST_HIGH"


def test_deny_wins_when_priority_and_specificity_are_equal():
    policies = [
        make_test_policy("TEST_ALLOW", "ALLOW", 5, "HIGH"),
        make_test_policy("TEST_DENY", "DENY", 5, "HIGH")
    ]

    result = run_isolated_policy_test(policies)

    assert result["decision"] == "DENY"
    assert result["policy_code"] == "TEST_DENY"
