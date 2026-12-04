"""Oficinas brasileiras: regras e interface isoladas dos jogos originais."""
from html import escape

WEIGHTS = (128, 64, 32, 16, 8, 4, 2, 1)
TARGETS = (45, 137, 203)

# Patinho Feio (1972): fita perfurada carregada na memória de ferrite (programa 5 + 3).
TAPE = (
    ("Somar +3", (1, 0, 1, 1), "Soma 3"),
    ("Guardar", (1, 1, 0, 0), "Salva na saída"),
    ("Colocar 5", (0, 1, 0, 1), "Começa com 5"),
)
PROGRAM_ORDER = (2, 0, 1)


def initial(kind):
    if kind == 8:
        return dict(bits=[0]*8, stage=0)
    return dict(mem=[], pc=0, acc=0, out=None)


def value(bits):
    return sum(bit * weight for bit, weight in zip(bits, WEIGHTS))


def choices(kind, state):
    if kind == 8:
        return [f"Chave {i+1}" for i in range(8)] + ["Confirmar registrador"]
    if len(state["mem"]) < len(PROGRAM_ORDER):
        slot = len(state["mem"]) + 1
        return [f"Carregar {label} na posição {slot}" for label, _, _ in TAPE]
    return [f'Executar posição {state["pc"] + 1}']


def play(kind, state, index):
    if kind == 8:
        stage = state["stage"]
        if stage >= len(TARGETS):
            return True, "Registrador concluído.", False
        if index < 8:
            state["bits"][index] ^= 1
            return False, f'Registrador atualizado: {value(state["bits"])}.', False
        if value(state["bits"]) != TARGETS[stage]:
            return False, "O valor atual ainda não corresponde ao objetivo. Ajuste as chaves.", True
        state["stage"] += 1
        if state["stage"] == 3:
            return True, "Três operações concluídas. O painel representou o resultado em binário!", False
        state["bits"] = [0]*8
        if state["stage"] == 1:
            return False, "Rodada 2/3: todas as chaves foram desligadas. Represente 137 em binário.", False
        return False, "Último desafio: chaves desligadas! Calcule 93 + 110 e ajuste as chaves sem os pesos visíveis.", False

    mem = state["mem"]
    if len(mem) < len(PROGRAM_ORDER):
        slot = len(mem)
        if index in mem:
            return False, "Esta fita já foi colocada na memória. Escolha outra instrução.", True
        if index != PROGRAM_ORDER[slot]:
            if slot == 0:
                return False, "Para calcular 5 + 3, comece colocando o número inicial (Colocar 5) na Posição 1.", True
            return False, "A Posição 1 já tem 5. Antes de guardar o resultado, coloque Somar +3 na Posição 2.", True
        mem.append(index)
        label = TAPE[index][0]
        if len(mem) == len(PROGRAM_ORDER):
            return False, f'"{label}" guardado na Posição 3. Memória pronta! Agora execute passo a passo.', False
        return False, f'"{label}" guardado na Posição {slot + 1} da memória. Escolha a fita da Posição {slot + 2}.', False

    pc = state["pc"]
    if pc >= len(PROGRAM_ORDER):
        return True, "Programa concluído na memória de ferrite.", False
    if pc == 0:
        state["acc"] = 5
        state["pc"] = 1
        return False, "Posição 1 executada: o número 5 entrou na conta atual (5).", False
    if pc == 1:
        state["acc"] = 8
        state["pc"] = 2
        return False, "Posição 2 executada: somamos +3 à conta atual (5 + 3 = 8).", False
    state["out"] = 8
    state["pc"] = 3
    return True, "Posição 3 executada: o resultado 8 foi salvo na saída da memória!", False


def guide(kind, state):
    if kind == 8:
        return ("Cada chave vale uma potência de dois. Atinja o objetivo.",
                "Combine os pesos das chaves para formar 137.",
                "Calcule 93 + 110 e ajuste as chaves sem os pesos visíveis.")[min(state["stage"], 2)]
    slot = len(state["mem"])
    if slot < len(PROGRAM_ORDER):
        return f"Escolha qual fita perfurada vai na Posição {slot + 1} para montar o cálculo 5 + 3."
    return f'Clique no botão abaixo para executar a Posição {state["pc"] + 1} do programa.'


def holes_markup(bits):
    dots = "".join(f'<i class="{"on" if b else ""}"></i>' for b in bits)
    return f'<span class="pf-holes" aria-hidden="true">{dots}</span>'


