"""Sala 10 (2020): Rota do Robô — programação de rotas para robô autônomo."""
from html import escape
import json

GRID = 4
MAX_STEPS = 10

DIRS = (
    ("↑", "Cima", -1, 0),
    ("←", "Esquerda", 0, -1),
    ("↓", "Baixo", 1, 0),
    ("→", "Direita", 0, 1),
)

LEVELS = (
    {
        "title": "Curva na oficina",
        "start": (3, 0),
        "goal": (1, 2),
        "walls": ((1, 1), (2, 1)),
    },
    {
        "title": "Desvio no corredor",
        "start": (3, 0),
        "goal": (0, 3),
        "walls": ((0, 1), (1, 1), (1, 3), (3, 1)),
    },
    {
        "title": "Pista com sensores",
        "start": (3, 0),
        "goal": (0, 0),
        "walls": ((0, 3), (1, 0), (1, 1), (2, 3), (3, 1)),
    },
)


def initial():
    return dict(level=0, queue=[], trace=[], pos=None, crash=None)


def choices(state):
    return [
        "Cima",
        "Esquerda",
        "Baixo",
        "Direita",
        "Apagar último comando",
        "Limpar rota",
        "Executar rota",
    ]


def play(state, index):
    lvl_idx = state["level"]
    if lvl_idx >= len(LEVELS):
        return True, "Todas as rotas concluídas.", False

    if 0 <= index < 4:
        if len(state["queue"]) >= MAX_STEPS:
            return False, f"Limite de {MAX_STEPS} comandos atingido. Execute ou apague um passo.", True
        state["queue"].append(index)
        state["trace"] = []
        state["pos"] = None
        state["crash"] = None
        sym, name, _, _ = DIRS[index]
        return False, f"Comando {sym} ({name}) adicionado ({len(state['queue'])}/{MAX_STEPS}).", False

    if index == 4:
        if not state["queue"]:
            return False, "A fila de comandos já está vazia.", True
        state["queue"].pop()
        state["trace"] = []
        state["pos"] = None
        state["crash"] = None
        return False, "Último comando removido.", False

    if index == 5:
        state["queue"] = []
        state["trace"] = []
        state["pos"] = None
        state["crash"] = None
        return False, "Rota limpa. Monte uma nova sequência de setas.", False

    if index == 6:
        queue = state["queue"]
        if not queue:
            return False, "Adicione setas na rota antes de executar.", True

        lvl = LEVELS[lvl_idx]
        walls = set(lvl["walls"])
        r, c = lvl["start"]
        trace = [[r, c]]

        for step, d in enumerate(queue, 1):
            _, _, dr, dc = DIRS[d]
            nr, nc = r + dr, c + dc
            if not (0 <= nr < GRID and 0 <= nc < GRID):
                state["trace"] = trace
                state["pos"] = [r, c]
                state["crash"] = "edge"
                return False, f"Passo {step}: o robô saiu da pista! Ajuste a sequência.", True
            if (nr, nc) in walls:
                state["trace"] = trace
                state["pos"] = [r, c]
                state["crash"] = [nr, nc]
                return False, f"Passo {step}: obstáculo à frente! Desvie e tente de novo.", True

            r, c = nr, nc
            trace.append([r, c])

            if (r, c) == lvl["goal"]:
                state["level"] += 1
                if state["level"] >= len(LEVELS):
                    state["trace"] = trace
                    state["pos"] = [r, c]
                    state["crash"] = None
                    return True, "3/3 rotas concluídas! O robô chegou à base de recarga.", False
                state["queue"] = []
                state["trace"] = []
                state["pos"] = None
                state["crash"] = None
                return False, f"Fase {state['level']}/3 concluída! Programe a próxima rota.", False

        state["trace"] = trace
        state["pos"] = [r, c]
        state["crash"] = None
        return False, "O robô parou antes da base. Continue a sequência e execute de novo.", True

    return False, "Escolha uma direção ou execute a rota.", True


def guide(state):
    lvl_idx = min(state["level"], len(LEVELS) - 1)
    return f"Fase {lvl_idx + 1}/3: monte a sequência com as setas e clique em ▶ Executar."


DOCK_ICON = (
    '<svg class="rb-dock-ico" viewBox="0 0 16 16" aria-hidden="true">'
    '<rect x="2" y="4" width="10" height="8" rx="1.5"/>'
    '<rect x="12" y="6.2" width="2" height="3.6" rx="0.6"/>'
    '<rect class="rb-dock-bar" x="4" y="6" width="6" height="4" rx="0.6"/>'
    "</svg>"
)


