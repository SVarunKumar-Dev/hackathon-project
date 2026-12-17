from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_audit_store, require_admin
from app.api.schemas import ERROR_RESPONSES, AuditItem, AuditResponse
from app.application.admin_use_cases import list_audit
from app.domain.entities import Principal
from app.domain.interfaces import AuditStore

router = APIRouter(prefix="/v1", tags=["admin"])


@router.get(
    "/audit",
    response_model=AuditResponse,
    responses={k: v for k, v in ERROR_RESPONSES.items() if k != 503},
    summary="Recent gateway decisions, newest first (admin token)",
)
def audit(
    _: Annotated[Principal, Depends(require_admin)],
    store: Annotated[AuditStore, Depends(get_audit_store)],
    limit: Annotated[int, Query(ge=1, le=200, description="Number of items, 1 to 200")] = 50,
) -> AuditResponse:
    return AuditResponse(
        items=[
            AuditItem(
                request_id=r.request_id,
                timestamp=r.timestamp.isoformat().replace("+00:00", "Z"),
                input_mode=r.input_mode,
                language=r.language,
                decision=r.decision,
                reason_code=r.reason,
                masked_message=r.masked_message,
                masked_entities=list(r.masked_entities),
                gateway_latency_ms=r.latency_ms,
            )
            for r in list_audit(store, limit)
        ]
    )
