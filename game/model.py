"""Regras independentes da tela e dos dispositivos de entrada."""
from dataclasses import dataclass, field
import json
import os
from pathlib import Path


PATTERN = (
    (0, 0, 1, 1, 0, 0),
    (0, 1, 1, 1, 1, 0),
    (1, 1, 0, 0, 1, 1),
    (0, 1, 1, 1, 1, 0),
    (0, 0, 1, 1, 0, 0),
)
ROWS, COLS = len(PATTERN), len(PATTERN[0])


@dataclass
class Loom:
    cells: list = field(default_factory=lambda: [[0] * COLS for _ in range(ROWS)])
    woven: list = field(default_factory=lambda: [False] * ROWS)
    cursor: int = 0

    @property
    def complete(self):
        return all(self.woven)

    def move(self, direction):
        self.cursor = (self.cursor + direction) % (ROWS * COLS + 1)

    def interact(self):
        if self.cursor == ROWS * COLS:
            return "back", "Seu cartão fica guardado. Volte quando quiser."
        row, col = divmod(self.cursor, COLS)
        if self.woven[row]:
            return "hint", "Esta linha já foi tecida. Siga para uma linha sem o selo OK."
        self.cells[row][col] ^= 1
        if tuple(self.cells[row]) == PATTERN[row]:
            self.woven[row] = True
            if self.complete:
                return "complete", "Estampa pronta! Você deu instruções ao tear, furo por furo."
            next_row = next((r for r in range(row + 1, ROWS) if not self.woven[r]), None)
            if next_row is None:
                next_row = next(r for r in range(ROWS) if not self.woven[r])
            self.cursor = next_row * COLS
            return "row", f"Linha {row + 1} tecida! O cartão avança para a próxima linha."
        if self.cells[row][col] != PATTERN[row][col]:
            expected = "perfurada" if PATTERN[row][col] else "fechada"
            return "hint", f"Compare com o modelo: esta posição deve ficar {expected}. Aperte de novo."
        remaining = sum(a != b for a, b in zip(self.cells[row], PATTERN[row]))
        return "ok", f"Furo no lugar certo. Faltam {remaining} ajustes nesta linha."

    @classmethod
    def restore(cls, data):
        if not isinstance(data, dict):
            return cls()
        cells = data.get("cells")
        if not (isinstance(cells, list) and len(cells) == ROWS and
                all(isinstance(row, list) and len(row) == COLS and
                    all(type(v) is int and v in (0, 1) for v in row) for row in cells)):
            return cls()
        cells = [row[:] for row in cells]
        cursor = data.get("cursor", 0)
        if type(cursor) is not int or not 0 <= cursor <= ROWS * COLS:
            cursor = 0
        return cls(cells, [tuple(row) == target for row, target in zip(cells, PATTERN)], cursor)

    def export(self):
        return {"cells": self.cells, "cursor": self.cursor}


TASKS = (
    (0, "Troque a válvula", "Vá ao painel 1 · ENERGIA e interaja para trocar a válvula apagada."),
    (1, "Ajuste a chave para 3", "No painel 2 · CONTROLE, cada interação gira a chave uma posição."),
    (2, "Pegue o cabo A", "Vá ao painel 3 · ENTRADA. Interaja para pegar o cabo dos dados."),
    (3, "Ligue A ao cálculo", "Leve o cabo A ao painel 4 · CÁLCULO e interaja para conectar."),
    (3, "Pegue o cabo B", "Ainda no painel 4 · CÁLCULO, pegue o cabo que leva o resultado."),
    (4, "Ligue B à saída", "Leve o cabo B ao painel 5 · SAÍDA e interaja para conectar."),
    (4, "Execute o programa", "No painel 5 · SAÍDA, interaja para imprimir a tabela de cálculo."),
)
PANEL_NAMES = ("ENERGIA", "CONTROLE", "ENTRADA", "CÁLCULO", "SAÍDA")
TABLE = tuple((t, 2 * t + 1) for t in range(1, 5))


@dataclass
class Eniac:
    station: int = 0
    step: int = 0
    knob: int = 0

    @property
    def complete(self):
        return self.step == len(TASKS)

    @property
    def carrying(self):
        return self.step in (3, 5)

    @property
    def task(self):
        return TASKS[min(self.step, len(TASKS) - 1)]

    def move(self, direction):
        self.station = (self.station + direction) % 6

    def interact(self):
        if self.station == 5:
            return "back", "A máquina espera por você. Seu trabalho está guardado."
        if self.complete:
            return "complete", "Tabela pronta: 3, 5, 7 e 9. Programa executado!"
        expected, title, guide = self.task
        if self.station != expected:
            if self.carrying:
                cable = "A" if self.step == 3 else "B"
                self.step -= 1
                return "hint", f"Cabo {cable}: destino é o painel {expected + 1}. Ele voltou à origem; pegue-o de novo."
            return "hint", f"Vamos por partes: {guide}"
        if self.step == 1:
            self.knob = (self.knob + 1) % 4
            if self.knob != 3:
                return "ok", f"Chave em {self.knob}. A receita pede 3; interaja novamente, sem pressa."
        old_step = self.step
        self.step += 1
        messages = (
            "Válvula nova! Agora temos energia para executar as instruções.",
            "Chave em 3: configuração pronta. Vamos levar os dados ao cálculo.",
            "Cabo A em mãos. O destino é o painel 4 · CÁLCULO.",
            "Cabo A conectado. Dados chegaram ao cálculo. Pegue o cabo B neste painel.",
            "Cabo B em mãos. O destino é o painel 5 · SAÍDA.",
            "Cabo B conectado. Falta executar o programa neste painel.",
            "Tabela pronta: 3, 5, 7 e 9. Você programou uma máquina com as mãos!",
        )
        return ("complete" if self.complete else "ok"), messages[old_step]

    @classmethod
    def restore(cls, data):
        if not isinstance(data, dict):
            return cls()
        station, step, knob = (data.get(k, 0) for k in ("station", "step", "knob"))
        if (type(station) is not int or not 0 <= station <= 5 or
                type(step) is not int or not 0 <= step <= len(TASKS) or
                type(knob) is not int or not 0 <= knob <= 3):
            return cls()
        if (step == 0 and knob != 0) or (step == 1 and knob == 3) or (step >= 2 and knob != 3):
            return cls()
        return cls(station, step, knob)

    def export(self):
        return {"station": self.station, "step": self.step, "knob": self.knob}


class Storage:
    """Gravação atômica; dados inválidos nunca impedem a visita."""
    def __init__(self, directory=None):
        self.directory = Path(directory or os.environ.get("MUSEU_BIT_A_BIT_DATA") or
                              Path.home() / ".museu_bit_a_bit")
        self.path = self.directory / "visita.json"
        self.error = ""

    def load(self):
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def save(self, data):
        try:
            self.directory.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_suffix(".tmp")
            temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            temporary.replace(self.path)
            self.error = ""
            return True
        except OSError:
            self.error = "Não foi possível salvar. A visita continua nesta sessão."
            return False
