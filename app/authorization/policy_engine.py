
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.policy import Policy

from app.authorization.relationship_verifier import (
    verify_relationship
)


SPECIFICITY_RANK = {
    "HIGH": 3,
    "MEDIUM": 2,
    "LOW": 1,
    None: 0,
}


EXPECTED_ROLES = {
    "teaches_course": ("faculty", "student"),
    "manages_department": ("hod", "student"),
    "parent_of": ("parent", "student"),
}


def evaluate_policy(
    db: Session,
    tool_name: str,
    subject_user_id: int,
    target_user_id: int,
    trusted_context: dict | None = None
):
    """
    Evaluate authorization using active database policies.

    Roles and university relationships are retrieved from
    trusted database records.

    trusted_context must contain only facts established by
    trusted backend logic, never direct AI-agent claims.
    """

    trusted_context = trusted_context or {}

    # 1. Retrieve subject and target from the database.
    subject = db.query(User).filter(
        User.id == subject_user_id,
        User.is_active.is_(True)
    ).first()

    target = db.query(User).filter(
        User.id == target_user_id,
        User.is_active.is_(True)
    ).first()

    if subject is None or target is None:
        return {
            "decision": "DENY",
            "policy_code": None,
            "reason": (
                "Subject or target account is missing or inactive."
            ),
            "matched_policies": []
        }

    subject_role = subject.role.lower()
    target_role = target.role.lower()

    # 2. Retrieve active policies for the requested tool.
    policies = db.query(Policy).filter(
        Policy.tool_name == tool_name,
        Policy.is_active.is_(True)
    ).all()

    matching_policies = []

    # 3. Evaluate each policy.
    for policy in policies:

        role_matches = (
            policy.subject_role == "*"
            or policy.subject_role.lower() == subject_role
        )

        if not role_matches:
            continue

        # 4. Evaluate relationship-based policies.
        if policy.relationship_type:

            expected = EXPECTED_ROLES.get(
                policy.relationship_type
            )

            if expected is None:
                continue

            expected_subject_role, expected_target_role = expected

            if (
                subject_role != expected_subject_role
                or target_role != expected_target_role
            ):
                continue

            operator = policy.relationship_operator

            if operator not in ("EXISTS", "NOT_EXISTS"):
                continue

            relationship_exists = verify_relationship(
                db,
                subject_user_id,
                target_user_id,
                policy.relationship_type
            )

            if (
                operator == "EXISTS"
                and not relationship_exists
            ):
                continue

            if (
                operator == "NOT_EXISTS"
                and relationship_exists
            ):
                continue

        else:
            # 5. Evaluate target-rule conditions.
            rule = policy.target_rule

            if rule == "self":
                condition_matches = (
                    subject_user_id == target_user_id
                )

            elif rule == "self_or_advisor":
                is_self = (
                    subject_user_id == target_user_id
                )

                is_verified_advisor = verify_relationship(
                    db,
                    subject_user_id,
                    target_user_id,
                    "advisor_of"
                )

                condition_matches = (
                    is_self or is_verified_advisor
                )

            elif rule == "other_student":
                condition_matches = (
                    subject_user_id != target_user_id
                    and target_role == "student"
                )

            elif rule == "any_student":
                condition_matches = (
                    target_role == "student"
                )

            elif rule == "any_target":
                condition_matches = True

            elif rule == "own_course":
                condition_matches = (
                    verify_relationship(
                        db,
                        subject_user_id,
                        target_user_id,
                        "teaches_course"
                    )
                )

            elif rule == "own_department":
                condition_matches = (
                    verify_relationship(
                        db,
                        subject_user_id,
                        target_user_id,
                        "manages_department"
                    )
                )

            elif rule == "bulk_or_class_wide":
                # Must be calculated by trusted backend logic.
                condition_matches = (
                    trusted_context.get(
                        "bulk_or_class_wide"
                    ) is True
                )

            else:
                # Unknown rules fail closed.
                condition_matches = False

            if not condition_matches:
                continue

        matching_policies.append(policy)

    # 6. Default deny.
    if not matching_policies:
        return {
            "decision": "DENY",
            "policy_code": None,
            "reason": (
                "No matching active policy. "
                "Default deny applied."
            ),
            "matched_policies": []
        }

    # 7. Deterministic conflict resolution.
    matching_policies.sort(
        key=lambda policy: (
            -policy.priority,
            -SPECIFICITY_RANK.get(
                (policy.specificity or "").upper() or None,
                0
            ),
            0 if policy.effect.upper() == "DENY" else 1,
            policy.policy_code
        )
    )

    selected_policy = matching_policies[0]

    # 8. Validate the selected policy effect.
    if selected_policy.effect.upper() not in (
        "ALLOW",
        "DENY"
    ):
        return {
            "decision": "DENY",
            "policy_code": selected_policy.policy_code,
            "reason": "Invalid policy effect. Access denied.",
            "matched_policies": [
                policy.policy_code
                for policy in matching_policies
            ]
        }

    # 9. Return explainable authorization decision.
    return {
        "decision": selected_policy.effect.upper(),
        "policy_code": selected_policy.policy_code,
        "reason": (
            f"Decision based on policy "
            f"{selected_policy.policy_code}. "
            f"Tool: {tool_name}. "
            f"Priority: {selected_policy.priority}. "
            f"Specificity: "
            f"{selected_policy.specificity or 'Not specified'}."
        ),
        "matched_policies": [
            policy.policy_code
            for policy in matching_policies
        ]
    }
