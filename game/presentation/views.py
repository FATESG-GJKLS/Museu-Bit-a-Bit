"""Vistas semânticas da exposição compostas por widgets declarativos reutilizáveis."""

from html import escape

from game.domain.catalog import HISTORY, ROOMS, illustration_url
from game.domain.visit import VisitSession
from .boards import BoardRendererRegistry, create_default_board_registry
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
    Tag,
    Widget,
)


CHECK_SVG = (
    '<svg class="badge-ico check" viewBox="0 0 12 12" aria-hidden="true">'
    '<polyline points="2.2,6.4 4.9,9.1 9.8,3.2"/></svg>'
)
PLAY_SVG = (
    '<svg class="badge-ico play" viewBox="0 0 12 12" aria-hidden="true">'
    '<polygon points="4,2.5 9.8,6 4,9.5"/></svg>'
)
DOOR_ROOM_SVG = (
    '<svg class="door-room-svg" viewBox="0 0 16 16" shape-rendering="crispEdges" aria-hidden="true">'
    '<rect x="2" y="0" width="12" height="14" fill="#2c2737"/>'
    '<rect x="3" y="1" width="10" height="13" fill="#f6d4a2"/>'
    '<rect x="4" y="2" width="8" height="12" fill="#2c2737"/>'
    '<rect x="1" y="14" width="14" height="2" fill="#2c2737"/>'
    '<rect x="2" y="15" width="12" height="1" fill="#f6d4a2"/>'
    '<rect x="5" y="3" width="6" height="8" fill="#e5d9c3"/>'
    '<rect x="5" y="3" width="6" height="1" fill="#bfb29c"/>'
    '<rect x="5" y="4" width="1" height="7" fill="#d1c4ad"/>'
    '<rect x="10" y="4" width="1" height="7" fill="#d1c4ad"/>'
    '<rect x="5" y="11" width="6" height="1" fill="#8f6e52"/>'
    '<rect x="5" y="12" width="6" height="2" fill="#b78a60"/>'
    '<rect x="5" y="12" width="6" height="1" fill="#a27750"/>'
    '</svg>'
)

MILESTONES: tuple[str, ...] = (
    "Cartão perfurado",
    "Válvula",
    "Transistor e chip",
    "Painel binário",
    "Memória de ferrite",
    "Micro pessoal",
    "Rede e roteadores",
    "Urna eletrônica",
    "Smartphone",
    "Robô autônomo",
)


