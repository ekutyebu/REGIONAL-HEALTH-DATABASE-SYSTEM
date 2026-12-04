import uuid
from datetime import UTC, date, datetime
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_permissions
from app.models.core import Hospital, User
from app.models.patient import Patient
from app.models.sync_audit import AuditLog, RecordConflict, SynchronizationLog, SynchronizationQueue
from app.services.patient_service import generate_next_regional_patient_id

router = APIRouter(prefix="/sync", tags=["Synchronization & Conflicts"])


class SyncItemIn(BaseModel):
    idempotency_key: str = Field(..., min_length=6, max_length=120)
    entity_type: Literal["patient", "consultation", "appointment"]
    entity_id: uuid.UUID
    operation: Literal["create", "update"]
    entity_version: int = 1
    payload: dict[str, Any]


class SyncPushRequest(BaseModel):
    source_hospital_id: uuid.UUID
    items: list[SyncItemIn]


class ConflictResolveRequest(BaseModel):
    resolution: Literal["kept_central", "accepted_local"]
    resolution_notes: str | None = None


@router.get("/status")
def get_sync_status(_: User = Depends(get_current_user), db: Session = Depends(get_db)):
    pending_queue = db.query(SynchronizationQueue).filter(SynchronizationQueue.status == "pending").count()
    pending_conflicts = db.query(RecordConflict).filter(RecordConflict.resolution_status == "pending").count()
    recent_logs = (
        db.query(SynchronizationLog).order_by(SynchronizationLog.started_at.desc()).limit(15).all()
    )
    return {
        "pending_queue": pending_queue,
        "pending_conflicts": pending_conflicts,
        "recent_logs": [
            {
                "id": str(log.id),
                "source_hospital_id": str(log.source_hospital_id) if log.source_hospital_id else None,
                "direction": log.direction,
                "records_processed": log.records_processed,
                "records_succeeded": log.records_succeeded,
                "records_conflicted": log.records_conflicted,
                "records_failed": log.records_failed,
                "status": log.status,
                "started_at": log.started_at.isoformat(),
                "completed_at": log.completed_at.isoformat() if log.completed_at else None,
            }
            for log in recent_logs
        ],
    }


@router.post("/push")
def sync_push(
    body: SyncPushRequest,
    current_user: User = Depends(require_permissions("patients:write")),
    db: Session = Depends(get_db),
):
    hosp = db.query(Hospital).filter(Hospital.id == body.source_hospital_id).first()
    if not hosp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source hospital not found")

    log = SynchronizationLog(
        source_hospital_id=body.source_hospital_id,
        direction="push",
        records_processed=len(body.items),
        status="success",
    )
    db.add(log)
    db.flush()

    succeeded = 0
    conflicted = 0
    failed = 0
    results: list[dict[str, Any]] = []

    for item in body.items:
        # 1. Idempotency check (prevent duplicate submissions)
        existing_q = (
            db.query(SynchronizationQueue)
            .filter(SynchronizationQueue.idempotency_key == item.idempotency_key)
            .first()
        )
        if existing_q:
            results.append(
                {
                    "idempotency_key": item.idempotency_key,
                    "status": "duplicate_ignored",
                    "entity_id": str(item.entity_id),
                }
            )
            continue

        q_entry = SynchronizationQueue(
            idempotency_key=item.idempotency_key,
            hospital_id=body.source_hospital_id,
            entity_type=item.entity_type,
            entity_id=item.entity_id,
            operation=item.operation,
            payload=item.payload,
            entity_version=item.entity_version,
            status="pending",
        )
        db.add(q_entry)

        try:
            if item.entity_type == "patient":
                existing_patient = db.query(Patient).filter(Patient.id == item.entity_id).first()
                if item.operation == "create" and not existing_patient:
                    regional_id = item.payload.get("patient_id")
                    if not regional_id or not str(regional_id).startswith("RHD-PAT-"):
                        regional_id = generate_next_regional_patient_id(db)
                    dob_raw = item.payload["date_of_birth"]
                    dob_val = date.fromisoformat(dob_raw) if isinstance(dob_raw, str) else dob_raw
                    new_p = Patient(
                        id=item.entity_id,
                        patient_id=regional_id,
                        first_name=item.payload["first_name"],
                        last_name=item.payload["last_name"],
                        date_of_birth=dob_val,
                        gender=item.payload["gender"],
                        phone=item.payload.get("phone"),
                        division=item.payload.get("division"),
                        address=item.payload.get("address"),
                        registration_hospital_id=body.source_hospital_id,
                        version=1,
                    )
                    db.add(new_p)
                    q_entry.status = "synced"
                    q_entry.synced_at = datetime.now(UTC)
                    succeeded += 1
                    results.append(
                        {
                            "idempotency_key": item.idempotency_key,
                            "status": "synced",
                            "patient_id": new_p.patient_id,
                        }
                    )
                elif existing_patient:
                    # Conflict detection: if central version > local expected version, preserve both!
                    if existing_patient.version != item.entity_version:
                        central_snapshot = {
                            "patient_id": existing_patient.patient_id,
                            "first_name": existing_patient.first_name,
                            "last_name": existing_patient.last_name,
                            "phone": existing_patient.phone,
                            "address": existing_patient.address,
                            "version": existing_patient.version,
                        }
                        conflict = RecordConflict(
                            entity_type="patient",
                            entity_id=existing_patient.id,
                            patient_regional_id=existing_patient.patient_id,
                            source_hospital_id=body.source_hospital_id,
                            local_version=item.entity_version,
                            central_version=existing_patient.version,
                            local_payload=item.payload,
                            central_payload=central_snapshot,
                            resolution_status="pending",
                        )
                        db.add(conflict)
                        q_entry.status = "conflict"
                        conflicted += 1
                        results.append(
                            {
                                "idempotency_key": item.idempotency_key,
                                "status": "conflict",
                                "patient_id": existing_patient.patient_id,
                            }
                        )
                    else:
                        for field in ("first_name", "last_name", "phone", "address", "division", "blood_group"):
                            if field in item.payload and item.payload[field] is not None:
                                setattr(existing_patient, field, item.payload[field])
                        existing_patient.version += 1
                        q_entry.status = "synced"
                        q_entry.synced_at = datetime.now(UTC)
                        succeeded += 1
                        results.append(
                            {
                                "idempotency_key": item.idempotency_key,
                                "status": "synced",
                                "patient_id": existing_patient.patient_id,
                            }
                        )
                else:
                    q_entry.status = "failed"
                    q_entry.last_error = "Target patient not found for update"
                    failed += 1
            else:
                # Consultation/appointment sync queued & acknowledged
                q_entry.status = "synced"
                q_entry.synced_at = datetime.now(UTC)
                succeeded += 1
                results.append({"idempotency_key": item.idempotency_key, "status": "synced"})
        except Exception as exc:
            q_entry.status = "failed"
            q_entry.last_error = str(exc)
            failed += 1
            results.append({"idempotency_key": item.idempotency_key, "status": "failed", "error": str(exc)})

    log.records_succeeded = succeeded
    log.records_conflicted = conflicted
    log.records_failed = failed
    log.status = "partial" if (conflicted > 0 or failed > 0) else "success"
    log.completed_at = datetime.now(UTC)
    db.add(
        AuditLog(
            user_id=current_user.id,
            hospital_id=body.source_hospital_id,
            action="sync.push_completed",
            entity_type="synchronization_log",
            entity_id=str(log.id),
            details={"succeeded": succeeded, "conflicted": conflicted, "failed": failed},
        )
    )
    db.commit()

    return {
        "log_id": str(log.id),
        "processed": len(body.items),
        "succeeded": succeeded,
        "conflicted": conflicted,
        "failed": failed,
        "results": results,
    }


