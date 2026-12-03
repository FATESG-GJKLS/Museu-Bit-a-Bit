"""Oficinas brasileiras: regras e interface isoladas dos jogos originais."""
from html import escape

WEIGHTS = (128, 64, 32, 16, 8, 4, 2, 1)
TARGETS = (45, 137, 203)
MESSAGES = ("TESTE DE ENTRADA 1972", "DADOS RECEBIDOS", "SAIDA CONFIRMADA")
KEYS = tuple("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789") + ("SPACE", "BACKSPACE", "ENTER")
KEY_LABELS = {"SPACE": "Espaço", "BACKSPACE": "Apagar", "ENTER": "Confirmar linha"}


def initial(kind):
    if kind == 8:
        return dict(bits=[0]*8, stage=0)
    return dict(line=0, typed="", printed=[])


def value(bits):
    return sum(bit * weight for bit, weight in zip(bits, WEIGHTS))


def bits_for(number):
    return [int(bool(number & weight)) for weight in WEIGHTS]


def choices(kind, state):
    if kind == 8:
        return [f"Chave {i+1}" for i in range(8)] + ["Confirmar registrador"]
    return [KEY_LABELS.get(key, key) for key in KEYS]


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
    line = state["line"]
    if line >= len(MESSAGES):
        return True, "Teletipo concluído.", False
    key = KEYS[index]
    target = MESSAGES[line]
    if key == "BACKSPACE":
        state["typed"] = state["typed"][:-1]
        return False, "Correção feita. Continue digitando.", False
    if key == "ENTER":
        if state["typed"] != target:
            return False, "A linha ainda não corresponde à mensagem. Use Apagar para corrigir.", True
        state["printed"].append(state["typed"])
        state["typed"] = ""
        state["line"] += 1
        if state["line"] == len(MESSAGES):
            return True, "Três mensagens conferidas e impressas no papel!", False
        return False, "Linha impressa. Digite a próxima mensagem.", False
    if len(state["typed"]) >= len(target):
        return False, "A linha está cheia. Confirme ou apague para corrigir.", True
    state["typed"] += " " if key == "SPACE" else key
    if not target.startswith(state["typed"]):
        return False, "Caractere incorreto. Use Apagar para corrigir a linha.", True
    if state["typed"] == target:
        return False, "Mensagem completa! Confirme a linha para imprimir.", False
    return False, "Caractere recebido pelo teletipo.", False


def guide(kind, state):
    if kind == 8:
        return ("Cada chave vale uma potência de dois. Acione as chaves até atingir o objetivo.",
                "Três chaves estão incorretas. Compare o valor atual com o objetivo e corrija.",
                "Calcule 93 + 110 e represente o resultado. Os pesos das chaves estão ocultos.")[min(state["stage"], 2)]
    return "Digite a mensagem usando o teclado físico ou os botões. Apagar corrige a última letra; Confirmar linha imprime a mensagem."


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
    line = state["line"]
    printed = "".join(f'<div>› {escape(message)}</div>' for message in state["printed"])
    if done or line >= len(MESSAGES):
        return (f'<section class="teletype"><div class="br-heading"><b>PATINHO FEIO — POLI USP</b><span>3/3 linhas</span></div>'
                f'<div class="br-paper"><b>REGISTRO IMPRESSO</b>{printed}</div></section>')
    target = MESSAGES[line]
    typed = state["typed"]
    pending = "".join(f'<span class="{"br-wrong" if char != target[i] else ""}">{escape(char)}</span>'
                      for i, char in enumerate(typed))
    keyboard = []
    for key in "1234567890QWERTYUIOPASDFGHJKLZXCVBNM":
        keyboard.append(f'<button data-act="pick/{KEYS.index(key)}" data-key="{key}">{key}</button>')
    for key in ("SPACE", "BACKSPACE", "ENTER"):
        keyboard.append(f'<button class="br-special" data-act="pick/{KEYS.index(key)}" data-key="{key}">{KEY_LABELS[key]}</button>')
    return (f'<section class="teletype" data-typing><div class="br-heading"><b>PATINHO FEIO — POLI USP</b><span>Linha {line+1}/3</span></div>'
            f'<div class="br-display"><small>MENSAGEM A TRANSMITIR</small><strong class="br-message">{escape(target)}</strong></div>'
            f'<div class="br-paper"><b>REGISTRO IMPRESSO</b>{printed}<div class="br-pending">› {pending}<span aria-hidden="true">_</span></div></div>'
            f'<div class="br-keyboard">{"".join(keyboard)}</div></section>')
