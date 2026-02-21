import json
from http import HTTPStatus

from app.main import app


def test_health_endpoint() -> None:
    if hasattr(app, "dispatch"):
        status, mime, payload = app.dispatch("/api/health")
        assert status == HTTPStatus.OK
        assert mime == "application/json"
        assert json.loads(payload.decode("utf-8"))["status"] == "ok"
        return

    from fastapi.testclient import TestClient

    client = TestClient(app)
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
