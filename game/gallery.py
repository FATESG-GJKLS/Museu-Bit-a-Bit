"""Vistas semânticas da exposição. Os botões funcionam também como alvos de varredura."""

from hashlib import md5
from html import escape
from urllib.parse import quote

from .exhibits import CHECKS, HISTORY, PARTS, ROOMS, illustration, room_kind
from . import brazilian
from .model import PATTERN, TABLE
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

    if file_name.startswith(("http://", "https://", "/assets/")):
        src = file_name
    else:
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


def result_board(room_number, state):
    if room_number in (8, 9):
        return brazilian.board(room_number, state, True)

    if room_number == 1:

        def grid(rows):
            cells = []
            for row_index, row in enumerate(rows):
                for column_index, value in enumerate(row):
                    symbol = "●" if value else "·"
                    css_class = "hole" if value else "blank"
                    label = (
                        f"Linha {row_index + 1}, coluna {column_index + 1}: "
                        + ("furada" if value else "fechada")
                    )
                    cells.append(
                        f'<span class="{css_class}" aria-label="{label}">'
                        f"{symbol}</span>"
                    )
            return '<div class="grid6">' + "".join(cells) + "</div>"

        woven_rows = sum(
            tuple(row) == target
            for row, target in zip(state["cells"], PATTERN)
        )

        return (
            f"<b>{woven_rows} / 5 linhas tecidas</b>"
            '<div class="looms"><section><h3>Modelo</h3>'
            f"{grid(PATTERN)}</section><section><h3>Seu cartão</h3>"
            f'{grid(state["cells"])}</section></div>'
            "<p>● furo aberto &nbsp; · posição fechada</p>"
        )

    if room_number == 2:
        rows = "".join(
            f"<tr><td>{input_value}</td><td>{result}</td></tr>"
            for input_value, result in TABLE
        )
        return (
            "<h3>Saída da impressora</h3>"
            "<table><tr><th>Entrada</th><th>Resultado</th></tr>"
            f"{rows}</table>"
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
        return (
            '<div class="compare"><section><h3>Antes · 4 válvulas</h3>'
            f"{initial}</section><section>"
            f'<h3>Agora · {"1 chip" if state["chip"] else str(module_count) + " transistores"}</h3>'
            f"{current}</section></div>"
            "<p>Escala ilustrativa de tamanho e consumo.</p>"
        )

    if room_number == 4:
        lines = "".join(
            f'<li>{"✓" if index in state["parts"] else "○"} {part}</li>'
            for index, part in enumerate(PARTS)
        )
        screen = (
            "BEM-VINDO AO MICRO!" if state["on"] else "AGUARDANDO ENERGIA"
        )
        return (
            f'<div class="computer"><samp>{screen}</samp></div>'
            f'<ul class="inventory">{lines}</ul>'
        )

    if room_number == 6:
        return (
            '<section class="shipment"><h3>Arquivo entregue</h3>'
            "<p>PC de origem → Roteador → Servidor → PC de destino</p></section>"
        )

    if room_number == 7:
        logs = "".join(
            f"<li>{check[3]}</li>" for check in CHECKS[: state["tested"]]
        )
        return (
            '<section class="shipment"><h3>Laudo do smartphone</h3>'
            f"<ul>{logs}</ul></section>"
        )

    blank = (
        "<br>Branco · 1 registro"
        if "branco" in state["votes"]
        else ""
    )
    return (
        '<div class="ballotscreen"><h3>Boletim do ensaio</h3>'
        f"<p>Tear · 1 registro<br>Chip · 1 registro{blank}</p>"
        f'<b>Total conferido: {len(state["votes"])}</b></div>'
    )


def render(visit):
    page = visit["page"]
    room_number = visit["room"]
    room = ROOMS[room_number - 1]
    stamp_count = len(visit["stamps"])
    badge = tag(f"Sala {room_number:02} &nbsp; / &nbsp; {room.era}")
    title = f"{badge}<h1>{room.game}</h1>"

    if page == "home":
        total = len(ROOMS)
        if stamp_count == 0:
            cta = "Entrar no museu →"
            progress_note = "Entrada gratuita · 9 salas interativas"
        elif stamp_count < total:
            cta = "Continuar visita →"
            progress_note = f"Visita em andamento · {stamp_count}/{total} selos"
        else:
            cta = "Revisitar o museu →"
            progress_note = f"Visita completa · {total}/{total} selos ✓"

        years = "".join(
            f'<li class="{"done" if i in visit["stamps"] else ""}">'
            f'<b>{escape(item.era)}</b><span>{escape(item.game)}</span></li>'
            for i, item in enumerate(ROOMS, 1)
        )
        body = (
            '<div class="hero"><div class="herocopy">'
            + tag("Museu Digital · História da computação")
            + "<h1>Museu<br>Bit a Bit<span>.</span></h1>"
            '<p class="herolead">Do tear de cartões ao smartphone, descubra na prática o que muda '
            "quando o hardware muda.</p>"
            '<div class="herocta">'
            + button("map", cta, css_class="primary")
            + f'<span class="herostatus">{progress_note}</span>'
            "</div>"
            '</div><figure class="heroart">'
            '<img class="title-scene" src="/assets/web/galeria.webp" '
            'alt="Galeria com tear, painéis de válvulas, micro de mesa e urna eletrônica.">'
            "<figcaption>Acervo interativo · 1804–2007</figcaption>"
            "</figure></div>"
            '<section class="herofeatures" aria-label="Destaques da visita">'
            '<article><strong>09 salas jogáveis</strong>'
            "<p>Opere o tear, ligue cabos no ENIAC, programe o Zezinho e o Patinho Feio, monte um micro e explore redes e sensores.</p></article>"
            '<article><strong>No seu ritmo</strong>'
            "<p>Sem cronômetro ou derrota: cada erro vira uma dica para descobrir como cada máquina funciona.</p></article>"
            '<article><strong>Passaporte vivo</strong>'
            "<p>A cada selo carimbado, a ficha histórica abre a próxima sala e o visual do museu evolui de era em era.</p></article>"
            "</section>"
            f'<ol class="herotimeline" aria-label="Linha do tempo das nove salas">{years}</ol>'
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
    elif page == "complete":
        total = len(ROOMS)
        stamps_html = "".join(
            f'<article class="passport-stamp">'
            f'<div class="stamp-head"><span>Sala {i:02}</span><b>{escape(item.era)}</b></div>'
            f'<div class="stamp-art"><img src="{illustration(i)}" alt=""></div>'
            f'<h3>{escape(item.game)}</h3>'
            f'<p>{escape(item.title)}</p>'
            f'<span class="stamp-seal">✓ Selo carimbado</span>'
            f"</article>"
            for i, item in enumerate(ROOMS, 1)
        )
        milestones = (
            "Cartão perfurado",
            "Válvula",
            "Transistor e chip",
            "Painel binário",
            "Memória de ferrite",
            "Micro pessoal",
            "Rede e roteadores",
            "Urna eletrônica",
            "Smartphone",
        )
        journey = "".join(f"<li>{step}</li>" for step in milestones)
        body = (
            '<section class="celebrate-hero">'
            + tag(f"Visita concluída · {total}/{total} selos conquistados")
            + "<h1>Passaporte Completo<span>!</span></h1>"
            f'<div class="dialog celebrate-dialog">{sprite("guia")}<section>'
            "<h2>Parabéns pela jornada!</h2>"
            "<p>Você percorreu mais de dois séculos da história do hardware, "
            "do tear de cartões de 1804 ao smartphone de 2007, e carimbou "
            "todas as nove salas do Museu Bit a Bit.</p>"
            f'<ol class="journey-strip" aria-label="Evolução do hardware percorrida">{journey}</ol>'
            "</section></div>"
            "</section>"
            '<section class="certificate-sheet" aria-label="Certificado de visita">'
            '<div class="cert-header">'
            '<span class="cert-kicker">▦ Museu Bit a Bit · Museu Digital</span>'
            "<h2>Certificado de Visita</h2>"
            "<p>Certificamos que</p>"
            '<strong id="cert-name-display" class="cert-recipient">Visitante do Museu</strong>'
            "<p>concluiu as nove oficinas interativas da exposição "
            "<strong>História da Computação (1804–2007)</strong>, "
            "carimbando todos os selos do passaporte.</p>"
            "</div>"
            '<div class="passport-full" aria-label="Passaporte completo">'
            "<h2>Seu Passaporte do Museu</h2>"
            f'<div class="passport-grid">{stamps_html}</div>'
            "</div>"
            '<div class="cert-footer">'
            '<span id="cert-date"></span>'
            "<span>Museu Bit a Bit · História da Computação</span>"
            "</div>"
            "</section>"
            '<div class="cert-controls">'
            '<label for="visitor-name">Nome no certificado (opcional)</label>'
            '<input id="visitor-name" class="cert-input" type="text" maxlength="60" '
            'placeholder="Digite seu nome para imprimir ou salvar em PDF">'
            "</div>"
            '<div class="actionrow celebrate-actions">'
            + button("map", "Voltar ao corredor", css_class="primary")
            + '<button type="button" data-print="true" class="printbtn">Imprimir / Salvar certificado</button>'
            + button("reset", "Reiniciar visita")
            + "</div>"
        )
    elif page == "reset":
        body = (
            "<h1>Reiniciar a visita?</h1>"
            "<p>Você perderá os selos, o progresso das nove salas e "
            "as preferências deste navegador.</p>"
            + '<div class="actionrow">'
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
        stage = result_board(kind, state) if done else field(kind, state)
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
        body += '<div class="actionrow">'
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
