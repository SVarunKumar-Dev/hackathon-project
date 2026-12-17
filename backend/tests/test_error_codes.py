"""One test per documented error status and code, on the real routes."""

import pytest
from fastapi.testclient import TestClient

from app.domain.errors import ServiceUnavailable
from tests.helpers import create_app
from tests.conftest import ADMIN, CUSTOMER_1, auth
from tests.test_fail_closed import RaisingClassifier


def assert_envelope(r, status: int, code: str):
    assert r.status_code == status
    body = r.json()
    assert set(body) == {"error"}
    assert set(body["error"]) == {"code", "message"}
    assert body["error"]["code"] == code
    assert body["error"]["message"]


def test_401_unauthorized(client):
    assert_envelope(client.post("/v1/chat", json={"message": "hi"}), 401, "UNAUTHORIZED")


def test_403_forbidden(client):
    r = client.get("/v1/audit", headers=auth(CUSTOMER_1))
    assert_envelope(r, 403, "FORBIDDEN")


def test_422_validation_error(client):
    r = client.post("/v1/chat", json={"message": ""}, headers=auth(CUSTOMER_1))
    assert_envelope(r, 422, "VALIDATION_ERROR")


def test_422_on_malformed_json(client):
    r = client.post(
        "/v1/chat", content=b"{not json", headers={**auth(CUSTOMER_1), "Content-Type": "application/json"}
    )
    assert_envelope(r, 422, "VALIDATION_ERROR")


def test_503_service_unavailable(settings):
    client = TestClient(create_app(settings, classifier=RaisingClassifier(ServiceUnavailable())))
    r = client.post("/v1/chat", json={"message": "balance"}, headers=auth(CUSTOMER_1))
    assert_envelope(r, 503, "SERVICE_UNAVAILABLE")


def test_unexpected_error_is_500_without_details(settings):
    client = TestClient(create_app(settings, classifier=RaisingClassifier(ServiceUnavailable())), raise_server_exceptions=False)

    class Boom(Exception):
        pass

    client.app.state.chat_use_case = None  # force an AttributeError inside the route
    r = client.post("/v1/chat", json={"message": "balance"}, headers=auth(CUSTOMER_1))
    assert_envelope(r, 500, "INTERNAL_ERROR")
    assert "NoneType" not in r.text


@pytest.mark.parametrize(
    ("method", "path", "status", "code"),
    [("get", "/missing", 404, "NOT_FOUND"), ("get", "/v1/chat", 405, "METHOD_NOT_ALLOWED")],
)
def test_framework_errors_use_the_envelope(client, method, path, status, code):
    assert_envelope(getattr(client, method)(path, headers=auth(ADMIN)), status, code)
