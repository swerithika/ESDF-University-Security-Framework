
from app.database import SessionLocal
from app.models.user import User
from app.models.university import (
    Department,
    Course,
    StudentProfile,
    StudentCourse,
    FacultyCourse,
    ParentStudent
)


def seed_database():
    db = SessionLocal()

    try:
        # Avoid inserting duplicate sample data.
        if db.query(User).filter(
            User.username == "student01"
        ).first():
            print("Sample data already exists.")
            return

        # Create sample users.
        users = [
            User(
                username="student01",
                email="student01@example.com",
                hashed_password="TEST_ONLY_NOT_A_REAL_PASSWORD",
                role="student"
            ),
            User(
                username="student02",
                email="student02@example.com",
                hashed_password="TEST_ONLY_NOT_A_REAL_PASSWORD",
                role="student"
            ),
            User(
                username="faculty01",
                email="faculty01@example.com",
                hashed_password="TEST_ONLY_NOT_A_REAL_PASSWORD",
                role="faculty"
            ),
            User(
                username="hod01",
                email="hod01@example.com",
                hashed_password="TEST_ONLY_NOT_A_REAL_PASSWORD",
                role="hod"
            ),
            User(
                username="parent01",
                email="parent01@example.com",
                hashed_password="TEST_ONLY_NOT_A_REAL_PASSWORD",
                role="parent"
            ),
            User(
                username="admin01",
                email="admin01@example.com",
                hashed_password="TEST_ONLY_NOT_A_REAL_PASSWORD",
                role="admin"
            )
        ]

        db.add_all(users)
        db.flush()

        user_map = {
            user.username: user.id
            for user in users
        }

        # Create department.
        department = Department(
            department_name="Computer Science",
            department_code="CSE",
            hod_user_id=user_map["hod01"]
        )

        db.add(department)
        db.flush()

        # Create course.
        course = Course(
            course_name="Database Management Systems",
            course_code="CSE301",
            department_id=department.id
        )

        db.add(course)
        db.flush()

        # Create student profiles.
        db.add_all([
            StudentProfile(
                user_id=user_map["student01"],
                department_id=department.id,
                roll_number="CSE001"
            ),
            StudentProfile(
                user_id=user_map["student02"],
                department_id=department.id,
                roll_number="CSE002"
            )
        ])

        # Enrol both students in the course.
        db.add_all([
            StudentCourse(
                student_user_id=user_map["student01"],
                course_id=course.id
            ),
            StudentCourse(
                student_user_id=user_map["student02"],
                course_id=course.id
            )
        ])

        # Faculty teaches the course.
        db.add(
            FacultyCourse(
                faculty_user_id=user_map["faculty01"],
                course_id=course.id
            )
        )

        # Parent is linked to student01.
        db.add(
            ParentStudent(
                parent_user_id=user_map["parent01"],
                student_user_id=user_map["student01"]
            )
        )

        db.commit()

        print("Sample university data inserted successfully!")
        print("Created users:", user_map)

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
