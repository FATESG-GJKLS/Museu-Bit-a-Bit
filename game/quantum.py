"""Oficina da 10ª sala: Laboratório Quântico (qubits e criostato supercondutor)."""
from html import escape

ACTIONS = (
    ("Resfriar criostato", "Baixar para 15 mK"),
    ("Fechar blindagem", "Isolar ruído externo"),
    ("Superposição (H)", "Colocar Q1 em |0⟩+|1⟩"),
    ("Entrelaçar (CNOT)", "Conectar Q1 e Q2"),
    ("Medir qubits", "Ler resultado final"),
)


def initial():
    return dict(cooled=False, shielded=False, superposed=False, entangled=False, measured=False)


def choices(state):
    return [label for label, _ in ACTIONS]


def play(state, index):
    if state["measured"]:
        return True, "Medição quântica concluída: estado |11⟩ confirmado.", False

    if index == 0:
        if state["cooled"]:
            return False, "O criostato já está em 15 mK (estado supercondutor). Siga para o próximo passo.", True
        state["cooled"] = True
        return False, "Criostato resfriado a 15 mK! Os circuitos atingiram estado supercondutor.", False

    if index == 1:
        if not state["cooled"]:
            return False, "Resfrie primeiro o criostato até 15 mK antes de fechar a blindagem do chip.", True
        if state["shielded"]:
            return False, "A blindagem magnética já está fechada protegendo os qubits.", True
        state["shielded"] = True
        return False, "Blindagem fechada! O chip está isolado de vibrações e interferências.", False

    if index == 2:
        if not state["cooled"] or not state["shielded"]:
            return False, "Decoerência! Sem frio extremo (15 mK) e blindagem fechada, o ruído destrói a superposição.", True
        if state["superposed"]:
            return False, "Q1 já está em superposição. Agora aplique o entrelaçamento (CNOT) com Q2.", True
        state["superposed"] = True
        return False, "Porta Hadamard aplicada: Q1 entrou em superposição (|0⟩ + |1⟩).", False

    if index == 3:
        if not state["superposed"]:
            return False, "Coloque Q1 em superposição primeiro com a porta H para criar um par entrelaçado.", True
        if state["entangled"]:
            return False, "Q1 e Q2 já estão entrelaçados. Agora faça a medição do resultado.", True
        state["entangled"] = True
        return False, "Porta CNOT aplicada: Q1 e Q2 agora formam um par entrelaçado (|00⟩ + |11⟩)!", False

    if not state["entangled"]:
        return False, "Complete a preparação (criostato, blindagem, superposição e entrelaçamento) antes de medir.", True
    state["measured"] = True
    return True, "Medição concluída! O par entrelaçado colapsou em |11⟩ com sucesso.", False


def guide(state):
    if not state["cooled"]:
        return "Passo 1/5: resfrie o criostato até 15 mK para que o chip opere em estado supercondutor."
    if not state["shielded"]:
        return "Passo 2/5: feche a blindagem magnética para evitar que o ruído externo destrua os qubits."
    if not state["superposed"]:
        return "Passo 3/5: aplique a porta Hadamard (H) para colocar o qubit Q1 em superposição."
    if not state["entangled"]:
        return "Passo 4/5: aplique a porta CNOT para entrelaçar Q1 e Q2."
    return "Passo 5/5: meça o registrador quântico para ler o resultado do experimento."


def board(state, done=False):
    cooled = True if done else state["cooled"]
    shielded = True if done else state["shielded"]
    superposed = True if done else state["superposed"]
    entangled = True if done else state["entangled"]
    measured = True if done else state["measured"]

    temp_text = "0,015 K (15 mK)" if cooled else "300 K (ambiente)"
    shield_text = "Isolada" if shielded else "Aberta"
    q1 = "|1⟩" if measured else ("|0⟩ + |1⟩" if superposed else "|0⟩")
    q2 = "|1⟩" if measured else ("Entrelaçado" if entangled else "|0⟩")
    link = "Medido · |11⟩" if measured else ("Par |00⟩ + |11⟩" if entangled else "Independentes")

    step_done = sum((cooled, shielded, superposed, entangled, measured))
    heading = "Experimento concluído" if done else f"Preparação {step_done}/5"

    flags = (cooled, shielded, superposed, entangled, measured)
    controls = ""
    if not done:
        btns = []
        for i, (label, detail) in enumerate(ACTIONS):
            used = flags[i]
            cls = "q-btn done" if used else "q-btn"
            status = "Concluído" if used else detail
            aria = f"{label}: {status}"
            btns.append(
                f'<button class="{cls}" data-act="pick/{i}" aria-label="{escape(aria, quote=True)}">'
                f'<b>{escape(label)}</b><small>{escape(status)}</small></button>'
            )
        controls = f'<div class="q-controls">{"".join(btns)}</div>'

    return (
        f'<section class="q-lab"><div class="q-head"><b>CRIOSTATO QUÂNTICO · 2019</b><span>{heading}</span></div>'
        '<div class="q-metrics">'
        f'<div class="q-metric {"ok" if cooled else ""}"><small>TEMPERATURA</small><strong>{temp_text}</strong></div>'
        f'<div class="q-metric {"ok" if shielded else ""}"><small>BLINDAGEM</small><strong>{shield_text}</strong></div>'
        '</div>'
        '<div class="q-qubits">'
        f'<div class="q-node {"super" if superposed else ""} {"final" if measured else ""}"><small>QUBIT Q1</small><strong>{q1}</strong></div>'
        f'<div class="q-link {"on" if entangled else ""}"><span>{link}</span></div>'
        f'<div class="q-node {"super" if entangled else ""} {"final" if measured else ""}"><small>QUBIT Q2</small><strong>{q2}</strong></div>'
        '</div>'
        f'{controls}</section>'
    )
