"""
Secure Mapping Store — holds request_id → PII mapping for unmasking.

Default implementation: thread-safe in-memory dict.
Swap for Redis / Postgres in production.
"""

from __future__ import annotations

import threading
from typing import Dict, Optional


class MappingStore:
    """Thread-safe in-memory mapping store keyed by request_id."""

    def __init__(self):
        self._store: Dict[str, Dict[str, str]] = {}
        self._lock = threading.Lock()

    def save(self, request_id: str, mapping: Dict[str, str]) -> None:
        """Persist a PII mapping for the given request."""
        with self._lock:
            self._store[request_id] = mapping

    def get(self, request_id: str) -> Optional[Dict[str, str]]:
        """Retrieve the mapping for a request, or None if not found."""
        with self._lock:
            return self._store.get(request_id)

    def delete(self, request_id: str) -> None:
        """Remove a mapping after it's no longer needed."""
        with self._lock:
            self._store.pop(request_id, None)

    def __len__(self) -> int:
        with self._lock:
            return len(self._store)


# Singleton
mapping_store = MappingStore()
