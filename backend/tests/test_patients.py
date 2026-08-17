def test_list_patients(client, auth_headers):
    resp = client.get("/api/v1/patients", headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] >= 10
    assert len(body["items"]) >= 10


def test_get_patient_detail(client, auth_headers):
    resp = client.get("/api/v1/patients", headers=auth_headers)
    patient_id = resp.json()["items"][0]["id"]
    resp = client.get(f"/api/v1/patients/{patient_id}", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["mrn"]


def test_create_patient(client, auth_headers):
    resp = client.post("/api/v1/patients", headers=auth_headers, json={
        "first_name": "Test", "last_name": "Patient", "gender": "male",
        "ward": "ICU-1", "room": "A-01", "bed": "01",
    })
    assert resp.status_code == 201
    assert resp.json()["mrn"].startswith("EC")


def test_dashboard_summary(client, auth_headers):
    resp = client.get("/api/v1/dashboard/summary", headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["patients_online"] >= 10
    assert body["edge_devices"] >= 10


def test_analytics_alert_timeline(client, auth_headers):
    resp = client.get("/api/v1/analytics/alert-timeline?days=7", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 7


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "healthy"
