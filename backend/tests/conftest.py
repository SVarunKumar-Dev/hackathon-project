import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.config import Settings
from tests.helpers import create_app

CUSTOMER_1 = "test-customer-1"
CUSTOMER_2 = "test-customer-2"
ADMIN = "test-admin"


@pytest.fixture
def settings() -> Settings:
    return Settings(
        _env_file=None,
        customer_token_1=SecretStr(CUSTOMER_1),
        customer_token_2=SecretStr(CUSTOMER_2),
        admin_token=SecretStr(ADMIN),
        cors_origins="http://allowed.example",
    )


@pytest.fixture
def client(settings: Settings) -> TestClient:
    return TestClient(create_app(settings))


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}
