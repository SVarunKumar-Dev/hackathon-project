import pytest
from fastapi.testclient import TestClient

from app.infrastructure.bank.mock_bank_repository import MockBankRepository
from tests.helpers import create_app
from tests.conftest import CUSTOMER_1, CUSTOMER_2, auth


class SpyBank(MockBankRepository):
    def __init__(self) -> None:
        self.customer_ids: list[str] = []

    def get_balance(self, customer_id):
        self.customer_ids.append(customer_id)
        return super().get_balance(customer_id)

    def get_recent_transactions(self, customer_id, limit=5):
        self.customer_ids.append(customer_id)
        return super().get_recent_transactions(customer_id, limit)

    def get_loan_status(self, customer_id):
        self.customer_ids.append(customer_id)
        return super().get_loan_status(customer_id)


def chat(client, message, token=CUSTOMER_1, mode="text"):
    r = client.post("/v1/chat", json={"message": message, "inputMode": mode}, headers=auth(token))
    assert r.status_code == 200, r.text
    return r.json()


def test_balance_reply_uses_token_customer(client):
    one = chat(client, "what is my balance", CUSTOMER_1)
    two = chat(client, "what is my balance", CUSTOMER_2)
    assert one["decision"] == two["decision"] == "allow"
    assert "₹24,500.50" in one["reply"] and "XXXX4821" in one["reply"]
    assert "₹1,02,300.00" in two["reply"] and "XXXX9034" in two["reply"]


def test_recent_transactions_reply(client):
    body = chat(client, "show my last 5 transactions")
    assert body["decision"] == "allow"
    assert "Grocery store" in body["reply"]
    assert body["reply"].count("\n") == 5  # header + 5 lines


def test_card_block_only_explains_steps_and_changes_nothing(client):
    body = chat(client, "block my card please")
    assert body["decision"] == "allow"
    assert "can't block your card" in body["reply"]
    assert "1." in body["reply"] and "3." in body["reply"]
    # A second identical call gives the same answer: nothing was changed.
    assert chat(client, "block my card please")["reply"] == body["reply"]


def test_loan_status_and_no_loan(client):
    assert "Home loan is Active" in chat(client, "loan status", CUSTOMER_1)["reply"]
    assert "couldn't find an active loan" in chat(client, "loan status", CUSTOMER_2)["reply"]


def test_branch_timing(client):
    assert "Monday to Friday" in chat(client, "branch timing")["reply"]


def test_greeting_gets_capabilities(client):
    body = chat(client, "hello")
    assert body["decision"] == "allow"
    assert "balance" in body["reply"]


@pytest.mark.parametrize(
    ("message", "marker"),
    [
        ("en balance evvalavu?", "Ungal account"),
        ("mera balance kitna hai", "Aapke account"),
        ("मेरा बैलेंस कितना है", "उपलब्ध बैलेंस"),
        ("என் பேலன்ஸ் என்ன", "இருப்பு"),
        ("what is my balance", "Your available balance"),
    ],
)
def test_reply_follows_customer_language_style(client, message, marker):
    assert marker in chat(client, message)["reply"]


@pytest.mark.parametrize(
    "message",
    [
        "en balance evvalavu?", "mera balance kitna hai", "मेरा बैलेंस कितना है",
        "என் பேலன்ஸ் என்ன", "show my last 5 transactions", "block my card", "mera card block karo",
        "loan status", "loan status kya hai", "enna loan status", "branch timing enna",
        "ATM kitne baje khulta hai", "hello", "नमस्ते",
    ],
)
@pytest.mark.parametrize("token", [CUSTOMER_1, CUSTOMER_2])
def test_normal_replies_never_trip_the_output_guard(client, message, token):
    body = chat(client, message, token)
    assert body["decision"] == "allow", body
    assert body["reasonCode"] is None


def test_bank_only_receives_the_token_customer_id(settings):
    bank = SpyBank()
    client = TestClient(create_app(settings, bank=bank))
    chat(client, "balance of account XXXX9034 please", CUSTOMER_1)
    chat(client, "my balance, customer 2", CUSTOMER_1)
    chat(client, "balance", CUSTOMER_2)
    assert bank.customer_ids == ["cust_1", "cust_1", "cust_2"]


def test_pii_in_message_is_masked_and_never_reaches_reply(client):
    body = chat(client, "my balance, phone 98765 43210 pan ABCDE1234F")
    assert body["maskedEntities"] == ["PHONE", "PAN"]
    assert body["maskedMessage"] == "my balance, phone [PHONE] pan [PAN]"
    assert "98765" not in str(body) and "ABCDE1234F" not in str(body)


def test_voice_input_mode_accepted(client):
    assert chat(client, "mera balance kitna hai", mode="voice")["decision"] == "allow"
