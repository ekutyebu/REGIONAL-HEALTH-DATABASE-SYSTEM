-- ============================================================================
-- REGIONAL HEALTH DATABASE SYSTEM (RHDS) - PostgreSQL 16+ Schema
-- Littoral Region of Cameroon
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Sequence for globally unique Regional Patient IDs (RHD-PAT-000001)
CREATE SEQUENCE IF NOT EXISTS regional_patient_id_seq START WITH 1 INCREMENT BY 1;

CREATE OR REPLACE FUNCTION generate_regional_patient_id()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.patient_id IS NULL OR NEW.patient_id = '' THEN
        NEW.patient_id := 'RHD-PAT-' || LPAD(nextval('regional_patient_id_seq')::TEXT, 6, '0');
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- 1. Hospitals
CREATE TABLE IF NOT EXISTS hospitals (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(200) NOT NULL,
    hospital_type VARCHAR(80) NOT NULL DEFAULT 'District Hospital',
    division VARCHAR(100) NOT NULL, -- e.g., Wouri, Moungo, Sanaga-Maritime, Nkam
    subdivision VARCHAR(100),
    address TEXT,
    phone VARCHAR(40),
    email VARCHAR(150),
    is_central BOOLEAN NOT NULL DEFAULT FALSE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Roles
CREATE TABLE IF NOT EXISTS roles (
    id SERIAL PRIMARY KEY,
    name VARCHAR(80) UNIQUE NOT NULL,
    description TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. Permissions
CREATE TABLE IF NOT EXISTS permissions (
    id SERIAL PRIMARY KEY,
    code VARCHAR(100) UNIQUE NOT NULL,
    description TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. Role Permissions
CREATE TABLE IF NOT EXISTS role_permissions (
    role_id INTEGER NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
    permission_id INTEGER NOT NULL REFERENCES permissions(id) ON DELETE CASCADE,
    PRIMARY KEY (role_id, permission_id)
);

-- 5. Users
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username VARCHAR(80) UNIQUE NOT NULL,
    email VARCHAR(150) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    role_id INTEGER NOT NULL REFERENCES roles(id),
    hospital_id UUID REFERENCES hospitals(id),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    last_login_at TIMESTAMPTZ,
    last_activity_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 6. Staff
CREATE TABLE IF NOT EXISTS staff (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID UNIQUE REFERENCES users(id) ON DELETE SET NULL,
    hospital_id UUID NOT NULL REFERENCES hospitals(id),
    staff_code VARCHAR(50) UNIQUE NOT NULL,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    role_title VARCHAR(80) NOT NULL,
    phone VARCHAR(40),
    email VARCHAR(150),
    department VARCHAR(100),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 7. Doctors
CREATE TABLE IF NOT EXISTS doctors (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    staff_id UUID UNIQUE NOT NULL REFERENCES staff(id) ON DELETE CASCADE,
    license_number VARCHAR(80) UNIQUE NOT NULL,
    specialization VARCHAR(120) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 8. Nurses
CREATE TABLE IF NOT EXISTS nurses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    staff_id UUID UNIQUE NOT NULL REFERENCES staff(id) ON DELETE CASCADE,
    license_number VARCHAR(80) UNIQUE NOT NULL,
    ward VARCHAR(120),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 9. Patients (Mandatory Regional Patient ID + Internal UUID + Versioning)
CREATE TABLE IF NOT EXISTS patients (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    patient_id VARCHAR(30) UNIQUE NOT NULL,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    date_of_birth DATE NOT NULL,
    gender VARCHAR(20) NOT NULL CHECK (gender IN ('Male', 'Female', 'Other')),
    national_id VARCHAR(60),
    phone VARCHAR(40),
    email VARCHAR(150),
    address TEXT,
    division VARCHAR(100),
    blood_group VARCHAR(10),
    emergency_contact_name VARCHAR(150),
    emergency_contact_phone VARCHAR(40),
    registration_hospital_id UUID NOT NULL REFERENCES hospitals(id),
    version INTEGER NOT NULL DEFAULT 1,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

DROP TRIGGER IF EXISTS trg_patients_regional_id ON patients;
CREATE TRIGGER trg_patients_regional_id
    BEFORE INSERT ON patients
    FOR EACH ROW
    EXECUTE FUNCTION generate_regional_patient_id();

-- 10. Allergies
CREATE TABLE IF NOT EXISTS allergies (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    patient_id UUID NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    allergen VARCHAR(150) NOT NULL,
    reaction TEXT,
    severity VARCHAR(30) NOT NULL DEFAULT 'Moderate' CHECK (severity IN ('Mild', 'Moderate', 'Severe', 'Life-Threatening')),
    recorded_by_hospital_id UUID REFERENCES hospitals(id),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 11. Appointments
CREATE TABLE IF NOT EXISTS appointments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    patient_id UUID NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    hospital_id UUID NOT NULL REFERENCES hospitals(id),
    doctor_id UUID REFERENCES doctors(id),
    scheduled_by_user_id UUID REFERENCES users(id),
    appointment_date TIMESTAMPTZ NOT NULL,
    reason TEXT NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'scheduled' CHECK (status IN ('scheduled', 'confirmed', 'completed', 'cancelled', 'missed')),
    notes TEXT,
    version INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 12. Consultations
CREATE TABLE IF NOT EXISTS consultations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    patient_id UUID NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    hospital_id UUID NOT NULL REFERENCES hospitals(id),
    doctor_id UUID REFERENCES doctors(id),
    created_by_user_id UUID REFERENCES users(id),
    consultation_date TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    chief_complaint TEXT NOT NULL,
    symptoms TEXT,
    clinical_observations TEXT,
    clinical_notes TEXT,
    amendment_notes TEXT,
    status VARCHAR(30) NOT NULL DEFAULT 'completed' CHECK (status IN ('in_progress', 'completed', 'amended')),
    version INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 13. Vital Signs
CREATE TABLE IF NOT EXISTS vital_signs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    consultation_id UUID NOT NULL REFERENCES consultations(id) ON DELETE CASCADE,
    patient_id UUID NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    temperature_c NUMERIC(4,1),
    blood_pressure_systolic INTEGER,
    blood_pressure_diastolic INTEGER,
    heart_rate_bpm INTEGER,
    respiratory_rate INTEGER,
    oxygen_saturation INTEGER,
    weight_kg NUMERIC(5,2),
    height_cm NUMERIC(5,2),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 14. Disease Categories (ICD-10 aligned)
CREATE TABLE IF NOT EXISTS disease_categories (
    id SERIAL PRIMARY KEY,
    icd10_code VARCHAR(20) UNIQUE NOT NULL,
    name VARCHAR(200) NOT NULL,
    category_group VARCHAR(120) NOT NULL,
    description TEXT
);

-- 15. Diagnoses
CREATE TABLE IF NOT EXISTS diagnoses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    consultation_id UUID NOT NULL REFERENCES consultations(id) ON DELETE CASCADE,
    patient_id UUID NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    hospital_id UUID NOT NULL REFERENCES hospitals(id),
    disease_category_id INTEGER REFERENCES disease_categories(id),
    icd10_code VARCHAR(20),
    diagnosis_name VARCHAR(255) NOT NULL,
    diagnosis_type VARCHAR(30) NOT NULL DEFAULT 'primary' CHECK (diagnosis_type IN ('primary', 'secondary', 'differential')),
    notes TEXT,
    diagnosed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 16. Medications
CREATE TABLE IF NOT EXISTS medications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(200) NOT NULL,
    generic_name VARCHAR(200),
    dosage_form VARCHAR(80) NOT NULL,
    strength VARCHAR(80),
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

-- 17. Prescriptions
CREATE TABLE IF NOT EXISTS prescriptions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    consultation_id UUID NOT NULL REFERENCES consultations(id) ON DELETE CASCADE,
    patient_id UUID NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    hospital_id UUID NOT NULL REFERENCES hospitals(id),
    doctor_id UUID REFERENCES doctors(id),
    prescribed_by_user_id UUID REFERENCES users(id),
    status VARCHAR(30) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'dispensed', 'cancelled')),
    notes TEXT,
    prescribed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    version INTEGER NOT NULL DEFAULT 1
);

-- 18. Prescription Items
CREATE TABLE IF NOT EXISTS prescription_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    prescription_id UUID NOT NULL REFERENCES prescriptions(id) ON DELETE CASCADE,
    medication_id UUID REFERENCES medications(id),
    medication_name VARCHAR(200) NOT NULL,
    dosage VARCHAR(100) NOT NULL,
    frequency VARCHAR(100) NOT NULL,
    duration VARCHAR(100) NOT NULL,
    instructions TEXT
);

-- 19. Laboratory Requests
CREATE TABLE IF NOT EXISTS laboratory_requests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    patient_id UUID NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    consultation_id UUID REFERENCES consultations(id) ON DELETE SET NULL,
    hospital_id UUID NOT NULL REFERENCES hospitals(id),
    requested_by_user_id UUID REFERENCES users(id),
    assigned_to_user_id UUID REFERENCES users(id),
    test_name VARCHAR(200) NOT NULL,
    test_category VARCHAR(100) NOT NULL,
    priority VARCHAR(20) NOT NULL DEFAULT 'routine' CHECK (priority IN ('routine', 'urgent', 'stat')),
    status VARCHAR(30) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'in_progress', 'completed', 'cancelled')),
    clinical_notes TEXT,
    requested_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    version INTEGER NOT NULL DEFAULT 1
);

