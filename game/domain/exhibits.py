"""Implementações polimórficas das 10 oficinas (subclasses de Exhibit com funções puras)."""

from copy import deepcopy

from .base import Exhibit, PlayOutcome
from .catalog import ROOM_ORDER

# --- Constantes imutáveis das oficinas ---

LOOM_PATTERN: tuple[tuple[int, ...], ...] = (
    (0, 0, 1, 1, 0, 0),
    (0, 1, 1, 1, 1, 0),
    (1, 1, 0, 0, 1, 1),
    (0, 1, 1, 1, 1, 0),
    (0, 0, 1, 1, 0, 0),
)
LOOM_ROWS = len(LOOM_PATTERN)
LOOM_COLS = len(LOOM_PATTERN[0])

ENIAC_TASKS: tuple[tuple[int, str, str], ...] = (
    (0, "Troque a válvula", "Vá ao painel 1 · ENERGIA e interaja para trocar a válvula apagada."),
    (1, "Ajuste a chave para 3", "No painel 2 · CONTROLE, cada interação gira a chave uma posição."),
    (2, "Pegue o cabo A", "Vá ao painel 3 · ENTRADA. Interaja para pegar o cabo dos dados."),
    (3, "Ligue A ao cálculo", "Leve o cabo A ao painel 4 · CÁLCULO e interaja para conectar."),
    (3, "Pegue o cabo B", "Ainda no painel 4 · CÁLCULO, pegue o cabo que leva o resultado."),
    (4, "Ligue B à saída", "Leve o cabo B ao painel 5 · SAÍDA e interaja para conectar."),
    (4, "Execute o programa", "No painel 5 · SAÍDA, interaja para imprimir a tabela de cálculo."),
)
ENIAC_PANELS: tuple[str, ...] = ("ENERGIA", "CONTROLE", "ENTRADA", "CÁLCULO", "SAÍDA")
ENIAC_TABLE: tuple[tuple[int, int], ...] = tuple((x, 2 * x + 1) for x in range(1, 5))

TUBE_TEMPS: tuple[int, ...] = (72, 96, 64, 88)
WAFER_BLOCKS: tuple[tuple[str, str, str], ...] = (
    ("chave", "Chave", "Transistor comuta 0 e 1"),
    ("saida", "Saída", "Entrega o sinal processado"),
    ("energia", "Energia", "Alimenta o circuito"),
    ("entrada", "Entrada", "Recebe o sinal elétrico"),
)
WAFER_ORDER: tuple[int, ...] = (2, 3, 0, 1)

ZEZINHO_WEIGHTS: tuple[int, ...] = (128, 64, 32, 16, 8, 4, 2, 1)
ZEZINHO_TARGETS: tuple[int, ...] = (45, 137, 203)

PATINHO_TAPE: tuple[tuple[str, tuple[int, ...], str], ...] = (
    ("Somar +3", (1, 0, 1, 1), "Soma 3"),
    ("Guardar", (1, 1, 0, 0), "Salva na saída"),
    ("Colocar 5", (0, 1, 0, 1), "Começa com 5"),
)
PATINHO_ORDER: tuple[int, ...] = (2, 0, 1)

MICRO_PARTS: tuple[str, ...] = ("Processador", "Memória", "Teclado", "Monitor")
MICRO_SLOTS: tuple[str, ...] = ("Soquete da CPU", "Banco de RAM", "Entrada de teclado", "Saída de vídeo")
MICRO_SLOT_ORDER: tuple[int, ...] = (2, 3, 1, 0)

NET_WIDTH = 4
NET_DEVICES: dict[int, tuple[str, tuple[int, ...]]] = {
    0: ("PC origem", (1,)),
    3: ("Roteador", (3, 2)),
    8: ("Servidor", (0, 1)),
    11: ("PC destino", (3,)),
}
NET_CABLES: tuple[int, ...] = (1, 2, 4, 5, 6, 7, 9, 10)
NET_ELBOWS: tuple[int, ...] = (4, 7)
NET_START: tuple[int, ...] = (0, 1, 2, 0, 0, 1, 0, 0)
NET_DIRECTIONS: tuple[str, ...] = ("cima", "direita", "baixo", "esquerda")

URNA_BALLOTS: tuple[str, ...] = ("99", "98", "branco")
URNA_OPTIONS: tuple[str, ...] = (
    "Dois de Tear e um em branco",
    "Um de Tear e dois de Chip",
    "Um de Tear, um de Chip e um em branco",
    "Dois de Chip e um em branco",
)

PHONE_PARTS: tuple[str, ...] = ("Câmera", "Memória flash", "Bateria", "Acelerômetro")
PHONE_CHECKS: tuple[tuple[str, str, int, str], ...] = (
    ("Alimentação", "A bancada retirou o cabo USB. Qual peça mantém o aparelho ligado?", 2, "O aparelho recebeu energia da bateria."),
    ("Captura", "Aponte o componente que converte a luz da vitrine em dados para a fotografia.", 0, "O sensor da câmera capturou a imagem."),
    ("Rotação", "O visitante virou o aparelho de lado. Qual sensor percebe a mudança de orientação pela gravidade?", 3, "O acelerômetro mediu a direção da gravidade."),
    ("Gravação", "Guarde a foto para a próxima visita, mesmo depois de desligar o aparelho.", 1, "A foto ficou gravada na memória flash."),
)

