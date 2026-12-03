"""Vistas semânticas da exposição. Os botões funcionam também como alvos de varredura."""

from hashlib import md5
from html import escape
from urllib.parse import quote

from .exhibits import CHECKS, HISTORY, PARTS, ROOMS, choices, illustration, room_kind
from . import brazilian
from .model import Eniac, PANEL_NAMES, PATTERN, TABLE
from .pocket import field, room_map, sprite


def button(command, label, content=None, css_class=""):
    return (
        f'<button data-act="{command}" aria-label="{escape(label, quote=True)}" '
        f'class="{css_class}">{content or escape(label)}</button>'
    )


def art(room_number):
    return f'<img class="pixel" src="{illustration(room_number)}" alt="">'


def tag(text):
    return f'<span class="tag">{text}</span>'


def photo(file_name, caption, room_number):
    if not file_name:
        return (
            f'<figure class="photo">{art(room_number)}'
            f"<figcaption>{caption}</figcaption></figure>"
        )

    file_name = file_name.replace(" ", "_")
    digest = md5(file_name.encode()).hexdigest()
    path = quote(file_name)
    src = (
        "https://upload.wikimedia.org/wikipedia/commons/thumb/"
        f"{digest[0]}/{digest[:2]}/{path}/330px-{path}"
    )

    if file_name in ("Jacquard.loom.cards.jpg", "Two_women_operating_ENIAC.gif"):
        src = (
            "https://upload.wikimedia.org/wikipedia/commons/"
            f"{digest[0]}/{digest[:2]}/{path}"
        )

    return (
        f'<figure class="photo"><img src="{src}" '
        f'data-fallback="{illustration(room_number)}" alt="{caption}">'
        f"<figcaption>{caption}</figcaption></figure>"
    )


