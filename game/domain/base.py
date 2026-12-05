"""Contratos abstratos e objetos de valor imutáveis do domínio do museu."""

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class RoomSpec:
    """Metadados imutáveis de uma sala da exposição."""

    number: int
    kind: int
    era: str
    theme_axis: str
    subtheme: str
    title: str
    game: str
    mission: str
    lesson: str
    events: tuple[tuple[str, str], ...]
    photo: str
    caption: str


@dataclass(frozen=True)
class PlayOutcome:
    """Resultado imutável de uma jogada (função pura sem efeito colateral)."""

    state: dict
    completed: bool
    message: str
    is_mistake: bool = False
    next_focus: int | None = None


class Exhibit(ABC):
    """Classe abstrata base para todas as oficinas interativas (polimorfismo)."""

    kind: int = 0

    @abstractmethod
    def initial_state(self) -> dict:
        """Retorna um novo estado inicial para a oficina."""

    @abstractmethod
    def choices(self, state: dict) -> tuple[str, ...]:
        """Lista os alvos/ações disponíveis no estado atual."""

    @abstractmethod
    def apply_move(self, state: dict, choice_index: int) -> PlayOutcome:
        """Aplica uma jogada de forma pura, retornando um novo estado e resultado."""

    @abstractmethod
    def guide_text(self, state: dict) -> str:
        """Retorna a orientação contextual exibida antes da primeira jogada."""

    def normalize_state(self, state: dict) -> dict:
        """Valida ou normaliza um estado restaurado de persistência."""
        return state if isinstance(state, dict) else self.initial_state()