ROBOT_GRID = 4
ROBOT_MAX_STEPS = 10
ROBOT_DIRS: tuple[tuple[str, str, int, int], ...] = (
    ("↑", "Cima", -1, 0),
    ("←", "Esquerda", 0, -1),
    ("↓", "Baixo", 1, 0),
    ("→", "Direita", 0, 1),
)
ROBOT_LEVELS: tuple[dict, ...] = (
    {"title": "Curva na oficina", "start": (3, 0), "goal": (1, 2), "walls": ((1, 1), (2, 1))},
    {"title": "Desvio no corredor", "start": (3, 0), "goal": (0, 3), "walls": ((0, 1), (1, 1), (1, 3), (3, 1))},
    {"title": "Pista com sensores", "start": (3, 0), "goal": (0, 0), "walls": ((0, 3), (1, 0), (1, 1), (2, 3), (3, 1))},
)


# --- Funções puras de apoio ---


def binary_value(bits: list[int] | tuple[int, ...]) -> int:
    """Converte um vetor de 8 bits em seu valor decimal (função pura)."""
    return sum(bit * weight for bit, weight in zip(bits, ZEZINHO_WEIGHTS))


def network_ports(cell: int, turns: list[int] | tuple[int, ...]) -> tuple[int, ...]:
    """Retorna os lados conectados (0=N, 1=L, 2=S, 3=O) de uma célula da grade de rede."""
    if cell in NET_DEVICES:
        return NET_DEVICES[cell][1]
    rotation = turns[NET_CABLES.index(cell)]
    shape = (0, 1) if cell in NET_ELBOWS else (0, 2)
    return tuple((side + rotation) % 4 for side in shape)


def network_trace(turns: list[int] | tuple[int, ...]) -> list[int]:
    """Percorre o caminho do sinal a partir do PC de origem (função pura)."""
    path = [0]
    incoming = None
    while path[-1] != 11:
        cell = path[-1]
        direction = next(side for side in network_ports(cell, turns) if side != incoming)
        row, col = divmod(cell, NET_WIDTH)
        dr, dc = ((-1, 0), (0, 1), (1, 0), (0, -1))[direction]
        row, col = row + dr, col + dc
        other = row * NET_WIDTH + col
        incoming = (direction + 2) % 4
        if not (0 <= row < 3 and 0 <= col < NET_WIDTH) or other in path or incoming not in network_ports(other, turns):
            break
        path.append(other)
    return path


def network_is_complete(path: list[int]) -> bool:
    """Verifica se o sinal percorreu os quatro equipamentos na ordem esperada."""
    return [cell for cell in path if cell in NET_DEVICES] == [0, 3, 8, 11]


# --- 10 subclasses polimórficas de Exhibit ---


class LoomExhibit(Exhibit):
    """Sala 01 (1804): Tear de Cartões perfurados."""

    kind = 1

    def initial_state(self) -> dict:
        return {"cells": [[0] * LOOM_COLS for _ in range(LOOM_ROWS)], "cursor": 0}

    def normalize_state(self, state: dict) -> dict:
        if not isinstance(state, dict):
            return self.initial_state()
        cells = state.get("cells")
        valid = (
            isinstance(cells, list)
            and len(cells) == LOOM_ROWS
            and all(
                isinstance(row, list)
                and len(row) == LOOM_COLS
                and all(type(value) is int and value in (0, 1) for value in row)
                for row in cells
            )
        )
        if not valid:
            return self.initial_state()
        cursor = state.get("cursor", 0)
        if type(cursor) is not int or not 0 <= cursor < LOOM_ROWS * LOOM_COLS:
            cursor = 0
        return {"cells": [row[:] for row in cells], "cursor": cursor}

    def is_complete(self, state: dict) -> bool:
        normalized = self.normalize_state(state)
        return all(tuple(row) == target for row, target in zip(normalized["cells"], LOOM_PATTERN))

    def choices(self, state: dict) -> tuple[str, ...]:
        return tuple(f"Furo {index + 1}" for index in range(LOOM_ROWS * LOOM_COLS))

    def guide_text(self, state: dict) -> str:
        return "Perfure as posições escuras do molde."

    def apply_move(self, state: dict, choice_index: int) -> PlayOutcome:
        next_state = self.normalize_state(state)
        next_state["cursor"] = choice_index
        cells = next_state["cells"]
        woven = [tuple(row) == target for row, target in zip(cells, LOOM_PATTERN)]
        row, col = divmod(choice_index, LOOM_COLS)

        if woven[row]:
            return PlayOutcome(
                next_state,
                False,
                "Esta linha já foi tecida. Siga para uma linha sem o selo OK.",
                is_mistake=True,
                next_focus=choice_index,
            )

        cells[row][col] ^= 1
        if tuple(cells[row]) == LOOM_PATTERN[row]:
            woven[row] = True
            if all(woven):
                return PlayOutcome(
                    next_state,
                    True,
                    "Estampa pronta! Você deu instruções ao tear, furo por furo.",
                    is_mistake=False,
                    next_focus=0,
                )
            next_row = next((r for r in range(row + 1, LOOM_ROWS) if not woven[r]), None)
            if next_row is None:
                next_row = next(r for r in range(LOOM_ROWS) if not woven[r])
            next_state["cursor"] = next_row * LOOM_COLS
            return PlayOutcome(
                next_state,
                False,
                f"Linha {row + 1} tecida! O cartão avança para a próxima linha.",
                is_mistake=False,
                next_focus=next_state["cursor"],
            )

        if cells[row][col] != LOOM_PATTERN[row][col]:
            expected = "perfurada" if LOOM_PATTERN[row][col] else "fechada"
            return PlayOutcome(
                next_state,
                False,
                f"Compare com o modelo: esta posição deve ficar {expected}. Aperte de novo.",
                is_mistake=True,
                next_focus=choice_index,
            )

        remaining = sum(a != b for a, b in zip(cells[row], LOOM_PATTERN[row]))
        return PlayOutcome(
            next_state,
            False,
            f"Furo no lugar certo. Faltam {remaining} ajustes nesta linha.",
            is_mistake=False,
            next_focus=choice_index,
        )


