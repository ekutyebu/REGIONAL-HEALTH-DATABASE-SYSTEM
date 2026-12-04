import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permissions
from app.models.clinical import Appointment, Consultation, LaboratoryRequest, Prescription
from app.models.core import Hospital, User
from app.models.patient import Allergy, Patient
from app.models.sync_audit import AuditLog, PatientRecordAccess
from app.schemas.clinical import (
    AllergyCreate,
    AllergyOut,
    AppointmentOut,
    ConsultationOut,
    CrossHospitalHistoryOut,
    DiagnosisOut,
    LabRequestOut,
    LabResultOut,
    PatientCreate,
    PatientOut,
    PatientUpdate,
    PrescriptionItemOut,
    PrescriptionOut,
    VitalSignOut,
)
from app.services.patient_service import (
    find_potential_duplicates,
    generate_next_regional_patient_id,
)

router = APIRouter(prefix="/patients", tags=["Patients & Cross-Hospital History"])


def _to_patient_out(p: Patient) -> PatientOut:
    return PatientOut(
        id=p.id,
        patient_id=p.patient_id,
        first_name=p.first_name,
        last_name=p.last_name,
        date_of_birth=p.date_of_birth,
        gender=p.gender,
        national_id=p.national_id,
        phone=p.phone,
        email=p.email,
        address=p.address,
        division=p.division,
        blood_group=p.blood_group,
        emergency_contact_name=p.emergency_contact_name,
        emergency_contact_phone=p.emergency_contact_phone,
        registration_hospital_id=p.registration_hospital_id,
        registration_hospital_name=p.registration_hospital.name if p.registration_hospital else None,
        version=p.version,
        is_active=p.is_active,
        created_at=p.created_at,
        allergies=[
            AllergyOut(
                id=a.id,
                allergen=a.allergen,
                reaction=a.reaction,
                severity=a.severity,
                recorded_at=a.recorded_at,
            )
            for a in p.allergies
        ],
    )


@router.get("", response_model=list[PatientOut])
def search_patients(
    q: str | None = Query(default=None, description="Search by Regional Patient ID, name, or phone"),
    limit: int = Query(default=50, le=200),
    _: User = Depends(require_permissions("patients:read")),
    db: Session = Depends(get_db),
):
    query = db.query(Patient).filter(Patient.is_active.is_(True))
    if q and q.strip():
        term = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Patient.patient_id.ilike(term),
                Patient.first_name.ilike(term),
                Patient.last_name.ilike(term),
                Patient.phone.ilike(term),
                Patient.national_id.ilike(term),
            )
        )
    patients = query.order_by(Patient.created_at.desc()).limit(limit).all()
    return [_to_patient_out(p) for p in patients]


@router.post("", response_model=PatientOut, status_code=status.HTTP_201_CREATED)
def register_patient(
    payload: PatientCreate,
    current_user: User = Depends(require_permissions("patients:write")),
    db: Session = Depends(get_db),
):
    hospital_id = payload.registration_hospital_id or current_user.hospital_id
    if not hospital_id:
        default_hosp = db.query(Hospital).first()
        if not default_hosp:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No hospital found for registration")
        hospital_id = default_hosp.id

    if not payload.force_create:
        duplicates = find_potential_duplicates(
            db, payload.first_name, payload.last_name, payload.date_of_birth, payload.phone
        )
        if duplicates:
            dup_ids = [d.patient_id for d in duplicates]
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "message": "Potential duplicate patient registration detected",
                    "existing_patient_ids": dup_ids,
                },
            )

    regional_id = generate_next_regional_patient_id(db)
    data = payload.model_dump(exclude={"registration_hospital_id", "force_create"})
    patient = Patient(
        **data,
        patient_id=regional_id,
        registration_hospital_id=hospital_id,
    )
    db.add(patient)
    db.flush()
    db.add(
        AuditLog(
            user_id=current_user.id,
            hospital_id=hospital_id,
            action="patient.registered",
            entity_type="patient",
            entity_id=str(patient.id),
            details={"patient_id": patient.patient_id},
        )
    )
    db.commit()
    db.refresh(patient)
    return _to_patient_out(patient)


