from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permissions
from app.models.core import User
from app.models.sync_audit import AuditLog, PatientRecordAccess

router = APIRouter(prefix="/audit", tags=["Audit & Security Logs"])


@router.get("/logs")
def list_audit_logs(
    limit: int = Query(default=100, le=500),
    _: User = Depends(require_permissions("audit:read")),
    db: Session = Depends(get_db),
):
    rows = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
    return [
        {
            "id": str(r.id),
            "user_id": str(r.user_id) if r.user_id else None,
            "hospital_id": str(r.hospital_id) if r.hospital_id else None,
            "action": r.action,
            "entity_type": r.entity_type,
            "entity_id": r.entity_id,
            "details": r.details,
            "ip_address": r.ip_address,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/patient-access")
def list_patient_record_access(
    limit: int = Query(default=100, le=500),
    _: User = Depends(require_permissions("audit:read")),
    db: Session = Depends(get_db),
):
    rows = db.query(PatientRecordAccess).order_by(PatientRecordAccess.accessed_at.desc()).limit(limit).all()
    return [
        {
            "id": str(r.id),
            "patient_regional_id": r.patient_regional_id,
            "accessed_by_user_id": str(r.accessed_by_user_id),
            "accessing_hospital_id": str(r.accessing_hospital_id),
            "access_type": r.access_type,
            "reason": r.reason,
            "ip_address": r.ip_address,
            "accessed_at": r.accessed_at.isoformat(),
        }
        for r in rows
    ]