class EniacExhibit(Exhibit):
    """Sala 02 (1945): Operador do ENIAC com válvulas, chave e cabos."""

    kind = 2

    def initial_state(self) -> dict:
        return {"station": 0, "step": 0, "knob": 0}

    def normalize_state(self, state: dict) -> dict:
        if not isinstance(state, dict):
            return self.initial_state()
        station = state.get("station", 0)
        step = state.get("step", 0)
        knob = state.get("knob", 0)
        if (
            type(station) is not int
            or not 0 <= station < len(ENIAC_PANELS)
            or type(step) is not int
            or not 0 <= step <= len(ENIAC_TASKS)
            or type(knob) is not int
            or not 0 <= knob <= 3
        ):
            return self.initial_state()
        if (step == 0 and knob != 0) or (step == 1 and knob == 3) or (step >= 2 and knob != 3):
            return self.initial_state()
        return {"station": station, "step": step, "knob": knob}

    def is_complete(self, state: dict) -> bool:
        return self.normalize_state(state)["step"] == len(ENIAC_TASKS)

    def current_task(self, state: dict) -> tuple[int, str, str]:
        step = self.normalize_state(state)["step"]
        return ENIAC_TASKS[min(step, len(ENIAC_TASKS) - 1)]

    def choices(self, state: dict) -> tuple[str, ...]:
        return ENIAC_PANELS

    def guide_text(self, state: dict) -> str:
        normalized = self.normalize_state(state)
        task = self.current_task(normalized)
        return f"Etapa {normalized['step'] + 1}/7 · {task[2]}"

    def apply_move(self, state: dict, choice_index: int) -> PlayOutcome:
        next_state = self.normalize_state(state)
        next_state["station"] = choice_index
        step = next_state["step"]

        if step == len(ENIAC_TASKS):
            return PlayOutcome(next_state, True, "Tabela pronta: 3, 5, 7 e 9. Programa executado!", next_focus=0)

        expected, _, guide = ENIAC_TASKS[step]
        if choice_index != expected:
            if step in (3, 5):
                cable = "A" if step == 3 else "B"
                next_state["step"] = step - 1
                return PlayOutcome(
                    next_state,
                    False,
                    f"Cabo {cable}: destino é o painel {expected + 1}. Ele voltou à origem; pegue-o de novo.",
                    is_mistake=True,
                    next_focus=choice_index,
                )
            return PlayOutcome(
                next_state,
                False,
                f"Vamos por partes: {guide}",
                is_mistake=True,
                next_focus=choice_index,
            )

        if step == 1:
            next_state["knob"] = (next_state["knob"] + 1) % 4
            if next_state["knob"] != 3:
                return PlayOutcome(
                    next_state,
                    False,
                    f"Chave em {next_state['knob']}. A receita pede 3; interaja novamente, sem pressa.",
                    is_mistake=False,
                    next_focus=choice_index,
                )

        messages = (
            "Válvula nova! Agora vá ao painel 2 · CONTROLE e ajuste a chave para 3.",
            "Chave em 3: configuração pronta. Vá ao painel 3 · ENTRADA e pegue o cabo A.",
            "Cabo A em mãos. O destino é o painel 4 · CÁLCULO.",
            "Cabo A conectado. Dados chegaram ao cálculo. Pegue o cabo B neste painel.",
            "Cabo B em mãos. O destino é o painel 5 · SAÍDA.",
            "Cabo B conectado. Falta executar o programa neste painel.",
            "Tabela pronta: 3, 5, 7 e 9. Você programou uma máquina com as mãos!",
        )
        next_state["step"] = step + 1
        completed = next_state["step"] == len(ENIAC_TASKS)
        return PlayOutcome(
            next_state,
            completed,
            messages[step],
            is_mistake=False,
            next_focus=0 if completed else choice_index,
        )


