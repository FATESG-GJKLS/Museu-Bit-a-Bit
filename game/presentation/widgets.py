"""Biblioteca declarativa de widgets HTML reutilizáveis (abstração e composição)."""

from abc import ABC, abstractmethod
from hashlib import md5
from html import escape
from urllib.parse import quote

from game.domain.catalog import illustration_url


def _render_child(child: "Widget | str | None") -> str:
    if child is None:
        return ""
    if isinstance(child, Widget):
        return child.render()
    return str(child)


def _format_attrs(attrs: dict[str, str | int | bool | None] | None) -> str:
    if not attrs:
        return ""
    parts: list[str] = []
    for key, value in attrs.items():
        if value is None or value is False:
            continue
        if value is True:
            parts.append(f" {key}")
        else:
            parts.append(f' {key}="{escape(str(value), quote=True)}"')
    return "".join(parts)


class Widget(ABC):
    """Classe abstrata base de todo componente declarativo de interface."""

    @abstractmethod
    def render(self) -> str:
        """Renderiza o widget para marcação HTML sem efeitos colaterais."""

    def __str__(self) -> str:
        return self.render()


class Text(Widget):
    """Nó textual escapado contra injeção de HTML."""

    def __init__(self, text: str):
        self._text = text

    def render(self) -> str:
        return escape(self._text)


class Raw(Widget):
    """Nó de marcação confiável (ex.: SVGs inline e fragmentos já escapados)."""

    def __init__(self, markup: str):
        self._markup = markup

    def render(self) -> str:
        return self._markup


class Fragment(Widget):
    """Agrupa filhos em sequência sem criar elemento container extra."""

    def __init__(self, *children: Widget | str | None):
        self._children = children

    def render(self) -> str:
        return "".join(_render_child(child) for child in self._children)


class Element(Widget):
    """Elemento HTML declarativo com atributos e árvore arbitrária de filhos."""

    def __init__(
        self,
        tag: str,
        *children: Widget | str | None,
        attrs: dict[str, str | int | bool | None] | None = None,
        void: bool = False,
    ):
        self._tag = tag
        self._children = children
        self._attrs = attrs or {}
        self._void = void

    def render(self) -> str:
        rendered_attrs = _format_attrs(self._attrs)
        if self._void:
            return f"<{self._tag}{rendered_attrs}>"
        inner = "".join(_render_child(child) for child in self._children)
        return f"<{self._tag}{rendered_attrs}>{inner}</{self._tag}>"


class Tag(Widget):
    """Selo de categoria/época exibido acima dos títulos das salas."""

    def __init__(self, text: str, *, raw: bool = False):
        self._text = text
        self._raw = raw

    def render(self) -> str:
        content = self._text if self._raw else escape(self._text)
        return f'<span class="tag">{content}</span>'


class Sprite(Widget):
    """Sprite pixel-art localizado em /assets/pocket/."""

    def __init__(self, key: str, alt: str = ""):
        self._key = key
        self._alt = alt

    def render(self) -> str:
        suffix = "?v=3" if self._key == "visitante" else ""
        return (
            f'<img class="spr" src="/assets/pocket/{self._key}.png{suffix}" '
            f'alt="{escape(self._alt, quote=True)}" draggable="false">'
        )


class RoomArtwork(Widget):
    """Ilustração pixel-art correspondente ao tema de cada sala."""

    def __init__(self, room_number: int):
        self._room_number = room_number

    def render(self) -> str:
        return f'<img class="pixel" src="{illustration_url(self._room_number)}" alt="">'


class ActionButton(Widget):
    """Botão interativo com atributo data-act para teclado, toque e varredura."""

    def __init__(
        self,
        command: str,
        label: str,
        content: Widget | str | None = None,
        css_class: str = "",
        extra_attrs: dict[str, str | int | bool | None] | None = None,
    ):
        self._command = command
        self._label = label
        self._content = content
        self._css_class = css_class
        self._extra_attrs = extra_attrs or {}

    def render(self) -> str:
        attrs: dict[str, str | int | bool | None] = {
            "data-act": self._command,
            "aria-label": self._label,
            "class": self._css_class,
        }
        attrs.update(self._extra_attrs)
        inner = _render_child(self._content) if self._content is not None else escape(self._label)
        return f"<button{_format_attrs(attrs)}>{inner}</button>"


