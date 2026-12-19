
from sqlalchemy import Column, Integer, String, Text, DateTime
from sqlalchemy.sql import func

from app.database import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)

    tool_name = Column(String(100), nullable=False)

    subject_user_id = Column(Integer, nullable=False)

    target_user_id = Column(Integer, nullable=False)

    decision = Column(String(10), nullable=False)

    policy_code = Column(String(20), nullable=True)

    reason = Column(Text, nullable=False)

    previous_hash = Column(String(64), nullable=True)

    record_hash = Column(String(64), nullable=False, unique=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
