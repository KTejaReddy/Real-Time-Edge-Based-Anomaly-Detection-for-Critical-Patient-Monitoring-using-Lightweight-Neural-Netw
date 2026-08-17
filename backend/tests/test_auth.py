def test_login_success(client):
    resp = client.post("/api/v1/auth/login", json={"username": "admin", "password": "EdgeCare@123"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["access_token"]
    assert body["user"]["role"] == "admin"


def test_login_wrong_password(client):
    resp = client.post("/api/v1/auth/login", json={"username": "admin", "password": "nope"})
    assert resp.status_code == 401


def test_me_requires_auth(client):
    assert client.get("/api/v1/auth/me").status_code == 401


def test_me_with_token(client, auth_headers):
    resp = client.get("/api/v1/auth/me", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["username"] == "admin"


def test_rbac_blocks_nurse_from_audit(client):
    login = client.post("/api/v1/auth/login", json={"username": "nurse", "password": "EdgeCare@123"})
    token = login.json()["access_token"]
    resp = client.get("/api/v1/audit", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 403
