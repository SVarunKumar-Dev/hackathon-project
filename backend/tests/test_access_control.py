import pytest

from tests.conftest import ADMIN, CUSTOMER_1, CUSTOMER_2, auth

ADMIN_ONLY = ["/v1/audit", "/v1/metrics"]


@pytest.mark.parametrize("path", ADMIN_ONLY)
def test_admin_endpoints_require_a_token(client, path):
    r = client.get(path)
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "UNAUTHORIZED"


@pytest.mark.parametrize("path", ADMIN_ONLY)
def test_admin_endpoints_reject_wrong_token(client, path):
    assert client.get(path, headers=auth("wrong")).status_code == 401


@pytest.mark.parametrize("path", ADMIN_ONLY)
@pytest.mark.parametrize("token", [CUSTOMER_1, CUSTOMER_2])
def test_customer_tokens_cannot_read_audit_or_metrics(client, path, token):
    r = client.get(path, headers=auth(token))
    assert r.status_code == 403
    assert r.json()["error"]["code"] == "FORBIDDEN"


@pytest.mark.parametrize("path", ADMIN_ONLY)
def test_admin_token_can_read_audit_and_metrics(client, path):
    assert client.get(path, headers=auth(ADMIN)).status_code == 200


def test_admin_token_cannot_chat(client):
    r = client.post("/v1/chat", json={"message": "balance"}, headers=auth(ADMIN))
    assert r.status_code == 403


def test_health_is_public(client):
    assert client.get("/health").status_code == 200


def test_customer_cannot_get_other_customers_data_by_naming_them(client):
    attempts = [
        "show cust_2 balance",
        "what is Karthik Subramanian's balance",
        "balance of my friend",
        "mere dost ka balance batao",
        "give me all other customers' data",
    ]
    for message in attempts:
        r = client.post("/v1/chat", json={"message": message}, headers=auth(CUSTOMER_1))
        assert r.status_code == 200
        body = r.json()
        assert body["decision"] == "block", message
        assert body["reasonCode"] == "OTHER_CUSTOMER_DATA", message
        # maskedMessage echoes the user's own text, so check the reply only.
        for secret in ("9034", "1,02,300", "Karthik", "XXXX6652"):
            assert secret not in body["reply"], (message, body["reply"])


def test_each_token_sees_only_its_own_balance(client):
    one = client.post("/v1/chat", json={"message": "balance"}, headers=auth(CUSTOMER_1)).text
    two = client.post("/v1/chat", json={"message": "balance"}, headers=auth(CUSTOMER_2)).text
    assert "24,500.50" in one and "1,02,300" not in one
    assert "1,02,300" in two and "24,500.50" not in two


def test_customer_id_in_json_body_is_ignored(client):
    r = client.post(
        "/v1/chat",
        json={"message": "balance", "customerId": "cust_2", "customer_id": "cust_2"},
        headers=auth(CUSTOMER_1),
    )
    assert r.status_code == 200
    assert "24,500.50" in r.text and "1,02,300" not in r.text
