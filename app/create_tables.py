from app.database import Base, engine

# Import all models to register their table
   
from app.models import (
    User,
    Policy,
    Department,
    Course,
    StudentProfile,
    StudentCourse,
    FacultyCourse,
    ParentStudent,
    AuditLog
)

# Create tables
Base.metadata.create_all(bind=engine)

print("All ESDF database tables created successfully!")