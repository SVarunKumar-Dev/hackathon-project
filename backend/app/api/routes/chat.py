from typing import Annotated

from fastapi import APIRouter, Depends, Response

from app.api.deps import get_chat_use_case, require_customer
from app.api.schemas import ERROR_RESPONSES, ChatRequest, ChatResponse
from app.application.chat_use_case import ChatUseCase
from app.domain.entities import Principal

router = APIRouter(prefix="/v1", tags=["chat"])

# Which LLM setup handled the request (openai, anthropic, ollama). A header, so the JSON
# contract of the response body is unchanged.
LLM_MODE_HEADER = "X-Kaval-LLM-Mode"


@router.post(
    "/chat",
    response_model=ChatResponse,
    responses=ERROR_RESPONSES,
    summary="Send a customer message through the safety gateway",
)
def chat(
    body: ChatRequest,
    principal: Annotated[Principal, Depends(require_customer)],
    use_case: Annotated[ChatUseCase, Depends(get_chat_use_case)],
    response: Response,
) -> ChatResponse:
    result = use_case.handle(principal, body.message, body.input_mode)
    if result.llm_mode:
        response.headers[LLM_MODE_HEADER] = result.llm_mode
    return ChatResponse(
        request_id=result.request_id,
        decision=result.decision,
        reason_code=result.reason,
        masked_message=result.masked_message,
        masked_entities=list(result.masked_entities),
        reply=result.reply,
        gateway_latency_ms=result.latency_ms,
    )
