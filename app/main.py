from pathlib import Path

from fastapi import FastAPI, HTTPException, Depends
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.evaluation.routes import router as evaluation_router
from app.auth.routes import router as auth_router
from app.auth.admin_routes import router as admin_users_router
from app.auth.admin_policy_routes import router as admin_policies_router
from app.auth.dependencies import get_current_user, require_admin

from app.database import SessionLocal
from app.authorization.policy_engine import evaluate_policy

from app.audit.audit_service import (
    create_audit_log,
    verify_audit_chain
)

from app.agent.tool_gateway import execute_tool
from app.agent.decision_explainer import explain_decision

from app.models.user import User
from app.models.policy import Policy
from app.models.audit import AuditLog


# --------------------------------------------------
# 1. PROJECT PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

STATIC_DIR = BASE_DIR / "static"
TEMPLATE_DIR = BASE_DIR / "templates"


# --------------------------------------------------
# 2. FASTAPI APPLICATION
# --------------------------------------------------

app = FastAPI(
    title="ESDF - Explainable Security Decision Framework",
    description=(
        "Secure authorization for university "
        "AI agent tool invocation"
    ),
    version="1.0.0"
)

app.include_router(evaluation_router)
app.include_router(auth_router)
app.include_router(admin_users_router)
app.include_router(admin_policies_router)

app.mount(
    "/static",
    StaticFiles(directory=str(STATIC_DIR)),
    name="static"
)


# --------------------------------------------------
# 3. REQUEST SCHEMAS
# --------------------------------------------------
# subject_user_id is retained temporarily for compatibility
# with the existing dashboard. It is NEVER trusted.
# The authenticated user's ID is always used instead.


class AuthorizationRequest(BaseModel):
    tool_name: str = Field(min_length=1, max_length=100)

    subject_user_id: int | None = None

    target_user_id: int = Field(gt=0)


class EmailRequest(BaseModel):
    subject_user_id: int | None = None

    recipient_user_ids: list[int] = Field(
        min_length=1,
        max_length=100
    )

    message: str = Field(
        min_length=1,
        max_length=2000
    )


class ChatRequest(BaseModel):
    subject_user_id: int | None = None

    target_user_id: int | None = Field(
        default=None,
        gt=0
    )

    prompt: str = Field(
        min_length=2,
        max_length=1000
    )


# --------------------------------------------------
# 4. HOME ENDPOINT
# --------------------------------------------------

@app.get("/")
def home():
    return {
        "project": "ESDF",
        "status": "running",
        "message": (
            "Explainable Security Decision "
            "Framework API"
        )
    }


# --------------------------------------------------
# 5. HEALTH CHECK
# --------------------------------------------------

@app.get("/health")
def health():
    return {
        "status": "healthy"
    }


# --------------------------------------------------
# 6. DASHBOARD PAGE
# --------------------------------------------------

@app.get("/dashboard", include_in_schema=False)
def dashboard():
    return FileResponse(
        str(TEMPLATE_DIR / "dashboard.html")
    )


# --------------------------------------------------
# 7. DASHBOARD STATISTICS
# --------------------------------------------------

@app.get("/dashboard/stats")
def dashboard_stats(
    current_user: User = Depends(get_current_user)
):
    db = SessionLocal()

    try:
        total_policies = db.query(Policy).count()
        total_users = db.query(User).count()
        total_audit_records = db.query(AuditLog).count()

        audit_result = verify_audit_chain(db)

        return {
            "total_policies": total_policies,
            "total_users": total_users,
            "total_audit_records": total_audit_records,
            "audit_valid": audit_result["valid"]
        }

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve dashboard statistics."
        )

    finally:
        db.close()


# --------------------------------------------------
# 8. DASHBOARD POLICY OVERVIEW
# --------------------------------------------------

@app.get("/dashboard/policies")
def dashboard_policies(
    current_user: User = Depends(get_current_user)
):
    db = SessionLocal()

    try:
        policies = (
            db.query(Policy)
            .order_by(Policy.policy_code)
            .all()
        )

        return {
            "policies": [
                {
                    "policy_code": policy.policy_code,
                    "tool_name": policy.tool_name,
                    "subject_role": policy.subject_role,
                    "effect": policy.effect,
                    "priority": policy.priority,
                    "is_active": policy.is_active
                }
                for policy in policies
            ]
        }

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve policies."
        )

    finally:
        db.close()


# --------------------------------------------------
# 9. DASHBOARD DEMO USERS
# --------------------------------------------------
# Only administrators can retrieve the user list.


