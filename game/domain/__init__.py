"""Camada de domínio: abstrações, entidades, regras puras e polimorfismo das oficinas."""

from .base import Exhibit, PlayOutcome, RoomSpec
from .catalog import HISTORY, ROOM_ORDER, ROOM_SUBTHEMES, ROOMS, THEME_AXIS, illustration_url, room_kind
from .exhibits import ExhibitRegistry, create_default_registry
from .visit import VisitSession, migrate_visit_data

__all__ = [
    "Exhibit",
    "ExhibitRegistry",
    "HISTORY",
    "PlayOutcome",
    "ROOM_ORDER",
    "ROOM_SUBTHEMES",
    "ROOMS",
    "RoomSpec",
    "THEME_AXIS",
    "VisitSession",
    "create_default_registry",
    "illustration_url",
    "migrate_visit_data",
    "room_kind",
]
