
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import SessionLocal
from app.models.user import User
from app.models.policy import Policy
from app.auth.dependencies import require_admin


router = APIRouter(
    prefix="/admin/policies",
    tags=["Policy Management"]
)


VALID_ROLES = {
    "student", "faculty", "hod", "parent", "admin", "*"
}

VALID_TOOLS = {
    "get_timetable",
    "get_attendance",
    "get_exam_results",
    "get_fee_status",
    "send_email",
    "update_student_record",
    "update_fee_payment"
}

VALID_TARGET_RULES = {
    "self",
    "self_or_advisor",
    "other_student",
    "any_student",
    "any_target",
    "own_course",
    "own_department",
    "bulk_or_class_wide"
}

VALID_RELATIONSHIPS = {
    "teaches_course",
    "manages_department",
    "parent_of"
}

EXPECTED_RELATIONSHIP_ROLES = {
    "teaches_course": "faculty",
    "manages_department": "hod",
    "parent_of": "parent"
}

VALID_OPERATORS = {"EXISTS", "NOT_EXISTS"}
VALID_EFFECTS = {"ALLOW", "DENY"}
VALID_SPECIFICITY = {"HIGH", "MEDIUM", "LOW"}


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def policy_response(policy):
    return {
        "id": policy.id,
        "policy_code": policy.policy_code,
        "tool_name": policy.tool_name,
        "subject_role": policy.subject_role,
        "relationship_type": policy.relationship_type,
        "relationship_operator": policy.relationship_operator,
        "target_rule": policy.target_rule,
        "effect": policy.effect,
        "priority": policy.priority,
        "specificity": policy.specificity,
        "description": policy.description,
        "is_active": policy.is_active
    }


class PolicyCreate(BaseModel):
    policy_code: str = Field(min_length=1, max_length=20)
    tool_name: str = Field(min_length=1, max_length=100)
    subject_role: str = Field(min_length=1, max_length=30)

    relationship_type: str | None = None
    relationship_operator: str | None = None

    target_rule: str = Field(min_length=1, max_length=100)

    effect: str
    priority: int = Field(ge=0)
    specificity: str | None = None
    description: str | None = None
    is_active: bool = True


class PolicyUpdate(BaseModel):
    policy_code: str | None = Field(
        default=None, min_length=1, max_length=20
    )
    tool_name: str | None = Field(
        default=None, min_length=1, max_length=100
    )
    subject_role: str | None = Field(
        default=None, min_length=1, max_length=30
    )

    relationship_type: str | None = None
    relationship_operator: str | None = None

    target_rule: str | None = Field(
        default=None, min_length=1, max_length=100
    )

    effect: str | None = None
    priority: int | None = Field(default=None, ge=0)
    specificity: str | None = None
    description: str | None = None


class PolicyStatus(BaseModel):
    is_active: bool


def validate_policy_data(data):
    """Validate policy values against the authorization engine."""

    data["policy_code"] = data["policy_code"].strip().upper()
    data["tool_name"] = data["tool_name"].strip().lower()
    data["subject_role"] = data["subject_role"].strip().lower()
    data["target_rule"] = data["target_rule"].strip().lower()
    data["effect"] = data["effect"].strip().upper()

    if data["tool_name"] not in VALID_TOOLS:
        raise HTTPException(400, "Unsupported tool name")

    if data["subject_role"] not in VALID_ROLES:
        raise HTTPException(400, "Unsupported subject role")

    if data["effect"] not in VALID_EFFECTS:
        raise HTTPException(400, "Effect must be ALLOW or DENY")

    if data["priority"] < 0:
        raise HTTPException(400, "Priority cannot be negative")

    if data["specificity"] is not None:
        data["specificity"] = data["specificity"].strip().upper()

        if data["specificity"] not in VALID_SPECIFICITY:
            raise HTTPException(
                400,
                "Specificity must be HIGH, MEDIUM, LOW or null"
            )

    relationship_type = data["relationship_type"]
    relationship_operator = data["relationship_operator"]

    if relationship_type is not None:
        relationship_type = relationship_type.strip().lower()
        data["relationship_type"] = relationship_type

        if relationship_type not in VALID_RELATIONSHIPS:
            raise HTTPException(400, "Unsupported relationship type")

        if relationship_operator is None:
            raise HTTPException(
                400,
                "Relationship operator is required for relationship policies"
            )

        relationship_operator = relationship_operator.strip().upper()
        data["relationship_operator"] = relationship_operator

        if relationship_operator not in VALID_OPERATORS:
            raise HTTPException(
                400,
                "Relationship operator must be EXISTS or NOT_EXISTS"
            )

        expected_role = EXPECTED_RELATIONSHIP_ROLES[relationship_type]

        if data["subject_role"] not in (expected_role, "*"):
            raise HTTPException(
                400,
                f"{relationship_type} requires subject role {expected_role}"
            )

    elif relationship_operator is not None:
        raise HTTPException(
            400,
            "Relationship operator cannot be set without a relationship type"
        )

    elif data["target_rule"] not in VALID_TARGET_RULES:
        raise HTTPException(400, "Unsupported target rule")

    return data


