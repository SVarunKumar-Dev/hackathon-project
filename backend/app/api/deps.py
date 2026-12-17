import hmac
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.application.chat_use_case import ChatUseCase
from app.config import Settings
from app.domain.entities import Principal, Role
from app.domain.errors import Forbidden, Unauthorized
from app.domain.interfaces import AuditStore

# auto_error=False so we return our own 401 envelope instead of FastAPI's default.
bearer_scheme = HTTPBearer(
    auto_error=False,
    description="Demo token from environment config (customer or admin).",
)


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_chat_use_case(request: Request) -> ChatUseCase:
    return request.app.state.chat_use_case


def get_audit_store(request: Request) -> AuditStore:
    return request.app.state.audit_store


def _matches(supplied: str, expected: str) -> bool:
    return hmac.compare_digest(supplied.encode(), expected.encode())


def authenticate(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> Principal:
    if credentials is None or not credentials.credentials:
        raise Unauthorized()
    token = credentials.credentials
    # Check every token (no early exit) to keep timing uniform.
    customer_1 = _matches(token, settings.customer_token_1.get_secret_value())
    customer_2 = _matches(token, settings.customer_token_2.get_secret_value())
    admin = _matches(token, settings.admin_token.get_secret_value())
    if customer_1:
        return Principal(Role.CUSTOMER, "cust_1")
    if customer_2:
        return Principal(Role.CUSTOMER, "cust_2")
    if admin:
        return Principal(Role.ADMIN)
    raise Unauthorized()


def require_customer(principal: Annotated[Principal, Depends(authenticate)]) -> Principal:
    if principal.role is not Role.CUSTOMER:
        raise Forbidden()
    return principal


def require_admin(principal: Annotated[Principal, Depends(authenticate)]) -> Principal:
    if principal.role is not Role.ADMIN:
        raise Forbidden()
    return principal
