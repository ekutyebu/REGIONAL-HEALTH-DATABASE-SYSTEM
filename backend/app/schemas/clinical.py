import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, EmailStr, Field


# --- Hospitals ---
class HospitalCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=50)
    name: str = Field(..., min_length=3, max_length=200)
    hospital_type: str = "District Hospital"
    division: str = Field(..., min_length=2, max_length=100)
    subdivision: str | None = None
    address: str | None = None
    phone: str | None = None
    email: EmailStr | None = None
    is_central: bool = False


class HospitalUpdate(BaseModel):
    name: str | None = None
    hospital_type: str | None = None
    division: str | None = None
    subdivision: str | None = None
    address: str | None = None
    phone: str | None = None
    email: EmailStr | None = None
    is_active: bool | None = None


class HospitalOut(BaseModel):
    id: uuid.UUID
    code: str
    name: str
    hospital_type: str
    division: str
    subdivision: str | None
    address: str | None
    phone: str | None
    email: str | None
    is_central: bool
    is_active: bool
    created_at: datetime


# --- Staff ---
class StaffCreate(BaseModel):
    hospital_id: uuid.UUID
    staff_code: str = Field(..., min_length=2, max_length=50)
    first_name: str = Field(..., min_length=2, max_length=100)
    last_name: str = Field(..., min_length=2, max_length=100)
    role_title: str = Field(..., min_length=2, max_length=80)
    phone: str | None = None
    email: EmailStr | None = None
    department: str | None = None
    license_number: str | None = None
    specialization: str | None = None
    ward: str | None = None


class StaffOut(BaseModel):
    id: uuid.UUID
    hospital_id: uuid.UUID
    hospital_name: str | None = None
    staff_code: str
    first_name: str
    last_name: str
    role_title: str
    phone: str | None
    email: str | None
    department: str | None
    is_active: bool


# --- Patients & Allergies ---
class PatientCreate(BaseModel):
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    date_of_birth: date
    gender: Literal["Male", "Female", "Other"]
    national_id: str | None = None
    phone: str | None = None
    email: EmailStr | None = None
    address: str | None = None
    division: str | None = None
    blood_group: str | None = None
    emergency_contact_name: str | None = None
    emergency_contact_phone: str | None = None
    registration_hospital_id: uuid.UUID | None = None
    force_create: bool = False


class PatientUpdate(BaseModel):
    first_name: str | None = None
    last_name: str | None = None
    phone: str | None = None
    email: EmailStr | None = None
    address: str | None = None
    division: str | None = None
    blood_group: str | None = None
    emergency_contact_name: str | None = None
    emergency_contact_phone: str | None = None


class AllergyCreate(BaseModel):
    allergen: str = Field(..., min_length=1, max_length=150)
    reaction: str | None = None
    severity: Literal["Mild", "Moderate", "Severe", "Life-Threatening"] = "Moderate"


class AllergyOut(BaseModel):
    id: uuid.UUID
    allergen: str
    reaction: str | None
    severity: str
    recorded_at: datetime


class PatientOut(BaseModel):
    id: uuid.UUID
    patient_id: str
    first_name: str
    last_name: str
    date_of_birth: date
    gender: str
    national_id: str | None
    phone: str | None
    email: str | None
    address: str | None
    division: str | None
    blood_group: str | None
    emergency_contact_name: str | None
    emergency_contact_phone: str | None
    registration_hospital_id: uuid.UUID
    registration_hospital_name: str | None = None
    version: int
    is_active: bool
    created_at: datetime
    allergies: list[AllergyOut] = []


# --- Vitals, Diagnoses & Consultations ---
class VitalSignIn(BaseModel):
    temperature_c: Decimal | None = None
    blood_pressure_systolic: int | None = None
    blood_pressure_diastolic: int | None = None
    heart_rate_bpm: int | None = None
    respiratory_rate: int | None = None
    oxygen_saturation: int | None = None
    weight_kg: Decimal | None = None
    height_cm: Decimal | None = None


class VitalSignOut(VitalSignIn):
    id: uuid.UUID
    recorded_at: datetime


class DiagnosisCreate(BaseModel):
    icd10_code: str | None = None
    diagnosis_name: str = Field(..., min_length=2, max_length=255)
    diagnosis_type: Literal["primary", "secondary", "differential"] = "primary"
    notes: str | None = None


class DiagnosisOut(DiagnosisCreate):
    id: uuid.UUID
    diagnosed_at: datetime