def board(room_number, state, done):
    def pick(index, label, content=None, css_class=""):
        return button(f"pick/{index}", label, content, css_class)

    if room_number in (8, 9):
        return brazilian.board(room_number, state, done)

    if room_number == 1:

        def grid(is_model):
            cells = []
            rows = PATTERN if is_model else state["cells"]

            for row_index, row in enumerate(rows):
                for column_index, value in enumerate(row):
                    symbol = "●" if value else "·"
                    css_class = "hole" if value else "blank"
                    label = (
                        f"Linha {row_index + 1}, coluna {column_index + 1}: "
                        + ("furada" if value else "fechada")
                    )

                    if is_model or done:
                        cells.append(
                            f'<span class="{css_class}" aria-label="{label}">'
                            f"{symbol}</span>"
                        )
                    else:
                        choice_index = row_index * 6 + column_index
                        cells.append(pick(choice_index, label, symbol, css_class))

            return '<div class="grid6">' + "".join(cells) + "</div>"

        woven_rows = sum(
            tuple(row) == target
            for row, target in zip(state["cells"], PATTERN)
        )

        return (
            f"<b>{woven_rows} / 5 linhas tecidas</b>"
            '<div class="looms"><section><h3>Modelo</h3>'
            f"{grid(True)}</section><section><h3>Seu cartão</h3>"
            f"{grid(False)}</section></div>"
            "<p>● furo aberto &nbsp; · posição fechada</p>"
        )

    if room_number == 2:
        eniac = Eniac.restore(state)

        if done:
            rows = "".join(
                f"<tr><td>{input_value}</td><td>{result}</td></tr>"
                for input_value, result in TABLE
            )
            return (
                "<h3>Saída da impressora</h3>"
                "<table><tr><th>Entrada</th><th>Resultado</th></tr>"
                f"{rows}</table>"
            )

        panels = []
        for index, name in enumerate(PANEL_NAMES):
            content = (
                '<img src="/assets/sprites/eniac_panel.png" alt="">'
                f"<strong>{index + 1} · {name.title()}</strong>"
            )

            if index == 0:
                content += (
                    f'<small>Válvula {"acesa" if eniac.step else "apagada"}</small>'
                )
            if index == 1:
                content += f"<small>Chave em {eniac.knob}</small>"
            if index == 2 and eniac.step >= 3:
                content += "<small>Cabo A saiu</small>"
            if index == 3 and eniac.step >= 4:
                content += "<small>Cabo A ligado</small>"
            if index == 4 and eniac.step >= 6:
                content += "<small>Cabo B ligado</small>"
            if index == eniac.task[0]:
                content += "<small>Próximo passo</small>"
            if index == eniac.station:
                content += "<small>Você está aqui</small>"

            css_class = "panel target" if index == eniac.task[0] else "panel"
            panels.append(pick(index, name, content, css_class))

        return (
            tag(f"Etapa {eniac.step + 1} de 7 · Chave em {eniac.knob}")
            + f"<h3>{eniac.task[1]}</h3><p>Betty · {eniac.task[2]}</p>"
            + '<div class="panels">'
            + "".join(panels)
            + "</div>"
        )

    if room_number == 3:
        module_count = sum(state["modules"])
        size = 1 if state["chip"] else 12 - 2 * module_count
        energy = 1 if state["chip"] else 16 - 3 * module_count

        def meter(label, value, total):
            return (
                f"<label>{label} · {value}/{total}"
                f'<meter value="{value}" max="{total}">{value}</meter></label>'
            )

        def rack(modules, chip=False):
            if chip:
                pieces = '<span class="ic">CI</span>'
            else:
                pieces = "".join(
                    '<span class="transistor" title="Transistor"></span>'
                    if transistor
                    else '<img src="/assets/sprites/tube_on.png" alt="Válvula">'
                    for transistor in modules
                )

            return f'<div class="rack">{pieces}</div>'

        initial = (
            rack([0] * 4)
            + meter("Espaço", 12, 12)
            + meter("Energia", 16, 16)
        )
        current = (
            rack(state["modules"], state["chip"])
            + meter("Espaço", size, 12)
            + meter("Energia", energy, 16)
        )
        display = (
            '<div class="compare"><section><h3>Antes · 4 válvulas</h3>'
            f"{initial}</section><section>"
            f'<h3>Agora · {"1 chip" if state["chip"] else str(module_count) + " transistores"}</h3>'
            f"{current}</section></div>"
            "<p>Escala ilustrativa de tamanho e consumo.</p>"
        )
    elif room_number == 4:
        lines = "".join(
            f'<li>{"✓" if index in state["parts"] else "○"} {part}</li>'
            for index, part in enumerate(PARTS)
        )
        screen = (
            "BEM-VINDO AO MICRO!" if state["on"] else "AGUARDANDO ENERGIA"
        )
        display = (
            f'<div class="computer"><samp>{screen}</samp></div>'
            f'<ul class="inventory">{lines}</ul>'
        )

        if not done:
            heading = (
                "Chave de energia"
                if len(state["parts"]) == 4
                else (
                    "Escolha o encaixe"
                    if state["hand"] is not None
                    else "Prateleira de peças"
                )
            )
            display += f"<h3>{heading}</h3>"
    elif room_number == 6:
        display = (
            '<section class="shipment"><h3>Arquivo entregue</h3>'
            "<p>PC de origem → Roteador → Servidor → PC de destino</p></section>"
        )
    elif room_number == 7:
        logs = "".join(
            f"<li>{check[3]}</li>" for check in CHECKS[: state["tested"]]
        )
        display = (
            '<section class="shipment"><h3>Laudo do smartphone</h3>'
            f"<ul>{logs}</ul></section>"
        )
    else:
        blank = (
            "<br>Branco · 1 registro"
            if "branco" in state["votes"]
            else ""
        )
        display = (
            '<div class="ballotscreen"><h3>Boletim do ensaio</h3>'
            f"<p>Tear · 1 registro<br>Chip · 1 registro{blank}</p>"
            f'<b>Total conferido: {len(state["votes"])}</b></div>'
        )

    if done:
        return display

    buttons = []
    for index, name in enumerate(choices(room_number, state)):
        if room_number == 3 and not all(state["modules"]):
            component = "transistor" if state["modules"][index] else "válvula"
            name += " · " + component
        buttons.append(pick(index, name))

    return display + '<div class="choices">' + "".join(buttons) + "</div>"