def check_duplicate_code(db, policy_code, exclude_id=None):
    query = db.query(Policy).filter(
        Policy.policy_code == policy_code
    )

    if exclude_id is not None:
        query = query.filter(Policy.id != exclude_id)

    if query.first():
        raise HTTPException(409, "Policy code already exists")


@router.get("")
def list_policies(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    policies = db.query(Policy).order_by(Policy.id).all()
    return [policy_response(policy) for policy in policies]


@router.post("", status_code=201)
def create_policy(
    request: PolicyCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    data = validate_policy_data(request.model_dump())

    check_duplicate_code(db, data["policy_code"])

    policy = Policy(**data)

    try:
        db.add(policy)
        db.commit()
        db.refresh(policy)
        return policy_response(policy)

    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Policy code already exists")


def apply_policy_update(policy_id, request, db):
    policy = db.query(Policy).filter(
        Policy.id == policy_id
    ).first()

    if policy is None:
        raise HTTPException(404, "Policy not found")

    changes = request.model_dump(exclude_unset=True)

    if not changes:
        raise HTTPException(400, "No policy changes supplied")

    current_data = {
        "policy_code": policy.policy_code,
        "tool_name": policy.tool_name,
        "subject_role": policy.subject_role,
        "relationship_type": policy.relationship_type,
        "relationship_operator": policy.relationship_operator,
        "target_rule": policy.target_rule,
        "effect": policy.effect,
        "priority": policy.priority,
        "specificity": policy.specificity,
        "description": policy.description
    }

    current_data.update(changes)

    validated_data = validate_policy_data(current_data)

    check_duplicate_code(
        db,
        validated_data["policy_code"],
        exclude_id=policy_id
    )

    try:
        for field, value in validated_data.items():
            setattr(policy, field, value)

        db.commit()
        db.refresh(policy)

        return policy_response(policy)

    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Policy code already exists")


@router.put("/{policy_id}")
def update_policy(
    policy_id: int,
    request: PolicyUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    return apply_policy_update(policy_id, request, db)


@router.patch("/{policy_id}")
def patch_policy(
    policy_id: int,
    request: PolicyUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    return apply_policy_update(policy_id, request, db)


@router.patch("/{policy_id}/status")
def change_policy_status(
    policy_id: int,
    request: PolicyStatus,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    policy = db.query(Policy).filter(
        Policy.id == policy_id
    ).first()

    if policy is None:
        raise HTTPException(404, "Policy not found")

    policy.is_active = request.is_active

    db.commit()
    db.refresh(policy)

    return policy_response(policy)


@router.delete("/{policy_id}")
def delete_policy(
    policy_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    policy = db.query(Policy).filter(
        Policy.id == policy_id
    ).first()

    if policy is None:
        raise HTTPException(404, "Policy not found")

    policy.is_active = False

    db.commit()
    db.refresh(policy)

    return {
        "message": "Policy deactivated successfully",
        "policy_id": policy_id
    }
