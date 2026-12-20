
from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    DateTime,
    ForeignKey,
    func
)

from app.database import Base


class EvaluationTestCase(Base):
    __tablename__ = "evaluation_test_cases"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String(200), nullable=False)

    tool_name = Column(String(100), nullable=False)

    subject_user_id = Column(Integer, nullable=False)

    target_user_id = Column(Integer, nullable=False)

    expected_decision = Column(String(10), nullable=False)

    is_active = Column(Boolean, default=True, nullable=False)

    created_by = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
