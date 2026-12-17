"""Test-only stand-ins for the LLM. Never imported by app/: the server always uses a real provider."""

from tests.doubles.fake_chat_model import FakeChatModel
from tests.doubles.fake_classifier import FakeSafetyClassifier

__all__ = ["FakeChatModel", "FakeSafetyClassifier"]