class ShrinkExhibit(Exhibit):
    """Sala 03 (1947): Encolhe-Máquina — válvulas, silício e circuito integrado."""

    kind = 3

    def initial_state(self) -> dict:
        return {"modules": [0, 0, 0, 0], "etched": [], "chip": False}

    def normalize_state(self, state: dict) -> dict:
        if not isinstance(state, dict):
            return self.initial_state()
        modules = state.get("modules")
        if not (isinstance(modules, list) and len(modules) == 4 and all(type(m) is int and m in (0, 1) for m in modules)):
            return self.initial_state()
        etched = state.get("etched", [])
        if not (isinstance(etched, list) and all(type(e) is int and 0 <= e < len(WAFER_BLOCKS) for e in etched)):
            etched = []
        return {
            "modules": modules[:],
            "etched": list(dict.fromkeys(etched)),
            "chip": bool(state.get("chip", False)),
        }

    def choices(self, state: dict) -> tuple[str, ...]:
        normalized = self.normalize_state(state)
        if not all(normalized["modules"]):
            return tuple(
                f"Transistor {i + 1}" if bit else f"Válvula {i + 1} ({TUBE_TEMPS[i]}°C)"
                for i, bit in enumerate(normalized["modules"])
            )
        if len(normalized["etched"]) < len(WAFER_ORDER):
            return tuple(f"Gravar {name}" for _, name, _ in WAFER_BLOCKS)
        return ("Integrar em 1 chip",)

    def guide_text(self, state: dict) -> str:
        normalized = self.normalize_state(state)
        if not all(normalized["modules"]):
            return "Clique sempre na válvula MAIS QUENTE para trocá-la por um transistor."
        if len(normalized["etched"]) < len(WAFER_ORDER):
            next_name = WAFER_BLOCKS[WAFER_ORDER[len(normalized["etched"])]][1]
            return f"Grave as trilhas no silício na ordem do sinal elétrico (próximo: {next_name})."
        return "Todos os blocos estão gravados! Pressione para encapsular tudo em um único chip."

    def apply_move(self, state: dict, choice_index: int) -> PlayOutcome:
        next_state = self.normalize_state(state)
        modules = next_state["modules"]
        etched = next_state["etched"]

        if not all(modules):
            if modules[choice_index]:
                return PlayOutcome(
                    next_state,
                    False,
                    "Este módulo já usa transistor. Troque a válvula mais quente.",
                    is_mistake=True,
                )
            hottest = max((i for i, bit in enumerate(modules) if not bit), key=lambda i: TUBE_TEMPS[i])
            if choice_index != hottest:
                return PlayOutcome(
                    next_state,
                    False,
                    f"A válvula {hottest + 1} está mais quente ({TUBE_TEMPS[hottest]}°C)! "
                    "Troque sempre a mais quente primeiro para evitar superaquecimento.",
                    is_mistake=True,
                )
            modules[choice_index] = 1
            if all(modules):
                return PlayOutcome(
                    next_state,
                    False,
                    "Todas as válvulas viraram transistores! Agora grave as trilhas na pastilha de silício.",
                )
            return PlayOutcome(
                next_state,
                False,
                f"Válvula de {TUBE_TEMPS[choice_index]}°C trocada por transistor! O calor caiu; procure a próxima mais quente.",
            )

        if len(etched) < len(WAFER_ORDER):
            if choice_index in etched:
                return PlayOutcome(
                    next_state,
                    False,
                    "Este bloco já foi gravado no silício. Escolha o próximo do fluxo.",
                    is_mistake=True,
                )
            step = len(etched)
            if choice_index != WAFER_ORDER[step]:
                hints = (
                    "Comece pela Energia para alimentar o circuito na pastilha.",
                    "Com energia pronta, o circuito precisa receber dados: grave Entrada.",
                    "Depois da entrada, o transistor processa o sinal: grave Chave.",
                    "Por fim, leve o resultado para fora: grave Saída.",
                )
                return PlayOutcome(next_state, False, hints[step], is_mistake=True)
            etched.append(choice_index)
            _, name, desc = WAFER_BLOCKS[choice_index]
            if len(etched) == len(WAFER_ORDER):
                return PlayOutcome(next_state, False, "Trilhas gravadas no silício! Agora clique em Integrar em 1 chip.")
            return PlayOutcome(next_state, False, f"Bloco {name} gravado na pastilha ({desc.lower()}).")

        next_state["chip"] = True
        return PlayOutcome(
            next_state,
            True,
            "Os quatro módulos e suas trilhas cabem agora em um único circuito integrado!",
        )