@app.get("/dashboard/demo-users")
def dashboard_demo_users(
    current_user: User = Depends(require_admin)
):
    db = SessionLocal()

    try:
        users = (
            db.query(User)
            .filter(User.is_active.is_(True))
            .order_by(User.id)
            .all()
        )

        return {
            "users": [
                {
                    "id": user.id,
                    "username": user.username,
                    "role": user.role
                }
                for user in users
            ]
        }

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve users."
        )

    finally:
        db.close()


# --------------------------------------------------
# 10. AUTHORIZATION ENDPOINT
# --------------------------------------------------

@app.post("/authorize")
def authorize(
    request: AuthorizationRequest,
    current_user: User = Depends(get_current_user)
):
    db = SessionLocal()

    try:
        # Never use request.subject_user_id.
        # The verified login determines the requester.
        subject_user_id = current_user.id

        result = evaluate_policy(
            db=db,
            tool_name=request.tool_name,
            subject_user_id=subject_user_id,
            target_user_id=request.target_user_id
        )

        create_audit_log(
            db=db,
            tool_name=request.tool_name,
            subject_user_id=subject_user_id,
            target_user_id=request.target_user_id,
            decision=result["decision"],
            policy_code=result["policy_code"],
            reason=result["reason"]
        )

        return {
            "tool_name": request.tool_name,
            "subject_user_id": subject_user_id,
            "target_user_id": request.target_user_id,
            "decision": result["decision"],
            "policy_code": result["policy_code"],
            "reason": result["reason"],
            "matched_policies": result.get(
                "matched_policies", []
            ),
            "audit_logged": True
        }

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Authorization or audit logging failed"
        )

    finally:
        db.close()


# --------------------------------------------------
# 11. AUDIT CHAIN VERIFICATION
# --------------------------------------------------
# Audit integrity verification is administrator-only.


@app.get("/audit/verify")
def audit_verify(
    current_user: User = Depends(require_admin)
):
    db = SessionLocal()

    try:
        return verify_audit_chain(db)

    finally:
        db.close()


# --------------------------------------------------
# 12. SECURE TOOL EXECUTION
# --------------------------------------------------

@app.post("/execute-tool")
def execute_university_tool(
    request: AuthorizationRequest,
    current_user: User = Depends(get_current_user)
):
    db = SessionLocal()

    try:
        subject_user_id = current_user.id

        result = evaluate_policy(
            db=db,
            tool_name=request.tool_name,
            subject_user_id=subject_user_id,
            target_user_id=request.target_user_id
        )

        create_audit_log(
            db=db,
            tool_name=request.tool_name,
            subject_user_id=subject_user_id,
            target_user_id=request.target_user_id,
            decision=result["decision"],
            policy_code=result["policy_code"],
            reason=result["reason"]
        )

        if result["decision"] != "ALLOW":
            return {
                "decision": "DENY",
                "policy_code": result["policy_code"],
                "reason": result["reason"],
                "tool_executed": False,
                "message": (
                    "Access denied. "
                    "Tool execution blocked."
                )
            }

        tool_result = execute_tool(
            tool_name=request.tool_name,
            target_user_id=request.target_user_id
        )

        return {
            "decision": "ALLOW",
            "policy_code": result["policy_code"],
            "reason": result["reason"],
            "tool_executed": True,
            "tool_result": tool_result
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Secure tool execution failed"
        )

    finally:
        db.close()


# --------------------------------------------------
# 13. EMAIL AUTHORIZATION
# --------------------------------------------------

