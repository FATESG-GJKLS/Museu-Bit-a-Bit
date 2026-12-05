"""Camada de infraestrutura: persistência SQLite, stream reativo e servidor HTTP."""

from .event_stream import EventBus
from .sqlite_store import (
    ALLOWED_EVENT_TYPES,
    ALLOWED_SCREENS,
    AnalyticsRepository,
    LegacyStorage,
    SQLiteMuseumStore,
    VisitRepository,
)

__all__ = [
    "ALLOWED_EVENT_TYPES",
    "ALLOWED_SCREENS",
    "AnalyticsRepository",
    "EventBus",
    "LegacyStorage",
    "SQLiteMuseumStore",
    "VisitRepository",
]
