"""Oficina da 10ª sala: Laboratório Quântico (3 desafios guiados sobre qubits)."""
from html import escape

STAGES = (
    (
        "Resfriamento extremo",
        "O calor faz os qubits perderem a informação. O que o laboratório precisa ligar para estabilizar o chip quântico?",
        (
            "Ventoinha comum de computador",
            "Criostato perto do zero absoluto (-273 °C)",
            "Bateria extra de celular",
        ),
        1,
        "Criostato ativado! A -273 °C, o circuito fica supercondutor e os qubits estabilizam.",
    ),
    (
        "Superposição quântica",
        "Um bit clássico testa um caminho por vez (A, B, C, D). Qual recurso do qubit permite explorar os quatro caminhos juntos?",
        (
            "Superposição (combinar 0 e 1 ao mesmo tempo)",
            "Aumentar o brilho do monitor",
            "Instalar um teclado maior",
        ),
        0,
        "Superposição ativada! Os qubits exploram os quatro caminhos simultaneamente.",
    ),
    (
        "Medição do resultado",
        "O cálculo quântico terminou! Como transformamos o estado dos qubits em uma resposta legível na tela?",
        (
            "Aquecer o chip de volta",
            "Desligar o criostato antes de ler",
            "Fazer a medição final dos qubits",
        ),
        2,
        "Medição concluída! O caminho C foi encontrado e exibido no painel do laboratório.",
    ),
)


def initial():
    return dict(stage=0)


def choices(state):
    stage = min(state["stage"], len(STAGES) - 1)
    return list(STAGES[stage][2])


def play(state, index):
    stage = state["stage"]
    if stage >= len(STAGES):
        return True, "Experimento quântico concluído!", False
    _, _, options, correct, ok_msg = STAGES[stage]
    if index != correct:
        hints = (
            "Pense no que elimina o calor e a vibração: um chip quântico precisa de frio extremo.",
            "Enquanto o bit comum escolhe 0 ou 1, o qubit usa superposição para combinar os dois.",
            "Para obter um número ou caminho concreto no final do cálculo, é preciso medir os qubits.",
        )
        return False, f'"{options[index]}" não resolve esta etapa. {hints[stage]}', True
    state["stage"] += 1
    return state["stage"] == len(STAGES), ok_msg, False


def guide(state):
    stage = state["stage"]
    if stage >= len(STAGES):
        return "Experimento finalizado! Os qubits completaram o cálculo no criostato."
    return f"Etapa {stage + 1}/3: leia a situação no laboratório e escolha a ação correta."


def board(state, done=False):
    stage = len(STAGES) if done else state["stage"]
    cooled = stage >= 1
    superposed = stage >= 2
    measured = stage >= 3

    temp_label = "-273 °C · Estável ✓" if cooled else "25 °C · Muito quente"
    mode_label = (
        "Caminho C encontrado ✓"
        if measured
        else ("4 caminhos juntos (A B C D)" if superposed else "Aguardando resfriamento")
    )
    paths = "".join(
        f'<span class="q-path {"found" if measured and p == "C" else ("active" if superposed and not measured else "")}">{p}</span>'
        for p in ("A", "B", "C", "D")
    )

    body = (
        f'<section class="q-lab"><div class="q-head"><b>LABORATÓRIO QUÂNTICO · 2019</b>'
        f'<span>{"3/3 concluídas" if measured else f"Etapa {stage + 1}/3"}</span></div>'
        '<div class="q-metrics">'
        f'<div class="q-metric {"ok" if cooled else ""}"><small>TEMPERATURA DO CHIP</small><strong>{temp_label}</strong></div>'
        f'<div class="q-metric {"ok" if superposed else ""}"><small>MODO DOS QUBITS</small><strong>{mode_label}</strong></div>'
        '</div>'
        f'<div class="q-paths" aria-label="Caminhos do teste">{paths}</div>'
    )

    if done or measured:
        steps = "".join(f"<li>✓ {escape(item[0])}</li>" for item in STAGES)
        return body + f'<ul class="q-done">{steps}</ul></section>'

    title, prompt, options, _, _ = STAGES[stage]
    btns = "".join(
        f'<button class="q-btn" data-act="pick/{i}">{escape(opt)}</button>'
        for i, opt in enumerate(options)
    )
    return (
        body
        + f'<div class="q-question"><small>DESAFIO {stage + 1} DE {len(STAGES)} · {escape(title.upper())}</small>'
        + f'<p>{escape(prompt)}</p></div>'
        + f'<div class="q-controls">{btns}</div></section>'
    )