@router.get("/{patient_identifier}", response_model=PatientOut)
def get_patient(
    patient_identifier: str,
    _: User = Depends(require_permissions("patients:read")),
    db: Session = Depends(get_db),
):
    patient = None
    try:
        uid = uuid.UUID(patient_identifier)
        patient = db.query(Patient).filter(Patient.id == uid).first()
    except ValueError:
        patient = db.query(Patient).filter(Patient.patient_id == patient_identifier.upper()).first()

    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    return _to_patient_out(patient)


@router.patch("/{patient_id}", response_model=PatientOut)
def update_patient(
    patient_id: uuid.UUID,
    payload: PatientUpdate,
    current_user: User = Depends(require_permissions("patients:write")),
    db: Session = Depends(get_db),
):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(patient, k, v)
    patient.version += 1
    db.add(
        AuditLog(
            user_id=current_user.id,
            hospital_id=current_user.hospital_id,
            action="patient.updated",
            entity_type="patient",
            entity_id=str(patient.id),
            details={"patient_id": patient.patient_id, "version": patient.version},
        )
    )
    db.commit()
    db.refresh(patient)
    return _to_patient_out(patient)


@router.post("/{patient_id}/allergies", response_model=AllergyOut, status_code=status.HTTP_201_CREATED)
def add_allergy(
    patient_id: uuid.UUID,
    payload: AllergyCreate,
    current_user: User = Depends(require_permissions("patients:write")),
    db: Session = Depends(get_db),
):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    allergy = Allergy(
        patient_id=patient.id,
        allergen=payload.allergen,
        reaction=payload.reaction,
        severity=payload.severity,
        recorded_by_hospital_id=current_user.hospital_id,
    )
    db.add(allergy)
    db.commit()
    db.refresh(allergy)
    return AllergyOut(
        id=allergy.id,
        allergen=allergy.allergen,
        reaction=allergy.reaction,
        severity=allergy.severity,
        recorded_at=allergy.recorded_at,
    )


