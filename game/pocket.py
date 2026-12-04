"""Cenários de sprites com controles HTML nativos para teclado, toque e leitores de tela."""
from html import escape
from .exhibits import illustration, PARTS, SLOTS, SLOT_ORDER, BALLOTS, CHECKS, PHONE, choices
from .model import PATTERN, PANEL_NAMES, Eniac
from .visit import unlocked
from . import network, brazilian, robot

def sprite(key,alt=""):
    return f'<img class="spr" src="/assets/pocket/{key}.png" alt="{alt}" draggable="false">'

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
    return (
        f'<div class="maplayout"><aside><h2>Passaporte</h2><ul class="seallist">{"".join(seals)}</ul></aside>'
        f'<section class="mapmain">'
        f'<div class="corridor-bar">{summary}<div class="corridor-bar-right">{extra_btn}<progress class="corridor-progress" value="{stamped}" max="{total}">{stamped}/{total}</progress></div></div>'
        f'<div class="walkmap"><div class="corridor">{"".join(doors)}</div>'
        f'<div class="runner">{sprite("visitante")}</div></div>'
        '<div class="corridor-footer">'
        '<span class="corridor-legend">'
        '<i class="dot earned" aria-hidden="true">'
        '<svg viewBox="0 0 12 12"><polyline points="2.2,6.4 4.9,9.1 9.8,3.2"/></svg></i>Concluída '
        '<i class="dot next" aria-hidden="true">'
        '<svg viewBox="0 0 12 12"><polygon points="4,2.5 9.8,6 4,9.5"/></svg></i>Próxima '
        '<i class="dot locked" aria-hidden="true"></i>Trancada</span>'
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

def field(room,s):
    if room in (8, 9):
        return f'<div class="lcd room{room}">{brazilian.board(room, s)}</div><p class="readout">{brazilian.guide(room, s)}</p>'
    if room == 10:
        return f'<div class="lcd room10">{robot.board(s)}</div><p class="readout">{robot.guide(s)}</p>'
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
        m=Eniac.restore(s)
        statuses=["Acesa" if m.step else "Apagada",f"Chave {m.knob}", "Em mãos" if m.step==3 else "Cabo A",
                  "A ligado" if m.step>=4 else "Entrada A","B ligado" if m.step>=6 else "Entrada B"]
        view=rail(target(f"pick/{i}","painel",name.title(),statuses[i],"nextstop" if i==m.task[0] else "") for i,name in enumerate(PANEL_NAMES))
        view=(f'<div class="patchbay" data-step="{m.step}">{view}'
              '<svg class="cables" aria-hidden="true"></svg></div>')
        guide=f'Etapa {m.step+1}/7 · {m.task[2]}'
    elif room==3:
        n=sum(s["modules"])
        if n==4:
            view=rail([target("pick/0","chip","Integrar","Reunir os 4 módulos")])
        else:
            view=rail(target(f"pick/{i}","transistor" if bit else "valvula",f"Módulo {i+1}","Transistor" if bit else "Válvula") for i,bit in enumerate(s["modules"]))
        guide=f'Módulos: {n}/4 · Espaço: {12-2*n}/12 · Consumo: {16-3*n}/16.'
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
            view+=f'<div class="micro-power-wrap"><button class="micro-power" data-act="pick/0">{sprite("terminal")}<span>⏻ Ligar o micro</span></button></div>'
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
        n=s["tested"]
        title,prompt,_,_=CHECKS[n]
        chips="".join(f'<button class="chip part{i}" data-act="pick/{i}">{label}</button>' for i,label in enumerate(PHONE))
        logs="".join(f'<li>✓ {check[0]}</li>' for check in CHECKS[:n])
        view=(f'<div class="bench"><div class="handset">{chips}</div><section><small>DIAGNÓSTICO {n+1} / {len(CHECKS)}</small>'
              f'<h2>{title}</h2><p>{prompt}</p><ul>{logs}</ul></section></div>')
        guide="Toque na peça dentro do aparelho para executar o teste."
    else:
        votes=s["votes"]
        if len(votes)==len(BALLOTS):
            view='<div class="ballotscreen"><b>Conferência do boletim</b><p>Fichas do ensaio: 99 · Tear, 98 · Chip e um voto em branco.</p></div>'
            view+=rail(target(f"pick/{i}","pacote",label) for i,label in enumerate(choices(room,s)))
            guide="Selecione o boletim que corresponde aos três registros."
        else:
            digits=s["digits"]
            item={"99":"Tear","98":"Chip"}.get(digits,"")
            portrait = f'<img class="portrait" src="/assets/web/rosto-{digits}.svg" alt="Retrato de {item}">' if item else ""
            if s.get("blank"):
                item = "Voto em branco"
            labels=choices(room,s)
            keys="".join(f'<button class="urnkey key{i}" data-act="pick/{i}">{labels[i]}</button>'
                         for i in (*range(10),12,10,11))
            view=(f'<div class="urn"><section class="ballotscreen"><small>VISOR · ENSAIO {len(votes)+1}/3</small>'
                  f'<strong>{"" if s.get("blank") else digits.ljust(2,"_")}</strong>{portrait}<b>{item or "Aguardando conferência"}</b></section>'
                  f'<div class="keypad">{keys}</div></div>')
            guide=("Ficha: "+("99 · Tear", "98 · Chip")[len(votes)]+". Digite, confira e confirme." if len(votes)<2 else "Terceira ficha: pressione Branco e confirme.")
    return f'<div class="lcd room{room}">{view}</div><p class="readout">{guide}</p>'
