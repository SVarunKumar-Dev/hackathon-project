import threading
from collections import deque

from app.domain.entities import AuditRecord
from app.domain.interfaces import AuditStore


class InMemoryAuditStore(AuditStore):
    """Thread-safe, bounded. Oldest records drop first, so metrics cover the retained window."""

    def __init__(self, max_records: int = 10_000) -> None:
        self._records: deque[AuditRecord] = deque(maxlen=max_records)
        self._lock = threading.Lock()

    def add(self, record: AuditRecord) -> None:
        with self._lock:
            self._records.append(record)

    def recent(self, limit: int) -> list[AuditRecord]:
        with self._lock:
            items = list(self._records)
        return items[::-1][:limit]

    def all(self) -> list[AuditRecord]:
        with self._lock:
            return list(self._records)
