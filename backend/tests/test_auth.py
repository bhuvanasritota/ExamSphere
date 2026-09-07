def test_register_login_me_flow(client):
    # Register
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "student@example.com",
            "password": "SecurePass123",
            "full_name": "Test Student",
            "role": "STUDENT",
        },
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["email"] == "student@example.com"
    assert body["role"] == "STUDENT"
    assert "password" not in body
    assert "password_hash" not in body

    # Duplicate registration should be rejected
    dup = client.post(
        "/api/v1/auth/register",
        json={
            "email": "student@example.com",
            "password": "SecurePass123",
            "full_name": "Test Student",
            "role": "STUDENT",
        },
    )
    assert dup.status_code == 409

    # Registering as EXAMINER/ADMIN via public endpoint must fail
    bad_role = client.post(
        "/api/v1/auth/register",
        json={
            "email": "sneaky@example.com",
            "password": "SecurePass123",
            "full_name": "Sneaky",
            "role": "ADMIN",
        },
    )
    assert bad_role.status_code == 422

    # Login
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "student@example.com", "password": "SecurePass123"},
    )
    assert login_resp.status_code == 200, login_resp.text
    tokens = login_resp.json()
    assert "access_token" in tokens
    assert "refresh_token" in tokens

    # Wrong password
    wrong = client.post(
        "/api/v1/auth/login",
        json={"email": "student@example.com", "password": "WrongPassword"},
    )
    assert wrong.status_code == 401

    # /me with valid access token
    me = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["email"] == "student@example.com"

    # /me without token
    unauth = client.get("/api/v1/auth/me")
    assert unauth.status_code == 401

    # Refresh flow
    refresh_resp = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert refresh_resp.status_code == 200
    assert "access_token" in refresh_resp.json()

    # Using a refresh token as an access token must fail
    misuse = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {tokens['refresh_token']}"},
    )
    assert misuse.status_code == 401


def test_health_check(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
