
import hashlib
import json

from sqlalchemy.orm import Session

from app.models.audit import AuditLog


def calculate_hash(
    tool_name,
    subject_user_id,
    target_user_id,
    decision,
    policy_code,
    reason,
    previous_hash
):
    record_data = {
        "tool_name": tool_name,
        "subject_user_id": subject_user_id,
        "target_user_id": target_user_id,
        "decision": decision,
        "policy_code": policy_code,
        "reason": reason,
        "previous_hash": previous_hash
    }

    serialized_data = json.dumps(
        record_data,
        sort_keys=True
    )

    return hashlib.sha256(
        serialized_data.encode("utf-8")
    ).hexdigest()


def create_audit_log(
    db: Session,
    tool_name,
    subject_user_id,
    target_user_id,
    decision,
    policy_code,
    reason
):
    try:
        # Lock the audit table during chain creation
        # to prevent concurrent writes from sharing a previous hash.
        db.execute(
            __import__("sqlalchemy").text(
                "LOCK TABLE audit_logs IN EXCLUSIVE MODE"
            )
        )

        previous_record = (
            db.query(AuditLog)
            .order_by(AuditLog.id.desc())
            .first()
        )

        previous_hash = (
            previous_record.record_hash
            if previous_record
            else "GENESIS"
        )

        record_hash = calculate_hash(
            tool_name,
            subject_user_id,
            target_user_id,
            decision,
            policy_code,
            reason,
            previous_hash
        )

        audit_record = AuditLog(
            tool_name=tool_name,
            subject_user_id=subject_user_id,
            target_user_id=target_user_id,
            decision=decision,
            policy_code=policy_code,
            reason=reason,
            previous_hash=previous_hash,
            record_hash=record_hash
        )

        db.add(audit_record)
        db.commit()
        db.refresh(audit_record)

        return audit_record

    except Exception:
        db.rollback()
        raise


def verify_audit_chain(db: Session):
    records = (
        db.query(AuditLog)
        .order_by(AuditLog.id.asc())
        .all()
    )

    expected_previous_hash = "GENESIS"

    for record in records:

        if record.previous_hash != expected_previous_hash:
            return {
                "valid": False,
                "failed_record_id": record.id,
                "reason": "Previous hash does not match."
            }

        expected_hash = calculate_hash(
            record.tool_name,
            record.subject_user_id,
            record.target_user_id,
            record.decision,
            record.policy_code,
            record.reason,
            record.previous_hash
        )

        if record.record_hash != expected_hash:
            return {
                "valid": False,
                "failed_record_id": record.id,
                "reason": "Record contents were modified."
            }

        expected_previous_hash = record.record_hash

    return {
        "valid": True,
        "records_checked": len(records),
        "message": "Audit hash chain verified successfully."
    }
