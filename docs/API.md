# API Reference — Regional Health Database System (RHDS)

Base URL: `http://localhost:8000/api/v1` (Interactive OpenAPI/Swagger docs at `http://localhost:8000/docs`).

## Authentication & Users (`/auth`)
- `POST /auth/login` — Authenticate and receive JWT bearer token + user permissions.
- `POST /auth/logout` — Revoke active session token.
- `GET /auth/me` — Current authenticated user profile.
- `POST /auth/change-password` — Update current user password.
- `GET /auth/users` | `POST /auth/users` | `PATCH /auth/users/{id}/toggle-active` — Admin user management.

## Hospitals & Staff (`/hospitals`, `/staff`)
- `GET /hospitals` | `POST /hospitals` | `PATCH /hospitals/{id}`
- `GET /staff` | `POST /staff`

## Patients & Cross-Hospital History (`/patients`)
- `GET /patients?q=...` — Search by Regional Patient ID (`RHD-PAT-XXXXXX`), name, or phone.
- `POST /patients` — Register patient, detect potential duplicates (`409 Conflict`), and auto-generate `RHD-PAT-XXXXXX`.
- `GET /patients/{id_or_regional_id}` | `PATCH /patients/{id}`
- `POST /patients/{id}/allergies`
- `GET /patients/{id_or_regional_id}/history` — Cross-hospital medical history (logged to `patient_record_access`).

## Clinical Operations
- `GET /consultations` | `POST /consultations` | `PATCH /consultations/{id}/amend`
- `GET /prescriptions` | `POST /prescriptions`
- `GET /appointments` | `POST /appointments` | `PATCH /appointments/{id}/status`
- `GET /laboratory` | `POST /laboratory` | `POST /laboratory/{id}/results`
- `GET /catalogs/diseases` | `GET /catalogs/medications`

## Synchronization, Analytics & Audit
- `GET /sync/status` | `POST /sync/push` | `GET /sync/conflicts` | `POST /sync/conflicts/{id}/resolve`
- `GET /analytics/dashboard` | `GET /analytics/export/csv` | `GET /analytics/export/pdf`
- `GET /audit/logs` | `GET /audit/patient-access`
