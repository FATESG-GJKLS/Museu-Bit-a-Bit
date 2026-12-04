"""Cenários de sprites com controles HTML nativos para teclado, toque e leitores de tela."""
from html import escape
from .exhibits import (
    illustration,
    PARTS,
    SLOTS,
    SLOT_ORDER,
    BALLOTS,
    CHECKS,
    PHONE,
    TUBE_TEMPS,
    WAFER_BLOCKS,
    WAFER_ORDER,
    choices,
)
from .model import PATTERN, PANEL_NAMES, Eniac
from .visit import unlocked
from . import network, brazilian, robot

def sprite(key,alt=""):
    suffix = "?v=3" if key == "visitante" else ""
    return f'<img class="spr" src="/assets/pocket/{key}.png{suffix}" alt="{alt}" draggable="false">'

def target(cmd,icon,label,detail="",extra=""):
    return (f'<button class="station {extra}" data-act="{cmd}">{sprite(icon)}'
            f'<b>{escape(label)}</b><small>{escape(detail)}</small></button>')

CHECK_SVG = '<svg class="badge-ico check" viewBox="0 0 12 12" aria-hidden="true"><polyline points="2.2,6.4 4.9,9.1 9.8,3.2"/></svg>'
PLAY_SVG = '<svg class="badge-ico play" viewBox="0 0 12 12" aria-hidden="true"><polygon points="4,2.5 9.8,6 4,9.5"/></svg>'


def room_map(v):
    from .exhibits import ROOMS
    total = len(ROOMS)
    stamped = len(v["stamps"])
    next_room = next((i for i in range(1, total + 1) if i not in v["stamps"]), None)
    doors = []
    seals = []
    for number, room in enumerate(ROOMS, 1):
        earned = number in v["stamps"]
        is_open = unlocked(v, number)
        is_next = number == next_room
        badge_html = (
            f"{CHECK_SVG} Feita" if earned
            else f"{PLAY_SVG} Próxima" if is_next
            else "Aberta" if is_open
            else "Trancada"
        )
        state_cls = "earned" if earned else ("open nextroom" if is_next else ("open" if is_open else "locked"))
        aria_state = "Concluída" if earned else ("Próxima" if is_next else ("Aberta" if is_open else "Trancada"))
        aria = f"Sala {number:02}, {room.era}, {room.game}: {aria_state}"
        doors.append(
            f'<button class="station {state_cls}" data-act="room/{number-1}" aria-label="{escape(aria, quote=True)}">'
            f'<span class="door-year">{escape(room.era)}</span>'
            f'<span class="door-frame" aria-hidden="true"><img src="{illustration(number)}" alt="" draggable="false"></span>'
            f'{sprite("porta")}<b>{number:02} · {badge_html}</b><small>{escape(room.game)}</small></button>'
        )
        if earned:
            seals.append(
                f'<li class="badgeitem earned">'
                f'<img src="{illustration(number)}" alt="">'
                f'<span>{escape(room.game)}<small>{escape(room.era)} · ✓</small></span></li>'
            )
        else:
            seals.append(
                f'<li class="badgeitem empty" aria-label="Selo {number:02}: não conquistado">'
                f'<span class="badge-slot" aria-hidden="true">?</span>'
                f'<span>Selo {number:02}<small>A descobrir</small></span></li>'
            )
    if next_room is not None:
        upcoming = ROOMS[next_room - 1]
        summary = f'<span>Próxima parada: <strong>{next_room:02} · {escape(upcoming.game)} ({escape(upcoming.era)})</strong></span>'
        extra_btn = ""
    else:
        summary = f'<span><strong>Visita completa!</strong> Todos os {total} selos estão no seu passaporte.</span>'
        extra_btn = '<button class="corridor-complete-btn" data-act="complete">Ver passaporte completo</button>'
    pct = round(100 * stamped / total) if total else 0
    progress_html = (
        f'<div class="corridor-progress-wrap" role="progressbar" '
        f'aria-label="Progresso da visita" aria-valuenow="{stamped}" '
        f'aria-valuemin="0" aria-valuemax="{total}">'
        f'<span class="corridor-progress-label">{stamped}/{total} selos</span>'
        f'<span class="corridor-progress-track">'
        f'<i class="corridor-progress-fill" style="width:{pct}%"></i>'
        "</span></div>"
    )
    return (
        f'<div class="maplayout"><aside><h2>Passaporte</h2><ul class="seallist">{"".join(seals)}</ul></aside>'
        f'<section class="mapmain">'
        f'<div class="corridor-bar">{summary}<div class="corridor-bar-right">{progress_html}</div></div>'
        f'<div class="walkmap"><div class="corridor">{"".join(doors)}</div>'
        f'<div class="runner">{sprite("visitante")}</div></div>'
        '<div class="corridor-footer">'
        '<span class="corridor-legend">'
        '<i class="dot earned" aria-hidden="true">'
        '<svg viewBox="0 0 12 12"><polyline points="2.2,6.4 4.9,9.1 9.8,3.2"/></svg></i>Concluída '
        '<i class="dot next" aria-hidden="true">'
        '<svg viewBox="0 0 12 12"><polygon points="4,2.5 9.8,6 4,9.5"/></svg></i>Próxima '
        '<i class="dot locked" aria-hidden="true"></i>Trancada</span>'
        f'{extra_btn}'
        '</div></section></div>'
    )

