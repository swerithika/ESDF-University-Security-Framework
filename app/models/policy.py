
from sqlalchemy import Column, Integer, String, Boolean, Text
from app.database import Base


class Policy(Base):
    __tablename__ = "policies"

    id = Column(Integer, primary_key=True, index=True)

    policy_code = Column(String(20), unique=True, nullable=False)
    tool_name = Column(String(100), nullable=False)
    subject_role = Column(String(30), nullable=False)

    # Relationship between subject and target
    relationship_type = Column(String(50), nullable=True)
    relationship_operator = Column(String(20), nullable=True)

    # Target condition
    target_rule = Column(String(100), nullable=False)

    effect = Column(String(10), nullable=False)
    priority = Column(Integer, nullable=False)
    specificity = Column(String(20), nullable=True)

    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
