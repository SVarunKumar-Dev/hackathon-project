import math
from collections import Counter
from dataclasses import dataclass, field

from app.domain.entities import AuditRecord, Decision
from app.domain.interfaces import AuditStore


@dataclass(frozen=True)
class Metrics:
    total: int
    by_decision: dict[str, int]
    by_language: dict[str, int] = field(default_factory=dict)
    masked_entity_counts: dict[str, int] = field(default_factory=dict)
    p95_latency_ms: int = 0


def percentile_95(values: list[float]) -> float:
    """Nearest-rank 95th percentile. 0 for an empty list."""
    if not values:
        return 0
    ordered = sorted(values)
    return ordered[max(math.ceil(0.95 * len(ordered)) - 1, 0)]


def list_audit(store: AuditStore, limit: int) -> list[AuditRecord]:
    return store.recent(limit)


def compute_metrics(store: AuditStore) -> Metrics:
    records = store.all()
    decisions = Counter(r.decision for r in records)
    return Metrics(
        total=len(records),
        by_decision={d.value: decisions.get(d, 0) for d in Decision},
        by_language=dict(Counter(r.language.value for r in records)),
        masked_entity_counts=dict(Counter(e.value for r in records for e in r.masked_entities)),
        p95_latency_ms=int(percentile_95([r.latency_ms for r in records])),
    )