def rail(buttons):
    return '<div class="stationrow">'+''.join(buttons)+'</div>'

def pipe_board(state):
    turns = state["turns"]
    connected = network.trace(turns)
    cells = []
    ends = ((50,0),(100,50),(50,100),(0,50))
    for cell in range(12):
        sides = network.ports(cell, turns)
        points = [ends[sides[0]], (50,50), ends[sides[-1]]] if len(sides)==2 else [(50,50), ends[sides[0]]]
        line = " ".join(f"{x},{y}" for x,y in points)
        drawing = (f'<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">'
                   f'<polyline class="sheath" points="{line}"/><polyline class="core" points="{line}"/></svg>')
        cls = "tile powered" if cell in connected else "tile"
        if cell in network.DEVICES:
            label = network.DEVICES[cell][0]
            icon = {0:"pc", 3:"router", 8:"server", 11:"pc"}[cell]
            cells.append(f'<div class="{cls} device">{drawing}<img src="/assets/web/net-{icon}.svg" alt=""><b>{label}</b></div>')
        else:
            i = network.CABLES.index(cell)
            row, col = divmod(cell, network.WIDTH)
            directions = " e ".join(network.DIRECTIONS[d] for d in sides)
            signal = "Com sinal" if cell in connected else "Sem sinal"
            label = f"{signal}. Girar cabo na linha {row+1}, coluna {col+1}. Pontas para {directions}."
            cells.append(f'<button class="{cls}" data-act="pick/{i}" aria-label="{label}">{drawing}<span aria-hidden="true">↻</span></button>')
    return ('<div class="pipegrid">' + "".join(cells) + '</div>'
            + f'<button class="testlink" data-act="pick/{len(turns)}">Testar conexão</button>')