def render(visit):
    page = visit["page"]
    room_number = visit["room"]
    room = ROOMS[room_number - 1]
    stamp_count = len(visit["stamps"])
    badge = tag(f"Sala {room_number:02} &nbsp; / &nbsp; {room.era}")
    title = f"{badge}<h1>{room.game}</h1>"

    if page == "home":
        body = (
            '<div class="hero"><div>'
            + tag("Exposição permanente · História da computação")
            + "<h1>Museu<br>Bit a Bit<span>.</span></h1>"
            "<p>Do tear de cartões ao smartphone, descubra o que muda "
            "quando o hardware muda.</p>"
            + button("map", "Entrar no museu →", css_class="primary")
            + '</div><div class="heroart">'
            '<img class="title-scene" src="/assets/web/galeria.webp" '
            'alt="Galeria com tear, painéis de válvulas, micro de mesa e urna eletrônica.">'
            "</div></div>"
        )
    elif page == "guide":
        heading, importance, brazil = HISTORY[room_number - 1]
        body = (
            badge
            + f'<div class="dialog">{sprite("guia")}<section><h2>{heading}</h2>'
            f"<p>{importance}</p><h3>No Brasil</h3><p>{brazil}</p></section></div>"
            + button(
                "resume",
                "Voltar à bancada"
                if visit["guide_from"] == "game"
                else "Voltar à sala",
            )
        )
    elif page == "map":
        body = (
            tag(f"Visita · {stamp_count}/{len(ROOMS)} selos")
            + "<h1>Corredor das invenções</h1>"
            + room_map(visit)
        )
    elif page == "settings":
        body = (
            tag("Preferências da visita")
            + "<h1>Configurações</h1>"
            "<p>Use as setas para escolher e espaço para interagir. "
            "Por toque, você também pode escolher diretamente.</p>"
            '<fieldset class="accessbox"><legend>Acessibilidade</legend>'
            '<div class="choices">'
        )

        for key, label in [
            ("large", "Texto ampliado"),
            ("contrast", "Alto contraste"),
            ("quiet", "Reduzir animações"),
        ]:
            suffix = " · ligado" if visit[key] else " · desligado"
            body += button(key, label + suffix)

        body += (
            "</div></fieldset>"
            '<div class="settingsactions">'
            + button("return", "Voltar")
            + button("reset", "Reiniciar toda a visita")
            + "</div>"
        )
    elif page == "reset":
        body = (
            "<h1>Reiniciar a visita?</h1>"
            "<p>Você perderá os selos, o progresso das nove salas e "
            "as preferências deste navegador.</p>"
            + "<div style='margin-bottom: 20px; display: flex; gap: 2rem;'>"
            + button("cancel", "Manter minha visita")
            + button("erase", "Apagar e recomeçar")
            + "</div>"
        )
    elif page == "intro":
        body = (
            f'<div class="intro">{art(room_number)}<div>{title}'
            f"<p>{room.mission}</p></div></div>"
        )
        body += button(
            "start",
            "Ver resultado" if room_number in visit["finished"] else "Jogar →",
            css_class="primary",
        )

        if room_number in visit["stamps"]:
            body += button("replay", "Jogar de novo")
    elif page in ("result", "game"):
        done = page == "result"
        state = visit["states"][room_number - 1]
        kind = room_kind(room_number)
        stage = board(kind, state, True) if done else field(kind, state)
        body = title + f"<p>{room.mission}</p><div class=\"work\">{stage}</div>"

        if done:
            body += button("learn", "Concluir", css_class="primary")
    else:
        heading, importance, brazil = HISTORY[room_number - 1]
        timeline = "".join(
            f"<dt>{year}</dt><dd>{event}</dd>" for year, event in room.events
        )
        body = (
            badge
            + f"<h1>{room.title}</h1>"
            '<div class="story"><section>'
            f"<h2>{heading}</h2><p>{importance}</p>"
            f"<h2>No Brasil</h2><p>{brazil}</p><dl>{timeline}</dl></section>"
            + photo(room.photo, room.caption, room_number)
            + "</div>"
            + button("stamp", "Carimbar selo", css_class="primary")
        )

    if visit["hint"]:
        mistake = page == "game" and visit.get("mistake")
        style = "hint mistake" if mistake else "hint"
        prefix = "<strong>Tente de novo.</strong> " if mistake else ""
        body += (
            f'<p class="{style}" role="status">{prefix}'
            f'{escape(visit["hint"])}</p>'
        )

    if page in ("intro", "game"):
        body += "<div style='margin-bottom: 20px; display: flex; gap: 2rem;'>"
        body += button(
            "talk",
            "Conversar com a guia",
            sprite("guia") + "Conversar com a guia",
            "guidebtn",
        )
        body += "</div>"

    if page in ("intro", "game", "result", "learn"):
        body += '<nav>' + button("map", "Voltar ao corredor") + "</nav>"

    return body
