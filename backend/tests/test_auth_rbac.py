from tests.conftest import login_as


def test_health_check(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_login_and_me_for_all_seven_roles(client):
    roles_expected = {
        "superadmin": "Super Administrator",
        "regionaladmin": "Regional Administrator",
        "hospadmin": "Hospital Administrator",
        "doctor": "Doctor",
        "nurse": "Nurse",
        "receptionist": "Receptionist",
        "labtech": "Laboratory Technician",
    }
    for username, expected_role in roles_expected.items():
        headers = login_as(client, username)
        me_resp = client.get("/api/v1/auth/me", headers=headers)
        assert me_resp.status_code == 200
        assert me_resp.json()["role"] == expected_role


def test_invalid_login_rejected(client):
    resp = client.post("/api/v1/auth/login", json={"username": "doctor", "password": "wrongpassword"})
    assert resp.status_code == 401


def test_logout_revokes_session_token(client):
    headers = login_as(client, "doctor")
    logout_resp = client.post("/api/v1/auth/logout", headers=headers)
    assert logout_resp.status_code == 200

    # Reusing revoked token must fail
    me_resp = client.get("/api/v1/auth/me", headers=headers)
    assert me_resp.status_code == 401


def test_rbac_blocks_non_admin_from_listing_users(client):
    doctor_headers = login_as(client, "doctor")
    resp = client.get("/api/v1/auth/users", headers=doctor_headers)
    assert resp.status_code == 403

    admin_headers = login_as(client, "superadmin")
    resp_ok = client.get("/api/v1/auth/users", headers=admin_headers)
    assert resp_ok.status_code == 200
    assert len(resp_ok.json()) >= 7


def test_change_password_and_toggle_user_active(client):
    # Change nurse password and restore it
    nurse_headers = login_as(client, "nurse")
    cp = client.post(
        "/api/v1/auth/change-password",
        headers=nurse_headers,
        json={"current_password": "Rhds@2026!", "new_password": "NewNurse@2026!"},
    )
    assert cp.status_code == 200
    new_headers = login_as(client, "nurse", "NewNurse@2026!")
    restore = client.post(
        "/api/v1/auth/change-password",
        headers=new_headers,
        json={"current_password": "NewNurse@2026!", "new_password": "Rhds@2026!"},
    )
    assert restore.status_code == 200

    # Admin deactivates receptionist, login fails, then reactivates
    admin_headers = login_as(client, "superadmin")
    users = client.get("/api/v1/auth/users", headers=admin_headers).json()
    recep = next(u for u in users if u["username"] == "receptionist")

    toggle1 = client.patch(f"/api/v1/auth/users/{recep['id']}/toggle-active", headers=admin_headers)
    assert toggle1.status_code == 200
    assert toggle1.json()["is_active"] is False

    blocked = client.post("/api/v1/auth/login", json={"username": "receptionist", "password": "Rhds@2026!"})
    assert blocked.status_code == 403

    toggle2 = client.patch(f"/api/v1/auth/users/{recep['id']}/toggle-active", headers=admin_headers)
    assert toggle2.status_code == 200
    assert toggle2.json()["is_active"] is True
