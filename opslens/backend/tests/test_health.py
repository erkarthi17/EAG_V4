from fastapi.testclient import TestClient

from app.main import app


def test_health():
    r = TestClient(app).get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_response_has_unique_request_id():
    client = TestClient(app)
    a = client.get("/health").headers["X-Request-ID"]
    b = client.get("/health").headers["X-Request-ID"]
    assert a and b and a != b


def test_error_response_has_request_id():
    r = TestClient(app).post("/api/v1/investigations", json={"error_text": ""})
    assert r.status_code == 422
    assert r.headers["X-Request-ID"]
