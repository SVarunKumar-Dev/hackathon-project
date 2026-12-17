"""create_app with test doubles filled in, so tests never need a key or the network."""

from fastapi import FastAPI

from app.main import create_app as _create_app
from tests.doubles import FakeChatModel, FakeSafetyClassifier


def create_app(settings, *, classifier=None, chat_model=None, **overrides) -> FastAPI:
    return _create_app(
        settings,
        classifier=classifier or FakeSafetyClassifier(),
        chat_model=chat_model or FakeChatModel(),
        **overrides,
    )