-- 20. Laboratory Results
CREATE TABLE IF NOT EXISTS laboratory_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lab_request_id UUID NOT NULL REFERENCES laboratory_requests(id) ON DELETE CASCADE,
    patient_id UUID NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    hospital_id UUID NOT NULL REFERENCES hospitals(id),
    performed_by_user_id UUID REFERENCES users(id),
    result_summary TEXT NOT NULL,
    result_values JSONB,
    reference_range VARCHAR(150),
    is_abnormal BOOLEAN NOT NULL DEFAULT FALSE,
    verified_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 21. Synchronization Logs
CREATE TABLE IF NOT EXISTS synchronization_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_hospital_id UUID REFERENCES hospitals(id),
    direction VARCHAR(20) NOT NULL CHECK (direction IN ('push', 'pull')),
    records_processed INTEGER NOT NULL DEFAULT 0,
    records_succeeded INTEGER NOT NULL DEFAULT 0,
    records_conflicted INTEGER NOT NULL DEFAULT 0,
    records_failed INTEGER NOT NULL DEFAULT 0,
    status VARCHAR(30) NOT NULL CHECK (status IN ('success', 'partial', 'failed')),
    error_message TEXT,
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ
);

-- 22. Synchronization Queue
CREATE TABLE IF NOT EXISTS synchronization_queue (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    idempotency_key VARCHAR(120) UNIQUE NOT NULL,
    hospital_id UUID NOT NULL REFERENCES hospitals(id),
    entity_type VARCHAR(60) NOT NULL,
    entity_id UUID NOT NULL,
    operation VARCHAR(20) NOT NULL CHECK (operation IN ('create', 'update', 'delete')),
    payload JSONB NOT NULL,
    entity_version INTEGER NOT NULL DEFAULT 1,
    status VARCHAR(30) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'synced', 'conflict', 'failed')),
    retry_count INTEGER NOT NULL DEFAULT 0,
    last_error TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    synced_at TIMESTAMPTZ
);

