-- ============================================================================
-- REGIONAL HEALTH DATABASE SYSTEM (RHDS) - Initial Seed Data
-- ============================================================================

-- Roles (7 mandatory roles)
INSERT INTO roles (name, description) VALUES
('Super Administrator', 'Full system-wide access across all hospitals and settings'),
('Regional Administrator', 'Regional oversight, hospital management, analytics, and conflict resolution'),
('Hospital Administrator', 'Hospital-level staff, patient, and operational management'),
('Doctor', 'Clinical consultations, diagnoses, prescriptions, lab requests, and cross-hospital history'),
('Nurse', 'Patient vitals, triage, appointments, and nursing observations'),
('Receptionist', 'Patient registration, search, and appointment scheduling'),
('Laboratory Technician', 'Laboratory request processing and result entry')
ON CONFLICT (name) DO NOTHING;

-- Granular Permissions
INSERT INTO permissions (code, description) VALUES
('hospitals:manage', 'Create, update, and deactivate hospitals'),
('staff:manage', 'Register and manage hospital staff'),
('patients:read', 'View patient profiles and search patients'),
('patients:write', 'Register and update patient records'),
('patients:cross_hospital', 'Access cross-hospital regional patient histories'),
('consultations:read', 'View consultations and vital signs'),
('consultations:write', 'Create and amend consultations and vitals'),
('diagnoses:write', 'Record ICD-10 diagnoses'),
('prescriptions:read', 'View prescriptions'),
('prescriptions:write', 'Create and manage prescriptions'),
('appointments:read', 'View appointments'),
('appointments:write', 'Schedule and update appointments'),
('laboratory:read', 'View laboratory requests and results'),
('laboratory:write', 'Create lab requests and record lab results'),
('sync:manage', 'Trigger synchronization and resolve record conflicts'),
('analytics:read', 'View regional analytics and export reports'),
('audit:read', 'View system audit and access logs')
ON CONFLICT (code) DO NOTHING;

-- Assign all permissions to Super Administrator
INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id FROM roles r CROSS JOIN permissions p
WHERE r.name = 'Super Administrator'
ON CONFLICT DO NOTHING;

-- Regional Administrator permissions
INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id FROM roles r, permissions p
WHERE r.name = 'Regional Administrator'
  AND p.code IN ('hospitals:manage', 'staff:manage', 'patients:read', 'patients:cross_hospital', 'consultations:read', 'prescriptions:read', 'appointments:read', 'laboratory:read', 'sync:manage', 'analytics:read', 'audit:read')
ON CONFLICT DO NOTHING;

-- Hospital Administrator permissions
INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id FROM roles r, permissions p
WHERE r.name = 'Hospital Administrator'
  AND p.code IN ('staff:manage', 'patients:read', 'patients:write', 'patients:cross_hospital', 'consultations:read', 'appointments:read', 'appointments:write', 'laboratory:read', 'sync:manage', 'analytics:read', 'audit:read')
ON CONFLICT DO NOTHING;

-- Doctor permissions
INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id FROM roles r, permissions p
WHERE r.name = 'Doctor'
  AND p.code IN ('patients:read', 'patients:write', 'patients:cross_hospital', 'consultations:read', 'consultations:write', 'diagnoses:write', 'prescriptions:read', 'prescriptions:write', 'appointments:read', 'appointments:write', 'laboratory:read', 'laboratory:write', 'analytics:read')
ON CONFLICT DO NOTHING;

-- Nurse permissions
INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id FROM roles r, permissions p
WHERE r.name = 'Nurse'
  AND p.code IN ('patients:read', 'patients:write', 'consultations:read', 'consultations:write', 'prescriptions:read', 'appointments:read', 'appointments:write', 'laboratory:read')
ON CONFLICT DO NOTHING;

-- Receptionist permissions
INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id FROM roles r, permissions p
WHERE r.name = 'Receptionist'
  AND p.code IN ('patients:read', 'patients:write', 'appointments:read', 'appointments:write')
