"""Camada de apresentação declarativa do Museu Bit a Bit."""

from .boards import BoardRendererRegistry, ExhibitBoardRenderer, create_default_board_registry
from .views import CorridorWidget, MuseumView, render_visit
from .widgets import (
    ActionButton,
    DialogBox,
    Element,
    Fragment,
    PhotoFigure,
    ProgressBar,
    Raw,
    RoomArtwork,
    RoomStepper,
    Sprite,
    StationCard,
    Tag,
    Text,
    Widget,
)

__all__ = [
    "ActionButton",
    "BoardRendererRegistry",
    "CorridorWidget",
    "DialogBox",
    "Element",
    "ExhibitBoardRenderer",
    "Fragment",
    "MuseumView",
    "PhotoFigure",
    "ProgressBar",
    "Raw",
    "RoomArtwork",
    "RoomStepper",
    "Sprite",
    "StationCard",
    "Tag",
    "Text",
    "Widget",
    "create_default_board_registry",
    "render_visit",
]
