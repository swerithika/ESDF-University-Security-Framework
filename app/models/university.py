
from sqlalchemy import Column, Integer, String, ForeignKey, UniqueConstraint

from app.database import Base


class Department(Base):
    __tablename__ = "departments"

    id = Column(Integer, primary_key=True, index=True)
    department_name = Column(String(100), unique=True, nullable=False)
    department_code = Column(String(20), unique=True, nullable=False)

    # User who manages this department
    hod_user_id = Column(
        Integer,
        ForeignKey("users.id"),
        unique=True,
        nullable=True
    )


class Course(Base):
    __tablename__ = "courses"

    id = Column(Integer, primary_key=True, index=True)
    course_name = Column(String(150), nullable=False)
    course_code = Column(String(30), unique=True, nullable=False)

    department_id = Column(
        Integer,
        ForeignKey("departments.id"),
        nullable=False
    )


class StudentProfile(Base):
    __tablename__ = "student_profiles"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        unique=True,
        nullable=False
    )

    department_id = Column(
        Integer,
        ForeignKey("departments.id"),
        nullable=False
    )

    roll_number = Column(String(30), unique=True, nullable=False)


class StudentCourse(Base):
    __tablename__ = "student_courses"

    id = Column(Integer, primary_key=True, index=True)

    student_user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    course_id = Column(
        Integer,
        ForeignKey("courses.id"),
        nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "student_user_id",
            "course_id",
            name="uq_student_course"
        ),
    )


class FacultyCourse(Base):
    __tablename__ = "faculty_courses"

    id = Column(Integer, primary_key=True, index=True)

    faculty_user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    course_id = Column(
        Integer,
        ForeignKey("courses.id"),
        nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "faculty_user_id",
            "course_id",
            name="uq_faculty_course"
        ),
    )


class ParentStudent(Base):
    __tablename__ = "parent_student"

    id = Column(Integer, primary_key=True, index=True)

    parent_user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    student_user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "parent_user_id",
            "student_user_id",
            name="uq_parent_student"
        ),
    )

class AdvisorStudent(Base):
    __tablename__ = "advisor_students"

    id = Column(Integer, primary_key=True, index=True)

    advisor_user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    student_user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "advisor_user_id",
            "student_user_id",
            name="unique_advisor_student"
        ),
    )