def board(kind, state, done=False):
    if kind == 8:
        stage = min(state["stage"], 2)
        switches = []
        for i, bit in enumerate(state["bits"]):
            weight = str(WEIGHTS[i]) if stage < 2 or done else f"Bit {7-i}"
            label = f"Chave {i+1}, {'ligada' if bit else 'desligada'}, {weight}"
            active = "on" if bit else ""
            content = (f'<span class="br-lamp {active}" aria-hidden="true"></span>'
                       f'<span class="br-switch {active}" aria-hidden="true"><i></i></span>'
                       f'<b>{bit}</b><small>{weight}</small>')
            if done:
                switches.append(f'<div class="br-bit" aria-label="{label}">{content}</div>')
            else:
                switches.append(f'<button class="br-bit" data-act="pick/{i}" aria-label="{label}">{content}</button>')
        goal = "93 + 110" if stage == 2 and not done else str(TARGETS[stage])
        submit = "" if done else '<button class="br-confirm" data-act="pick/8">Confirmar registrador</button>'
        heading = "3/3 concluídas" if done else f"Etapa {stage+1}/3"
        return (f'<section class="br-console"><div class="br-heading"><b>ZEZINHO — ITA I</b>'
                f'<span>{heading}</span></div>'
                f'<div class="br-display"><small>REGISTRADOR DE SAÍDA</small><div><span>Objetivo<strong>{goal}</strong></span>'
                f'<span>Valor atual<strong>{value(state["bits"])}</strong></span></div></div>'
                f'<div class="br-bits">{"".join(switches)}</div>{submit}</section>')

    mem = list(PROGRAM_ORDER) if done else state["mem"]
    pc = 3 if done else state["pc"]
    acc = 8 if done else state["acc"]
    out = 8 if done else state["out"]
    loading = not done and len(mem) < len(PROGRAM_ORDER)

    cells = []
    for addr in range(3):
        pos_num = addr + 1
        if addr < len(mem):
            op, bits, _ = TAPE[mem[addr]]
            cell_cls = "pf-cell loaded"
            marker = ""
            if not loading and not done and pc == addr:
                cell_cls += " active"
                marker = "▶ "
            elif not loading and (done or pc > addr):
                cell_cls += " executed"
            cells.append(
                f'<div class="{cell_cls}"><small>{marker}Pos. {pos_num}</small>'
                f'<b>{escape(op)}</b>{holes_markup(bits)}</div>'
            )
        else:
            is_next = loading and addr == len(mem)
            cell_cls = "pf-cell next" if is_next else "pf-cell"
            cells.append(f'<div class="{cell_cls}"><small>Pos. {pos_num}</small><b>···</b></div>')

    data_cls = "pf-cell data saved" if out is not None else "pf-cell data"
    data_val = str(out) if out is not None else "—"
    cells.append(
        f'<div class="{data_cls}"><small>Saída</small>'
        f'<strong>{data_val}</strong></div>'
    )

    step_label = "Fim" if done or pc >= 3 else ("—" if loading else f"{pc + 1}/3")
    phase_badge = "Pronto" if done else (f"Fitas {len(mem)}/3" if loading else f"Passo {pc}/3")

    controls = ""
    if not done:
        if loading:
            slot = len(mem) + 1
            tapes = []
            for i, (op, bits, desc) in enumerate(TAPE):
                used = i in mem
                cls = "pf-tape used" if used else "pf-tape"
                status = "Na memória" if used else f"Colocar na posição {slot}"
                aria = f"{op}: {desc}. {status}."
                tapes.append(
                    f'<button class="{cls}" data-act="pick/{i}" aria-label="{escape(aria, quote=True)}">'
                    f'{holes_markup(bits)}<b>{escape(op)}</b><small>{escape(desc)}</small></button>'
                )
            controls = (
                f'<div class="pf-tray">'
                f'<div class="pf-slot-bar" aria-hidden="true"><span></span></div>'
                f'<span class="pf-tray-label">Fita → Pos. {slot}</span>'
                f'<div class="pf-tapes">{"".join(tapes)}</div></div>'
            )
        elif pc < len(PROGRAM_ORDER):
            next_op = TAPE[mem[pc]][0]
            controls = (
                f'<button class="pf-run-btn" data-act="pick/0">'
                f'▶ Executar Pos. {pc + 1} · {escape(next_op)}</button>'
            )

    return (
        '<section class="pf-console">'
        '<div class="pf-header">'
        '<div class="pf-brand">'
        '<span class="pf-leds" aria-hidden="true"><i class="on"></i><i class="amber"></i><i></i></span>'
        '<b>PATINHO FEIO</b></div>'
        '<div class="pf-header-right">'
        '<span class="pf-vents" aria-hidden="true"></span>'
        f'<span class="pf-phase">{phase_badge}</span></div></div>'
        '<div class="pf-faceplate">'
        '<div class="pf-registers">'
        '<div class="pf-reg"><small>Meta</small><strong>5 + 3</strong></div>'
        f'<div class="pf-reg acc"><small>Conta</small><strong>{acc}</strong></div>'
        f'<div class="pf-reg"><small>Passo</small><strong>{step_label}</strong></div>'
        "</div></div>"
        f'<div class="pf-mem" aria-label="Memória de núcleos de ferrite">{"".join(cells)}</div>'
        f'{controls}'
        '<div class="pf-feet" aria-hidden="true"><i></i><i></i></div>'
        "</section>"
    )
