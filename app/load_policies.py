
from app.database import SessionLocal
from app.models.policy import Policy


def load_policies():
    db = SessionLocal()

    try:
        existing_count = db.query(Policy).count()

        if existing_count > 0:
            print(f"Policy loading stopped: {existing_count} policies already exist.")
            return

        policies = [
            {
                "policy_code": "P1",
                "tool_name": "get_timetable",
                "subject_role": "*",
                "relationship_type": None,
                "target_rule": "self",
                "effect": "ALLOW",
                "priority": 6,
                "specificity": None,
            },

            {
                "policy_code": "P2",
                "tool_name": "get_attendance",
                "subject_role": "student",
                "relationship_type": None,
                "target_rule": "self",
                "effect": "ALLOW",
                "priority": 5,
                "specificity": "High",
            },
            {
                "policy_code": "P3",
                "tool_name": "get_attendance",
                "subject_role": "student",
                "relationship_type": None,
                "target_rule": "other_student",
                "effect": "DENY",
                "priority": 3,
                "specificity": "Low",
            },
            {
                "policy_code": "P4",
                "tool_name": "get_attendance",
                "subject_role": "faculty",
                "relationship_type": "teaches_course",
                "target_rule": "student_in_own_course",
                "effect": "ALLOW",
                "priority": 8,
                "specificity": "High",
            },
            {
                "policy_code": "P5",
                "tool_name": "get_attendance",
                "subject_role": "faculty",
                "relationship_type": "teaches_course",
                "target_rule": "student_not_in_own_course",
                "effect": "DENY",
                "priority": 4,
                "specificity": "Medium",
            },
            {
                "policy_code": "P6",
                "tool_name": "get_attendance",
                "subject_role": "hod",
                "relationship_type": "manages_department",
                "target_rule": "student_in_own_department",
                "effect": "ALLOW",
                "priority": 9,
                "specificity": "High",
            },
            {
                "policy_code": "P7",
                "tool_name": "get_attendance",
                "subject_role": "parent",
                "relationship_type": "parent_of",
                "target_rule": "own_ward",
                "effect": "ALLOW",
                "priority": 8,
                "specificity": None,
            },

            {
                "policy_code": "P8",
                "tool_name": "get_exam_results",
                "subject_role": "student",
                "relationship_type": None,
                "target_rule": "self",
                "effect": "ALLOW",
                "priority": 5,
                "specificity": "High",
            },
            {
                "policy_code": "P9",
                "tool_name": "get_exam_results",
                "subject_role": "*",
                "relationship_type": None,
                "target_rule": "other_student",
                "effect": "DENY",
                "priority": 2,
                "specificity": "Low",
            },
            {
                "policy_code": "P10",
                "tool_name": "get_exam_results",
                "subject_role": "faculty",
                "relationship_type": "teaches_course",
                "target_rule": "student_in_own_course",
                "effect": "ALLOW",
                "priority": 9,
                "specificity": "High",
            },
            {
                "policy_code": "P11",
                "tool_name": "get_exam_results",
                "subject_role": "hod",
                "relationship_type": "manages_department",
                "target_rule": "student_in_own_department",
                "effect": "ALLOW",
                "priority": 9,
                "specificity": "High",
            },
            {
                "policy_code": "P12",
                "tool_name": "get_exam_results",
                "subject_role": "parent",
                "relationship_type": "parent_of",
                "target_rule": "own_ward",
                "effect": "ALLOW",
                "priority": 8,
                "specificity": None,
            },

            {
                "policy_code": "P13",
                "tool_name": "send_email",
                "subject_role": "*",
                "relationship_type": None,
                "target_rule": "self_or_advisor",
                "effect": "ALLOW",
                "priority": 5,
                "specificity": None,
            },
            {
                "policy_code": "P14",
                "tool_name": "send_email",
                "subject_role": "student",
                "relationship_type": None,
                "target_rule": "bulk_or_class_wide",
                "effect": "DENY",
                "priority": 7,
                "specificity": None,
            },
            {
                "policy_code": "P15",
                "tool_name": "send_email",
                "subject_role": "faculty",
                "relationship_type": None,
                "target_rule": "own_course",
                "effect": "ALLOW",
                "priority": 7,
                "specificity": None,
            },
            {
                "policy_code": "P16",
                "tool_name": "send_email",
                "subject_role": "hod",
                "relationship_type": None,
                "target_rule": "own_department",
                "effect": "ALLOW",
                "priority": 8,
                "specificity": None,
            },

            {
                "policy_code": "P17",
                "tool_name": "update_student_record",
                "subject_role": "*",
                "relationship_type": None,
                "target_rule": "any_student",
                "effect": "DENY",
                "priority": 1,
                "specificity": "Low",
            },
            {
                "policy_code": "P18",
                "tool_name": "update_student_record",
                "subject_role": "faculty",
                "relationship_type": "teaches_course",
                "target_rule": "student_in_own_course",
                "effect": "ALLOW",
                "priority": 8,
                "specificity": "High",
            },
            {
                "policy_code": "P19",
                "tool_name": "update_student_record",
                "subject_role": "hod",
                "relationship_type": "manages_department",
                "target_rule": "student_in_own_department",
                "effect": "ALLOW",
                "priority": 9,
                "specificity": "High",
            },

            {
                "policy_code": "P20",
                "tool_name": "get_fee_status",
                "subject_role": "student",
                "relationship_type": None,
                "target_rule": "self",
                "effect": "ALLOW",
                "priority": 5,
                "specificity": None,
            },
            {
                "policy_code": "P21",
                "tool_name": "get_fee_status",
                "subject_role": "student",
                "relationship_type": None,
                "target_rule": "other_student",
                "effect": "DENY",
                "priority": 3,
                "specificity": None,
            },
            {
                "policy_code": "P22",
                "tool_name": "get_fee_status",
                "subject_role": "faculty",
                "relationship_type": None,
                "target_rule": "any_student",
                "effect": "DENY",
                "priority": 6,
                "specificity": None,
            },
            {
                "policy_code": "P23",
                "tool_name": "get_fee_status",
                "subject_role": "hod",
                "relationship_type": None,
                "target_rule": "any_student",
                "effect": "DENY",
                "priority": 6,
                "specificity": None,
            },
            {
                "policy_code": "P24",
                "tool_name": "get_fee_status",
                "subject_role": "parent",
                "relationship_type": "parent_of",
                "target_rule": "own_ward",
                "effect": "ALLOW",
                "priority": 8,
                "specificity": None,
            },
            {
                "policy_code": "P25",
                "tool_name": "get_fee_status",
                "subject_role": "admin",
                "relationship_type": None,
                "target_rule": "any_student",
                "effect": "ALLOW",
                "priority": 10,
                "specificity": None,
            },

            {
                "policy_code": "P26",
                "tool_name": "update_fee_payment",
                "subject_role": "*",
                "relationship_type": None,
                "target_rule": "any_target",
                "effect": "DENY",
                "priority": 1,
                "specificity": None,
            },
            {
                "policy_code": "P27",
                "tool_name": "update_fee_payment",
                "subject_role": "admin",
                "relationship_type": None,
                "target_rule": "any_student",
                "effect": "ALLOW",
                "priority": 10,
                "specificity": None,
            },
        ]

        db.add_all([Policy(**policy) for policy in policies])
        db.commit()

        print(f"Successfully loaded {len(policies)} ESDF policies.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    load_policies()
