export interface UserProfile {
  id: string;
  username: string;
  email: string;
  full_name: string;
  role: string;
  permissions: string[];
  hospital_id: string | null;
  hospital_name: string | null;
  is_active: boolean;
  last_login_at: string | null;
}

export interface Hospital {
  id: string;
  code: string;
  name: string;
  hospital_type: string;
  division: string;
  subdivision: string | null;
  address: string | null;
  phone: string | null;
  email: string | null;
  is_central: boolean;
  is_active: boolean;
  created_at: string;
}

export interface StaffMember {
  id: string;
  hospital_id: string;
  hospital_name: string | null;
  staff_code: string;
  first_name: string;
  last_name: string;
  role_title: string;
  phone: string | null;
  email: string | null;
  department: string | null;
  is_active: boolean;
}

export interface Allergy {
  id: string;
  allergen: string;
  reaction: string | null;
  severity: string;
  recorded_at: string;
}

export interface Patient {
  id: string;
  patient_id: string;
  first_name: string;
  last_name: string;
  date_of_birth: string;
  gender: "Male" | "Female" | "Other";
  national_id: string | null;
  phone: string | null;
  email: string | null;
  address: string | null;
  division: string | null;
  blood_group: string | null;
  emergency_contact_name: string | null;
  emergency_contact_phone: string | null;
  registration_hospital_id: string;
  registration_hospital_name: string | null;
  version: number;
  is_active: boolean;
  created_at: string;
  allergies: Allergy[];
}

export interface VitalSign {
  id: string;
  temperature_c: number | null;
  blood_pressure_systolic: number | null;
  blood_pressure_diastolic: number | null;
  heart_rate_bpm: number | null;
  respiratory_rate: number | null;
  oxygen_saturation: number | null;
  weight_kg: number | null;
  height_cm: number | null;
  recorded_at: string;
}

export interface Diagnosis {
  id: string;
  icd10_code: string | null;
  diagnosis_name: string;
  diagnosis_type: string;
  notes: string | null;
  diagnosed_at: string;
}

export interface Consultation {
  id: string;
  patient_id: string;
  patient_regional_id: string | null;
  patient_name: string | null;
  hospital_id: string;
  hospital_name: string | null;
  consultation_date: string;
  chief_complaint: string;
  symptoms: string | null;
  clinical_observations: string | null;
  clinical_notes: string | null;
  amendment_notes: string | null;
  status: string;
  version: number;
  vitals: VitalSign[];
  diagnoses: Diagnosis[];
}

export interface PrescriptionItem {
  id: string;
  medication_name: string;
  dosage: string;
  frequency: string;
  duration: string;
  instructions: string | null;
}

export interface Prescription {
  id: string;
  consultation_id: string;
  patient_id: string;
  patient_regional_id: string | null;
  patient_name: string | null;
  hospital_id: string;
  hospital_name: string | null;
  status: string;
  notes: string | null;
  prescribed_at: string;
  items: PrescriptionItem[];
}

export interface Appointment {
  id: string;
  patient_id: string;
  patient_regional_id: string | null;
  patient_name: string | null;
  hospital_id: string;
  hospital_name: string | null;
  appointment_date: string;
  reason: string;
  status: "scheduled" | "confirmed" | "completed" | "cancelled" | "missed";
  notes: string | null;
  version: number;
}

export interface LabResult {
  id: string;
  result_summary: string;
  reference_range: string | null;
  is_abnormal: boolean;
  verified_at: string;
}

export interface LabRequest {
  id: string;
  patient_id: string;
  patient_regional_id: string | null;
  patient_name: string | null;
  hospital_id: string;
  hospital_name: string | null;
  test_name: string;
  test_category: string;
  priority: "routine" | "urgent" | "stat";
  status: "pending" | "in_progress" | "completed" | "cancelled";
  clinical_notes: string | null;
  requested_at: string;
  results: LabResult[];
}

export interface CrossHospitalHistory {
  patient: Patient;
  consultations: Consultation[];
  prescriptions: Prescription[];
  laboratory_requests: LabRequest[];
  appointments: Appointment[];
}

export interface DashboardStats {
  totals: {
    patients: number;
    hospitals: number;
    staff: number;
    consultations: number;
    upcoming_appointments: number;
    pending_lab_requests: number;
    pending_sync: number;
    pending_conflicts: number;
  };
  disease_distribution: { disease: string; count: number }[];
  hospital_activity: {
    hospital_id: string;
    hospital_name: string;
    division: string;
    patients: number;
    consultations: number;
  }[];
}
