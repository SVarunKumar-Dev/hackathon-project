import pytest

from tests.conftest import ADMIN, CUSTOMER_1, auth

CHAT = {"message": "en balance evvalavu?", "inputMode": "text"}


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_chat_stub_returns_contract_shape(client):
    r = client.post("/v1/chat", json=CHAT, headers=auth(CUSTOMER_1))
    assert r.status_code == 200
    body = r.json()
    assert set(body) == {
        "requestId", "decision", "reasonCode", "maskedMessage",
        "maskedEntities", "reply", "gatewayLatencyMs",
    }
    assert body["decision"] == "allow"
    assert body["reasonCode"] is None
    assert body["maskedEntities"] == []
    assert isinstance(body["gatewayLatencyMs"], int)


def test_input_mode_defaults_to_text(client):
    r = client.post("/v1/chat", json={"message": "hi"}, headers=auth(CUSTOMER_1))
    assert r.status_code == 200


# --- error codes ---------------------------------------------------------

def test_401_without_token(client):
    r = client.post("/v1/chat", json=CHAT)
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "UNAUTHORIZED"
    assert r.headers["www-authenticate"] == "Bearer"


def test_401_with_wrong_token(client):
    r = client.post("/v1/chat", json=CHAT, headers=auth("nope"))
    assert r.status_code == 401
    assert r.json() == {"error": {"code": "UNAUTHORIZED", "message": "Missing or invalid token."}}


def test_401_with_non_bearer_scheme(client):
    r = client.post("/v1/chat", json=CHAT, headers={"Authorization": f"Basic {CUSTOMER_1}"})
    assert r.status_code == 401


def test_403_admin_token_on_chat(client):
    r = client.post("/v1/chat", json=CHAT, headers=auth(ADMIN))
    assert r.status_code == 403
    assert r.json()["error"]["code"] == "FORBIDDEN"


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"message": ""},
        {"message": "   "},
        {"message": "x" * 1001},
        {"message": "hi", "inputMode": "fax"},
        {"message": 123},
    ],
)
def test_422_invalid_payload(client, payload):
    r = client.post("/v1/chat", json=payload, headers=auth(CUSTOMER_1))
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "VALIDATION_ERROR"


def test_message_is_trimmed_and_1000_chars_accepted(client):
    r = client.post("/v1/chat", json={"message": "  " + "a" * 1000 + "  "}, headers=auth(CUSTOMER_1))
    assert r.status_code == 200
    assert r.json()["maskedMessage"] == "a" * 1000


def test_422_does_not_echo_submitted_value(client):
    secret = "SECRET-VALUE-9999"
    r = client.post("/v1/chat", json={"message": "hi", "inputMode": secret}, headers=auth(CUSTOMER_1))
    assert r.status_code == 422
    assert secret not in r.text


def test_404_uses_error_envelope(client):
    r = client.get("/nope")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "NOT_FOUND"


# --- CORS and docs ---------------------------------------------------------

def test_cors_allows_configured_origin(client):
    r = client.options(
        "/v1/chat",
        headers={
            "Origin": "http://allowed.example",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )
    assert r.headers.get("access-control-allow-origin") == "http://allowed.example"


def test_cors_rejects_other_origin(client):
    r = client.options(
        "/v1/chat",
        headers={"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"},
    )
    assert "access-control-allow-origin" not in r.headers


def test_openapi_has_bearer_scheme_and_examples(client):
    spec = client.get("/openapi.json").json()
    schemes = spec["components"]["securitySchemes"]
    assert any(s.get("type") == "http" and s.get("scheme") == "bearer" for s in schemes.values())
    assert spec["components"]["schemas"]["ChatRequest"]["examples"]
    assert client.get("/docs").status_code == 200


def test_missing_token_config_fails_closed(monkeypatch):
    from pydantic import ValidationError

    from app.config import Settings

    for name in ("KAVAL_CUSTOMER_TOKEN_1", "KAVAL_CUSTOMER_TOKEN_2", "KAVAL_ADMIN_TOKEN"):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)