@router.get("/{patient_identifier}/history", response_model=CrossHospitalHistoryOut)
def get_cross_hospital_history(
    patient_identifier: str,
    request: Request,
    reason: str | None = Query(default="Clinical review"),
    current_user: User = Depends(require_permissions("patients:cross_hospital")),
    db: Session = Depends(get_db),
):
    patient = None
    try:
        uid = uuid.UUID(patient_identifier)
        patient = db.query(Patient).filter(Patient.id == uid).first()
    except ValueError:
        patient = db.query(Patient).filter(Patient.patient_id == patient_identifier.upper()).first()

    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")

    accessing_hosp_id = current_user.hospital_id or patient.registration_hospital_id
    db.add(
        PatientRecordAccess(
            patient_id=patient.id,
            patient_regional_id=patient.patient_id,
            accessed_by_user_id=current_user.id,
            accessing_hospital_id=accessing_hosp_id,
            access_type="cross_hospital_history",
            reason=reason,
            ip_address=request.client.host if request.client else None,
        )
    )
    db.commit()

    consultations = (
        db.query(Consultation)
        .filter(Consultation.patient_id == patient.id)
        .order_by(Consultation.consultation_date.desc())
        .all()
    )
    prescriptions = (
        db.query(Prescription)
        .filter(Prescription.patient_id == patient.id)
        .order_by(Prescription.prescribed_at.desc())
        .all()
    )
    lab_requests = (
        db.query(LaboratoryRequest)
        .filter(LaboratoryRequest.patient_id == patient.id)
        .order_by(LaboratoryRequest.requested_at.desc())
        .all()
    )
    appointments = (
        db.query(Appointment)
        .filter(Appointment.patient_id == patient.id)
        .order_by(Appointment.appointment_date.desc())
        .all()
    )

    patient_name = f"{patient.first_name} {patient.last_name}"

    return CrossHospitalHistoryOut(
        patient=_to_patient_out(patient),
        consultations=[
            ConsultationOut(
                id=c.id,
                patient_id=c.patient_id,
                patient_regional_id=patient.patient_id,
                patient_name=patient_name,
                hospital_id=c.hospital_id,
                hospital_name=c.hospital.name if c.hospital else None,
                consultation_date=c.consultation_date,
                chief_complaint=c.chief_complaint,
                symptoms=c.symptoms,
                clinical_observations=c.clinical_observations,
                clinical_notes=c.clinical_notes,
                amendment_notes=c.amendment_notes,
                status=c.status,
                version=c.version,
                vitals=[
                    VitalSignOut(
                        id=v.id,
                        temperature_c=v.temperature_c,
                        blood_pressure_systolic=v.blood_pressure_systolic,
                        blood_pressure_diastolic=v.blood_pressure_diastolic,
                        heart_rate_bpm=v.heart_rate_bpm,
                        respiratory_rate=v.respiratory_rate,
                        oxygen_saturation=v.oxygen_saturation,
                        weight_kg=v.weight_kg,
                        height_cm=v.height_cm,
                        recorded_at=v.recorded_at,
                    )
                    for v in c.vitals
                ],
                diagnoses=[
                    DiagnosisOut(
                        id=d.id,
                        icd10_code=d.icd10_code,
                        diagnosis_name=d.diagnosis_name,
                        diagnosis_type=d.diagnosis_type,
                        notes=d.notes,
                        diagnosed_at=d.diagnosed_at,
                    )
                    for d in c.diagnoses
                ],
            )
            for c in consultations
        ],
        prescriptions=[
            PrescriptionOut(
                id=rx.id,
                consultation_id=rx.consultation_id,
                patient_id=rx.patient_id,
                patient_regional_id=patient.patient_id,
                patient_name=patient_name,
                hospital_id=rx.hospital_id,
                hospital_name=rx.hospital.name if rx.hospital else None,
                status=rx.status,
                notes=rx.notes,
                prescribed_at=rx.prescribed_at,
                items=[
                    PrescriptionItemOut(
                        id=it.id,
                        medication_name=it.medication_name,
                        dosage=it.dosage,
                        frequency=it.frequency,
                        duration=it.duration,
                        instructions=it.instructions,
                    )
                    for it in rx.items
                ],
            )
            for rx in prescriptions
        ],
        laboratory_requests=[
            LabRequestOut(
                id=lr.id,
                patient_id=lr.patient_id,
                patient_regional_id=patient.patient_id,
                patient_name=patient_name,
                hospital_id=lr.hospital_id,
                hospital_name=lr.hospital.name if lr.hospital else None,
                test_name=lr.test_name,
                test_category=lr.test_category,
                priority=lr.priority,
                status=lr.status,
                clinical_notes=lr.clinical_notes,
                requested_at=lr.requested_at,
                results=[
                    LabResultOut(
                        id=res.id,
                        result_summary=res.result_summary,
                        reference_range=res.reference_range,
                        is_abnormal=res.is_abnormal,
                        verified_at=res.verified_at,
                    )
                    for res in lr.results
                ],
            )
            for lr in lab_requests
        ],
        appointments=[
            AppointmentOut(
                id=a.id,
                patient_id=a.patient_id,
                patient_regional_id=patient.patient_id,
                patient_name=patient_name,
                hospital_id=a.hospital_id,
                hospital_name=a.hospital.name if a.hospital else None,
                appointment_date=a.appointment_date,
                reason=a.reason,
                status=a.status,
                notes=a.notes,
                version=a.version,
            )
            for a in appointments
        ],
    )