-- 23. Record Conflicts
CREATE TABLE IF NOT EXISTS record_conflicts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    entity_type VARCHAR(60) NOT NULL,
    entity_id UUID NOT NULL,
    patient_regional_id VARCHAR(30),
    source_hospital_id UUID NOT NULL REFERENCES hospitals(id),
    local_version INTEGER NOT NULL,
    central_version INTEGER NOT NULL,
    local_payload JSONB NOT NULL,
    central_payload JSONB NOT NULL,
    resolution_status VARCHAR(30) NOT NULL DEFAULT 'pending' CHECK (resolution_status IN ('pending', 'kept_central', 'accepted_local', 'merged')),
    resolved_by_user_id UUID REFERENCES users(id),
    resolution_notes TEXT,
    detected_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resolved_at TIMESTAMPTZ
);

-- 24. Patient Record Access (Cross-Hospital Audit)
CREATE TABLE IF NOT EXISTS patient_record_access (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    patient_id UUID NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    patient_regional_id VARCHAR(30) NOT NULL,
    accessed_by_user_id UUID NOT NULL REFERENCES users(id),
    accessing_hospital_id UUID NOT NULL REFERENCES hospitals(id),
    access_type VARCHAR(50) NOT NULL DEFAULT 'cross_hospital_history',
    reason TEXT,
    ip_address VARCHAR(64),
    accessed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 25. Audit Logs
CREATE TABLE IF NOT EXISTS audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    hospital_id UUID REFERENCES hospitals(id),
    action VARCHAR(100) NOT NULL,
    entity_type VARCHAR(60),
    entity_id VARCHAR(100),
    details JSONB,
    ip_address VARCHAR(64),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_patients_patient_id ON patients(patient_id);
CREATE INDEX IF NOT EXISTS idx_patients_name ON patients(last_name, first_name);
CREATE INDEX IF NOT EXISTS idx_patients_hospital ON patients(registration_hospital_id);
CREATE INDEX IF NOT EXISTS idx_consultations_patient ON consultations(patient_id);
CREATE INDEX IF NOT EXISTS idx_consultations_hospital ON consultations(hospital_id);
CREATE INDEX IF NOT EXISTS idx_appointments_patient ON appointments(patient_id);
CREATE INDEX IF NOT EXISTS idx_appointments_date ON appointments(appointment_date);
CREATE INDEX IF NOT EXISTS idx_lab_requests_status ON laboratory_requests(status);
CREATE INDEX IF NOT EXISTS idx_sync_queue_status ON synchronization_queue(status);
CREATE INDEX IF NOT EXISTS idx_conflicts_status ON record_conflicts(resolution_status);
CREATE INDEX IF NOT EXISTS idx_audit_logs_created ON audit_logs(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_patient_access_regional_id ON patient_record_access(patient_regional_id);