class CorridorWidget(Widget):
    """Widget composto do corredor das invenções com passaporte e progresso."""

    def __init__(self, session: VisitSession):
        self._session = session

    def render(self) -> str:
        total = len(ROOMS)
        stamps = self._session.stamps
        stamped = len(stamps)
        next_room = next((i for i in range(1, total + 1) if i not in stamps), None)

        doors: list[str] = []
        seals: list[str] = []
        for room in ROOMS:
            number = room.number
            earned = number in stamps
            is_open = self._session.is_unlocked(number)
            is_next = number == next_room
            badge_html = (
                f"{CHECK_SVG} Feita"
                if earned
                else f"{PLAY_SVG} Próxima"
                if is_next
                else "Aberta"
                if is_open
                else "Trancada"
            )
            state_cls = (
                "earned"
                if earned
                else ("open nextroom" if is_next else ("open" if is_open else "locked"))
            )
            aria_state = (
                "Concluída"
                if earned
                else ("Próxima" if is_next else ("Aberta" if is_open else "Trancada"))
            )
            aria = f"Sala {number:02}, {room.era}, {room.game}: {aria_state}"
            doors.append(
                f'<button class="station {state_cls}" data-act="room/{number - 1}" '
                f'aria-label="{escape(aria, quote=True)}">'
                f'<span class="door-year">{escape(room.era)}</span>'
                f'<span class="door-frame" aria-hidden="true"><img src="{illustration_url(number)}" alt="" draggable="false"></span>'
                f'<span class="door-portal" aria-hidden="true">{DOOR_ROOM_SVG}{Sprite("porta").render()}</span>'
                f'<b>{number:02} · {badge_html}</b>'
                f"<small>{escape(room.game)}</small></button>"
            )
            if earned:
                seals.append(
                    '<li class="badgeitem earned">'
                    f'<img src="{illustration_url(number)}" alt="">'
                    f"<span>{escape(room.game)}<small>{escape(room.era)} · ✓</small></span></li>"
                )
            else:
                seals.append(
                    f'<li class="badgeitem empty" aria-label="Selo {number:02}: não conquistado">'
                    '<span class="badge-slot" aria-hidden="true">?</span>'
                    f"<span>Selo {number:02}<small>A descobrir</small></span></li>"
                )

        if next_room is not None:
            upcoming = ROOMS[next_room - 1]
            summary = f"<span>Próxima parada: <strong>{next_room:02} · {escape(upcoming.game)} ({escape(upcoming.era)})</strong></span>"
            extra_btn = ""
        else:
            summary = f"<span><strong>Visita completa!</strong> Todos os {total} selos estão no seu passaporte.</span>"
            extra_btn = '<button class="corridor-complete-btn" data-act="complete">Ver passaporte completo</button>'

        progress_html = ProgressBar(stamped, total).render()
        return (
            f'<div class="maplayout"><aside><h2>Passaporte</h2><ul class="seallist">{"".join(seals)}</ul></aside>'
            '<section class="mapmain">'
            f'<div class="corridor-bar">{summary}<div class="corridor-bar-right">{progress_html}</div></div>'
            f'<div class="walkmap"><div class="corridor">{"".join(doors)}</div>'
            f'<div class="runner">{Sprite("visitante").render()}</div></div>'
            '<div class="corridor-footer">'
            '<span class="corridor-legend">'
            '<i class="dot earned" aria-hidden="true">'
            '<svg viewBox="0 0 12 12"><polyline points="2.2,6.4 4.9,9.1 9.8,3.2"/></svg></i>Concluída '
            '<i class="dot next" aria-hidden="true">'
            '<svg viewBox="0 0 12 12"><polygon points="4,2.5 9.8,6 4,9.5"/></svg></i>Próxima '
            '<i class="dot locked" aria-hidden="true"></i>Trancada</span>'
            f"{extra_btn}"
            "</div></section></div>"
        )