ON CONFLICT DO NOTHING;

-- Laboratory Technician permissions
INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id FROM roles r, permissions p
WHERE r.name = 'Laboratory Technician'
  AND p.code IN ('patients:read', 'laboratory:read', 'laboratory:write')
ON CONFLICT DO NOTHING;

-- Littoral Region Hospitals
INSERT INTO hospitals (code, name, hospital_type, division, subdivision, address, phone, email, is_central) VALUES
('REGIONAL-CENTRAL', 'Littoral Regional Health Coordination Center', 'Regional Hub', 'Wouri', 'Douala I', 'Bonanjo, Douala', '+237 233 42 00 01', 'central@rhds-littoral.cm', TRUE),
('HOSP-LAQUINTINIE', 'Hôpital Laquintinie de Douala', 'Reference Hospital', 'Wouri', 'Douala I', 'Akwa, Douala', '+237 233 42 68 00', 'contact@laquintinie.cm', FALSE),
('HOSP-BONASSAMA', 'Hôpital de District de Bonassama', 'District Hospital', 'Wouri', 'Douala IV', 'Bonabéri, Douala', '+237 233 39 12 45', 'contact@bonassama.cm', FALSE),
('HOSP-EDEA', 'Hôpital Régional Annexe d''Edéa', 'Regional Annex Hospital', 'Sanaga-Maritime', 'Edéa I', 'Quartier Administratif, Edéa', '+237 233 46 41 10', 'contact@edea-hosp.cm', FALSE),
('HOSP-NKONGSAMBA', 'Hôpital Régional de Nkongsamba', 'Regional Hospital', 'Moungo', 'Nkongsamba I', 'Centre Ville, Nkongsamba', '+237 233 49 11 22', 'contact@nkongsamba-hosp.cm', FALSE)
ON CONFLICT (code) DO NOTHING;

-- Common ICD-10 Disease Categories
INSERT INTO disease_categories (icd10_code, name, category_group, description) VALUES
('B50.9', 'Plasmodium falciparum malaria, unspecified', 'Infectious & Parasitic', 'Malaria endemic in Littoral Region'),
('A01.0', 'Typhoid fever', 'Infectious & Parasitic', 'Salmonella typhi infection'),
('I10', 'Essential (primary) hypertension', 'Cardiovascular', 'Elevated systemic arterial blood pressure'),
('E11.9', 'Type 2 diabetes mellitus without complications', 'Endocrine & Metabolic', 'Non-insulin-dependent diabetes'),
('J18.9', 'Pneumonia, unspecified organism', 'Respiratory', 'Lower respiratory tract infection'),
('J06.9', 'Acute upper respiratory infection, unspecified', 'Respiratory', 'Common acute URI'),
('A09', 'Infectious gastroenteritis and colitis', 'Digestive', 'Acute diarrheal disease'),
('O80', 'Encounter for full-term uncomplicated delivery', 'Maternal Health', 'Normal obstetric delivery')
ON CONFLICT (icd10_code) DO NOTHING;

-- Essential Medications
INSERT INTO medications (code, name, generic_name, dosage_form, strength) VALUES
('MED-ACT-01', 'Coartem (Artemether/Lumefantrine)', 'Artemether + Lumefantrine', 'Tablet', '20mg/120mg'),
('MED-AMX-01', 'Amoxicillin', 'Amoxicillin', 'Capsule', '500mg'),
('MED-PAR-01', 'Paracetamol', 'Acetaminophen', 'Tablet', '500mg'),
('MED-CIP-01', 'Ciprofloxacin', 'Ciprofloxacin', 'Tablet', '500mg'),
('MED-MET-01', 'Metformin', 'Metformin Hydrochloride', 'Tablet', '850mg'),
('MED-AML-01', 'Amlodipine', 'Amlodipine Besylate', 'Tablet', '5mg'),
('MED-ORS-01', 'Oral Rehydration Salts (ORS)', 'Electrolytes + Glucose', 'Sachet', '20.5g')
ON CONFLICT (code) DO NOTHING;
