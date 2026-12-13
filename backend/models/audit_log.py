"""Immutable audit log ORM model."""

from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, Integer, String, Text
from database.connection import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    actor_role = Column(String(32), nullable=False)  # doctor | patient | system
    actor_id = Column(Integer, nullable=True)
    actor_email = Column(String(160), default="")
    action = Column(String(80), nullable=False, index=True)
    resource_type = Column(String(60), nullable=False)
    resource_id = Column(String(64), default="")
    outcome = Column(String(32), nullable=False, default="success")
    detail = Column(Text, default="")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)