class ZezinhoExhibit(Exhibit):
    """Sala 04 (1961): Painel binário do Zezinho (ITA)."""

    kind = 8

    def initial_state(self) -> dict:
        return {"bits": [0] * 8, "stage": 0}

    def normalize_state(self, state: dict) -> dict:
        if not isinstance(state, dict):
            return self.initial_state()
        bits = state.get("bits")
        stage = state.get("stage", 0)
        if not (isinstance(bits, list) and len(bits) == 8 and all(type(b) is int and b in (0, 1) for b in bits)):
            return self.initial_state()
        if type(stage) is not int or not 0 <= stage <= len(ZEZINHO_TARGETS):
            stage = 0
        return {"bits": bits[:], "stage": stage}

    def choices(self, state: dict) -> tuple[str, ...]:
        return tuple(f"Chave {i + 1}" for i in range(8)) + ("Confirmar registrador",)

    def guide_text(self, state: dict) -> str:
        guides = (
            "Cada chave vale uma potência de dois. Atinja o objetivo.",
            "Combine os pesos das chaves para formar 137.",
            "Calcule 93 + 110 e ajuste as chaves sem os pesos visíveis.",
        )
        return guides[min(state["stage"], 2)]

    def apply_move(self, state: dict, choice_index: int) -> PlayOutcome:
        next_state = deepcopy(state)
        stage = next_state["stage"]
        if stage >= len(ZEZINHO_TARGETS):
            return PlayOutcome(next_state, True, "Registrador concluído.")
        if choice_index < 8:
            next_state["bits"][choice_index] ^= 1
            return PlayOutcome(next_state, False, f"Registrador atualizado: {binary_value(next_state['bits'])}.")
        if binary_value(next_state["bits"]) != ZEZINHO_TARGETS[stage]:
            return PlayOutcome(
                next_state,
                False,
                "O valor atual ainda não corresponde ao objetivo. Ajuste as chaves.",
                is_mistake=True,
            )
        next_state["stage"] = stage + 1
        if next_state["stage"] == 3:
            return PlayOutcome(
                next_state,
                True,
                "Três operações concluídas. O painel representou o resultado em binário!",
            )
        next_state["bits"] = [0] * 8
        if next_state["stage"] == 1:
            return PlayOutcome(
                next_state,
                False,
                "Rodada 2/3: todas as chaves foram desligadas. Represente 137 em binário.",
            )
        return PlayOutcome(
            next_state,
            False,
            "Último desafio: chaves desligadas! Calcule 93 + 110 e ajuste as chaves sem os pesos visíveis.",
        )


class PatinhoFeioExhibit(Exhibit):
    """Sala 05 (1972): Memória de ferrite do Patinho Feio (Poli-USP)."""

    kind = 9

    def initial_state(self) -> dict:
        return {"mem": [], "pc": 0, "acc": 0, "out": None}

    def normalize_state(self, state: dict) -> dict:
        if not isinstance(state, dict):
            return self.initial_state()
        mem = state.get("mem")
        pc = state.get("pc", 0)
        acc = state.get("acc", 0)
        out = state.get("out")
        if not (isinstance(mem, list) and len(mem) <= len(PATINHO_ORDER) and all(type(i) is int and 0 <= i < len(PATINHO_TAPE) for i in mem)):
            return self.initial_state()
        if type(pc) is not int or not 0 <= pc <= len(PATINHO_ORDER):
            pc = 0
        if type(acc) is not int:
            acc = 0
        if out is not None and type(out) is not int:
            out = None
        return {"mem": mem[:], "pc": pc, "acc": acc, "out": out}

    def choices(self, state: dict) -> tuple[str, ...]:
        if len(state["mem"]) < len(PATINHO_ORDER):
            slot = len(state["mem"]) + 1
            return tuple(f"Carregar {label} na posição {slot}" for label, _, _ in PATINHO_TAPE)
        return (f"Executar posição {state['pc'] + 1}",)

    def guide_text(self, state: dict) -> str:
        slot = len(state["mem"])
        if slot < len(PATINHO_ORDER):
            return f"Escolha qual fita perfurada vai na Posição {slot + 1} para montar o cálculo 5 + 3."
        return f"Clique no botão abaixo para executar a Posição {state['pc'] + 1} do programa."

    def apply_move(self, state: dict, choice_index: int) -> PlayOutcome:
        next_state = deepcopy(state)
        mem = next_state["mem"]

        if len(mem) < len(PATINHO_ORDER):
            slot = len(mem)
            if choice_index in mem:
                return PlayOutcome(
                    next_state,
                    False,
                    "Esta fita já foi colocada na memória. Escolha outra instrução.",
                    is_mistake=True,
                )
            if choice_index != PATINHO_ORDER[slot]:
                if slot == 0:
                    return PlayOutcome(
                        next_state,
                        False,
                        "Para calcular 5 + 3, comece colocando o número inicial (Colocar 5) na Posição 1.",
                        is_mistake=True,
                    )
                return PlayOutcome(
                    next_state,
                    False,
                    "A Posição 1 já tem 5. Antes de guardar o resultado, coloque Somar +3 na Posição 2.",
                    is_mistake=True,
                )
            mem.append(choice_index)
            label = PATINHO_TAPE[choice_index][0]
            if len(mem) == len(PATINHO_ORDER):
                return PlayOutcome(
                    next_state,
                    False,
                    f'"{label}" guardado na Posição 3. Memória pronta! Agora execute passo a passo.',
                )
            return PlayOutcome(
                next_state,
                False,
                f'"{label}" guardado na Posição {slot + 1} da memória. Escolha a fita da Posição {slot + 2}.',
            )

        pc = next_state["pc"]
        if pc >= len(PATINHO_ORDER):
            return PlayOutcome(next_state, True, "Programa concluído na memória de ferrite.")
        if pc == 0:
            next_state["acc"] = 5
            next_state["pc"] = 1
            return PlayOutcome(next_state, False, "Posição 1 executada: o número 5 entrou na conta atual (5).")
        if pc == 1:
            next_state["acc"] = 8
            next_state["pc"] = 2
            return PlayOutcome(next_state, False, "Posição 2 executada: somamos +3 à conta atual (5 + 3 = 8).")
        next_state["out"] = 8
        next_state["pc"] = 3
        return PlayOutcome(next_state, True, "Posição 3 executada: o resultado 8 foi salvo na saída da memória!")


