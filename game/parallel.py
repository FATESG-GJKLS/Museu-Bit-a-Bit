"""Oficina da 10ª sala: Chip de IA / Processamento Paralelo (balanceamento de núcleos)."""
from html import escape

ROUNDS = (
    (
        2,
        5,
        (("Imagem", 3), ("Áudio", 2), ("Texto", 4), ("Filtro", 1)),
    ),
    (
        3,
        6,
        (("Rosto", 5), ("Fala", 1), ("Mapa", 4), ("Cor", 2), ("Texto", 3), ("Borda", 3)),
    ),
)


def initial():
    return dict(stage=0, assign=[-1] * len(ROUNDS[0][2]), hand=None)


def choices(state):
    stage = min(state["stage"], len(ROUNDS) - 1)
    cores, _, blocks = ROUNDS[stage]
    return [f"{name} ({weight})" for name, weight in blocks] + [
        f"Núcleo {c + 1}" for c in range(cores)
    ]


def play(state, index):
    stage = state["stage"]
    if stage >= len(ROUNDS):
        return True, "Lotes executados em paralelo!", False

    cores, target, blocks = ROUNDS[stage]
    n_blocks = len(blocks)
    assign = state["assign"]

    if index < n_blocks:
        name, weight = blocks[index]
        if assign[index] != -1:
            old_core = assign[index]
            assign[index] = -1
            state["hand"] = index
            return (
                False,
                f"{name} ({weight}) retirado do Núcleo {old_core + 1}. Escolha outro núcleo para equilibrar.",
                False,
            )
        state["hand"] = index
        return (
            False,
            f"Bloco {name} ({weight} ciclos) selecionado. Arraste ou clique em um núcleo.",
            False,
        )

    core = index - n_blocks
    if not (0 <= core < cores):
        return False, "Escolha um núcleo válido no chip.", True
    if state["hand"] is None:
        return False, "Primeiro arraste ou clique em um bloco de tarefa na bandeja abaixo.", True

    held = state["hand"]
    name, weight = blocks[held]
    assign[held] = core
    state["hand"] = None

    loads = [
        sum(blocks[i][1] for i in range(n_blocks) if assign[i] == c)
        for c in range(cores)
    ]

    if -1 not in assign:
        if all(load == target for load in loads):
            state["stage"] += 1
            if state["stage"] == len(ROUNDS):
                return (
                    True,
                    f"Lote concluído em {target} ciclos em vez de {target * cores}! Os {cores} núcleos trabalharam juntos.",
                    False,
                )
            next_cores, next_target, next_blocks = ROUNDS[state["stage"]]
            state["assign"] = [-1] * len(next_blocks)
            state["hand"] = None
            return (
                False,
                f"Rodada 1/2 concluída em {target} ciclos (2× mais rápido)! Agora equilibre {next_cores} núcleos com {next_target} ciclos cada.",
                False,
            )
        peak = max(loads)
        return (
            False,
            f"Os núcleos ficaram desequilibrados (pico de {peak} ciclos). Clique em um bloco dentro de um núcleo para movê-lo até deixar {target} em cada um.",
            True,
        )

    if loads[core] > target:
        return (
            False,
            f"Núcleo {core + 1} passou de {target} ciclos ({loads[core]}/{target}). Clique em um bloco dentro dele para redistribuir.",
            True,
        )

    return (
        False,
        f"{name} ({weight}) enviado ao Núcleo {core + 1} ({loads[core]}/{target} ciclos).",
        False,
    )


def guide(state):
    stage = state["stage"]
    if stage >= len(ROUNDS):
        return "Todos os núcleos executaram suas tarefas em paralelo!"
    cores, target, _ = ROUNDS[stage]
    return (
        f"Rodada {stage + 1}/{len(ROUNDS)}: distribua os blocos nos {cores} núcleos para que cada um some {target} ciclos "
        f"(arraste até o núcleo ou clique no bloco e depois no núcleo)."
    )