@app.post("/authorize-email")
def authorize_email(
    request: EmailRequest,
    current_user: User = Depends(get_current_user)
):
    db = SessionLocal()

    try:
        # The sender is always the authenticated user.
        subject_user_id = current_user.id

        recipient_ids = request.recipient_user_ids

        if len(recipient_ids) != len(set(recipient_ids)):
            raise HTTPException(
                status_code=400,
                detail="Duplicate recipient IDs are not allowed."
            )

        if subject_user_id in recipient_ids:
            raise HTTPException(
                status_code=400,
                detail="Sender cannot be included as a recipient."
            )

        is_bulk = len(recipient_ids) > 1

        decisions = []

        for recipient_id in recipient_ids:
            result = evaluate_policy(
                db=db,
                tool_name="send_email",
                subject_user_id=subject_user_id,
                target_user_id=recipient_id,
                trusted_context={
                    "bulk_or_class_wide": is_bulk
                }
            )

            create_audit_log(
                db=db,
                tool_name="send_email",
                subject_user_id=subject_user_id,
                target_user_id=recipient_id,
                decision=result["decision"],
                policy_code=result["policy_code"],
                reason=result["reason"]
            )

            decisions.append({
                "recipient_user_id": recipient_id,
                "decision": result["decision"],
                "policy_code": result["policy_code"],
                "reason": result["reason"]
            })

        all_allowed = all(
            item["decision"] == "ALLOW"
            for item in decisions
        )

        return {
            "tool": "send_email",
            "bulk_email": is_bulk,
            "decision": (
                "ALLOW" if all_allowed else "DENY"
            ),
            "email_authorized": all_allowed,
            "email_sent": False,
            "message": (
                "Email authorization successful."
                if all_allowed
                else "Email operation blocked by ESDF."
            ),
            "recipient_decisions": decisions
        }

    except HTTPException:
        raise

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Email authorization failed."
        )

    finally:
        db.close()


# --------------------------------------------------
# 14. NATURAL LANGUAGE TOOL IDENTIFICATION
# --------------------------------------------------

def identify_tool(prompt: str):

    prompt = prompt.lower()

    if any(word in prompt for word in [
        "attendance", "attend"
    ]):
        return "get_attendance"

    if any(word in prompt for word in [
        "timetable",
        "time table",
        "schedule",
        "class schedule"
    ]):
        return "get_timetable"

    if any(word in prompt for word in [
        "exam result",
        "exam results",
        "results",
        "marks",
        "grades"
    ]):
        return "get_exam_results"

    if any(word in prompt for word in [
        "fee",
        "fees",
        "payment status"
    ]):
        return "get_fee_status"

    return None


# --------------------------------------------------
# 15. ESDF NATURAL LANGUAGE CHAT
# --------------------------------------------------

@app.post("/chat")
def esdf_chat(
    request: ChatRequest,
    current_user: User = Depends(get_current_user)
):
    db = SessionLocal()

    try:
        # The JWT-verified user is the requester.
        subject = (
            db.query(User)
            .filter(
                User.id == current_user.id,
                User.is_active.is_(True)
            )
            .first()
        )

        if not subject:
            raise HTTPException(
                status_code=401,
                detail="Authenticated user is no longer active."
            )

        target_user_id = (
            request.target_user_id
            if request.target_user_id is not None
            else subject.id
        )

        target = (
            db.query(User)
            .filter(
                User.id == target_user_id,
                User.is_active.is_(True)
            )
            .first()
        )

        if not target:
            raise HTTPException(
                status_code=404,
                detail="Active target user not found."
            )

        tool_name = identify_tool(request.prompt)

        if tool_name is None:
            return {
                "status": "unsupported",
                "message": (
                    "I can help with attendance, "
                    "timetable, exam results, "
                    "and fee status."
                )
            }

        # ESDF policy engine makes the authorization decision.
        policy_result = evaluate_policy(
            db=db,
            tool_name=tool_name,
            subject_user_id=subject.id,
            target_user_id=target.id
        )

        decision = policy_result["decision"]

        # Record the decision before execution.
        create_audit_log(
            db=db,
            tool_name=tool_name,
            subject_user_id=subject.id,
            target_user_id=target.id,
            decision=decision,
            policy_code=policy_result["policy_code"],
            reason=policy_result["reason"]
        )

        tool_result = None
        tool_executed = False

        # Execute only when ESDF returns ALLOW.
        if decision == "ALLOW":
            tool_result = execute_tool(
                tool_name=tool_name,
                target_user_id=target.id
            )

            tool_executed = True

        # AI explains the finalized decision only.
        # It cannot change ALLOW or DENY.
        explanation = explain_decision(
            decision=decision,
            tool_name=tool_name,
            policy_code=policy_result["policy_code"],
            reason=policy_result["reason"],
            result=tool_result,
            requester=subject.username,
            requester_role=subject.role,
            target=target.username
)
        return {
            "status": "success",
            "requester": subject.username,
            "role": subject.role,
            "target": target.username,
            "tool_name": tool_name,
            "decision": decision,
            "policy_code": policy_result["policy_code"],
            "reason": policy_result["reason"],
            "tool_executed": tool_executed,
            "tool_result": tool_result,
            "ai_explanation": explanation,
            "audit_logged": True
        }

    except HTTPException:
        raise

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="ESDF chat processing failed."
        )

    finally:
        db.close()