import uuid

from tests.conftest import login_as


def test_sync_idempotency_conflict_detection_and_resolution(client):
    admin_headers = login_as(client, "superadmin")
    doctor_headers = login_as(client, "doctor")

    hospitals = client.get("/api/v1/hospitals", headers=admin_headers).json()
    hosp_a = next(h for h in hospitals if h["code"] == "HOSP-LAQUINTINIE")
    hosp_b = next(h for h in hospitals if h["code"] == "HOSP-BONASSAMA")

    # 1. Hospital A pushes a new patient via sync
    patient_uuid = str(uuid.uuid4())
    idem_create = f"create-{patient_uuid}"
    push1 = client.post(
        "/api/v1/sync/push",
        headers=doctor_headers,
        json={
            "source_hospital_id": hosp_a["id"],
            "items": [
                {
                    "idempotency_key": idem_create,
                    "entity_type": "patient",
                    "entity_id": patient_uuid,
                    "operation": "create",
                    "entity_version": 1,
                    "payload": {
                        "first_name": "Clarisse",
                        "last_name": "Mbella",
                        "date_of_birth": "1988-09-20",
                        "gender": "Female",
                        "phone": "+237699112233",
                        "division": "Wouri",
                    },
                }
            ],
        },
    )
    assert push1.status_code == 200, push1.text
    assert push1.json()["succeeded"] == 1

    # 2. Re-sending the exact same idempotency_key must not duplicate
    push_dup = client.post(
        "/api/v1/sync/push",
        headers=doctor_headers,
        json={
            "source_hospital_id": hosp_a["id"],
            "items": [
                {
                    "idempotency_key": idem_create,
                    "entity_type": "patient",
                    "entity_id": patient_uuid,
                    "operation": "create",
                    "entity_version": 1,
                    "payload": {
                        "first_name": "Clarisse",
                        "last_name": "Mbella",
                        "date_of_birth": "1988-09-20",
                        "gender": "Female",
                    },
                }
            ],
        },
    )
    assert push_dup.status_code == 200
    assert push_dup.json()["results"][0]["status"] == "duplicate_ignored"

    # 3. Hospital A updates the patient (central version becomes 2)
    upd1 = client.patch(
        f"/api/v1/patients/{patient_uuid}",
        headers=doctor_headers,
        json={"phone": "+237699000001"},
    )
    assert upd1.status_code == 200
    assert upd1.json()["version"] == 2

    # 4. Hospital B pushes a stale update claiming entity_version=1 -> Conflict preserved!
    push_conflict = client.post(
        "/api/v1/sync/push",
        headers=doctor_headers,
        json={
            "source_hospital_id": hosp_b["id"],
            "items": [
                {
                    "idempotency_key": f"conflict-{uuid.uuid4()}",
                    "entity_type": "patient",
                    "entity_id": patient_uuid,
                    "operation": "update",
                    "entity_version": 1,
                    "payload": {"phone": "+237699888888", "address": "Bonabéri"},
                }
            ],
        },
    )
    assert push_conflict.status_code == 200
    assert push_conflict.json()["conflicted"] == 1

    # 5. Admin inspects and resolves the conflict
    conflicts = client.get("/api/v1/sync/conflicts?status_filter=pending", headers=admin_headers).json()
    assert len(conflicts) >= 1
    c_id = conflicts[0]["id"]
    resolve = client.post(
        f"/api/v1/sync/conflicts/{c_id}/resolve",
        headers=admin_headers,
        json={"resolution": "accepted_local", "resolution_notes": "Verified latest Bonabéri address"},
    )
    assert resolve.status_code == 200
    assert resolve.json()["resolution_status"] == "accepted_local"


def test_analytics_exports_and_audit_logs(client):
    admin_headers = login_as(client, "superadmin")

    dash = client.get("/api/v1/analytics/dashboard", headers=admin_headers)
    assert dash.status_code == 200
    assert "totals" in dash.json()
    assert dash.json()["totals"]["hospitals"] >= 5

    csv_resp = client.get("/api/v1/analytics/export/csv", headers=admin_headers)
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]
    assert "Hospital Code" in csv_resp.text

    pdf_resp = client.get("/api/v1/analytics/export/pdf", headers=admin_headers)
    assert pdf_resp.status_code == 200
    assert "application/pdf" in pdf_resp.headers["content-type"]
    assert pdf_resp.content.startswith(b"%PDF")

    audit_resp = client.get("/api/v1/audit/logs", headers=admin_headers)
    assert audit_resp.status_code == 200
    assert len(audit_resp.json()) >= 1
