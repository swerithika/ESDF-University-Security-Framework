
from sqlalchemy.orm import Session

from app.models.user import User

from app.models.university import (
    Department,
    StudentProfile,
    StudentCourse,
    FacultyCourse,
    ParentStudent,
    AdvisorStudent
)


def verify_relationship(
    db: Session,
    subject_user_id: int,
    target_user_id: int,
    relationship_type: str
) -> bool:
    """
    Verify relationships using trusted university database records.

    Both subject and target accounts must exist and be active.
    Relationship information is never accepted directly
    from an AI agent or untrusted client.
    """

    # Step 1: Verify that the subject account exists and is active.
    subject = db.query(User).filter(
        User.id == subject_user_id,
        User.is_active.is_(True)
    ).first()

    # Step 2: Verify that the target account exists and is active.
    target = db.query(User).filter(
        User.id == target_user_id,
        User.is_active.is_(True)
    ).first()

    # Reject missing or inactive accounts.
    if subject is None or target is None:
        return False

    # Step 3: Verify faculty-to-student course relationship.
    if relationship_type == "teaches_course":

        if subject.role.lower() != "faculty":
            return False

        if target.role.lower() != "student":
            return False

        matching_record = (
            db.query(FacultyCourse.id)
            .join(
                StudentCourse,
                StudentCourse.course_id == FacultyCourse.course_id
            )
            .filter(
                FacultyCourse.faculty_user_id == subject_user_id,
                StudentCourse.student_user_id == target_user_id
            )
            .first()
        )

        return matching_record is not None

    # Step 4: Verify HOD-to-student department relationship.
    if relationship_type == "manages_department":

        if subject.role.lower() != "hod":
            return False

        if target.role.lower() != "student":
            return False

        matching_record = (
            db.query(Department.id)
            .join(
                StudentProfile,
                StudentProfile.department_id == Department.id
            )
            .filter(
                Department.hod_user_id == subject_user_id,
                StudentProfile.user_id == target_user_id
            )
            .first()
        )

        return matching_record is not None

    # Step 5: Verify parent-to-student relationship.
    if relationship_type == "parent_of":

        if subject.role.lower() != "parent":
            return False

        if target.role.lower() != "student":
            return False

        matching_record = (
            db.query(ParentStudent.id)
            .filter(
                ParentStudent.parent_user_id == subject_user_id,
                ParentStudent.student_user_id == target_user_id
            )
            .first()
        )

        return matching_record is not None
    if relationship_type == "advisor_of":
        if (
            subject.role.lower() != "faculty"
            or target.role.lower() != "student"
        ):
            return False

        matching_record = db.query(AdvisorStudent.id).filter(
            AdvisorStudent.advisor_user_id == subject_user_id,
            AdvisorStudent.student_user_id == target_user_id
        ).first()

        return matching_record is not None

    # Reject unsupported relationship types.
    raise ValueError(
        f"Unsupported relationship type: {relationship_type}"
    )