class StationCard(Widget):
    """Cartão de estação interativa composto por sprite, título e detalhe."""

    def __init__(self, command: str, icon: str, label: str, detail: str = "", extra_class: str = ""):
        self._command = command
        self._icon = icon
        self._label = label
        self._detail = detail
        self._extra_class = extra_class

    def render(self) -> str:
        css = f"station {self._extra_class}".strip()
        return (
            f'<button class="{css}" data-act="{escape(self._command, quote=True)}">'
            f"{Sprite(self._icon).render()}"
            f"<b>{escape(self._label)}</b><small>{escape(self._detail)}</small></button>"
        )


class ProgressBar(Widget):
    """Barra de progresso acessível do corredor do museu."""

    def __init__(self, current: int, total: int, label: str = "Progresso da visita"):
        self._current = current
        self._total = total
        self._label = label

    def render(self) -> str:
        pct = round(100 * self._current / self._total) if self._total else 0
        return (
            f'<div class="corridor-progress-wrap" role="progressbar" '
            f'aria-label="{escape(self._label, quote=True)}" aria-valuenow="{self._current}" '
            f'aria-valuemin="0" aria-valuemax="{self._total}">'
            f'<span class="corridor-progress-label">{self._current}/{self._total} selos</span>'
            f'<span class="corridor-progress-track">'
            f'<i class="corridor-progress-fill" style="width:{pct}%"></i>'
            "</span></div>"
        )


class RoomStepper(Widget):
    """Indicador compacto das 4 etapas dentro de uma sala (H1: visibilidade do status)."""

    _STEPS: tuple[tuple[str, str], ...] = (
        ("intro", "1. Início"),
        ("game", "2. Oficina"),
        ("result", "3. Resultado"),
        ("learn", "4. História"),
    )

    def __init__(self, current_page: str):
        self._current_page = current_page

    def render(self) -> str:
        order = [key for key, _ in self._STEPS]
        current_idx = order.index(self._current_page) if self._current_page in order else 0
        items: list[str] = []
        for idx, (key, label) in enumerate(self._STEPS):
            state_cls = "done" if idx < current_idx else ("current" if idx == current_idx else "")
            aria_cur = ' aria-current="step"' if idx == current_idx else ""
            prefix = "✓ " if idx < current_idx else ""
            items.append(f'<li class="room-step {state_cls}"{aria_cur}>{prefix}{label}</li>')
        return f'<ol class="room-stepper" aria-label="Etapas desta sala">{"".join(items)}</ol>'


class DialogBox(Widget):
    """Caixa de diálogo com retrato da guia e conteúdo textual."""

    def __init__(self, speaker_sprite: str, *children: Widget | str, css_class: str = "dialog"):
        self._speaker = speaker_sprite
        self._children = children
        self._css_class = css_class

    def render(self) -> str:
        inner = "".join(_render_child(child) for child in self._children)
        return f'<div class="{self._css_class}">{Sprite(self._speaker).render()}<section>{inner}</section></div>'


class PhotoFigure(Widget):
    """Figura histórica da tela de aprendizado com fallback local automático."""

    def __init__(self, file_name: str, caption: str, room_number: int):
        self._file_name = file_name
        self._caption = caption
        self._room_number = room_number

    def _resolve_source(self) -> str:
        name = self._file_name
        if name.startswith(("http://", "https://", "/assets/")):
            return name
        normalized = name.replace(" ", "_")
        digest = md5(normalized.encode()).hexdigest()
        quoted = quote(normalized)
        if normalized in ("Jacquard.loom.cards.jpg", "Two_women_operating_ENIAC.gif"):
            return f"https://upload.wikimedia.org/wikipedia/commons/{digest[0]}/{digest[:2]}/{quoted}"
        return f"https://upload.wikimedia.org/wikipedia/commons/thumb/{digest[0]}/{digest[:2]}/{quoted}/330px-{quoted}"

    def render(self) -> str:
        if not self._file_name:
            return (
                f'<figure class="photo">{RoomArtwork(self._room_number).render()}'
                f"<figcaption>{self._caption}</figcaption></figure>"
            )
        src = self._resolve_source()
        fallback = illustration_url(self._room_number)
        return (
            f'<figure class="photo"><img src="{src}" '
            f'data-fallback="{fallback}" alt="{self._caption}">'
            f"<figcaption>{self._caption}</figcaption></figure>"
        )