class MuseumView:
    """Orquestrador de apresentação que compõe as páginas a partir de VisitSession."""

    def __init__(self, board_registry: BoardRendererRegistry | None = None):
        self._boards = board_registry or create_default_board_registry()

    def render(self, session: VisitSession) -> str:
        """Renderiza a página ativa da sessão em HTML semântico (função pura)."""
        page = session.page
        dispatch = {
            "home": self._render_home,
            "guide": self._render_guide,
            "map": self._render_map,
            "settings": self._render_settings,
            "complete": self._render_complete,
            "reset": self._render_reset,
            "intro": self._render_intro,
            "game": self._render_game,
            "result": self._render_result,
        }
        renderer = dispatch.get(page, self._render_learn)
        parts: list[Widget | str] = [renderer(session)]

        if session.hint and page in ("game", "map", "home"):
            mistake = page == "game" and session.mistake
            css = "hint mistake" if mistake else "hint"
            prefix = "<strong>Tente de novo.</strong> " if mistake else ""
            parts.append(f'<p class="{css}" role="status">{prefix}{escape(session.hint)}</p>')

        if page in ("intro", "game"):
            guide_btn = ActionButton(
                "talk",
                "Conversar com a guia",
                content=Fragment(Sprite("guia"), "Conversar com a guia"),
                css_class="guidebtn",
            )
            parts.append(Element("div", guide_btn, attrs={"class": "actionrow"}))

        if page in ("intro", "game", "result", "learn"):
            parts.append(Element("nav", ActionButton("map", "Voltar ao corredor")))

        return Fragment(*parts).render()

    def _room_header(self, session: VisitSession) -> tuple[Widget, Widget]:
        room = session.current_room_spec
        badge = Tag(f"Sala {room.number:02} &nbsp; / &nbsp; {room.era}", raw=True)
        title = Fragment(badge, Element("h1", room.game))
        return badge, title

    def _render_home(self, session: VisitSession) -> Widget:
        total = len(ROOMS)
        stamps = len(session.stamps)
        if stamps == 0:
            cta = "▶ Jogar"
            status_line = f"{total} salas jogáveis · 1804 — 2020"
        elif stamps < total:
            cta = f"▶ Continuar ({stamps}/{total})"
            status_line = f"{stamps} de {total} selos no passaporte · 1804 — 2020"
        else:
            cta = f"▶ Revisitar ({total}/{total})"
            status_line = f"Passaporte completo · {total}/{total} selos ✓"

        return Element(
            "section",
            Element(
                "div",
                Element(
                    "img",
                    attrs={
                        "class": "title-scene",
                        "src": "/assets/web/images/galeria.webp",
                        "alt": "Galeria com tear, painéis de válvulas, micro de mesa e urna eletrônica.",
                    },
                    void=True,
                ),
                Element(
                    "div",
                    Tag("Museu Digital · História da computação"),
                    Raw("<h1>Museu Bit a Bit<span>.</span></h1>"),
                    Element("p", "Do tear de cartões aos robôs autônomos.", attrs={"class": "title-tagline"}),
                    Element(
                        "div",
                        ActionButton("map", cta, css_class="primary startbtn"),
                        attrs={"class": "title-cta"},
                    ),
                    Element("span", status_line, attrs={"class": "title-meta"}),
                    attrs={"class": "title-overlay"},
                ),
                attrs={"class": "title-poster"},
            ),
            attrs={"class": "title-screen"},
        )

    def _render_guide(self, session: VisitSession) -> Widget:
        badge, _ = self._room_header(session)
        heading, importance, brazil = HISTORY[session.room - 1]
        back_label = "Voltar à bancada" if session.guide_from == "game" else "Voltar à sala"
        return Fragment(
            badge,
            DialogBox(
                "guia",
                Element("h2", heading),
                Element("p", importance),
                Element("h3", "No Brasil"),
                Element("p", brazil),
            ),
            ActionButton("resume", back_label),
        )

    def _render_map(self, session: VisitSession) -> Widget:
        star_svg = (
            '<svg class="map-banner-ico" viewBox="0 0 16 16" width="18" height="18" '
            'shape-rendering="crispEdges" aria-hidden="true">'
            '<rect x="7" y="1" width="2" height="14" fill="currentColor"/>'
            '<rect x="1" y="7" width="14" height="2" fill="currentColor"/>'
            '<rect x="5" y="5" width="6" height="6" fill="currentColor"/>'
            '<rect x="7" y="7" width="2" height="2" fill="#192744"/>'
            "</svg>"
        )
        banner = Element(
            "div",
            Element(
                "div",
                Element("span", "Mapa das fases · 1804 — 2020", attrs={"class": "map-banner-kicker"}),
                Element(
                    "div",
                    Raw(star_svg),
                    Element("h1", "Corredor das invenções"),
                    Raw(star_svg),
                    attrs={"class": "map-banner-row"},
                ),
                attrs={"class": "map-banner"},
            ),
            attrs={"class": "map-banner-wrap"},
        )
        return Fragment(banner, CorridorWidget(session))

    def _render_settings(self, session: VisitSession) -> Widget:
        toggles = (
            ("large", "Texto ampliado", session.large),
            ("contrast", "Alto contraste", session.contrast),
            ("quiet", "Reduzir animações", session.quiet),
        )
        toggle_buttons = [
            ActionButton(
                key,
                f"{label} · {'ligado' if enabled else 'desligado'}",
                content=f"{'✓ ' if enabled else ''}{label} · {'ligado' if enabled else 'desligado'}",
                css_class="toggle-btn toggle-on" if enabled else "toggle-btn",
                extra_attrs={"aria-pressed": "true" if enabled else "false"},
            )
            for key, label, enabled in toggles
        ]
        return Fragment(
            Tag("Preferências da visita"),
            Element("h1", "Configurações"),
            Element(
                "p",
                "Use as setas para escolher e espaço para interagir. "
                "Por toque, você também pode escolher diretamente.",
            ),
            Element(
                "fieldset",
                Element("legend", "Acessibilidade"),
                Element("div", *toggle_buttons, attrs={"class": "choices"}),
                attrs={"class": "accessbox"},
            ),
            Element(
                "div",
                ActionButton("return", "Voltar"),
                ActionButton("reset", "Reiniciar toda a visita"),
                attrs={"class": "settingsactions"},
            ),
        )

    def _render_complete(self, session: VisitSession) -> Widget:
        stamps_html = "".join(
            '<article class="passport-stamp">'
            f'<div class="stamp-head"><span>Sala {item.number:02}</span><b>{escape(item.era)}</b></div>'
            f'<div class="stamp-art"><img src="{illustration_url(item.number)}" alt=""></div>'
            f"<h3>{escape(item.game)}</h3>"
            f"<p>{escape(item.title)}</p>"
            '<span class="stamp-seal">✓ Selo carimbado</span>'
            "</article>"
            for item in ROOMS
        )
        journey = "".join(f"<li>{step}</li>" for step in MILESTONES)
        return Fragment(
            Raw(
                '<section class="celebrate-hero">'
                "<h1>Passaporte Completo<span>!</span></h1>"
                '<div class="celebrate-banner">'
                + DialogBox(
                    "guia",
                    Element("h2", "Parabéns pela jornada!"),
                    Element(
                        "p",
                        "Você percorreu mais de dois séculos da história do hardware, "
                        "do tear de cartões de 1804 aos robôs autônomos de 2020, e carimbou "
                        "todas as dez salas do Museu Bit a Bit.",
                    ),
                    Raw(f'<ol class="journey-strip" aria-label="Evolução do hardware percorrida">{journey}</ol>'),
                    css_class="dialog celebrate-dialog",
                ).render()
                + '<figure class="selfie-card">'
                '<img class="pixel" src="/assets/web/images/selfie.png" '
                'alt="Selfie do visitante com a guia do Museu Bit a Bit.">'
                "</figure></div></section>"
                '<section class="certificate-sheet" aria-label="Certificado de visita">'
                '<div class="cert-header">'
                '<div class="cert-header-text">'
                '<span class="cert-kicker">▦ Museu Bit a Bit · Museu Digital</span>'
                "<h2>Certificado de Visita</h2>"
                "<p>Certificamos que</p>"
                '<strong id="cert-name-display" class="cert-recipient">Visitante do Museu</strong>'
                "<p>concluiu as dez oficinas interativas da exposição "
                "<strong>História da Computação (1804–2020)</strong>, "
                "carimbando todos os selos do passaporte.</p>"
                "</div>"
                '<figure class="cert-selfie">'
                '<img class="pixel" src="/assets/web/images/selfie.png" '
                'alt="Selfie do visitante com a guia do Museu Bit a Bit.">'
                "</figure></div>"
                '<div class="passport-full" aria-label="Passaporte completo">'
                "<h2>Seu Passaporte do Museu</h2>"
                f'<div class="passport-grid">{stamps_html}</div>'
                "</div>"
                '<div class="cert-footer">'
                '<span id="cert-date"></span>'
                "<span>Museu Bit a Bit · História da Computação</span>"
                "</div></section>"
                '<div class="cert-controls">'
                '<label for="visitor-name">Nome no certificado (opcional)</label>'
                '<input id="visitor-name" class="cert-input" type="text" maxlength="60" '
                'placeholder="Digite seu nome para imprimir ou salvar em PDF">'
                "</div>"
            ),
            Element(
                "div",
                ActionButton("map", "Voltar ao corredor", css_class="primary"),
                Raw('<button type="button" data-print="true" class="printbtn">Imprimir / Salvar certificado</button>'),
                ActionButton("reset", "Reiniciar visita"),
                attrs={"class": "actionrow celebrate-actions"},
            ),
        )

    def _render_reset(self, session: VisitSession) -> Widget:
        return Fragment(
            Element("h1", "Reiniciar a visita?"),
            Element(
                "p",
                "Você perderá os selos, o progresso das dez salas e as preferências deste navegador.",
            ),
            Element(
                "div",
                ActionButton("cancel", "Manter minha visita", css_class="primary"),
                ActionButton("erase", "Apagar e recomeçar", css_class="danger"),
                attrs={"class": "actionrow"},
            ),
        )

    def _render_intro(self, session: VisitSession) -> Widget:
        room = session.current_room_spec
        _, title = self._room_header(session)
        start_label = "Ver resultado" if room.number in session.finished else "Jogar →"
        actions: list[Widget] = [ActionButton("start", start_label, css_class="primary")]
        if room.number in session.stamps:
            actions.append(ActionButton("replay", "Jogar de novo", css_class="secondary"))
        return Fragment(
            RoomStepper("intro"),
            Element(
                "div",
                RoomArtwork(room.number),
                Element("div", title, Element("p", room.mission)),
                attrs={"class": "intro"},
            ),
            Element("div", *actions, attrs={"class": "actionrow intro-actions"}),
        )

    def _render_game(self, session: VisitSession) -> Widget:
        room = session.current_room_spec
        _, title = self._room_header(session)
        exhibit = session.current_exhibit
        state = exhibit.normalize_state(session.room_state())
        renderer = self._boards.for_kind(exhibit.kind)
        stage_html = renderer.render_stage(state, exhibit)
        readout = f'<p class="readout">{escape(exhibit.guide_text(state))}</p>' if not session.hint else ""
        return Fragment(
            RoomStepper("game"),
            title,
            Element("p", escape(room.mission), attrs={"class": "game-mission"}),
            Raw(f'<div class="work"><div class="lcd room{exhibit.kind}">{stage_html}</div>{readout}</div>'),
        )

    def _render_result(self, session: VisitSession) -> Widget:
        _, title = self._room_header(session)
        exhibit = session.current_exhibit
        state = session.room_state()
        renderer = self._boards.for_kind(exhibit.kind)
        result_html = renderer.render_result(state, exhibit)
        return Fragment(
            RoomStepper("result"),
            title,
            Raw(f'<div class="work">{result_html}</div>'),
            ActionButton("learn", "Concluir", css_class="primary"),
        )

    def _render_learn(self, session: VisitSession) -> Widget:
        room = session.current_room_spec
        badge, _ = self._room_header(session)
        heading, importance, brazil = HISTORY[room.number - 1]
        timeline = "".join(f"<dt>{year}</dt><dd>{event}</dd>" for year, event in room.events)
        return Fragment(
            RoomStepper("learn"),
            badge,
            Element("h1", room.title),
            Raw(
                '<div class="story"><section>'
                f"<h2>{heading}</h2><p>{importance}</p>"
                f"<h2>No Brasil</h2><p>{brazil}</p><dl>{timeline}</dl></section>"
                + PhotoFigure(room.photo, room.caption, room.number).render()
                + "</div>"
            ),
            ActionButton(
                "stamp",
                "Carimbar selo",
                css_class="primary stamp-btn",
                extra_attrs={
                    "data-stamp-room": str(room.number),
                    "data-stamp-era": room.era,
                    "data-stamp-game": room.game,
                    "data-stamp-art": illustration_url(room.number),
                    "data-stamp-already": "1" if room.number in session.stamps else "0",
                    "data-stamp-next-total": str(len(set(session.stamps) | {room.number})),
                    "data-stamp-total": str(len(ROOMS)),
                },
            ),
        )


def render_visit(session: VisitSession, view: MuseumView | None = None) -> str:
    """Atalho funcional para renderizar uma VisitSession."""
    return (view or MuseumView()).render(session)