def eniac_panel_face(index, m):
    if index == 0:
        powered = m.step >= 1
        state_cls = "on" if powered else "off"
        return (
            f'<span class="eniac-face eniac-power {state_cls}" aria-hidden="true">'
            '<span class="eniac-glow"></span>'
            '<img class="pixel eniac-tube-img" src="/assets/sprites/tube_on.png" alt="" draggable="false">'
            '<span class="eniac-socket-base"></span>'
            f'<span class="eniac-led {state_cls}"></span>'
            "</span>"
        )
    if index == 1:
        deg = (0, 90, 180, 270)[m.knob]
        ready_cls = " ready" if m.step >= 2 else ""
        marks = "".join(
            f'<i class="knob-mark m{i}{" active" if i == m.knob else ""}{" target" if i == 3 else ""}">{i}</i>'
            for i in range(4)
        )
        return (
            f'<span class="eniac-face eniac-knob{ready_cls}" aria-hidden="true">'
            f'<span class="knob-dial">{marks}'
            f'<span class="knob-wheel" style="transform:rotate({deg}deg)">'
            '<span class="knob-ptr"></span>'
            "</span></span></span>"
        )
    if index == 2:
        jack_cls = "held" if m.step == 3 else ("linked" if m.step >= 4 else "idle")
        pwr = " on" if m.step >= 1 else ""
        return (
            f'<span class="eniac-face eniac-input {jack_cls}" aria-hidden="true">'
            f'<span class="eniac-bars{pwr}"><i></i><i></i><i></i></span>'
            f'<span class="eniac-jack jack-a {jack_cls}">A</span>'
            "</span>"
        )
    if index == 3:
        a_cls = "linked" if m.step >= 4 else "idle"
        b_cls = "held" if m.step == 5 else ("linked" if m.step >= 6 else "idle")
        lamps_cls = " active" if m.step >= 4 else (" powered" if m.step >= 1 else "")
        return (
            f'<span class="eniac-face eniac-calc{lamps_cls}" aria-hidden="true">'
            '<span class="eniac-lamps"><i></i><i></i><i></i><i></i></span>'
            '<span class="eniac-jacks">'
            f'<span class="eniac-jack jack-a {a_cls}">A</span>'
            f'<span class="eniac-jack jack-b {b_cls}">B</span>'
            "</span></span>"
        )
    b_cls = "linked" if m.step >= 6 else "idle"
    ready = " ready" if m.step >= 6 else ""
    return (
        f'<span class="eniac-face eniac-output{ready}" aria-hidden="true">'
        '<span class="eniac-printer">'
        '<span class="eniac-slot"></span>'
        '<span class="eniac-paper">3·5·7·9</span>'
        "</span>"
        f'<span class="eniac-jack jack-b {b_cls}">B</span>'
        "</span>"
    )


def eniac_board(s):
    m = Eniac.restore(s)
    statuses = [
        "Acesa" if m.step else "Apagada",
        f"Chave {m.knob}",
        "Em mãos" if m.step == 3 else ("A ligado" if m.step >= 4 else "Cabo A"),
        "B em mãos" if m.step == 5 else ("A e B" if m.step >= 6 else ("A ligado" if m.step >= 4 else "Entrada A")),
        "Executar" if m.step == 6 else ("B ligado" if m.step >= 6 else "Entrada B"),
    ]
    panels = []
    for i, name in enumerate(PANEL_NAMES):
        cls = ["station", "eniac-panel"]
        if i == m.task[0]:
            cls.append("nextstop")
        if m.step >= 1:
            cls.append("is-powered")
        aria = f"Painel {i + 1} · {name.title()}: {statuses[i]}"
        panels.append(
            f'<button class="{" ".join(cls)}" data-act="pick/{i}" data-panel="{i}" '
            f'aria-label="{escape(aria, quote=True)}">'
            f'{eniac_panel_face(i, m)}<b>{escape(name.title())}</b>'
            f'<small>{escape(statuses[i])}</small></button>'
        )
    powered = "1" if m.step >= 1 else "0"
    view = (
        f'<div class="patchbay" data-step="{m.step}" data-knob="{m.knob}" data-powered="{powered}">'
        + rail(panels)
        + '<svg class="cables" aria-hidden="true"></svg>'
        + f'<div class="eniac-runner" aria-hidden="true">{sprite("visitante")}</div>'
        + "</div>"
    )
    guide = f"Etapa {m.step+1}/7 · {m.task[2]}"
    return view, guide


