"""Camada de aplicação: casos de uso e orquestração entre domínio, persistência e eventos."""

from .museum_service import CommandExecution, MuseumService, classify_visit_events

__all__ = ["CommandExecution", "MuseumService", "classify_visit_events"]
