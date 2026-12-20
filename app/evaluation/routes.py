
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.evaluation import EvaluationTestCase
from app.evaluation.evaluator import run_evaluation
from app.auth.dependencies import require_admin


router = APIRouter(
    prefix="/evaluation",
    tags=["Evaluation"]
)


# ==========================================================
# DATABASE DEPENDENCY
# ==========================================================

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ==========================================================
# VALIDATION
# ==========================================================

VALID_TOOLS = {
    "get_timetable",
    "get_attendance",
    "get_exam_results",
    "get_fee_status",
    "send_email",
    "update_student_record",
    "update_fee_payment"
}


def validate_tool(tool_name):
    if tool_name not in VALID_TOOLS:
        raise HTTPException(
            status_code=400,
            detail="Invalid tool name."
        )


def validate_decision(decision):
    if decision not in {"ALLOW", "DENY"}:
        raise HTTPException(
            status_code=400,
            detail="Expected decision must be ALLOW or DENY."
        )


# ==========================================================
# REQUEST SCHEMAS
# ==========================================================

class EvaluationTestCaseCreate(BaseModel):
    name: str = Field(min_length=3, max_length=200)
    tool_name: str = Field(min_length=1, max_length=100)
    subject_user_id: int = Field(gt=0)
    target_user_id: int = Field(gt=0)
    expected_decision: str


class EvaluationTestCaseUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=3, max_length=200)
    tool_name: str | None = None
    subject_user_id: int | None = Field(default=None, gt=0)
    target_user_id: int | None = Field(default=None, gt=0)
    expected_decision: str | None = None
    is_active: bool | None = None


# ==========================================================
# RESPONSE FORMAT
# ==========================================================

def serialize_test_case(test):
    return {
        "id": test.id,
        "name": test.name,
        "tool_name": test.tool_name,
        "subject_user_id": test.subject_user_id,
        "target_user_id": test.target_user_id,
        "expected_decision": test.expected_decision,
        "is_active": test.is_active,
        "created_by": test.created_by,
        "created_at": (
            test.created_at.isoformat()
            if test.created_at else None
        )
    }


# ==========================================================
# CREATE TEST CASE
# POST /evaluation/test-cases
# ==========================================================

@router.post("/test-cases")
def create_test_case(
    data: EvaluationTestCaseCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_admin)
):

    validate_tool(data.tool_name)
    validate_decision(data.expected_decision)

    test_case = EvaluationTestCase(
        name=data.name.strip(),
        tool_name=data.tool_name,
        subject_user_id=data.subject_user_id,
        target_user_id=data.target_user_id,
        expected_decision=data.expected_decision,
        created_by=current_user.id,
        is_active=True
    )

    db.add(test_case)
    db.commit()
    db.refresh(test_case)

    return {
        "status": "success",
        "message": "Evaluation test case created successfully.",
        "test_case": serialize_test_case(test_case)
    }


# ==========================================================
# LIST TEST CASES
# GET /evaluation/test-cases
# ==========================================================

@router.get("/test-cases")
def list_test_cases(
    db: Session = Depends(get_db),
    current_user=Depends(require_admin)
):

    test_cases = (
        db.query(EvaluationTestCase)
        .order_by(EvaluationTestCase.id.desc())
        .all()
    )

    return {
        "status": "success",
        "total": len(test_cases),
        "test_cases": [
            serialize_test_case(test)
            for test in test_cases
        ]
    }


# ==========================================================
# UPDATE TEST CASE
# PATCH /evaluation/test-cases/{test_case_id}
# ==========================================================

@router.patch("/test-cases/{test_case_id}")
def update_test_case(
    test_case_id: int,
    data: EvaluationTestCaseUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_admin)
):

    test_case = db.query(EvaluationTestCase).filter(
        EvaluationTestCase.id == test_case_id
    ).first()

    if not test_case:
        raise HTTPException(
            status_code=404,
            detail="Evaluation test case not found."
        )

    updates = data.model_dump(exclude_unset=True)

    for field, value in updates.items():

        if value is None:
            raise HTTPException(
                status_code=400,
                detail=f"{field} cannot be null."
            )

        if field == "tool_name":
            validate_tool(value)

        if field == "expected_decision":
            validate_decision(value)

        if field == "name":
            value = value.strip()
            if len(value) < 3:
                raise HTTPException(
                    status_code=400,
                    detail="Test case name must contain at least 3 characters."
                )

        setattr(test_case, field, value)

    db.commit()
    db.refresh(test_case)

    return {
        "status": "success",
        "message": "Evaluation test case updated successfully.",
        "test_case": serialize_test_case(test_case)
    }


# ==========================================================
# DELETE TEST CASE (SOFT DELETE)
# DELETE /evaluation/test-cases/{test_case_id}
# ==========================================================

@router.delete("/test-cases/{test_case_id}")
def delete_test_case(
    test_case_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_admin)
):

    test_case = db.query(EvaluationTestCase).filter(
        EvaluationTestCase.id == test_case_id
    ).first()

    if not test_case:
        raise HTTPException(
            status_code=404,
            detail="Evaluation test case not found."
        )

    test_case.is_active = False

    db.commit()

    return {
        "status": "success",
        "message": "Evaluation test case deactivated successfully."
    }


# ==========================================================
# RUN DYNAMIC EVALUATION
# GET /evaluation/metrics
# ==========================================================

@router.get("/metrics")
def get_evaluation_metrics():

    try:
        results = run_evaluation()

        return {
            "status": "success",
            "message": "Dynamic ESDF evaluation completed successfully.",
            "evaluation": results
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Evaluation failed: {str(error)}"
        )