def board(state, done=False):
    if done or state["stage"] >= len(ROUNDS):
        cores, target, blocks = ROUNDS[-1]
        total_seq = cores * target
        return (
            '<section class="ai-chip"><div class="ai-head"><b>CHIP DE IA · NÚCLEOS PARALELOS</b>'
            '<span>2/2 lotes concluídos</span></div>'
            '<div class="ai-compare">'
            f'<div class="ai-stat"><span>1 núcleo (em fila)</span><strong>{total_seq} ciclos</strong></div>'
            f'<div class="ai-stat fast"><span>{cores} núcleos juntos</span><strong>{target} ciclos · {cores}× mais rápido</strong></div>'
            "</div>"
            '<div class="ai-summary">Cada núcleo processou sua parte ao mesmo tempo, reduzindo o tempo total de espera.</div>'
            "</section>"
        )

    stage = state["stage"]
    cores, target, blocks = ROUNDS[stage]
    n_blocks = len(blocks)
    assign = state["assign"]
    held = state["hand"]
    total_seq = cores * target

    loads = [
        sum(blocks[i][1] for i in range(n_blocks) if assign[i] == c)
        for c in range(cores)
    ]
    current_max = max(loads) if any(loads) else 0

    core_cards = []
    for c in range(cores):
        load = loads[c]
        pct = min(100, round(load * 100 / target))
        status_cls = "balanced" if load == target else ("over" if load > target else "")
        ready_cls = " ready" if held is not None else ""
        chips_inside = "".join(
            f'<button class="ai-chiplet in-core" data-act="pick/{i}" '
            f'aria-label="Retirar {escape(blocks[i][0])} ({blocks[i][1]} ciclos) do Núcleo {c + 1}">'
            f'{escape(blocks[i][0])} <b>+{blocks[i][1]}</b> ×</button>'
            for i in range(n_blocks)
            if assign[i] == c
        )
        aria = f"Núcleo {c + 1}: {load} de {target} ciclos"
        core_cards.append(
            f'<div class="ai-core {status_cls}{ready_cls}" data-core="{c}">'
            f'<div class="ai-core-top"><b>Núcleo {c + 1}</b><span>{load}/{target} ciclos</span></div>'
            f'<div class="ai-meter"><i style="width:{pct}%"></i></div>'
            f'<div class="ai-core-items">{chips_inside or "<small>Vazio</small>"}</div>'
            f'<button class="ai-drop-btn" data-core="{c}" data-act="pick/{n_blocks + c}" aria-label="{aria}">'
            f'{"Soltar aqui" if held is not None else "Enviar para Núcleo " + str(c + 1)}</button>'
            "</div>"
        )

    tray_cards = []
    for i, (name, weight) in enumerate(blocks):
        if assign[i] != -1:
            continue
        cls = "ai-task holding" if held == i else "ai-task"
        tray_cards.append(
            f'<button class="{cls}" draggable="true" data-task="{i}" data-act="pick/{i}" '
            f'aria-label="Bloco {escape(name)}, {weight} ciclos">'
            f'<strong>{weight}</strong><span>{escape(name)}</span><small>ciclos</small></button>'
        )

    tray_html = (
        "".join(tray_cards)
        if tray_cards
        else '<p class="ai-tray-empty">Todos os blocos foram alocados! Clique em um bloco dentro de um núcleo para movê-lo.</p>'
    )

    return (
        f'<section class="ai-chip"><div class="ai-head"><b>CHIP DE IA · NÚCLEOS PARALELOS</b>'
        f'<span>Rodada {stage + 1}/{len(ROUNDS)}</span></div>'
        '<div class="ai-compare">'
        f'<div class="ai-stat"><span>1 núcleo (em fila)</span><strong>{total_seq} ciclos</strong></div>'
        f'<div class="ai-stat fast"><span>Meta paralela</span><strong>{target} ciclos / núcleo</strong></div>'
        f'<div class="ai-stat"><span>Maior carga atual</span><strong>{current_max} ciclos</strong></div>'
        "</div>"
        f'<div class="ai-cores cores-{cores}">{"".join(core_cards)}</div>'
        '<div class="ai-tray"><small class="ai-tray-label">TAREFAS DA REDE NEURAL · ARRASTE OU CLIQUE NO BLOCO</small>'
        f'<div class="ai-tasks">{tray_html}</div></div>'
        "</section>"
    )