@router.get("/conflicts")
def list_conflicts(
    status_filter: str | None = "pending",
    _: User = Depends(require_permissions("sync:manage")),
    db: Session = Depends(get_db),
):
    q = db.query(RecordConflict)
    if status_filter:
        q = q.filter(RecordConflict.resolution_status == status_filter)
    rows = q.order_by(RecordConflict.detected_at.desc()).all()
    return [
        {
            "id": str(c.id),
            "entity_type": c.entity_type,
            "entity_id": str(c.entity_id),
            "patient_regional_id": c.patient_regional_id,
            "source_hospital_id": str(c.source_hospital_id),
            "local_version": c.local_version,
            "central_version": c.central_version,
            "local_payload": c.local_payload,
            "central_payload": c.central_payload,
            "resolution_status": c.resolution_status,
            "detected_at": c.detected_at.isoformat(),
            "resolved_at": c.resolved_at.isoformat() if c.resolved_at else None,
        }
        for c in rows
    ]


@router.post("/conflicts/{conflict_id}/resolve")
def resolve_conflict(
    conflict_id: uuid.UUID,
    body: ConflictResolveRequest,
    current_user: User = Depends(require_permissions("sync:manage")),
    db: Session = Depends(get_db),
):
    conflict = db.query(RecordConflict).filter(RecordConflict.id == conflict_id).first()
    if not conflict:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conflict not found")
    if conflict.resolution_status != "pending":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Conflict is already resolved")

    if body.resolution == "accepted_local" and conflict.entity_type == "patient":
        patient = db.query(Patient).filter(Patient.id == conflict.entity_id).first()
        if patient:
            for field in ("first_name", "last_name", "phone", "address", "division", "blood_group"):
                if field in conflict.local_payload and conflict.local_payload[field] is not None:
                    setattr(patient, field, conflict.local_payload[field])
            patient.version += 1

    conflict.resolution_status = body.resolution
    conflict.resolved_by_user_id = current_user.id
    conflict.resolution_notes = body.resolution_notes
    conflict.resolved_at = datetime.now(UTC)
    db.add(
        AuditLog(
            user_id=current_user.id,
            hospital_id=current_user.hospital_id,
            action="sync.conflict_resolved",
            entity_type="record_conflict",
            entity_id=str(conflict.id),
            details={"resolution": body.resolution, "patient_regional_id": conflict.patient_regional_id},
        )
    )
    db.commit()
    return {"message": "Conflict resolved", "resolution_status": conflict.resolution_status}