class ConsultationCreate(BaseModel):
    patient_id: uuid.UUID
    hospital_id: uuid.UUID | None = None
    chief_complaint: str = Field(..., min_length=2)
    symptoms: str | None = None
    clinical_observations: str | None = None
    clinical_notes: str | None = None
    vitals: VitalSignIn | None = None
    diagnoses: list[DiagnosisCreate] = []


class ConsultationAmend(BaseModel):
    amendment_notes: str = Field(..., min_length=2)
    clinical_notes: str | None = None


class ConsultationOut(BaseModel):
    id: uuid.UUID
    patient_id: uuid.UUID
    patient_regional_id: str | None = None
    patient_name: str | None = None
    hospital_id: uuid.UUID
    hospital_name: str | None = None
    consultation_date: datetime
    chief_complaint: str
    symptoms: str | None
    clinical_observations: str | None
    clinical_notes: str | None
    amendment_notes: str | None
    status: str
    version: int
    vitals: list[VitalSignOut] = []
    diagnoses: list[DiagnosisOut] = []


# --- Prescriptions ---
class PrescriptionItemIn(BaseModel):
    medication_name: str = Field(..., min_length=1, max_length=200)
    dosage: str = Field(..., min_length=1, max_length=100)
    frequency: str = Field(..., min_length=1, max_length=100)
    duration: str = Field(..., min_length=1, max_length=100)
    instructions: str | None = None


class PrescriptionItemOut(PrescriptionItemIn):
    id: uuid.UUID


class PrescriptionCreate(BaseModel):
    consultation_id: uuid.UUID
    patient_id: uuid.UUID
    hospital_id: uuid.UUID | None = None
    notes: str | None = None
    items: list[PrescriptionItemIn] = Field(..., min_length=1)


class PrescriptionOut(BaseModel):
    id: uuid.UUID
    consultation_id: uuid.UUID
    patient_id: uuid.UUID
    patient_regional_id: str | None = None
    patient_name: str | None = None
    hospital_id: uuid.UUID
    hospital_name: str | None = None
    status: str
    notes: str | None
    prescribed_at: datetime
    items: list[PrescriptionItemOut] = []


# --- Appointments ---
class AppointmentCreate(BaseModel):
    patient_id: uuid.UUID
    hospital_id: uuid.UUID | None = None
    appointment_date: datetime
    reason: str = Field(..., min_length=2)
    notes: str | None = None


class AppointmentStatusUpdate(BaseModel):
    status: Literal["scheduled", "confirmed", "completed", "cancelled", "missed"]
    notes: str | None = None


class AppointmentOut(BaseModel):
    id: uuid.UUID
    patient_id: uuid.UUID
    patient_regional_id: str | None = None
    patient_name: str | None = None
    hospital_id: uuid.UUID
    hospital_name: str | None = None
    appointment_date: datetime
    reason: str
    status: str
    notes: str | None
    version: int


# --- Laboratory ---
class LabRequestCreate(BaseModel):
    patient_id: uuid.UUID
    consultation_id: uuid.UUID | None = None
    hospital_id: uuid.UUID | None = None
    test_name: str = Field(..., min_length=2, max_length=200)
    test_category: str = Field(..., min_length=2, max_length=100)
    priority: Literal["routine", "urgent", "stat"] = "routine"
    clinical_notes: str | None = None
    assigned_to_user_id: uuid.UUID | None = None


class LabResultCreate(BaseModel):
    result_summary: str = Field(..., min_length=2)
    reference_range: str | None = None
    is_abnormal: bool = False


class LabResultOut(BaseModel):
    id: uuid.UUID
    result_summary: str
    reference_range: str | None
    is_abnormal: bool
    verified_at: datetime


class LabRequestOut(BaseModel):
    id: uuid.UUID
    patient_id: uuid.UUID
    patient_regional_id: str | None = None
    patient_name: str | None = None
    hospital_id: uuid.UUID
    hospital_name: str | None = None
    test_name: str
    test_category: str
    priority: str
    status: str
    clinical_notes: str | None
    requested_at: datetime
    results: list[LabResultOut] = []


# --- Cross-Hospital History ---
class CrossHospitalHistoryOut(BaseModel):
    patient: PatientOut
    consultations: list[ConsultationOut]
    prescriptions: list[PrescriptionOut]
    laboratory_requests: list[LabRequestOut]
    appointments: list[AppointmentOut]