def board(state, done=False):
    lvl_idx = min(state["level"], len(LEVELS) - 1)
    lvl = LEVELS[lvl_idx]
    walls = set(lvl["walls"])
    goal = lvl["goal"]
    start = lvl["start"]

    if done:
        robot_pos = goal
        visited = {tuple(p) for p in state.get("trace", [])} or {start, goal}
        crash_cell = None
        heading = "3/3 concluídas"
    else:
        robot_pos = tuple(state["pos"]) if state.get("pos") else start
        visited = {tuple(p) for p in state.get("trace", [])}
        crash = state.get("crash")
        crash_cell = tuple(crash) if isinstance(crash, list) else None
        heading = f"Fase {lvl_idx + 1}/3 · {lvl['title']}"

    cells = []
    for r in range(GRID):
        for c in range(GRID):
            pos = (r, c)
            cls = ["rb-cell"]
            content = ""
            label = f"Linha {r + 1}, coluna {c + 1}"

            if pos in walls:
                cls.append("wall")
                if pos == crash_cell:
                    cls.append("crash")
                content = '<span class="rb-wall" aria-hidden="true">▪▪</span>'
                label += ": obstáculo"
            else:
                if pos in visited and pos != robot_pos:
                    cls.append("path")
                if pos == goal:
                    cls.append("goal")
                    if done:
                        cls.append("reached")
                    label += ": base de recarga"
                if pos == robot_pos:
                    cls.append("has-bot")
                    if state.get("crash") and not done:
                        cls.append("bumped")
                    content = (
                        '<img class="rb-bot" src="/assets/web/room10.png" alt="">'
                        + ('<span class="rb-goal-tag" aria-hidden="true"></span>' if pos == goal else "")
                    )
                    label += ": robô"
                elif pos == goal:
                    content = f'<span class="rb-dock" aria-hidden="true">{DOCK_ICON}<small>BASE</small></span>'
                elif pos in visited:
                    content = '<span class="rb-dot" aria-hidden="true"></span>'

            cells.append(
                f'<div class="{" ".join(cls)}" data-row="{r}" data-col="{c}" aria-label="{label}">{content}</div>'
            )

    grid_html = f'<div class="rb-grid" role="group" aria-label="Tabuleiro 4 por 4">{"".join(cells)}</div>'

    if done:
        medals = "".join(
            f'<span class="rb-medal">✓ {idx}. {lvl_item["title"]}</span>'
            for idx, lvl_item in enumerate(LEVELS, 1)
        )
        return (
            '<section class="rb-stage rb-done-stage">'
            f'<div class="rb-head"><b>ROTA DO ROBÔ</b><span>{heading}</span></div>'
            '<div class="rb-result-layout">'
            f"{grid_html}"
            '<div class="rb-victory">'
            '<div class="rb-scene">'
            '<div class="rb-bubbles">'
            '<span class="rb-bubble visitor">Mandou bem!</span>'
            '<span class="rb-bubble bot">BIP-BOP! 100%</span>'
            "</div>"
            '<div class="rb-actors">'
            '<img class="pixel rb-actor-visitor" src="/assets/pocket/visitante.png?v=3" alt="Visitante comemorando com o robô">'
            '<span class="rb-spark" aria-hidden="true">★</span>'
            '<img class="pixel rb-actor-bot" src="/assets/web/room10.png" alt="Robô recarregado na base">'
            "</div>"
            '<div class="rb-floor" aria-hidden="true"></div>'
            "</div>"
            '<div class="rb-charge-box">'
            '<div class="rb-charge-top"><span>BASE DE RECARGA</span><b>100%</b></div>'
            '<div class="rb-charge-bar"><i></i></div>'
            "</div>"
            f'<div class="rb-medals">{medals}</div>'
            "</div></div></section>"
        )

    queue = state["queue"]
    if queue:
        chips = "".join(
            f'<span class="rb-step" data-step="{i - 1}"><small>{i}</small>{DIRS[d][0]}</span>'
            for i, d in enumerate(queue, 1)
        )
    else:
        chips = '<span class="rb-empty">Clique nas setas abaixo para montar a rota</span>'

    plan = escape(
        json.dumps(
            {
                "start": list(start),
                "goal": list(goal),
                "walls": [list(w) for w in walls],
                "queue": list(queue),
            },
            separators=(",", ":"),
        ),
        quote=True,
    )

    pad = (
        '<div class="rb-pad">'
        '<div class="rb-dpad">'
        '<span class="rb-spacer" aria-hidden="true"></span>'
        '<button class="rb-dir" data-act="pick/0" aria-label="Cima">↑</button>'
        '<span class="rb-spacer" aria-hidden="true"></span>'
        '<button class="rb-dir" data-act="pick/1" aria-label="Esquerda">←</button>'
        '<button class="rb-dir" data-act="pick/2" aria-label="Baixo">↓</button>'
        '<button class="rb-dir" data-act="pick/3" aria-label="Direita">→</button>'
        "</div>"
        '<div class="rb-actions">'
        '<button class="rb-run" data-act="pick/6">▶ Executar</button>'
        '<div class="rb-subactions">'
        '<button class="rb-tool" data-act="pick/4">⌫ Apagar</button>'
        '<button class="rb-tool" data-act="pick/5">Limpar</button>'
        "</div></div></div>"
    )

    return (
        f'<section class="rb-stage" data-plan="{plan}"><div class="rb-head"><b>ROTA DO ROBÔ</b>'
        f'<span>{heading}</span></div>'
        f'<div class="rb-layout">{grid_html}'
        f'<div class="rb-panel">'
        f'<div class="rb-queue-box"><small>ROTA ({len(queue)}/{MAX_STEPS})</small>'
        f'<div class="rb-queue">{chips}</div></div>'
        f"{pad}</div></div></section>"
    )
