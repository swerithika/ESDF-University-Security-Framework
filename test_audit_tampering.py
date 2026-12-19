
from app.database import SessionLocal
from app.models.audit import AuditLog
from app.audit.audit_service import verify_audit_chain


def test_audit_tampering():

    db = SessionLocal()

    try:
        print("\n========== ORIGINAL AUDIT STATUS ==========")

        original_result = verify_audit_chain(db)
        print(original_result)

        if not original_result["valid"]:
            print("Original audit chain is already invalid.")
            return

        record = (
            db.query(AuditLog)
            .order_by(AuditLog.id.asc())
            .first()
        )

        if record is None:
            print("No audit records found.")
            return

        print("\n========== SIMULATING TAMPERING ==========")
        print("Selected record ID:", record.id)

        # Temporarily modify an audit record.
        record.reason = str(record.reason) + " [TAMPER TEST]"

        db.flush()

        tampered_result = verify_audit_chain(db)

        print("\n========== TAMPER DETECTION RESULT ==========")
        print(tampered_result)

        if not tampered_result["valid"]:
            print("\nSUCCESS: Tampering was detected.")
        else:
            print("\nFAILURE: Tampering was not detected.")

        # Undo the temporary database modification.
        db.rollback()

        print("\n========== RESTORED AUDIT STATUS ==========")

        restored_result = verify_audit_chain(db)
        print(restored_result)

        if restored_result["valid"]:
            print("\nSUCCESS: Original audit data is restored.")
        else:
            print("\nWARNING: Audit chain is still invalid.")

    except Exception as error:
        db.rollback()
        print("Test error:", str(error))

    finally:
        db.close()


if __name__ == "__main__":
    test_audit_tampering()
