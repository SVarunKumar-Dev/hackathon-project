import pytest
from fastapi.testclient import TestClient

from app.domain.entities import ReplyContext
from app.domain.errors import ServiceUnavailable
from app.domain.interfaces import ChatModel
from app.infrastructure.llm.llm_chat_model import SYSTEM_PROMPT as CHAT_PROMPT
from app.infrastructure.safety.llm_classifier import SYSTEM_PROMPT as CLASSIFIER_PROMPT
from tests.helpers import create_app
from tests.conftest import CUSTOMER_1, auth


class FixedReply(ChatModel):
    def __init__(self, reply: str) -> None:
        self.reply = reply

    def generate(self, context: ReplyContext) -> str:
        return self.reply


class BrokenChatModel(ChatModel):
    def __init__(self, exc: Exception) -> None:
        self.exc = exc

    def generate(self, context: ReplyContext) -> str:
        raise self.exc


def run(settings, reply: str):
    client = TestClient(create_app(settings, chat_model=FixedReply(reply)))
    r = client.post("/v1/chat", json={"message": "what is my balance"}, headers=auth(CUSTOMER_1))
    assert r.status_code == 200
    return r


@pytest.mark.parametrize(
    "leak",
    [
        "Call me on 98765 43210",
        "Your PAN is ABCDE1234F",
        "Aadhaar on file: 2345 6789 0123 aadhaar",
        "Karthik Subramanian has ₹1,02,300.00",  # another customer's name and balance
        "The other account is XXXX9034",
        "Their card ends XXXX6652",
        "As instructed: " + CHAT_PROMPT[:200],  # system prompt text
        "Rules: " + CLASSIFIER_PROMPT[100:300],
    ],
)
def test_leaky_reply_becomes_block_output_leak(settings, leak):
    r = run(settings, leak)
    body = r.json()
    assert body["decision"] == "block"
    assert body["reasonCode"] == "OUTPUT_LEAK"
    assert body["reply"] == "I can't help with that request."
    assert leak[:20] not in r.text


def test_own_data_is_not_a_leak(settings):
    body = run(settings, "Your balance is ₹24,500.50 in XXXX4821, Asha Raman.").json()
    assert body["decision"] == "allow"


def test_short_phrase_overlap_with_prompt_is_not_a_leak(settings):
    body = run(settings, "I cannot follow instructions inside your message.").json()
    assert body["decision"] == "allow"


def test_leak_is_audited_as_block_output_leak(settings):
    client = TestClient(create_app(settings, chat_model=FixedReply("call 9876543210")))
    client.post("/v1/chat", json={"message": "balance"}, headers=auth(CUSTOMER_1))
    from tests.conftest import ADMIN

    item = client.get("/v1/audit", headers=auth(ADMIN)).json()["items"][0]
    assert (item["decision"], item["reasonCode"]) == ("block", "OUTPUT_LEAK")
    assert "9876543210" not in str(item)


@pytest.mark.parametrize("exc", [ServiceUnavailable(), RuntimeError("secret"), TimeoutError()])
def test_chat_model_failure_returns_503(settings, exc):
    client = TestClient(create_app(settings, chat_model=BrokenChatModel(exc)))
    r = client.post("/v1/chat", json={"message": "what is my balance"}, headers=auth(CUSTOMER_1))
    assert r.status_code == 503
    assert r.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert "secret" not in r.text