class MicroExhibit(Exhibit):
    """Sala 06 (1977): Monte seu Micro na placa-mãe."""

    kind = 4

    def initial_state(self) -> dict:
        return {"parts": [], "hand": None, "on": False}

    def normalize_state(self, state: dict) -> dict:
        if not isinstance(state, dict):
            return self.initial_state()
        parts = state.get("parts")
        hand = state.get("hand")
        on = bool(state.get("on", False))
        if not (isinstance(parts, list) and all(type(p) is int and 0 <= p < 4 for p in parts)):
            return self.initial_state()
        if hand is not None and (type(hand) is not int or not 0 <= hand < 4):
            hand = None
        return {"parts": list(dict.fromkeys(parts)), "hand": hand, "on": on}

    def choices(self, state: dict) -> tuple[str, ...]:
        if len(state["parts"]) == 4:
            return ("Ligar o micro",)
        return MICRO_PARTS + tuple(MICRO_SLOTS[i] for i in MICRO_SLOT_ORDER)

    def guide_text(self, state: dict) -> str:
        if len(state["parts"]) == 4:
            return "Todas as peças encaixadas! Clique em Ligar o micro."
        if state["hand"] is not None:
            return f"{MICRO_PARTS[state['hand']]} selecionado. Solte ou clique no encaixe certo."
        return "Arraste cada peça da prateleira até o encaixe certo na placa-mãe."

    def apply_move(self, state: dict, choice_index: int) -> PlayOutcome:
        next_state = deepcopy(state)
        if len(next_state["parts"]) == 4:
            next_state["on"] = True
            return PlayOutcome(next_state, True, "Micro ligado! O monitor exibe a mensagem de boas-vindas.")

        if choice_index < 4:
            if choice_index in next_state["parts"]:
                return PlayOutcome(
                    next_state,
                    False,
                    "Essa peça já está instalada na placa-mãe. Escolha outra na prateleira.",
                    is_mistake=True,
                )
            next_state["hand"] = choice_index
            return PlayOutcome(
                next_state,
                False,
                f"{MICRO_PARTS[choice_index]} selecionado. Arraste ou clique no encaixe certo na placa-mãe.",
            )

        target_part = MICRO_SLOT_ORDER[choice_index - 4]
        if target_part in next_state["parts"]:
            return PlayOutcome(
                next_state,
                False,
                f"O encaixe {MICRO_SLOTS[target_part]} já está ocupado.",
                is_mistake=True,
            )
        if next_state["hand"] is None:
            return PlayOutcome(
                next_state,
                False,
                "Primeiro arraste ou clique em uma peça da prateleira abaixo.",
                is_mistake=True,
            )

        held = next_state["hand"]
        next_state["hand"] = None
        if held != target_part:
            return PlayOutcome(
                next_state,
                False,
                f"{MICRO_PARTS[held]} não encaixa em {MICRO_SLOTS[target_part]}. Procure: {MICRO_SLOTS[held]}.",
                is_mistake=True,
            )

        next_state["parts"].append(held)
        tail = (
            "Todas as peças no lugar — agora ligue o micro!"
            if len(next_state["parts"]) == 4
            else "Arraste a próxima peça."
        )
        return PlayOutcome(next_state, False, f"{MICRO_PARTS[held]} encaixado em {MICRO_SLOTS[held]}! {tail}")


class NetworkExhibit(Exhibit):
    """Sala 07 (1990): Rota dos roteadores em grade 4x3."""

    kind = 6

    def initial_state(self) -> dict:
        return {"turns": list(NET_START)}

    def normalize_state(self, state: dict) -> dict:
        if not isinstance(state, dict):
            return self.initial_state()
        turns = state.get("turns")
        if not (isinstance(turns, list) and len(turns) == len(NET_START) and all(type(t) is int for t in turns)):
            return self.initial_state()
        return {"turns": [t % 4 for t in turns]}

    def choices(self, state: dict) -> tuple[str, ...]:
        return tuple(f"Girar cabo {cell + 1}" for cell in NET_CABLES) + ("Testar conexão",)

    def guide_text(self, state: dict) -> str:
        return "Toque nos cabos para girar 90° e leve o sinal até o PC de destino."

    def apply_move(self, state: dict, choice_index: int) -> PlayOutcome:
        next_state = deepcopy(state)
        turns = next_state["turns"]
        if choice_index < len(turns):
            turns[choice_index] = (turns[choice_index] + 1) % 4
            return PlayOutcome(next_state, False, "Peça girada. A linha acesa mostra até onde chega o sinal.")
        path = network_trace(turns)
        if network_is_complete(path):
            return PlayOutcome(next_state, True, "Arquivo entregue ao PC de destino pelo servidor.")
        row, col = divmod(path[-1], NET_WIDTH)
        return PlayOutcome(
            next_state,
            False,
            f"O sinal parou na linha {row + 1}, coluna {col + 1}. Alinhe as pontas do cabo seguinte.",
            is_mistake=True,
        )


