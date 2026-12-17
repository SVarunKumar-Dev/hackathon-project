from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import get_audit_store, require_admin
from app.api.schemas import ERROR_RESPONSES, MetricsResponse
from app.application.admin_use_cases import compute_metrics
from app.domain.entities import Principal
from app.domain.interfaces import AuditStore

router = APIRouter(prefix="/v1", tags=["admin"])


@router.get(
    "/metrics",
    response_model=MetricsResponse,
    responses={k: v for k, v in ERROR_RESPONSES.items() if k not in (422, 503)},
    summary="Aggregate gateway metrics (admin token)",
)
def metrics(
    _: Annotated[Principal, Depends(require_admin)],
    store: Annotated[AuditStore, Depends(get_audit_store)],
) -> MetricsResponse:
    m = compute_metrics(store)
    return MetricsResponse(
        total=m.total,
        by_decision=m.by_decision,
        by_language=m.by_language,
        masked_entity_counts=m.masked_entity_counts,
        p95_latency_ms=m.p95_latency_ms,
    )
