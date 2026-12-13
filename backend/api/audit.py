"""Phase 8: Audit log inspection route for authorized clinicians."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc
from sqlalchemy.orm import Session

from database.connection import get_db
from models.audit_log import AuditLog
from models.doctor import Doctor
from services.auth_service import get_current_doctor

router = APIRouter(prefix="/api/audit", tags=["Audit Logs"])


@router.get("/logs")
def list_audit_logs(
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_doctor: Doctor = Depends(get_current_doctor),
):
    """Return recent security and clinical audit trail entries."""
    logs = db.query(AuditLog).order_by(desc(AuditLog.created_at)).limit(limit).all()
    return {
        "logs": [
            {
                "id": log.id,
                "actor_role": log.actor_role,
                "actor_id": log.actor_id,
                "actor_email": log.actor_email,
                "action": log.action,
                "resource_type": log.resource_type,
                "resource_id": log.resource_id,
                "outcome": log.outcome,
                "detail": log.detail,
                "created_at": log.created_at.isoformat(),
            }
            for log in logs
        ]
    }