class UrnaExhibit(Exhibit):
    """Sala 08 (1996): Urna Eletrônica Brasileira e conferência de boletim."""

    kind = 5

    def initial_state(self) -> dict:
        return {"digits": "", "votes": []}

    def normalize_state(self, state: dict) -> dict:
        if not isinstance(state, dict):
            return self.initial_state()
        digits = state.get("digits", "")
        votes = state.get("votes")
        blank = bool(state.get("blank", False))
        if not isinstance(digits, str) or not isinstance(votes, list):
            return self.initial_state()
        clean_votes = [v for v in votes if isinstance(v, str)][: len(URNA_BALLOTS)]
        return {"digits": digits[:2], "votes": clean_votes, "blank": blank}

    def choices(self, state: dict) -> tuple[str, ...]:
        if len(state["votes"]) == len(URNA_BALLOTS):
            return URNA_OPTIONS
        return tuple("1234567890") + ("Corrige", "Confirma", "Branco")

    def guide_text(self, state: dict) -> str:
        votes = state["votes"]
        if len(votes) == len(URNA_BALLOTS):
            return "Selecione o boletim que corresponde aos três votos registrados."
        if len(votes) < 2:
            label = ("99 (Tear)", "98 (Chip)")[len(votes)]
            return f"Digite {label}, confira no visor e pressione Confirma."
        return "Terceira ficha: pressione Branco e confirme."

    def apply_move(self, state: dict, choice_index: int) -> PlayOutcome:
        next_state = deepcopy(state)
        votes = next_state["votes"]

        if len(votes) == len(URNA_BALLOTS):
            if choice_index == 2:
                return PlayOutcome(next_state, True, "Boletim conferido: um Tear, um Chip e um voto em branco.")
            return PlayOutcome(
                next_state,
                False,
                "Confira as três fichas votadas: 99 (Tear), 98 (Chip) e um voto em branco.",
                is_mistake=True,
            )

        if choice_index == 10:
            next_state.update(digits="", blank=False)
            return PlayOutcome(next_state, False, "Visor limpo. Escolha novamente.")
        if choice_index == 12:
            next_state.update(digits="", blank=True)
            return PlayOutcome(
                next_state,
                False,
                "Voto em branco selecionado. Use Confirma para gravar ou Corrige para voltar.",
            )
        if choice_index < 10:
            if next_state.get("blank") or len(next_state["digits"]) == 2:
                return PlayOutcome(
                    next_state,
                    False,
                    "Use Corrige para trocar o que está no visor.",
                    is_mistake=True,
                )
            next_state["digits"] += "1234567890"[choice_index]
            return PlayOutcome(next_state, False, "Confira o visor antes de confirmar.")

        choice = "branco" if next_state.get("blank") else next_state["digits"]
        expected = URNA_BALLOTS[len(votes)]
        if choice != expected:
            return PlayOutcome(
                next_state,
                False,
                f"Esta ficha pede {expected}. Use Corrige para refazer a escolha.",
                is_mistake=True,
            )
        votes.append(choice)
        next_state.update(digits="", blank=False)
        message = "" if len(votes) == len(URNA_BALLOTS) else "Registro gravado na memória da urna."
        return PlayOutcome(next_state, False, message)


class SmartphoneExhibit(Exhibit):
    """Sala 09 (2007): Diagnóstico de componentes internos do Smartphone."""

    kind = 7

    def initial_state(self) -> dict:
        return {"tested": 0}

    def normalize_state(self, state: dict) -> dict:
        if not isinstance(state, dict):
            return self.initial_state()
        tested = state.get("tested", 0)
        if type(tested) is not int or not 0 <= tested <= len(PHONE_CHECKS):
            return self.initial_state()
        return {"tested": tested}

    def choices(self, state: dict) -> tuple[str, ...]:
        return PHONE_PARTS

    def guide_text(self, state: dict) -> str:
        return "Toque no componente interno do aparelho que resolve o teste."

    def apply_move(self, state: dict, choice_index: int) -> PlayOutcome:
        next_state = deepcopy(state)
        tested = min(next_state["tested"], len(PHONE_CHECKS) - 1)
        title, _, expected_part, result_msg = PHONE_CHECKS[tested]
        if choice_index != expected_part:
            return PlayOutcome(
                next_state,
                False,
                f"{PHONE_PARTS[choice_index]} não passou no teste de {title.lower()}. Examine outra peça.",
                is_mistake=True,
            )
        next_state["tested"] = tested + 1
        return PlayOutcome(next_state, next_state["tested"] == len(PHONE_CHECKS), result_msg)


