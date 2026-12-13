"""Phase 8: Audit logging helper service."""

from typing import Optional
from sqlalchemy.orm import Session

from models.audit_log import AuditLog


def record_audit_event(
    db: Session,
    actor_role: str,
    actor_id: Optional[int],
    actor_email: str,
    action: str,
    resource_type: str,
    resource_id: str = "",
    outcome: str = "success",
    detail: str = "",
) -> None:
    """Persist an immutable audit log entry for security and clinical traceability."""
    entry = AuditLog(
        actor_role=actor_role,
        actor_id=actor_id,
        actor_email=actor_email,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id),
        outcome=outcome,
        detail=detail[:500],
    )
    db.add(entry)
    db.commit()
