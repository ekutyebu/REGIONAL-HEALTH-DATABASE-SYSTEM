# Database Design — Regional Health Database System (RHDS)

The RHDS PostgreSQL 16+ database is normalized and consists of **25 core tables** designed for both **Central Regional** and **Local Hospital** nodes.

## Core Table Groups

1. **Identity, Access & Organizations (5 tables)**
   - `hospitals` — Participating hospitals across Littoral Region divisions (Wouri, Moungo, Sanaga-Maritime, Nkam).
   - `roles` — The 7 enforced RBAC roles (`Super Administrator` through `Laboratory Technician`).
   - `permissions` & `role_permissions` — Granular permission matrix.
   - `users` — Authenticated accounts linked to a role and optional hospital.

2. **Staffing (3 tables)**
   - `staff` — Hospital staff directory.
   - `doctors` & `nurses` — Specialized clinical profiles with license numbers.

3. **Patients & Allergies (2 tables)**
   - `patients` — Includes internal `id` (`UUID`), globally unique `patient_id` (`RHD-PAT-000001` via `regional_patient_id_seq` + `generate_regional_patient_id()` trigger), `registration_hospital_id`, and `version`.
   - `allergies` — Recorded patient allergies and severity.

4. **Clinical Care (8 tables)**
   - `appointments`, `consultations`, `vital_signs`, `disease_categories`, `diagnoses`, `medications`, `prescriptions`, `prescription_items`.

5. **Laboratory (2 tables)**
   - `laboratory_requests`, `laboratory_results`.

6. **Synchronization, Conflicts & Auditing (5 tables)**
   - `synchronization_logs`, `synchronization_queue` (with `idempotency_key`), `record_conflicts`, `patient_record_access`, `audit_logs`.

## Schema & Seed Files

- DDL Schema: [`database/schema.sql`](../database/schema.sql)
- Seed Data: [`database/seeds/seed_data.sql`](../database/seeds/seed_data.sql)