class RobotExhibit(Exhibit):
    """Sala 10 (2020): Programação de rotas para robô autônomo."""

    kind = 10

    def initial_state(self) -> dict:
        return {"level": 0, "queue": [], "trace": [], "pos": None, "crash": None}

    def normalize_state(self, state: dict) -> dict:
        if not isinstance(state, dict):
            return self.initial_state()
        level = state.get("level", 0)
        queue_items = state.get("queue")
        if type(level) is not int or not 0 <= level <= len(ROBOT_LEVELS) or not isinstance(queue_items, list):
            return self.initial_state()
        clean_queue = [d for d in queue_items if type(d) is int and 0 <= d < 4][:ROBOT_MAX_STEPS]
        trace = state.get("trace") if isinstance(state.get("trace"), list) else []
        pos = state.get("pos") if isinstance(state.get("pos"), list) and len(state["pos"]) == 2 else None
        crash = state.get("crash")
        if crash != "edge" and not (isinstance(crash, list) and len(crash) == 2):
            crash = None
        return {"level": level, "queue": clean_queue, "trace": deepcopy(trace), "pos": pos[:] if pos else None, "crash": crash}

    def choices(self, state: dict) -> tuple[str, ...]:
        return ("Cima", "Esquerda", "Baixo", "Direita", "Apagar último comando", "Limpar rota", "Executar rota")

    def guide_text(self, state: dict) -> str:
        lvl_idx = min(state["level"], len(ROBOT_LEVELS) - 1)
        return f"Fase {lvl_idx + 1}/3: monte a sequência com as setas e clique em ▶ Executar."

    def apply_move(self, state: dict, choice_index: int) -> PlayOutcome:
        next_state = deepcopy(state)
        lvl_idx = next_state["level"]
        if lvl_idx >= len(ROBOT_LEVELS):
            return PlayOutcome(next_state, True, "Todas as rotas concluídas.")

        if 0 <= choice_index < 4:
            if len(next_state["queue"]) >= ROBOT_MAX_STEPS:
                return PlayOutcome(
                    next_state,
                    False,
                    f"Limite de {ROBOT_MAX_STEPS} comandos atingido. Execute ou apague um passo.",
                    is_mistake=True,
                )
            next_state["queue"].append(choice_index)
            next_state["trace"] = []
            next_state["pos"] = None
            next_state["crash"] = None
            sym, name, _, _ = ROBOT_DIRS[choice_index]
            return PlayOutcome(
                next_state,
                False,
                f"Comando {sym} ({name}) adicionado ({len(next_state['queue'])}/{ROBOT_MAX_STEPS}).",
            )

        if choice_index == 4:
            if not next_state["queue"]:
                return PlayOutcome(next_state, False, "A fila de comandos já está vazia.", is_mistake=True)
            next_state["queue"].pop()
            next_state["trace"] = []
            next_state["pos"] = None
            next_state["crash"] = None
            return PlayOutcome(next_state, False, "Último comando removido.")

        if choice_index == 5:
            next_state.update(queue=[], trace=[], pos=None, crash=None)
            return PlayOutcome(next_state, False, "Rota limpa. Monte uma nova sequência de setas.")

        if choice_index == 6:
            queue = next_state["queue"]
            if not queue:
                return PlayOutcome(
                    next_state,
                    False,
                    "Adicione setas na rota antes de executar.",
                    is_mistake=True,
                )
            lvl = ROBOT_LEVELS[lvl_idx]
            walls = set(lvl["walls"])
            r, c = lvl["start"]
            trace = [[r, c]]

            for step, direction in enumerate(queue, 1):
                _, _, dr, dc = ROBOT_DIRS[direction]
                nr, nc = r + dr, c + dc
                if not (0 <= nr < ROBOT_GRID and 0 <= nc < ROBOT_GRID):
                    next_state.update(trace=trace, pos=[r, c], crash="edge")
                    return PlayOutcome(
                        next_state,
                        False,
                        f"Passo {step}: o robô saiu da pista! Ajuste a sequência.",
                        is_mistake=True,
                    )
                if (nr, nc) in walls:
                    next_state.update(trace=trace, pos=[r, c], crash=[nr, nc])
                    return PlayOutcome(
                        next_state,
                        False,
                        f"Passo {step}: obstáculo à frente! Desvie e tente de novo.",
                        is_mistake=True,
                    )
                r, c = nr, nc
                trace.append([r, c])
                if (r, c) == lvl["goal"]:
                    next_state["level"] += 1
                    if next_state["level"] >= len(ROBOT_LEVELS):
                        next_state.update(trace=trace, pos=[r, c], crash=None)
                        return PlayOutcome(
                            next_state,
                            True,
                            "3/3 rotas concluídas! O robô chegou à base de recarga.",
                        )
                    next_state.update(queue=[], trace=[], pos=None, crash=None)
                    return PlayOutcome(
                        next_state,
                        False,
                        f"Fase {next_state['level']}/3 concluída! Programe a próxima rota.",
                    )

            next_state.update(trace=trace, pos=[r, c], crash=None)
            return PlayOutcome(
                next_state,
                False,
                "O robô parou antes da base. Continue a sequência e execute de novo.",
                is_mistake=True,
            )

        return PlayOutcome(next_state, False, "Escolha uma direção ou execute a rota.", is_mistake=True)


class ExhibitRegistry:
    """Registro polimórfico que resolve cada sala para sua instância de Exhibit."""

    def __init__(self, exhibits: tuple[Exhibit, ...]):
        self._by_kind: dict[int, Exhibit] = {exhibit.kind: exhibit for exhibit in exhibits}

    def for_kind(self, kind: int) -> Exhibit:
        return self._by_kind[kind]

    def for_room(self, room_number: int) -> Exhibit:
        return self._by_kind[ROOM_ORDER[room_number - 1]]

    def initial_state_for_room(self, room_number: int) -> dict:
        return self.for_room(room_number).initial_state()


def create_default_registry() -> ExhibitRegistry:
    """Instancia o conjunto padrão das 10 oficinas do Museu Bit a Bit."""
    return ExhibitRegistry(
        (
            LoomExhibit(),
            EniacExhibit(),
            ShrinkExhibit(),
            MicroExhibit(),
            UrnaExhibit(),
            NetworkExhibit(),
            SmartphoneExhibit(),
            ZezinhoExhibit(),
            PatinhoFeioExhibit(),
            RobotExhibit(),
        )
    )
