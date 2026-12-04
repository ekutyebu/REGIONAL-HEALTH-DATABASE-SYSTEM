from datetime import UTC, datetime

from tests.conftest import login_as


def test_hospitals_and_staff_crud(client):
    admin_headers = login_as(client, "superadmin")
    hosp_list = client.get("/api/v1/hospitals", headers=admin_headers)
    assert hosp_list.status_code == 200
    assert len(hosp_list.json()) >= 5

    new_hosp = client.post(
        "/api/v1/hospitals",
        headers=admin_headers,
        json={
            "code": "HOSP-YABASSI",
            "name": "Hôpital de District de Yabassi",
            "division": "Nkam",
            "subdivision": "Yabassi",
        },
    )
    assert new_hosp.status_code == 201
    hosp_id = new_hosp.json()["id"]

    staff_resp = client.post(
        "/api/v1/staff",
        headers=admin_headers,
        json={
            "hospital_id": hosp_id,
            "staff_code": "STF-YAB-001",
            "first_name": "Alain",
            "last_name": "Kouam",
            "role_title": "Doctor",
            "license_number": "CM-MD-9901",
            "specialization": "Internal Medicine",
        },
    )
    assert staff_resp.status_code == 201
    assert staff_resp.json()["staff_code"] == "STF-YAB-001"


def test_patient_id_generation_duplicate_detection_and_clinical_flow(client):
    recep_headers = login_as(client, "receptionist")
    doctor_headers = login_as(client, "doctor")
    lab_headers = login_as(client, "labtech")

    # 1. Register patient -> automatic RHD-PAT-XXXXXX
    p1 = client.post(
        "/api/v1/patients",
        headers=recep_headers,
        json={
            "first_name": "Emmanuel",
            "last_name": "Ngassa",
            "date_of_birth": "1990-05-14",
            "gender": "Male",
            "phone": "+237670001122",
            "division": "Wouri",
        },
    )
    assert p1.status_code == 201, p1.text
    p1_data = p1.json()
    assert p1_data["patient_id"].startswith("RHD-PAT-")
    regional_id = p1_data["patient_id"]
    patient_uuid = p1_data["id"]

    # 2. Duplicate registration detection (same name + DOB)
    dup = client.post(
        "/api/v1/patients",
        headers=recep_headers,
        json={
            "first_name": "Emmanuel",
            "last_name": "Ngassa",
            "date_of_birth": "1990-05-14",
            "gender": "Male",
        },
    )
    assert dup.status_code == 409
    assert regional_id in dup.json()["detail"]["existing_patient_ids"]

    # 3. Search by Regional Patient ID
    search = client.get(f"/api/v1/patients?q={regional_id}", headers=doctor_headers)
    assert search.status_code == 200
    assert len(search.json()) == 1
    assert search.json()[0]["patient_id"] == regional_id

    # 4. Consultation + Vitals + Diagnosis
    consult = client.post(
        "/api/v1/consultations",
        headers=doctor_headers,
        json={
            "patient_id": patient_uuid,
            "chief_complaint": "High fever and chills for 3 days",
            "symptoms": "Fever, headache, fatigue",
            "vitals": {
                "temperature_c": 39.2,
                "blood_pressure_systolic": 120,
                "blood_pressure_diastolic": 80,
                "heart_rate_bpm": 96,
            },
            "diagnoses": [
                {
                    "icd10_code": "B50.9",
                    "diagnosis_name": "Plasmodium falciparum malaria, unspecified",
                    "diagnosis_type": "primary",
                }
            ],
        },
    )
    assert consult.status_code == 201, consult.text
    consult_id = consult.json()["id"]

    # 5. Prescription
    rx = client.post(
        "/api/v1/prescriptions",
        headers=doctor_headers,
        json={
            "consultation_id": consult_id,
            "patient_id": patient_uuid,
            "items": [
                {
                    "medication_name": "Coartem (Artemether/Lumefantrine)",
                    "dosage": "4 tablets",
                    "frequency": "Twice daily",
                    "duration": "3 days",
                }
            ],
        },
    )
    assert rx.status_code == 201

    # 6. Appointment
    appt = client.post(
        "/api/v1/appointments",
        headers=recep_headers,
        json={
            "patient_id": patient_uuid,
            "appointment_date": datetime.now(UTC).isoformat(),
            "reason": "Malaria follow-up",
        },
    )
    assert appt.status_code == 201
    appt_id = appt.json()["id"]
    appt_upd = client.patch(
        f"/api/v1/appointments/{appt_id}/status",
        headers=recep_headers,
        json={"status": "confirmed"},
    )
    assert appt_upd.status_code == 200
    assert appt_upd.json()["status"] == "confirmed"

    # 7. Laboratory Request & Result
    lab_req = client.post(
        "/api/v1/laboratory",
        headers=doctor_headers,
        json={
            "patient_id": patient_uuid,
            "consultation_id": consult_id,
            "test_name": "Thick Blood Smear (Malaria)",
            "test_category": "Parasitology",
            "priority": "urgent",
        },
    )
    assert lab_req.status_code == 201
    lab_id = lab_req.json()["id"]

    lab_res = client.post(
        f"/api/v1/laboratory/{lab_id}/results",
        headers=lab_headers,
        json={"result_summary": "Positive for P. falciparum trophozoites (++)", "is_abnormal": True},
    )
    assert lab_res.status_code == 200
    assert lab_res.json()["status"] == "completed"

    # 8. Cross-Hospital Medical History lookup by Regional Patient ID
    history = client.get(f"/api/v1/patients/{regional_id}/history", headers=doctor_headers)
    assert history.status_code == 200
    hdata = history.json()
    assert hdata["patient"]["patient_id"] == regional_id
    assert len(hdata["consultations"]) >= 1
    assert len(hdata["prescriptions"]) >= 1
    assert len(hdata["laboratory_requests"]) >= 1
    assert len(hdata["appointments"]) >= 1

    # 9. Receptionist cannot access cross-hospital medical history
    forbidden = client.get(f"/api/v1/patients/{regional_id}/history", headers=recep_headers)
    assert forbidden.status_code == 403


def test_sql_injection_safety_in_patient_search(client):
    doctor_headers = login_as(client, "doctor")
    sqli_payload = "' OR '1'='1'; DROP TABLE patients;--"
    resp = client.get(f"/api/v1/patients?q={sqli_payload}", headers=doctor_headers)
    assert resp.status_code == 200
    assert resp.json() == []
