from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.api.deps import get_settings, require_admin
from app.api.schemas import ERROR_RESPONSES, ErrorResponse, LlmConfigRequest, LlmConfigResponse
from app.config import Settings
from app.container import ConfigurationError, LlmCheckFailed, LlmStatus, LlmSwitcher
from app.domain.entities import Principal
from app.domain.errors import LlmSetupRejected

router = APIRouter(prefix="/v1/admin", tags=["admin"])

_RESPONSES = {
    400: {"model": ErrorResponse, "description": "Provider rejected the key; old setup kept"},
    **{k: v for k, v in ERROR_RESPONSES.items() if k != 503},
}


def get_llm_switcher(request: Request) -> LlmSwitcher:
    return request.app.state.llm_switcher


def _to_response(status: LlmStatus) -> LlmConfigResponse:
    return LlmConfigResponse(
        provider=status.provider,
        classifier_model=status.classifier_model,
        chat_model=status.chat_model,
        key_configured=status.key_configured,
        source=status.source,
    )


@router.get(
    "/llm",
    response_model=LlmConfigResponse,
    responses={k: v for k, v in _RESPONSES.items() if k not in (400, 422)},
    summary="Active LLM provider and models (admin token). Never returns the key.",
)
def get_llm(
    _: Annotated[Principal, Depends(require_admin)],
    switcher: Annotated[LlmSwitcher, Depends(get_llm_switcher)],
) -> LlmConfigResponse:
    return _to_response(switcher.status)


@router.post(
    "/llm",
    response_model=LlmConfigResponse,
    responses=_RESPONSES,
    summary="Switch the LLM provider at runtime (admin token)",
    description=(
        "Runs one small test call first. If it fails, returns 400 and the previous setup "
        "stays active. The key is kept in memory only and is lost on restart. Omit `apiKey` "
        "to reuse the key from the server's .env. `ollama` needs no key."
    ),
)
def set_llm(
    body: LlmConfigRequest,
    _: Annotated[Principal, Depends(require_admin)],
    switcher: Annotated[LlmSwitcher, Depends(get_llm_switcher)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> LlmConfigResponse:
    pasted = body.api_key.get_secret_value() if body.api_key else ""
    key = pasted or settings.api_key_for(body.provider)
    try:
        status = switcher.switch(
            body.provider, key, source="dashboard" if pasted else "env"
        )
    except ConfigurationError:
        raise LlmSetupRejected("An API key is required for this provider.") from None
    except LlmCheckFailed:
        raise LlmSetupRejected() from None
    return _to_response(status)