WAFER_ICONS = {
    "energia": (
        '<svg class="wafer-ico" viewBox="0 0 12 12" shape-rendering="crispEdges" aria-hidden="true">'
        '<rect x="6" y="1" width="2" height="4"/>'
        '<rect x="4" y="4" width="6" height="2"/>'
        '<rect x="4" y="6" width="2" height="5"/>'
        '<rect x="2" y="6" width="4" height="2"/>'
        "</svg>"
    ),
    "entrada": (
        '<svg class="wafer-ico" viewBox="0 0 12 12" shape-rendering="crispEdges" aria-hidden="true">'
        '<rect x="1" y="5" width="7" height="2"/>'
        '<rect x="6" y="3" width="2" height="6"/>'
        '<rect x="8" y="4" width="2" height="4"/>'
        '<rect x="10" y="5" width="1" height="2"/>'
        "</svg>"
    ),
    "chave": (
        '<svg class="wafer-ico" viewBox="0 0 12 12" shape-rendering="crispEdges" aria-hidden="true">'
        '<rect x="2" y="2" width="2" height="8"/>'
        '<rect x="4" y="5" width="3" height="2"/>'
        '<rect x="7" y="3" width="2" height="2"/>'
        '<rect x="9" y="1" width="2" height="2"/>'
        '<rect x="7" y="7" width="2" height="2"/>'
        '<rect x="9" y="9" width="2" height="2"/>'
        "</svg>"
    ),
    "saida": (
        '<svg class="wafer-ico" viewBox="0 0 12 12" shape-rendering="crispEdges" aria-hidden="true">'
        '<rect x="1" y="2" width="4" height="8"/>'
        '<rect x="2" y="3" width="2" height="6" class="ico-hole"/>'
        '<rect x="6" y="5" width="4" height="2"/>'
        '<rect x="8" y="3" width="2" height="6"/>'
        '<rect x="10" y="4" width="1" height="4"/>'
        "</svg>"
    ),
}


