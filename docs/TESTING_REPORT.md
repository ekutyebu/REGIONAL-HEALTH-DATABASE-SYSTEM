# Testing Report — Regional Health Database System (RHDS)

## 1. Backend Automated Tests (`pytest` & `ruff`)

Executed in `backend/` using Python 3.14.6:
- **Linter (`ruff check app tests`):** Passed (0 errors).
- **Test Suite (`pytest -v --tb=short`):** **11 passed, 0 failed**.

### Verified Backend Test Cases
1. `test_health_check` — FastAPI `/health` endpoint returns node role and status.
2. `test_login_and_me_for_all_seven_roles` — Authenticates all 7 RBAC roles and verifies `/auth/me`.
3. `test_invalid_login_rejected` — Invalid password returns `401 Unauthorized`.
4. `test_logout_revokes_session_token` — Logout revokes session JTI; subsequent calls fail with `401`.
5. `test_rbac_blocks_non_admin_from_listing_users` — Non-admins receive `403 Forbidden`.
6. `test_change_password_and_toggle_user_active` — Password update + account deactivation blocks login (`403`).
7. `test_hospitals_and_staff_crud` — Hospital and doctor/staff registration.
8. `test_patient_id_generation_duplicate_detection_and_clinical_flow` — Verifies automatic `RHD-PAT-XXXXXX` generation, `409` duplicate warning, search by Regional ID, consultations/vitals/diagnoses, prescriptions, appointments, lab results, and cross-hospital history access + RBAC restriction.
9. `test_sql_injection_safety_in_patient_search` — Parameterized SQLAlchemy queries neutralize SQLi payloads.
10. `test_sync_idempotency_conflict_detection_and_resolution` — Verifies duplicate `idempotency_key` rejection, version mismatch preservation in `record_conflicts`, and authorized resolution.
11. `test_analytics_exports_and_audit_logs` — Verifies live dashboard stats, CSV stream, `%PDF` export, and audit logs.

---

## 2. Frontend Checks (`tsc`, `eslint`, `next build`)

Executed in `frontend/`:
- **TypeScript (`npx tsc --noEmit`):** Passed (0 errors).
- **ESLint (`npm run lint`):** Passed (0 errors, 4 non-blocking warnings).
- **Production Build (`npm run build`):** Passed (17/17 App Router routes compiled and prerendered).

---

## 3. Notes & Limitations
- Playwright E2E tests (`frontend/tests/e2e.spec.ts`) are configured and integrated into `.github/workflows/ci.yml` to run against live FastAPI + Next.js servers in CI; they were not executed against live servers locally in this session.
- Local PostgreSQL required a non-default password and Docker Desktop was not running locally, so local `pytest` ran against SQLite while GitHub Actions CI runs `pytest` against `postgres:16`.
