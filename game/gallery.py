"""Vistas semânticas da exposição. Os botões funcionam também como alvos de varredura."""

from hashlib import md5
from html import escape
from urllib.parse import quote

from .exhibits import CHECKS, HISTORY, PARTS, ROOMS, illustration, room_kind
from . import brazilian, robot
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
    if room_number == 10:
        return robot.board(state, True)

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
        )

    if room_number == 2:
        rows = "".join(
            f"<tr><td>{input_value}</td>"
            f'<td class="eniac-formula">2 × {input_value} + 1</td>'
            f'<td><span class="eniac-out-val">{result}</span></td></tr>'
            for input_value, result in TABLE
        )
        return (
            '<section class="eniac-report">'
            '<div class="eniac-report-head">'
            '<div class="eniac-report-title"><i class="eniac-r-led" aria-hidden="true"></i>'
            '<b>ENIAC · SAÍDA DA IMPRESSORA</b></div>'
            '<div class="eniac-report-tags">'
            "<span>✓ Válvula</span><span>✓ Chave 3</span><span>✓ Cabos A + B</span>"
            "</div></div>"
            '<div class="eniac-printer-feed">'
            '<div class="eniac-feed-slot" aria-hidden="true"></div>'
            '<div class="eniac-sheet">'
            '<div class="eniac-sheet-meta">TABELA DE CÁLCULO · REGRA: 2 × ENTRADA + 1</div>'
            "<table><thead><tr><th>Entrada</th><th>Cálculo</th><th>Saída</th></tr></thead>"
            f"<tbody>{rows}</tbody></table>"
            '<div class="eniac-sheet-foot">FIM DA IMPRESSÃO · 4 LINHAS PROCESSADAS</div>'
            "</div></div></section>"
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
        )

    if room_number == 4:
        icons = ("chip", "ram", "teclado", "monitor")
        cards = "".join(
            f'<li class="micro-res-card{" ok" if index in state["parts"] else ""}">'
            f'{sprite(icons[index])}<div><b>{part}</b>'
            f'<small>{"✓ Conectado" if index in state["parts"] else "Pendente"}</small></div></li>'
            for index, part in enumerate(PARTS)
        )
        boot_lines = (
            "MICRO BIT-77 · PRONTO\n"
            "CPU ........ OK\n"
            "MEMÓRIA .... OK\n"
            "TECLADO .... OK\n"
            "\n"
            "&gt; BEM-VINDO AO MICRO!"
            if state["on"]
            else "AGUARDANDO ENERGIA..."
        )
        led_cls = " on" if state["on"] else ""
        return (
            '<section class="micro-result">'
            '<div class="micro-rig">'
            '<div class="micro-monitor">'
            '<div class="micro-bezel">'
            f'<div class="micro-crt"><pre>{boot_lines}<span class="micro-cursor" aria-hidden="true">_</span></pre></div>'
            "</div>"
            f'<div class="micro-chin"><span class="micro-brand">BIT-77</span>'
            f'<i class="micro-led{led_cls}" aria-hidden="true"></i></div>'
            "</div>"
            '<div class="micro-desk">'
            '<span class="micro-vents" aria-hidden="true"></span>'
            '<span class="micro-floppy" aria-hidden="true"><i></i></span>'
            "</div></div>"
            f'<ul class="micro-res-list">{cards}</ul>'
            "</section>"
        )

    if room_number == 6:
        nodes = (
            ("pc", "PC origem", "Enviou"),
            ("router", "Roteador", "Encaminhou"),
            ("server", "Servidor", "Armazenou"),
            ("pc", "PC destino", "Recebeu ✓"),
        )
        route_items = []
        for idx, (icon, name, status) in enumerate(nodes):
            if idx > 0:
                route_items.append('<span class="net-link" aria-hidden="true"><i></i></span>')
            final_cls = " final" if idx == len(nodes) - 1 else ""
            route_items.append(
                f'<div class="net-node{final_cls}">'
                f'<img src="/assets/web/net-{icon}.svg" alt="">'
                f'<b>{name}</b><small>{status}</small></div>'
            )
        return (
            '<section class="net-result">'
            '<div class="net-res-head">'
            '<div class="net-res-title"><i class="net-res-led" aria-hidden="true"></i>'
            '<b>ARQUIVO ENTREGUE PELA REDE</b></div>'
            '<span class="net-res-badge">✓ Conexão ativa</span></div>'
            f'<div class="net-route" aria-label="Percurso: PC origem, Roteador, Servidor, PC destino">{"".join(route_items)}</div>'
            '<div class="net-receipt">'
            '<div><small>Arquivo</small><b>museu_1990.txt</b></div>'
            '<div><small>Saltos</small><b>3 enlaces</b></div>'
            '<div><small>Status</small><b>Entrega OK ✓</b></div>'
            "</div></section>"
        )

    if room_number == 7:
        titles = ("Bateria", "Câmera", "Acelerômetro", "Memória flash")
        cards = "".join(
            f'<li class="phone-res-item">'
            f'<div class="phone-res-top"><b>{titles[idx]}</b><span>✓ OK</span></div>'
            f"<small>{check[3]}</small></li>"
            for idx, check in enumerate(CHECKS[: state["tested"]])
        )
        return (
            '<section class="phone-result">'
            '<div class="phone-mockup">'
            '<div class="phone-topbar"><span>MUSEU</span><span>90° · 100%</span></div>'
            '<div class="phone-screen-body">'
            '<div class="phone-photo-frame">'
            '<img src="/assets/web/galeria.webp" alt="Foto salva da galeria do museu">'
            '<span class="phone-photo-tag">foto_museu.jpg · Salva ✓</span>'
            "</div></div>"
            '<div class="phone-home-btn" aria-hidden="true"></div>'
            "</div>"
            '<div class="phone-res-panel">'
            '<div class="phone-res-head"><b>SMARTPHONE · 2007</b><span>4/4 testes OK</span></div>'
            f'<ul class="phone-res-list">{cards}</ul>'
            "</div></section>"
        )

    has_blank = "branco" in state["votes"]
    blank_row = (
        '<li class="urn-res-row blank">'
        '<span class="urn-blank-ico" aria-hidden="true">—</span>'
        '<div class="urn-res-info"><b>Voto em branco</b><small>Registro sem candidato</small></div>'
        '<strong class="urn-res-count">1 voto</strong></li>'
        if has_blank
        else ""
    )
    return (
        '<section class="urn-result">'
        '<div class="urn-res-head">'
        '<div class="urn-res-title"><i class="urn-res-led" aria-hidden="true"></i>'
        '<b>URNA DO MUSEU · 1996</b></div>'
        '<span class="urn-res-badge">✓ Boletim conferido</span></div>'
        '<div class="urn-printer-slot" aria-hidden="true"></div>'
        '<div class="urn-receipt">'
        '<div class="urn-rec-top"><b>BOLETIM DE URNA · ENSAIO</b><span>SEÇÃO 08 · MUSEU BIT A BIT</span></div>'
        '<ul class="urn-res-rows">'
        '<li class="urn-res-row">'
        '<img class="portrait" src="/assets/web/rosto-99.svg" alt="">'
        '<div class="urn-res-info"><b>99 · Tear</b><small>Cartão perfurado</small></div>'
        '<strong class="urn-res-count">1 voto</strong></li>'
        '<li class="urn-res-row">'
        '<img class="portrait" src="/assets/web/rosto-98.svg" alt="">'
        '<div class="urn-res-info"><b>98 · Chip</b><small>Circuito integrado</small></div>'
        '<strong class="urn-res-count">1 voto</strong></li>'
        f"{blank_row}"
        "</ul>"
        '<div class="urn-rec-total">'
        f'<span>Total apurado</span><strong>{len(state["votes"])} votos</strong></div>'
        '<div class="urn-rec-seal">✓ MEMÓRIA CONFERIDA COM SUCESSO</div>'
        "</div></section>"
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
            cta = "▶ Jogar"
            status_line = f"{total} salas jogáveis · 1804 — 2020"
        elif stamp_count < total:
            cta = f"▶ Continuar ({stamp_count}/{total})"
            status_line = f"{stamp_count} de {total} selos no passaporte · 1804 — 2020"
        else:
            cta = f"▶ Revisitar ({total}/{total})"
            status_line = f"Passaporte completo · {total}/{total} selos ✓"

        body = (
            '<section class="title-screen">'
            '<div class="title-poster">'
            '<img class="title-scene" src="/assets/web/galeria.webp" '
            'alt="Galeria com tear, painéis de válvulas, micro de mesa e urna eletrônica.">'
            '<div class="title-overlay">'
            + tag("Museu Digital · História da computação")
            + "<h1>Museu Bit a Bit<span>.</span></h1>"
            '<p class="title-tagline">Do tear de cartões aos robôs autônomos.</p>'
            '<div class="title-cta">'
            + button("map", cta, css_class="primary startbtn")
            + "</div>"
            f'<span class="title-meta">{status_line}</span>'
            "</div>"
            "</div>"
            "</section>"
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
            '<div class="map-banner">'
            '<span class="map-banner-mark" aria-hidden="true">▪▪</span>'
            "<h1>Corredor das invenções</h1>"
            '<span class="map-banner-mark" aria-hidden="true">▪▪</span>'
            "</div>"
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
            "Robô autônomo",
        )
        journey = "".join(f"<li>{step}</li>" for step in milestones)
        body = (
            '<section class="celebrate-hero">'
            "<h1>Passaporte Completo<span>!</span></h1>"
            '<div class="celebrate-banner">'
            f'<div class="dialog celebrate-dialog">{sprite("guia")}<section>'
            "<h2>Parabéns pela jornada!</h2>"
            "<p>Você percorreu mais de dois séculos da história do hardware, "
            "do tear de cartões de 1804 aos robôs autônomos de 2020, e carimbou "
            "todas as dez salas do Museu Bit a Bit.</p>"
            f'<ol class="journey-strip" aria-label="Evolução do hardware percorrida">{journey}</ol>'
            "</section></div>"
            '<figure class="selfie-card">'
            '<img class="pixel" src="/assets/web/selfie.png" '
            'alt="Selfie do visitante com a guia do Museu Bit a Bit.">'
            "</figure>"
            "</div>"
            "</section>"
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
            '<img class="pixel" src="/assets/web/selfie.png" '
            'alt="Selfie do visitante com a guia do Museu Bit a Bit.">'
            "</figure>"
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
            "<p>Você perderá os selos, o progresso das dez salas e "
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
        intro_actions = button(
            "start",
            "Ver resultado" if room_number in visit["finished"] else "Jogar →",
            css_class="primary",
        )
        if room_number in visit["stamps"]:
            intro_actions += button("replay", "Jogar de novo", css_class="secondary")
        body += f'<div class="actionrow intro-actions">{intro_actions}</div>'
    elif page in ("result", "game"):
        done = page == "result"
        state = visit["states"][room_number - 1]
        kind = room_kind(room_number)
        if done:
            stage = result_board(kind, state)
            body = title + f'<div class="work">{stage}</div>' + button("learn", "Concluir", css_class="primary")
        else:
            stage = field(kind, state, show_guide=not visit["hint"])
            body = title + f'<div class="work">{stage}</div>'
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

    if visit["hint"] and page in ("game", "map", "home"):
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
