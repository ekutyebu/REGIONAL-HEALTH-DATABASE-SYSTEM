import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_permissions
from app.models.clinical import (
    Appointment,
    Consultation,
    Diagnosis,
    DiseaseCategory,
    LaboratoryRequest,
    LaboratoryResult,
    Medication,
    Prescription,
    PrescriptionItem,
    VitalSign,
)
from app.models.core import User
from app.models.patient import Patient
from app.models.sync_audit import AuditLog
from app.schemas.clinical import (
    AppointmentCreate,
    AppointmentOut,
    AppointmentStatusUpdate,
    ConsultationAmend,
    ConsultationCreate,
    ConsultationOut,
    DiagnosisOut,
    LabRequestCreate,
    LabRequestOut,
    LabResultCreate,
    LabResultOut,
    PrescriptionCreate,
    PrescriptionItemOut,
    PrescriptionOut,
    VitalSignOut,
)

router = APIRouter(tags=["Clinical Operations"])


def _resolve_hospital_id(explicit_id: uuid.UUID | None, user: User, patient: Patient) -> uuid.UUID:
    return explicit_id or user.hospital_id or patient.registration_hospital_id


# --- Catalogs (ICD-10 & Medications) ---
@router.get("/catalogs/diseases")
def list_disease_categories(_: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(DiseaseCategory).order_by(DiseaseCategory.icd10_code.asc()).all()


@router.get("/catalogs/medications")
def list_medications(_: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(Medication).filter(Medication.is_active.is_(True)).order_by(Medication.name.asc()).all()


# --- Consultations ---
@router.get("/consultations", response_model=list[ConsultationOut])
def list_consultations(
    patient_id: uuid.UUID | None = None,
    _: User = Depends(require_permissions("consultations:read")),
    db: Session = Depends(get_db),
):
    q = db.query(Consultation)
    if patient_id:
        q = q.filter(Consultation.patient_id == patient_id)
    rows = q.order_by(Consultation.consultation_date.desc()).limit(100).all()
    patients = {p.id: p for p in db.query(Patient).all()}
    return [
        ConsultationOut(
            id=c.id,
            patient_id=c.patient_id,
            patient_regional_id=patients[c.patient_id].patient_id if c.patient_id in patients else None,
            patient_name=(
                f"{patients[c.patient_id].first_name} {patients[c.patient_id].last_name}"
                if c.patient_id in patients
                else None
            ),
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
        for c in rows
    ]


@router.post("/consultations", response_model=ConsultationOut, status_code=status.HTTP_201_CREATED)
def create_consultation(
    payload: ConsultationCreate,
    current_user: User = Depends(require_permissions("consultations:write")),
    db: Session = Depends(get_db),
):
    patient = db.query(Patient).filter(Patient.id == payload.patient_id).first()
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    hosp_id = _resolve_hospital_id(payload.hospital_id, current_user, patient)

    consult = Consultation(
        patient_id=patient.id,
        hospital_id=hosp_id,
        created_by_user_id=current_user.id,
        chief_complaint=payload.chief_complaint,
        symptoms=payload.symptoms,
        clinical_observations=payload.clinical_observations,
        clinical_notes=payload.clinical_notes,
    )
    db.add(consult)
    db.flush()

    if payload.vitals:
        db.add(VitalSign(consultation_id=consult.id, patient_id=patient.id, **payload.vitals.model_dump()))

    for diag in payload.diagnoses:
        db.add(
            Diagnosis(
                consultation_id=consult.id,
                patient_id=patient.id,
                hospital_id=hosp_id,
                **diag.model_dump(),
            )
        )

    db.add(
        AuditLog(
            user_id=current_user.id,
            hospital_id=hosp_id,
            action="consultation.created",
            entity_type="consultation",
            entity_id=str(consult.id),
            details={"patient_id": patient.patient_id},
        )
    )
    db.commit()
    db.refresh(consult)
    return ConsultationOut(
        id=consult.id,
        patient_id=consult.patient_id,
        patient_regional_id=patient.patient_id,
        patient_name=f"{patient.first_name} {patient.last_name}",
        hospital_id=consult.hospital_id,
        hospital_name=consult.hospital.name if consult.hospital else None,
        consultation_date=consult.consultation_date,
        chief_complaint=consult.chief_complaint,
        symptoms=consult.symptoms,
        clinical_observations=consult.clinical_observations,
        clinical_notes=consult.clinical_notes,
        amendment_notes=consult.amendment_notes,
        status=consult.status,
        version=consult.version,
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
            for v in consult.vitals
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
            for d in consult.diagnoses
        ],
    )


@router.patch("/consultations/{consultation_id}/amend", response_model=ConsultationOut)
def amend_consultation(
    consultation_id: uuid.UUID,
    payload: ConsultationAmend,
    current_user: User = Depends(require_permissions("consultations:write")),
    db: Session = Depends(get_db),
):
    consult = db.query(Consultation).filter(Consultation.id == consultation_id).first()
    if not consult:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consultation not found")
    consult.amendment_notes = payload.amendment_notes
    if payload.clinical_notes is not None:
        consult.clinical_notes = payload.clinical_notes
    consult.status = "amended"
    consult.version += 1
    db.add(
        AuditLog(
            user_id=current_user.id,
            hospital_id=consult.hospital_id,
            action="consultation.amended",
            entity_type="consultation",
            entity_id=str(consult.id),
            details={"version": consult.version},
        )
    )
    db.commit()
    db.refresh(consult)
    patient = db.query(Patient).filter(Patient.id == consult.patient_id).first()
    return ConsultationOut(
        id=consult.id,
        patient_id=consult.patient_id,
        patient_regional_id=patient.patient_id if patient else None,
        patient_name=f"{patient.first_name} {patient.last_name}" if patient else None,
        hospital_id=consult.hospital_id,
        hospital_name=consult.hospital.name if consult.hospital else None,
        consultation_date=consult.consultation_date,
        chief_complaint=consult.chief_complaint,
        symptoms=consult.symptoms,
        clinical_observations=consult.clinical_observations,
        clinical_notes=consult.clinical_notes,
        amendment_notes=consult.amendment_notes,
        status=consult.status,
        version=consult.version,
        vitals=[],
        diagnoses=[],
    )


# --- Prescriptions ---
@router.get("/prescriptions", response_model=list[PrescriptionOut])
def list_prescriptions(
    patient_id: uuid.UUID | None = None,
    _: User = Depends(require_permissions("prescriptions:read")),
    db: Session = Depends(get_db),
):
    q = db.query(Prescription)
    if patient_id:
        q = q.filter(Prescription.patient_id == patient_id)
    rows = q.order_by(Prescription.prescribed_at.desc()).limit(100).all()
    patients = {p.id: p for p in db.query(Patient).all()}
    return [
        PrescriptionOut(
            id=rx.id,
            consultation_id=rx.consultation_id,
            patient_id=rx.patient_id,
            patient_regional_id=patients[rx.patient_id].patient_id if rx.patient_id in patients else None,
            patient_name=(
                f"{patients[rx.patient_id].first_name} {patients[rx.patient_id].last_name}"
                if rx.patient_id in patients
                else None
            ),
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
        for rx in rows
    ]


@router.post("/prescriptions", response_model=PrescriptionOut, status_code=status.HTTP_201_CREATED)
def create_prescription(
    payload: PrescriptionCreate,
    current_user: User = Depends(require_permissions("prescriptions:write")),
    db: Session = Depends(get_db),
):
    patient = db.query(Patient).filter(Patient.id == payload.patient_id).first()
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    hosp_id = _resolve_hospital_id(payload.hospital_id, current_user, patient)
    rx = Prescription(
        consultation_id=payload.consultation_id,
        patient_id=patient.id,
        hospital_id=hosp_id,
        prescribed_by_user_id=current_user.id,
        notes=payload.notes,
    )
    db.add(rx)
    db.flush()
    for item in payload.items:
        db.add(PrescriptionItem(prescription_id=rx.id, **item.model_dump()))
    db.add(
        AuditLog(
            user_id=current_user.id,
            hospital_id=hosp_id,
            action="prescription.created",
            entity_type="prescription",
            entity_id=str(rx.id),
            details={"patient_id": patient.patient_id},
        )
    )
    db.commit()
    db.refresh(rx)
    return PrescriptionOut(
        id=rx.id,
        consultation_id=rx.consultation_id,
        patient_id=rx.patient_id,
        patient_regional_id=patient.patient_id,
        patient_name=f"{patient.first_name} {patient.last_name}",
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


# --- Appointments ---
@router.get("/appointments", response_model=list[AppointmentOut])
def list_appointments(
    status_filter: str | None = None,
    _: User = Depends(require_permissions("appointments:read")),
    db: Session = Depends(get_db),
):
    q = db.query(Appointment)
    if status_filter:
        q = q.filter(Appointment.status == status_filter)
    rows = q.order_by(Appointment.appointment_date.asc()).limit(100).all()
    patients = {p.id: p for p in db.query(Patient).all()}
    return [
        AppointmentOut(
            id=a.id,
            patient_id=a.patient_id,
            patient_regional_id=patients[a.patient_id].patient_id if a.patient_id in patients else None,
            patient_name=(
                f"{patients[a.patient_id].first_name} {patients[a.patient_id].last_name}"
                if a.patient_id in patients
                else None
            ),
            hospital_id=a.hospital_id,
            hospital_name=a.hospital.name if a.hospital else None,
            appointment_date=a.appointment_date,
            reason=a.reason,
            status=a.status,
            notes=a.notes,
            version=a.version,
        )
        for a in rows
    ]


@router.post("/appointments", response_model=AppointmentOut, status_code=status.HTTP_201_CREATED)
def create_appointment(
    payload: AppointmentCreate,
    current_user: User = Depends(require_permissions("appointments:write")),
    db: Session = Depends(get_db),
):
    patient = db.query(Patient).filter(Patient.id == payload.patient_id).first()
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    hosp_id = _resolve_hospital_id(payload.hospital_id, current_user, patient)
    appt = Appointment(
        patient_id=patient.id,
        hospital_id=hosp_id,
        scheduled_by_user_id=current_user.id,
        appointment_date=payload.appointment_date,
        reason=payload.reason,
        notes=payload.notes,
    )
    db.add(appt)
    db.commit()
    db.refresh(appt)
    return AppointmentOut(
        id=appt.id,
        patient_id=appt.patient_id,
        patient_regional_id=patient.patient_id,
        patient_name=f"{patient.first_name} {patient.last_name}",
        hospital_id=appt.hospital_id,
        hospital_name=appt.hospital.name if appt.hospital else None,
        appointment_date=appt.appointment_date,
        reason=appt.reason,
        status=appt.status,
        notes=appt.notes,
        version=appt.version,
    )


@router.patch("/appointments/{appointment_id}/status", response_model=AppointmentOut)
def update_appointment_status(
    appointment_id: uuid.UUID,
    payload: AppointmentStatusUpdate,
    _: User = Depends(require_permissions("appointments:write")),
    db: Session = Depends(get_db),
):
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")
    appt.status = payload.status
    if payload.notes is not None:
        appt.notes = payload.notes
    appt.version += 1
    db.commit()
    db.refresh(appt)
    patient = db.query(Patient).filter(Patient.id == appt.patient_id).first()
    return AppointmentOut(
        id=appt.id,
        patient_id=appt.patient_id,
        patient_regional_id=patient.patient_id if patient else None,
        patient_name=f"{patient.first_name} {patient.last_name}" if patient else None,
        hospital_id=appt.hospital_id,
        hospital_name=appt.hospital.name if appt.hospital else None,
        appointment_date=appt.appointment_date,
        reason=appt.reason,
        status=appt.status,
        notes=appt.notes,
        version=appt.version,
    )


# --- Laboratory ---
@router.get("/laboratory", response_model=list[LabRequestOut])
def list_lab_requests(
    status_filter: str | None = None,
    _: User = Depends(require_permissions("laboratory:read")),
    db: Session = Depends(get_db),
):
    q = db.query(LaboratoryRequest)
    if status_filter:
        q = q.filter(LaboratoryRequest.status == status_filter)
    rows = q.order_by(LaboratoryRequest.requested_at.desc()).limit(100).all()
    patients = {p.id: p for p in db.query(Patient).all()}
    return [
        LabRequestOut(
            id=lr.id,
            patient_id=lr.patient_id,
            patient_regional_id=patients[lr.patient_id].patient_id if lr.patient_id in patients else None,
            patient_name=(
                f"{patients[lr.patient_id].first_name} {patients[lr.patient_id].last_name}"
                if lr.patient_id in patients
                else None
            ),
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
                    id=r.id,
                    result_summary=r.result_summary,
                    reference_range=r.reference_range,
                    is_abnormal=r.is_abnormal,
                    verified_at=r.verified_at,
                )
                for r in lr.results
            ],
        )
        for lr in rows
    ]


@router.post("/laboratory", response_model=LabRequestOut, status_code=status.HTTP_201_CREATED)
def create_lab_request(
    payload: LabRequestCreate,
    current_user: User = Depends(require_permissions("laboratory:write")),
    db: Session = Depends(get_db),
):
    patient = db.query(Patient).filter(Patient.id == payload.patient_id).first()
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    hosp_id = _resolve_hospital_id(payload.hospital_id, current_user, patient)
    lr = LaboratoryRequest(
        patient_id=patient.id,
        consultation_id=payload.consultation_id,
        hospital_id=hosp_id,
        requested_by_user_id=current_user.id,
        assigned_to_user_id=payload.assigned_to_user_id,
        test_name=payload.test_name,
        test_category=payload.test_category,
        priority=payload.priority,
        clinical_notes=payload.clinical_notes,
    )
    db.add(lr)
    db.commit()
    db.refresh(lr)
    return LabRequestOut(
        id=lr.id,
        patient_id=lr.patient_id,
        patient_regional_id=patient.patient_id,
        patient_name=f"{patient.first_name} {patient.last_name}",
        hospital_id=lr.hospital_id,
        hospital_name=lr.hospital.name if lr.hospital else None,
        test_name=lr.test_name,
        test_category=lr.test_category,
        priority=lr.priority,
        status=lr.status,
        clinical_notes=lr.clinical_notes,
        requested_at=lr.requested_at,
        results=[],
    )


@router.post("/laboratory/{request_id}/results", response_model=LabRequestOut)
def record_lab_result(
    request_id: uuid.UUID,
    payload: LabResultCreate,
    current_user: User = Depends(require_permissions("laboratory:write")),
    db: Session = Depends(get_db),
):
    lr = db.query(LaboratoryRequest).filter(LaboratoryRequest.id == request_id).first()
    if not lr:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Laboratory request not found")
    res = LaboratoryResult(
        lab_request_id=lr.id,
        patient_id=lr.patient_id,
        hospital_id=lr.hospital_id,
        performed_by_user_id=current_user.id,
        result_summary=payload.result_summary,
        reference_range=payload.reference_range,
        is_abnormal=payload.is_abnormal,
    )
    db.add(res)
    lr.status = "completed"
    lr.version += 1
    db.commit()
    db.refresh(lr)
    patient = db.query(Patient).filter(Patient.id == lr.patient_id).first()
    return LabRequestOut(
        id=lr.id,
        patient_id=lr.patient_id,
        patient_regional_id=patient.patient_id if patient else None,
        patient_name=f"{patient.first_name} {patient.last_name}" if patient else None,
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
                id=r.id,
                result_summary=r.result_summary,
                reference_range=r.reference_range,
                is_abnormal=r.is_abnormal,
                verified_at=r.verified_at,
            )
            for r in lr.results
        ],
    )
