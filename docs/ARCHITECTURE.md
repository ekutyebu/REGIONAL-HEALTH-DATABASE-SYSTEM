# System Architecture — Regional Health Database System (RHDS)

## Overview

The **Regional Health Database System (RHDS)** is a distributed, offline-capable healthcare information system designed for hospitals in the **Littoral Region of Cameroon**.

It connects participating hospitals to a Central Regional Server while allowing each hospital to operate independently during internet outages and synchronize safely when connectivity is restored.

---

## 1. Three-Tier Distributed Topology

1. **Central Regional Server (`NODE_ROLE=central`)**
   - Hosts the authoritative regional PostgreSQL database (`rhds_central`).
   - Receives and validates synchronized clinical records from participating hospitals.
   - Provides authorized cross-hospital patient history lookups by unique Regional Patient ID (`RHD-PAT-XXXXXX`).
   - Manages regional hospitals, administrators, analytics, and conflict resolution.

2. **Local Hospital Servers (`NODE_ROLE=hospital`)**
   - Each participating hospital runs a FastAPI instance backed by its own local PostgreSQL database (e.g., `rhds_hospital_a`, `rhds_hospital_b`).
   - Supports full patient registration, consultations, diagnoses, prescriptions, appointments, and laboratory workflows even when disconnected from the Central Regional Server.
   - Queues outbound changes in `synchronization_queue` and pushes/pulls updates when Central is reachable.

3. **Browser Offline Layer (PWA + Service Worker + IndexedDB)**
   - The Next.js frontend registers a Service Worker (`public/sw.js`) to cache the application shell and static assets.
   - When a clinician's browser loses connectivity to the local hospital server, supported actions (patient registrations, consultations, appointments) are queued in **IndexedDB** (`rhds_offline_db`) with client-generated UUIDs and idempotency keys.
   - IndexedDB complements—never replaces—the hospital's local PostgreSQL database.

---

## 2. Regional Patient ID & Identity Consistency

- Every registered patient receives a globally unique, immutable Regional Patient ID in the format:
  `RHD-PAT-000001`
- Internally, records also carry a `UUID` (`uuid`) for distributed synchronization.
- During registration, duplicate detection checks name, date of birth, gender, and phone number to warn staff before creating duplicate identities.
- A patient retains the exact same `RHD-PAT-XXXXXX` across all participating hospitals in the Littoral Region.

---

## 3. Synchronization & Conflict Management

- **Idempotency:** Every queued sync transaction carries a unique `idempotency_key` so retries never create duplicate records.
- **Optimistic Versioning:** Mutable clinical entities carry a `version` integer and `updated_at` timestamp.
- **Conflict Preservation:** If Central detects a version mismatch (e.g., two hospitals updated the same patient or consultation concurrently), it **never silently overwrites** clinical data. Instead, both versions are stored in `record_conflicts` with `pending` status for authorized review and resolution.
- **Auditability:** Every sync batch is logged in `synchronization_logs`, and every cross-hospital patient history view is recorded in `patient_record_access`.

---

## 4. Security & Role-Based Access Control (RBAC)

Seven roles are enforced on every FastAPI endpoint:
1. `Super Administrator`
2. `Regional Administrator`
3. `Hospital Administrator`
4. `Doctor`
5. `Nurse`
6. `Receptionist`
7. `Laboratory Technician`

Security controls include Argon2/bcrypt password hashing, JWT authentication with session tracking and inactivity timeout, strict Pydantic input validation, SQLAlchemy parameterized queries, security headers (CSP, X-Content-Type-Options, X-Frame-Options), and comprehensive `audit_logs`.
