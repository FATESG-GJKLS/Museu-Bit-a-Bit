"""Oficinas brasileiras: regras e interface isoladas dos jogos originais."""
from html import escape

WEIGHTS = (128, 64, 32, 16, 8, 4, 2, 1)
TARGETS = (45, 137, 203)

# Patinho Feio (1972): fita perfurada carregada na memória de ferrite (programa 5 + 3).
TAPE = (
    ("SOMAR 3", (1, 0, 1, 1), "Soma 3 ao acumulador"),
    ("GRAVAR 03", (1, 1, 0, 0), "Grava o acumulador no endereço 03"),
    ("CARREGAR 5", (0, 1, 0, 1), "Coloca 5 no acumulador"),
)
PROGRAM_ORDER = (2, 0, 1)


def initial(kind):
    if kind == 8:
        return dict(bits=[0]*8, stage=0)
    return dict(mem=[], pc=0, acc=0, out=None)


def value(bits):
    return sum(bit * weight for bit, weight in zip(bits, WEIGHTS))


def bits_for(number):
    return [int(bool(number & weight)) for weight in WEIGHTS]


def choices(kind, state):
    if kind == 8:
        return [f"Chave {i+1}" for i in range(8)] + ["Confirmar registrador"]
    if len(state["mem"]) < len(PROGRAM_ORDER):
        slot = len(state["mem"])
        return [f"Carregar {label} no endereço {slot:02}" for label, _, _ in TAPE]
    return [f'Executar passo (PC {state["pc"]:02})']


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
        if state["stage"] == 1:
            state["bits"] = bits_for(TARGETS[1] ^ (128 | 16 | 2))
            return False, "Agora corrija o registrador: três bits estão incorretos.", False
        state["bits"] = [0]*8
        return False, "Último desafio: calcule a soma e ajuste as chaves sem os pesos visíveis.", False

    mem = state["mem"]
    if len(mem) < len(PROGRAM_ORDER):
        slot = len(mem)
        if index in mem:
            return False, "Esta fita já foi carregada na memória de ferrite. Escolha outra instrução.", True
        if index != PROGRAM_ORDER[slot]:
            if slot == 0:
                return False, "Para calcular 5 + 3, comece carregando o valor inicial 5 no endereço 00.", True
            return False, "O endereço 00 já tem 5. Antes de gravar o resultado, carregue a soma de 3 no endereço 01.", True
        mem.append(index)
        label = TAPE[index][0]
        if len(mem) == len(PROGRAM_ORDER):
            return False, f"{label} gravado no endereço {slot:02}. Memória pronta! Execute o programa passo a passo.", False
        return False, f"{label} gravado no endereço {slot:02} da memória de ferrite.", False

    pc = state["pc"]
    if pc >= len(PROGRAM_ORDER):
        return True, "Programa concluído na memória de ferrite.", False
    if pc == 0:
        state["acc"] = 5
        state["pc"] = 1
        return False, "PC 00 executado: 5 carregado no acumulador (ACC = 5).", False
    if pc == 1:
        state["acc"] = 8
        state["pc"] = 2
        return False, "PC 01 executado: 5 + 3 = 8 no acumulador (ACC = 8).", False
    state["out"] = 8
    state["pc"] = 3
    return True, "PC 02 executado: resultado 8 gravado no endereço 03 da memória de ferrite!", False


def guide(kind, state):
    if kind == 8:
        return ("Cada chave vale uma potência de dois. Acione as chaves até atingir o objetivo.",
                "Três chaves estão incorretas. Compare o valor atual com o objetivo e corrija.",
                "Calcule 93 + 110 e represente o resultado. Os pesos das chaves estão ocultos.")[min(state["stage"], 2)]
    slot = len(state["mem"])
    if slot < len(PROGRAM_ORDER):
        return (f"Etapa de carga ({slot}/3): escolha qual trecho da fita perfurada vai para o endereço {slot:02} "
                "para montar o programa 5 + 3.")
    return (f'Etapa de execução ({state["pc"]}/3): acione o painel para executar a instrução '
            f'apontada por PC {state["pc"]:02}.')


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
        if addr < len(mem):
            op, bits, _ = TAPE[mem[addr]]
            cell_cls = "pf-cell loaded"
            if not loading and not done and pc == addr:
                cell_cls += " active"
            cells.append(
                f'<div class="{cell_cls}"><small>END {addr:02}</small>'
                f'<b>{escape(op)}</b>{holes_markup(bits)}</div>'
            )
        else:
            cell_cls = "pf-cell next" if loading and addr == len(mem) else "pf-cell"
            cells.append(f'<div class="{cell_cls}"><small>END {addr:02}</small><b>— vazio —</b></div>')

    data_cls = "pf-cell data saved" if out is not None else "pf-cell data"
    data_val = f"{out:02}" if out is not None else "00"
    cells.append(f'<div class="{data_cls}"><small>END 03 · DADO</small><b>{data_val}</b><span>Resultado</span></div>')

    pc_label = "FIM" if pc >= 3 else f"{pc:02}"
    heading = "Programa concluído" if done else (f"Carregar fita {len(mem)}/3" if loading else f"Executar {pc}/3")

    controls = ""
    if not done:
        if loading:
            slot = len(mem)
            tapes = []
            for i, (op, bits, desc) in enumerate(TAPE):
                used = i in mem
                cls = "pf-tape used" if used else "pf-tape"
                status = "Carregada" if used else f"Gravar em END {slot:02}"
                aria = f"{op}: {desc}. {status}."
                tapes.append(
                    f'<button class="{cls}" data-act="pick/{i}" aria-label="{escape(aria, quote=True)}">'
                    f'{holes_markup(bits)}<b>{escape(op)}</b><small>{escape(desc)}</small></button>'
                )
            controls = (
                f'<div class="pf-tray"><small>LEITORA DE FITA PERFURADA · PRÓXIMO ENDEREÇO: END {slot:02}</small>'
                f'<div class="pf-tapes">{"".join(tapes)}</div></div>'
            )
        else:
            op = TAPE[mem[pc]][0]
            controls = (
                f'<button class="br-confirm" data-act="pick/0">'
                f'Executar passo (PC {pc:02} · {escape(op)})</button>'
            )

    return (
        f'<section class="br-console pf-panel"><div class="br-heading"><b>PATINHO FEIO — POLI USP</b>'
        f'<span>{heading}</span></div>'
        f'<div class="br-display"><small>REGISTRADORES DO PAINEL</small><div>'
        f'<span>Contador (PC)<strong>{pc_label}</strong></span>'
        f'<span>Acumulador (ACC)<strong>{acc}</strong></span></div></div>'
        f'<div class="pf-mem" aria-label="Memória de núcleos de ferrite">{"".join(cells)}</div>'
        f'{controls}</section>'
    )