def shrink_board(s):
    modules = s["modules"]
    etched = s.get("etched", [])
    swapped = sum(modules)
    if swapped < 4:
        stage = 1
        space = 12 - 2 * swapped
        energy = 16 - 3 * swapped
        temp = max(TUBE_TEMPS[i] for i, bit in enumerate(modules) if not bit)
        subtitle = f"Fase 1/3 · 1947 Válvulas ({swapped}/4)"
    elif len(etched) < len(WAFER_ORDER):
        stage = 2
        e = len(etched)
        space = max(2, 4 - (e // 2))
        energy = max(2, 4 - (e // 2))
        temp = 38 - 2 * e
        subtitle = f"Fase 2/3 · 1958 Pastilha ({e}/4)"
    else:
        stage = 3
        space = 2
        energy = 2
        temp = 30
        subtitle = "Fase 3/3 · 1959 Circuito Integrado"

    def meter(name, value, total, unit="", extra=""):
        pct = max(6, round(100 * value / total))
        txt = f"{value}{unit}" if unit else f"{value}/{total}"
        return (
            f'<div class="sh-meter {extra}" data-meter="{name.lower()}">'
            f'<div class="sh-meter-top"><span>{name}</span><b>{txt}</b></div>'
            f'<div class="sh-bar"><i style="width:{pct}%"></i></div></div>'
        )

    hud = (
        f'<div class="sh-head"><b>ENCOLHE-MÁQUINA</b><span>{subtitle}</span></div>'
        '<div class="sh-meters">'
        + meter("Espaço", space, 12)
        + meter("Energia", energy, 16)
        + meter("Calor", temp, 100, "°C", "hot" if temp >= 70 else "cool")
        + "</div>"
    )

    if stage == 1:
        hottest_temp = max(TUBE_TEMPS[i] for i, bit in enumerate(modules) if not bit)
        bays = []
        for i, bit in enumerate(modules):
            t = TUBE_TEMPS[i]
            if bit:
                aria = f"Módulo {i+1}: transistor instalado, 38 graus"
                bays.append(
                    f'<button class="sh-bay cooled" data-act="pick/{i}" data-bay="{i}" aria-label="{aria}">'
                    '<span class="sh-temp-tag cool">38°C ✓</span>'
                    '<span class="sh-visual">'
                    '<span class="sh-mini-slot"><img class="spr" src="/assets/pocket/transistor.png" alt="" draggable="false"></span>'
                    "</span>"
                    f'<b>Módulo {i+1}</b><small>Transistor</small></button>'
                )
            else:
                is_max = t == hottest_temp
                pct = round((t - 30) * 100 / 70)
                hot_cls = " tube-hot" if t >= 85 else " tube-warm"
                aria = f"Módulo {i+1}: válvula a {t} graus"
                bays.append(
                    f'<button class="sh-bay tube{hot_cls}" data-act="pick/{i}" data-bay="{i}" '
                    f'data-hottest="{"1" if is_max else "0"}" aria-label="{aria}">'
                    f'<span class="sh-temp-tag hot">{t}°C</span>'
                    '<span class="sh-visual">'
                    '<span class="sh-heat-aura" aria-hidden="true"></span>'
                    '<img class="pixel sh-tube-img" src="/assets/sprites/tube_on.png" alt="" draggable="false">'
                    f'<span class="sh-thermo" aria-hidden="true"><i style="height:{pct}%"></i></span>'
                    "</span>"
                    f'<b>Módulo {i+1}</b><small>Válvula</small></button>'
                )
        body = f'<div class="sh-rack">{"".join(bays)}</div>'
        guide = "Clique sempre na válvula MAIS QUENTE para trocá-la por um transistor."
    elif stage == 2:
        flow_steps = []
        for pos, block_idx in enumerate(WAFER_ORDER):
            _, name, _ = WAFER_BLOCKS[block_idx]
            cls = "done" if block_idx in etched else ("cur" if pos == len(etched) else "")
            flow_steps.append(f'<span class="wf-step {cls}">{pos+1}. {name}</span>')
        blocks_html = []
        for i, (key, name, desc) in enumerate(WAFER_BLOCKS):
            done_blk = i in etched
            cls = "wf-block etched" if done_blk else "wf-block"
            status = "Gravado ✓" if done_blk else desc
            aria = f"Bloco {name}: {status}"
            blocks_html.append(
                f'<button class="{cls}" data-act="pick/{i}" data-block="{i}" aria-label="{escape(aria, quote=True)}">'
                f'{WAFER_ICONS[key]}<b>{name}</b><small>{"✓ No silício" if done_blk else desc}</small></button>'
            )
        body = (
            f'<div class="wf-flow" aria-label="Ordem do circuito">{"".join(flow_steps)}</div>'
            f'<div class="wf-die"><div class="wf-grid">{"".join(blocks_html)}</div></div>'
        )
        next_name = WAFER_BLOCKS[WAFER_ORDER[len(etched)]][1]
        guide = f"Grave as trilhas no silício na ordem do sinal elétrico (próximo: {next_name})."
    else:
        pieces = "".join(
            f'<span class="fuse-piece p{i}">{WAFER_ICONS[WAFER_BLOCKS[idx][0]]}<b>{WAFER_BLOCKS[idx][1]}</b></span>'
            for i, idx in enumerate(WAFER_ORDER)
        )
        body = (
            '<div class="fuse-chamber">'
            f'<div class="fuse-pieces">{pieces}</div>'
            '<div class="fuse-chip" aria-hidden="true">'
            '<span class="chip-pins top"><i></i><i></i><i></i><i></i></span>'
            '<span class="chip-body"><b>CI</b><small>1959</small></span>'
            '<span class="chip-pins bottom"><i></i><i></i><i></i><i></i></span>'
            "</div></div>"
            '<button class="shrink-fuse-btn" data-act="pick/0">Integrar em 1 chip</button>'
        )
        guide = "Todos os blocos estão gravados! Pressione para encapsular tudo em um único chip."

    view = (
        f'<section class="shrink-lab" data-stage="{stage}" '
        f'data-swapped="{swapped}" data-etched="{len(etched)}">'
        f"{hud}{body}</section>"
    )
    return view, guide


def field(room, s, show_guide=True):
    if room in (8, 9):
        readout = f'<p class="readout">{brazilian.guide(room, s)}</p>' if show_guide else ""
        return f'<div class="lcd room{room}">{brazilian.board(room, s)}</div>{readout}'
    if room == 10:
        readout = f'<p class="readout">{robot.guide(s)}</p>' if show_guide else ""
        return f'<div class="lcd room10">{robot.board(s)}</div>{readout}'
    if room==1:
        rows=[]
        targets=[]
        for r,pattern in enumerate(PATTERN):
            done=tuple(s['cells'][r])==pattern
            rows.append('<div class="swatch">'+''.join(
                f'<i class="thread {"ink" if bit else ""} {"woven" if done else ""}"></i>' for bit in pattern)+'</div>')
            for c,value in enumerate(s['cells'][r]):
                label=f'Linha {r+1}, coluna {c+1}, '+('perfurada' if value else 'fechada')
                targets.append(f'<button data-act="pick/{r*6+c}" aria-label="{label}" class="punch {"punched" if value else ""}">{"●" if value else "·"}</button>')
        view=f'<div class="loomfield"><section>{sprite("tecido")}<b>Molde do tecido</b>{"".join(rows)}</section><section><b>Cartão de comando</b><div class="cardholes">{"".join(targets)}</div></section></div>'
        guide='Perfure as posições escuras do molde.'
    elif room==2:
        view,guide=eniac_board(s)
    elif room==3:
        view,guide=shrink_board(s)
    elif room==4:
        icons=["chip","ram","teclado","monitor"]
        held=s["hand"]
        slots_html=[]
        for pos,part in enumerate(SLOT_ORDER):
            if part in s["parts"]:
                slots_html.append(
                    f'<div data-slot="{pos}" class="socket filled">'
                    f'{sprite(icons[part])}<b>{PARTS[part]}</b><small>{SLOTS[part]}</small></div>'
                )
            else:
                ready = " ready" if held is not None else ""
                aria = f"Encaixe {SLOTS[part]}, vazio" + (f". Soltar {PARTS[held]} aqui" if held is not None else "")
                slots_html.append(
                    f'<button data-slot="{pos}" data-act="pick/{4 + pos}" class="socket dropzone{ready}" '
                    f'aria-label="{escape(aria, quote=True)}">'
                    f'<span class="slot-mark" aria-hidden="true">+</span><b>{SLOTS[part]}</b>'
                    f'<small>{"Soltar aqui" if held is not None else "Vazio"}</small></button>'
                )
        view=(f'<div class="micro-board"><small class="micro-label">PLACA-MÃE · ENCAIXES</small>'
              f'<div class="sockets">{"".join(slots_html)}</div></div>')
        if len(s["parts"])==4:
            view+=f'<div class="micro-power-wrap"><button class="micro-power" data-act="pick/0">{sprite("terminal")}<span>Ligar o micro</span></button></div>'
            guide="Todas as peças encaixadas! Clique em Ligar o micro."
        else:
            cards=[]
            for i,icon in enumerate(icons):
                installed_part = i in s["parts"]
                if installed_part:
                    cards.append(
                        f'<div class="station micro-part installed">{sprite(icon)}'
                        f'<b>{PARTS[i]}</b><small>✓ Instalado</small></div>'
                    )
                else:
                    cls = "micro-part holding" if held == i else "micro-part"
                    detail = "Selecionada" if held == i else "Arrastar ✥"
                    cards.append(
                        f'<button class="station {cls}" draggable="true" data-part="{i}" data-act="pick/{i}">'
                        f'{sprite(icon)}<b>{PARTS[i]}</b><small>{detail}</small></button>'
                    )
            view+=(f'<div class="micro-shelf"><small class="micro-label">PRATELEIRA DE PEÇAS · ARRASTE ATÉ O ENCAIXE</small>'
                   f'<div class="stationrow">{"".join(cards)}</div></div>')
            guide=(
                f'{PARTS[held]} selecionado. Solte ou clique no encaixe certo.'
                if held is not None
                else "Arraste cada peça da prateleira até o encaixe certo na placa-mãe."
            )
    elif room==6:
        view=pipe_board(s)
        guide="Toque nos cabos para girar 90° e leve o sinal até o PC de destino."
    elif room==7:
        n=min(s["tested"], len(CHECKS) - 1)
        title,prompt,_,_=CHECKS[n]
        passed_parts = {check[2] for check in CHECKS[:n]}
        chips=[]
        for i,label in enumerate(PHONE):
            ok = i in passed_parts
            cls = f"chip part{i}" + (" tested" if ok else "")
            mark = " ✓" if ok else ""
            aria = f"{label}: testado com sucesso" if ok else label
            chips.append(f'<button class="{cls}" data-act="pick/{i}" aria-label="{escape(aria, quote=True)}">{label}{mark}</button>')
        steps_bar = "".join(
            f'<span class="ph-step{" done" if idx < n else (" cur" if idx == n else "")}">'
            f'{"✓ " if idx < n else f"{idx+1}. "}{check[0]}</span>'
            for idx, check in enumerate(CHECKS)
        )
        if n == 0:
            preview = '<div class="ph-preview off"><b>TELA APAGADA</b><small>Sem energia</small></div>'
        elif n == 1:
            preview = '<div class="ph-preview powered"><span class="ph-stat">100%</span><b>LIGADO</b><small>Pronto para foto</small></div>'
        elif n == 2:
            preview = (
                '<div class="ph-preview photo"><span class="ph-stat">100%</span>'
                '<img src="/assets/web/galeria.webp" alt=""><small>Foto capturada</small></div>'
            )
        else:
            preview = (
                '<div class="ph-preview landscape"><span class="ph-stat">90° · 100%</span>'
                '<img src="/assets/web/galeria.webp" alt=""><small>Modo paisagem · Salvar?</small></div>'
            )
        view=(
            '<div class="phone-lab">'
            f'<div class="ph-steps" aria-label="Etapas do diagnóstico">{steps_bar}</div>'
            '<div class="bench">'
            f'<div class="handset">{"".join(chips)}</div>'
            '<section class="ph-console">'
            f"{preview}"
            f'<div class="ph-task"><small>TESTE {n+1} / {len(CHECKS)}</small>'
            f'<h2>{title}</h2><p>{prompt}</p></div>'
            "</section></div></div>"
        )
        guide="Toque no componente interno do aparelho que resolve o teste."
    else:
        votes=s["votes"]
        if len(votes)==len(BALLOTS):
            view='<div class="ballotscreen"><b>Conferência do boletim</b><p>Os três votos do ensaio foram registrados. Escolha o boletim correto:</p></div>'
            view+='<div class="ballot-options">'+''.join(target(f"pick/{i}","pacote",label) for i,label in enumerate(choices(room,s)))+'</div>'
            guide="Selecione o boletim que corresponde aos três votos registrados."
        else:
            digits=s["digits"]
            item={"99":"Tear","98":"Chip"}.get(digits,"")
            portrait = f'<img class="portrait" src="/assets/web/rosto-{digits}.svg" alt="Retrato de {item}">' if item else ""
            if s.get("blank"):
                item = "Voto em branco"
            labels=choices(room,s)
            keys="".join(f'<button class="urnkey key{i}" data-act="pick/{i}">{labels[i]}</button>'
                         for i in (*range(10),12,10,11))
            ballot_target = ("99 · Tear", "98 · Chip", "Voto em branco")[len(votes)]
            view=(f'<div class="urn"><section class="ballotscreen"><small>FICHA {len(votes)+1}/3 · {ballot_target}</small>'
                  f'<strong>{"" if s.get("blank") else digits.ljust(2,"_")}</strong>{portrait}<b>{item or "Aguardando conferência"}</b></section>'
                  f'<div class="keypad">{keys}</div></div>')
            guide=("Digite "+("99 (Tear)", "98 (Chip)")[len(votes)]+", confira no visor e pressione Confirma." if len(votes)<2 else "Terceira ficha: pressione Branco e confirme.")
    readout = f'<p class="readout">{guide}</p>' if show_guide else ""
    return f'<div class="lcd room{room}">{view}</div>{readout}'
