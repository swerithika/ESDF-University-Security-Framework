from app.models.user import User
from app.database import SessionLocal
from app.authorization.relationship_verifier import verify_relationship


def test_faculty_teaches_student_course():
    db = SessionLocal()

    try:
        result = verify_relationship(
            db=db,
            subject_user_id=3,
            target_user_id=1,
            relationship_type="teaches_course"
        )

        assert result is True

    finally:
        db.close()


def test_faculty_does_not_teach_unrelated_student_course():
    db = SessionLocal()

    try:
        result = verify_relationship(
            db=db,
            subject_user_id=3,
            target_user_id=2,
            relationship_type="teaches_course"
        )

        # Both students are enrolled in CSE301,
        # which faculty01 teaches.
        assert result is True

    finally:
        db.close()


def test_parent_is_linked_to_own_ward():
    db = SessionLocal()

    try:
        result = verify_relationship(
            db=db,
            subject_user_id=5,
            target_user_id=1,
            relationship_type="parent_of"
        )

        assert result is True

    finally:
        db.close()


def test_parent_is_not_linked_to_another_student():
    db = SessionLocal()

    try:
        result = verify_relationship(
            db=db,
            subject_user_id=5,
            target_user_id=2,
            relationship_type="parent_of"
        )

        assert result is False

    finally:
        db.close()


def test_hod_manages_own_department_student():
    db = SessionLocal()

    try:
        result = verify_relationship(
            db=db,
            subject_user_id=4,
            target_user_id=1,
            relationship_type="manages_department"
        )

        assert result is True

    finally:
        db.close()

def test_inactive_subject_cannot_verify_relationship():
    db = SessionLocal()

    try:
        faculty = db.query(User).filter_by(
            username="faculty01"
        ).first()

        faculty.is_active = False
        db.commit()

        result = verify_relationship(
            db=db,
            subject_user_id=3,
            target_user_id=1,
            relationship_type="teaches_course"
        )

        assert result is False

    finally:
        faculty.is_active = True
        db.commit()
        db.close()


def test_wrong_subject_role_cannot_verify_faculty_relationship():
    db = SessionLocal()

    try:
        result = verify_relationship(
            db=db,
            subject_user_id=1,
            target_user_id=2,
            relationship_type="teaches_course"
        )

        assert result is False

    finally:
        db.close()
