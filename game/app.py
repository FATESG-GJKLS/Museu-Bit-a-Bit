"""Aplicação Pygame. Toda navegação passa por LEFT, RIGHT ou ACT."""
import math
from pathlib import Path
import pygame

from .controls import Controls, ACTIONS, LEFT, RIGHT, ACT
from .model import Loom, Eniac, Storage, PATTERN, ROWS, COLS, PANEL_NAMES, TASKS, TABLE
from .graphics import (UI, Art, W, H, BG, PANEL, PANEL_LIGHT, INK, MUTED,
                       GOLD, CORAL, TEAL, EDGE, PAPER, DARK)


STATIONS = (150, 360, 570, 780, 990, 1174)
INTRO = {
    1: {
        "era": "SALA 01  /  1804",
        "title": "Tear de Cartões",
        "subtitle": "Engrenagens e cartões perfurados",
        "goal": "Reproduza o losango do modelo no cartão. Cada furo é uma instrução para o tear.",
        "steps": (
            ("01", "Escolha uma posição", "Esquerda e direita percorrem o cartão, linha por linha."),
            ("02", "Perfure ou feche", "Interagir alterna entre um furo e uma posição fechada."),
            ("03", "Veja o tecido nascer", "Uma linha igual ao modelo é tecida e guardada automaticamente."),
        ),
        "note": "Sem pressa: qualquer furo pode ser corrigido. O cartão fica salvo ao sair.",
    },
    2: {
        "era": "SALA 02  /  1945",
        "title": "Operador do ENIAC",
        "subtitle": "A era das válvulas",
        "goal": "Prepare a máquina e conecte seus painéis para imprimir uma pequena tabela de cálculo.",
        "steps": (
            ("01", "Caminhe entre os painéis", "Esquerda e direita levam a operadora até o painel escolhido."),
            ("02", "Siga a receita da guia", "Interagir troca a válvula, gira a chave ou conecta um cabo."),
            ("03", "Execute o programa", "Com os cabos A e B ligados, imprima os resultados na saída."),
        ),
        "note": "Um cabo no destino errado volta à origem. A guia explica como continuar.",
    },
}


class App:
    def __init__(self, storage=None, size=None):
        # O jogo é silencioso: áudio não é necessário para nenhuma informação.
        pygame.display.init()
        pygame.font.init()
        pygame.joystick.init()
        if size is None:
            desktop_w, desktop_h = pygame.display.get_desktop_sizes()[0]
            scale = min(1.0, max(480, desktop_w-80)/W, max(300, desktop_h-100)/H)
            size = (round(W*scale), round(H*scale))
        self.window = pygame.display.set_mode(size, pygame.RESIZABLE)
        pygame.display.set_caption("Museu Bit a Bit · MVP")
        self.canvas = pygame.Surface((W, H))
        self.ui = UI(self.canvas)
        self.art = Art()
        pygame.display.set_icon(self.art.originals["card"])
        self.store = storage or Storage()
        data = self.store.load()
        self.loom = Loom.restore(data.get("loom"))
        self.eniac = Eniac.restore(data.get("eniac"))
        stamps = data.get("stamps", [])
        self.stamps = {v for v in stamps if type(v) is int and v in (1, 2)} if isinstance(stamps, list) else set()
        if self.loom.complete:
            self.stamps.add(1)
        if self.eniac.complete:
            self.stamps.add(2)
        self.controls = Controls(data.get("controls"))
        self.ui.large = data.get("large_text") is True
        self.mode = "menu"
        self.room = 1
        self.selection = 0
        self.message = "Escolha uma sala. Você pode visitar em qualquer ordem."
        self.message_good = False
        self.running = True
        self.time = 0.0
        self.completion_ready = False
        self.char_x = float(STATIONS[self.eniac.station])
        self.facing_left = False
        self.pending_interact = False
        self.fullscreen = False
        self.windowed_size = size
        self.viewport = pygame.Rect(0, 0, *size)
        self.capture_status = ""

    def save(self):
        return self.store.save({
            "version": 1, "loom": self.loom.export(), "eniac": self.eniac.export(),
            "stamps": sorted(self.stamps), "controls": self.controls.export(),
            "large_text": self.ui.large,
        })

    def screen(self, mode, selection=0):
        self.mode, self.selection = mode, selection
        self.controls.clear()
        self.pending_interact = False
        self.completion_ready = False

    def museum(self):
        self.save()
        self.screen("menu", self.room - 1)
        self.message = "Escolha uma sala. Seu passaporte guarda cada descoberta."

    def open_room(self, room):
        self.room = room
        complete = self.loom.complete if room == 1 else self.eniac.complete
        self.screen("learn" if complete else "intro")

    def start_room(self, replay=False):
        if replay:
            if self.room == 1:
                self.loom = Loom()
            else:
                self.eniac = Eniac()
        self.screen("loom" if self.room == 1 else "eniac")
        self.char_x = float(STATIONS[self.eniac.station])
        self.message = ("Dourado no modelo = furo. Reproduza uma linha de cada vez." if self.room == 1
                        else self.eniac.task[2])
        self.message_good = False
        self.save()

    def act(self, action):
        if action not in ACTIONS or self.controls.capture:
            return
        if self.completion_ready:
            if action == ACT:
                self.screen("learn")
            return
        direction = -1 if action == LEFT else 1
        if action != ACT:
            if self.mode == "loom":
                self.loom.move(direction)
            elif self.mode == "eniac":
                self.eniac.move(direction)
                self.pending_interact = False
            else:
                counts = {"menu": 5, "intro": 2, "learn": 3, "passport": 3, "settings": 6}
                self.selection = (self.selection + direction) % counts[self.mode]
            return
        if self.mode == "menu":
            if self.selection < 2:
                self.open_room(self.selection + 1)
            elif self.selection == 2:
                self.screen("passport")
            elif self.selection == 3:
                self.screen("settings")
            else:
                self.save()
                self.running = False
        elif self.mode == "intro":
            self.start_room() if self.selection == 0 else self.museum()
        elif self.mode in ("loom", "eniac"):
            if self.mode == "eniac" and abs(self.char_x - STATIONS[self.eniac.station]) > 3:
                self.pending_interact = True
            else:
                self.interact_game()
        elif self.mode == "learn":
            if self.selection == 0:
                if self.room == 1:
                    self.open_room(2)
                else:
                    self.screen("passport")
            elif self.selection == 1:
                self.start_room(replay=True)
            else:
                self.museum()
        elif self.mode == "passport":
            self.museum() if self.selection == 0 else self.open_room(self.selection)
        elif self.mode == "settings":
            self.settings_action()

    def interact_game(self):
        code, message = self.loom.interact() if self.mode == "loom" else self.eniac.interact()
        self.message = message
        self.message_good = code in ("ok", "row", "complete")
        if code == "back":
            self.museum()
        elif code == "complete":
            self.stamps.add(self.room)
            self.completion_ready = True
            self.message += " Interaja para ver sua descoberta."
        self.save()

    def settings_action(self):
        if self.selection in (0, 1):
            self.controls.begin_capture("pad" if self.selection == 0 else "keys")
            self.capture_status = ""
        elif self.selection == 2:
            self.ui.large = not self.ui.large
        elif self.selection == 3:
            self.fullscreen = not self.fullscreen
            if self.fullscreen:
                self.windowed_size = self.window.get_size()
                self.window = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
            else:
                self.window = pygame.display.set_mode(self.windowed_size, pygame.RESIZABLE)
        elif self.selection == 4:
            self.controls.keys = {LEFT: pygame.K_LEFT, RIGHT: pygame.K_RIGHT, ACT: pygame.K_SPACE}
            self.controls.pad = {}
            self.controls.clear()
            self.capture_status = "Controles restaurados: setas + espaço; direcional + botão 1."
        else:
            self.museum()
        self.save()

    def update(self, dt):
        self.time += dt
        self.controls.now = self.time
        if self.mode == "eniac":
            target = STATIONS[self.eniac.station]
            distance = target - self.char_x
            if abs(distance) > 0.1:
                self.facing_left = distance < 0
            self.char_x += max(-190 * dt, min(190 * dt, distance))
            if self.pending_interact and abs(self.char_x - target) <= 3:
                self.pending_interact = False
                self.interact_game()

    def pointer_action(self, position):
        if not self.viewport.collidepoint(position):
            return None
        x = (position[0] - self.viewport.x) * W / self.viewport.w
        y = (position[1] - self.viewport.y) * H / self.viewport.h
        for action, rectangle in zip(ACTIONS, self.ui.footer_rects()):
            if rectangle.collidepoint(x, y):
                return action
        return None

    def process_event(self, event):
        if event.type == pygame.QUIT:
            self.save()
            self.running = False
            return
        if event.type == pygame.VIDEORESIZE and not self.fullscreen:
            self.window = pygame.display.set_mode((max(480, event.w), max(300, event.h)), pygame.RESIZABLE)
            return
        if event.type in (pygame.JOYDEVICEADDED, pygame.JOYDEVICEREMOVED, pygame.WINDOWFOCUSLOST):
            self.controls.event(event)
            if event.type == pygame.WINDOWFOCUSLOST:
                self.pending_interact = False
            return
        pointer = None
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and not getattr(event, "touch", False):
            pointer = self.pointer_action(event.pos)
        elif event.type == pygame.FINGERDOWN:
            width, height = self.window.get_size()
            pointer = self.pointer_action((event.x * width, event.y * height))
        if self.controls.capture:
            if pointer == ACT:
                self.controls.cancel_capture()
                self.capture_status = "Configuração cancelada. O mapeamento anterior continua ativo."
            else:
                result = self.controls.capture_event(event)
                if result == "saved":
                    self.capture_status = "Três ações configuradas! Teste aqui e volte ao museu."
                    self.save()
                elif result == "cancelled":
                    self.capture_status = "Configuração cancelada."
            return
        if pointer:
            self.act(pointer)
        else:
            for action in self.controls.event(event):
                self.act(action)

    def run(self, frame_limit=None):
        clock = pygame.time.Clock()
        frames = 0
        while self.running:
            dt = min(clock.tick(60) / 1000, 0.05)
            self.controls.now = self.time
            for event in pygame.event.get():
                self.process_event(event)
            for action in self.controls.repeat(self.time):
                self.act(action)
            self.update(dt)
            self.draw()
            self.present()
            frames += 1
            if frame_limit is not None and frames >= frame_limit:
                break
        self.save()

    def present(self):
        width, height = self.window.get_size()
        ratio = min(width / W, height / H)
        scaled = (max(1, round(W * ratio)), max(1, round(H * ratio)))
        self.viewport = pygame.Rect((width - scaled[0]) // 2, (height - scaled[1]) // 2, *scaled)
        self.window.fill("#080d16")
        self.window.blit(pygame.transform.smoothscale(self.canvas, scaled), self.viewport)
        pygame.display.flip()

    def screenshot(self, path):
        self.draw()
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        pygame.image.save(self.canvas, str(path))

    def draw(self):
        self.ui.issues.clear()
        self.ui.backdrop()
        renderers = {"menu": self.draw_menu, "intro": self.draw_intro, "loom": self.draw_loom,
                     "eniac": self.draw_eniac, "learn": self.draw_learn,
                     "passport": self.draw_passport, "settings": self.draw_settings}
        renderers[self.mode]()
        if self.controls.capture:
            self.draw_capture()
        label = "Selecionar"
        if self.mode == "loom":
            label = "Voltar ao museu" if self.loom.cursor == ROWS * COLS else "Perfurar / fechar"
        elif self.mode == "eniac":
            label = "Voltar ao museu" if self.eniac.station == 5 else "Interagir com o painel"
        if self.completion_ready:
            label = "Ver descoberta e selo"
        if self.controls.capture:
            label = "Cancelar configuração"
        self.ui.footer(self.controls, label, bool(self.controls.capture))
        if self.store.error:
            self.ui.box((36, 644, 1208, 60), PANEL, CORAL)
            self.ui.text(self.store.error, 54, 661, 20, CORAL)

    def draw_menu(self):
        u = self.ui
        u.text("EXPOSIÇÃO JOGÁVEL  /  DUAS SALAS", 44, 28, 18, GOLD, True)
        u.text("Museu Bit a Bit", 40, 65, 54, INK, True)
        u.paragraph("A história da computação, no seu ritmo.", 44, 140, 810, 26, MUTED)
        u.box((1012, 37, 228, 78), PANEL, EDGE)
        u.text(f"{len(self.stamps)} / 2", 1033, 49, 27, TEAL, True)
        u.text("selos no passaporte", 1033, 84, 16, MUTED)
        u.line((40, 201), (1240, 201))
        for index in range(2):
            x, y, width = 40 + index * 410, 226, 390
            accent = GOLD if index == 0 else TEAL
            selected = self.selection == index
            u.box((x, y, width, 366), PANEL, accent if selected else EDGE, 16, 3 if selected else 1)
            year = "1804" if index == 0 else "1945"
            u.text(f"0{index+1}   /   {year}", x+23, y+20, 18, accent, True)
            u.box((x+22, y+59, width-44, 173), DARK, None, 8)
            if index == 0:
                self.art.draw(self.canvas, "loom", x+89, y+61, 1.4)
                self.art.draw(self.canvas, "card", x+236, y+151, 1.4)
            else:
                for column in range(3):
                    self.art.draw(self.canvas, "eniac_panel", x+64+column*74, y+72, 1.7)
                self.art.draw(self.canvas, "operator_0", x+251, y+120, 1.8)
            u.text("Tear de Cartões" if index == 0 else "Operador do ENIAC", x+23, y+247, 26, INK, True)
            u.paragraph("Perfure instruções. Teça uma estampa." if index == 0 else
                        "Troque válvulas. Conecte um programa.", x+23, y+287, width-46, 20, MUTED)
            status = "SELO CONQUISTADO  ✓" if index+1 in self.stamps else "ENTRAR NA SALA  →"
            u.text(status, x+23, y+334, 17, accent, True)
        u.box((880, 226, 360, 366), PANEL, EDGE, 16)
        u.text("Uma visita tranquila", 902, 251, 23, INK, True)
        features = (("03", "Apenas três ações", "Esquerda, direita e interagir."),
                    ("∞", "Sem derrota", "Cada erro vira uma dica."),
                    ("✓", "No seu ritmo", "Sem tempo ou pontuação."))
        for i, (number, title, detail) in enumerate(features):
            sy = 310 + i*89
            u.text(number, 903, sy, 24, GOLD, True)
            u.text(title, 955, sy, 20, INK, True)
            u.paragraph(detail, 955, sy+30, 255, 18, MUTED)
        for i, (label, x, width) in enumerate((("Passaporte", 40, 390),
                                             ("Controles e acesso", 450, 390),
                                             ("Encerrar visita", 880, 360))):
            u.chip(label, (x, 611, width, 57), self.selection == i+2)
        u.text("Use os três botões abaixo, o teclado ou um controle externo.", 44, 688, 16, MUTED)

    def draw_intro(self):
        u = self.ui
        content = INTRO[self.room]
        accent = GOLD if self.room == 1 else TEAL
        u.header(content["era"], content["title"], content["subtitle"], accent)
        u.box((40, 167, 374, 433), PANEL, EDGE)
        if self.room == 1:
            self.art.draw(self.canvas, "loom", 74, 198, 2.7)
        else:
            for i in range(2):
                self.art.draw(self.canvas, "eniac_panel", 80+i*133, 216, 2.5)
            self.art.draw(self.canvas, "operator_0", 242, 373, 2.5)
        u.text("VOCÊ VAI DESCOBRIR", 63, 536, 17, accent, True)
        u.text("Instruções viram resultados.", 63, 565, 19, INK)
        u.paragraph(content["goal"], 450, 167, 766, color=INK)
        for i, (number, title, text) in enumerate(content["steps"]):
            y = 280 + i*103
            u.text(number, 450, y, 24, accent, True)
            u.text(title, 505, y, 24, INK, True)
            u.paragraph(text, 505, y+38, 710, 23 if u.large else 21, MUTED, leading=1.2)
        u.chip("Começar / continuar", (450, 608, 402, 62), self.selection == 0, accent)
        u.chip("Museu", (872, 608, 368, 62), self.selection == 1, accent)
        u.text(content["note"], 44, 690, 16, MUTED)

    def draw_loom(self):
        u = self.ui
        u.header("SALA 01", "Tear de Cartões", "Cada furo é uma instrução. Reproduza o losango do modelo.")
        u.text(f"{sum(self.loom.woven)} / {ROWS} linhas tecidas", 939, 81, 23, GOLD, True)
        u.box((40, 165, 756, 458), PANEL, EDGE)
        u.text("O TEAR", 65, 187, 17, MUTED, True)
        self.art.draw(self.canvas, "loom", 61, 221, 2.9)
        # O tecido é visível dentro da moldura e cresce linha a linha.
        for row in range(ROWS):
            for col in range(COLS):
                color = GOLD if PATTERN[row][col] else "#745b48"
                if not self.loom.woven[row]:
                    color = "#b4a68b" if col % 2 else "#ccbea0"
                pygame.draw.rect(self.canvas, color, (131+col*30, 340+row*24, 28, 22))
        self.art.draw(self.canvas, "operator_0", 84, 505, 1.8)
        u.paragraph("O cartão comanda.\nO tecido conta.", 175, 568, 210, 18, MUTED)
        u.box((411, 204, 360, 333), PAPER, None, 10)
        u.text("SEU CARTÃO", 431, 218, 18, DARK, True)
        for row in range(ROWS):
            for col in range(COLS):
                index = row*COLS+col
                x, y = 445+col*48, 264+row*48
                selected = self.loom.cursor == index
                fill = DARK if self.loom.cells[row][col] else "#f7edcf"
                u.box((x, y, 38, 38), fill, "#917f5f", 4)
                if self.loom.cells[row][col]:
                    pygame.draw.circle(self.canvas, GOLD, (x+19, y+19), 8)
                if selected:
                    pygame.draw.rect(self.canvas, CORAL, (x-5, y-5, 48, 48), 4, border_radius=7)
                    pygame.draw.rect(self.canvas, DARK, (x-7, y-7, 52, 52), 1, border_radius=8)
            u.text("✓" if self.loom.woven[row] else str(row+1), 425, 269+row*48, 20, DARK, True)
        is_back = self.loom.cursor == ROWS * COLS
        u.chip("Voltar ao museu", (411, 557, 360, 46), is_back, GOLD, 19)
        u.box((820, 165, 420, 281), PANEL, EDGE)
        u.text("MODELO  /  LOSANGO", 842, 186, 18, GOLD, True)
        for row in range(ROWS):
            for col in range(COLS):
                x, y = 846+col*37, 226+row*37
                u.box((x, y, 29, 29), GOLD if PATTERN[row][col] else PANEL_LIGHT,
                      GOLD if PATTERN[row][col] else MUTED, 4)
                if PATTERN[row][col]:
                    pygame.draw.circle(self.canvas, DARK, (x+14, y+14), 5)
        u.paragraph("● Furo\n\n□ Fechado", 1090, 250, 131, 18, INK, leading=1.4)
        u.box((820, 462, 420, 161), PANEL, EDGE)
        if self.loom.complete:
            title, hint = "Estampa pronta!", "Observe seu tecido com calma. Interaja para abrir a ficha e ver seu selo."
        elif is_back:
            title, hint = "Sair sem perder", "Interaja para voltar. Seu cartão estará aqui quando você retornar."
        else:
            row, col = divmod(self.loom.cursor, COLS)
            title = f"Linha {row+1} · posição {col+1}"
            if self.loom.woven[row]:
                hint = "Esta linha já está pronta. Escolha outra para continuar a estampa."
            else:
                hint = ("O modelo pede um furo aqui." if PATTERN[row][col] else
                        "O modelo pede esta posição fechada.")
                hint += " Use interagir para alternar."
        u.text(title, 842, 481, 23, INK, True)
        u.paragraph(hint, 842, 522, 374, 23 if u.large else 21, MUTED, leading=1.25)
        u.feedback(self.message, self.message_good)

    def draw_eniac(self):
        u = self.ui
        u.header("SALA 02", "Operador do ENIAC", "Um programa feito com válvulas, chaves e cabos.", TEAL)
        u.text(f"{min(self.eniac.step, 7)} / 7 etapas", 1036, 81, 23, TEAL, True)
        u.box((40, 165, 1200, 75), PANEL, TEAL, 12)
        task = self.eniac.task
        u.text("PRÓXIMA AÇÃO", 59, 180, 16, TEAL, True)
        u.text("Programa executado!" if self.eniac.complete else task[1], 59, 204, 23, INK, True)
        guide = "Tabela de demonstração: y = 2 × t + 1" if self.eniac.complete else task[2]
        u.paragraph(guide, 530, 181, 680, 23 if u.large else 21, MUTED, leading=1.25)
        u.box((40, 255, 1200, 367), "#192334", EDGE, 12)
        # Parede e piso da sala de computação.
        for y in (292, 342, 392, 442):
            u.line((43, y), (1236, y), "#243349")
        pygame.draw.rect(self.canvas, "#29384a", (43, 544, 1194, 75))
        u.line((44, 545), (1237, 545), "#526176", 2)
        for x in range(90, 1236, 86):
            u.line((x, 545), (x-40, 619), "#39495d")
        for i, center in enumerate(STATIONS[:5]):
            selected = self.eniac.station == i
            self.art.draw(self.canvas, "eniac_panel", center-78, 302, 3)
            if selected:
                u.box((center-84, 296, 166, 266), "#38475a", TEAL, 7, 3)
                self.art.draw(self.canvas, "eniac_panel", center-78, 302, 3)
            u.text(f"{i+1}  {PANEL_NAMES[i]}", center, 267, 16, TEAL if selected else INK, True, center=True)
            # Pequena etiqueta clara no topo de cada painel.
            label = ("ENERGIA", "CHAVE", "DADOS", "2 × t + 1", "TABELA")[i]
            u.text(label, center-1, 337, 12, DARK, True, center=True)
            if i == 0:
                pygame.draw.rect(self.canvas, "#29384b", (center-56, 389, 108, 89))
                lit = self.eniac.step > 0
                self.art.draw(self.canvas, "tube_on" if lit else "tube_off", center-26, 382, 2.4)
                u.text("LIGADA" if lit else "TROCAR", center, 495, 13, TEAL if lit else GOLD, True, center=True)
            elif i == 1:
                pygame.draw.rect(self.canvas, "#29384b", (center-56, 389, 108, 91))
                pygame.draw.circle(self.canvas, EDGE, (center, 425), 31)
                pygame.draw.circle(self.canvas, INK, (center, 425), 23)
                angle = (-135 + self.eniac.knob*90) * math.pi/180
                end = (center + 18*math.cos(angle), 425+18*math.sin(angle))
                pygame.draw.line(self.canvas, DARK, (center, 425), end, 5)
                u.text(f"{self.eniac.knob} / 3", center, 467, 19, INK, True, center=True)
            elif i == 2:
                pygame.draw.rect(self.canvas, "#29384b", (center-55, 389, 106, 89))
                u.text("t", center, 390, 18, TEAL, True, center=True)
                u.text("1  2", center, 419, 20, INK, center=True)
                u.text("3  4", center, 447, 20, INK, center=True)
            elif i == 4 and self.eniac.complete:
                pygame.draw.rect(self.canvas, PAPER, (center-51, 385, 102, 103))
                for row, (t, value) in enumerate(TABLE):
                    u.text(f"{t} → {value}", center, 389+row*23, 16, DARK, True, center=True)
            # Tomadas de cabos têm letras, além de cores.
            if i in (2, 3, 4):
                letter = "A" if i == 2 else "A / B" if i == 3 else "B"
                u.text(letter, center, 501, 16, GOLD if i < 4 else TEAL, True, center=True)
        if self.eniac.step >= 4:
            self.draw_cable(STATIONS[2]+15, STATIONS[3]-15, 526, GOLD, "A")
        if self.eniac.step >= 6:
            self.draw_cable(STATIONS[3]+15, STATIONS[4]-15, 535, TEAL, "B")
        u.box((1123, 369, 101, 183), "#304151", TEAL if self.eniac.station == 5 else EDGE, 5,
              3 if self.eniac.station == 5 else 1)
        u.text("MUSEU", 1174, 398, 17, INK, True, center=True)
        u.text("→", 1174, 438, 38, TEAL, True, center=True)
        pygame.draw.circle(self.canvas, GOLD, (1205, 481), 4)
        walking = abs(self.char_x - STATIONS[self.eniac.station]) > 3
        frame = 1 + int(self.time*3) % 2 if walking else 0
        self.art.draw(self.canvas, f"operator_{frame}", self.char_x-40, 480, 2, self.facing_left)
        if self.eniac.carrying:
            cable = "A" if self.eniac.step == 3 else "B"
            u.box((round(self.char_x+29), 522, 34, 34), GOLD if cable == "A" else TEAL, None, 7)
            u.text(cable, self.char_x+46, 525, 20, DARK, True, center=True)
        state = "MUSEU" if self.eniac.station == 5 else f"PAINEL {self.eniac.station+1}"
        if self.pending_interact:
            state += " · ação ao chegar"
        u.text(state, 640, 596, 16, INK, True, center=True)
        u.feedback(self.message, self.message_good)

    def draw_cable(self, start_x, end_x, y, color, letter):
        points = [(start_x, y-14), (start_x+13, y+5), (end_x-13, y+5), (end_x, y-14)]
        pygame.draw.lines(self.canvas, DARK, False, points, 9)
        pygame.draw.lines(self.canvas, color, False, points, 5)
        for x in (start_x, end_x):
            pygame.draw.circle(self.canvas, INK, (x, y-14), 5)

    def draw_learn(self):
        u = self.ui
        accent = GOLD if self.room == 1 else TEAL
        u.header("DESCOBERTA REGISTRADA", "Um selo, uma ideia para levar.",
                 "A história da computação também foi escrita por quem operava as máquinas.", accent)
        u.box((40, 166, 373, 442), PANEL, accent)
        self.art.draw(self.canvas, "stamp_loom" if self.room == 1 else "stamp_eniac", 128, 199, 3)
        u.text("SALA CONCLUÍDA", 226, 420, 20, accent, True, center=True)
        u.text("Tear de Cartões" if self.room == 1 else "Operador do ENIAC", 226, 461, 25, INK, True, center=True)
        u.paragraph("Selo guardado! Você pode revisitar esta sala quando quiser.",
                    67, 515, 320, 22 if u.large else 20)
        title = "Programar é dar instruções." if self.room == 1 else "Programar também era ligar cabos."
        body = ("No tear de Jacquard, cartões perfurados selecionavam os fios do tecido. "
                "Uma sequência de cartões criava um padrão que podia ser repetido." if self.room == 1 else
                "No ENIAC, mudar um programa envolvia conectar cabos e ajustar chaves. "
                "Seis mulheres foram pioneiras na programação dessa máquina.")
        u.text(title, 450, 180, 27, INK, True)
        end = u.paragraph(body, 450, 230, 760, 25 if u.large else 23, MUTED)
        if self.room == 1:
            entries = (("1804", "Cartões e tecido", "O tear de Jacquard automatiza padrões de tecelagem."),
                       ("1843", "Ada Lovelace", "Publica notas com um algoritmo para a Máquina Analítica."))
        else:
            entries = (("1946", "Apresentação do ENIAC", "Uma máquina enorme, com cerca de 18 mil válvulas."),
                       ("1951", "UNIVAC I", "A computação comercial ganha espaço nos Estados Unidos."))
        y = max(375, end+26)
        for year, heading, detail in entries:
            u.text(year, 450, y, 23, accent, True)
            u.text(heading, 544, y, 23, INK, True)
            u.paragraph(detail, 544, y+37, 665, 22 if u.large else 20, MUTED, leading=1.25)
            y += 101
        if self.room == 2:
            u.text("No jogo: tabela didática y = 2 × t + 1; não é uma simulação balística.",
                   450, 586, 15, MUTED)
        labels = (("Visitar sala 2" if self.room == 1 else "Ver passaporte"), "Jogar novamente", "Museu")
        for i, label in enumerate(labels):
            u.chip(label, (40+i*410, 633, 380, 61), self.selection == i, accent)

    def draw_passport(self):
        u = self.ui
        u.header("PASSAPORTE DIGITAL", "Suas pequenas grandes descobertas.",
                 f"{len(self.stamps)} de 2 salas descobertas. As visitas podem acontecer em qualquer ordem.")
        for i in range(2):
            x = 40+i*610
            earned = i+1 in self.stamps
            accent = (GOLD if i == 0 else TEAL) if earned else MUTED
            u.box((x, 173, 590, 407), PANEL, accent)
            if earned:
                self.art.draw(self.canvas, "stamp_loom" if i == 0 else "stamp_eniac", x+205, 204, 2.8)
            else:
                pygame.draw.circle(self.canvas, EDGE, (x+295, 292), 84, 3)
                u.text("?", x+295, 248, 62, MUTED, True, center=True)
            u.text("Tear de Cartões" if i == 0 else "Operador do ENIAC", x+295, 414, 30, INK, True, center=True)
            u.text("SELO CONQUISTADO" if earned else "UMA DESCOBERTA À SUA ESPERA", x+295, 471,
                   18, accent, True, center=True)
            u.paragraph("Você transformou furos em instruções." if i == 0 else
                        "Você conectou um programa com as mãos.", x+45, 520, 510, 20, MUTED)
        for i, label in enumerate(("Voltar ao museu", "Visitar sala 1", "Visitar sala 2")):
            u.chip(label, (40+i*410, 625, 380, 63), self.selection == i)

    def draw_settings(self):
        u = self.ui
        u.header("CONTROLES E ACESSO", "Três ações. O seu jeito de jogar.",
                 "Teclado, botões adaptados, gamepad USB/Bluetooth ou os três botões na tela.")
        u.box((40, 168, 610, 454), PANEL, EDGE)
        choices = ("Remapear três entradas do controle", "Remapear três teclas",
                   f"Texto ampliado: {'sim' if u.large else 'não'}",
                   f"Tela cheia: {'sim' if self.fullscreen else 'não'}", "Restaurar controles padrão", "Voltar ao museu")
        for i, label in enumerate(choices):
            u.chip(label, (61, 188+i*70, 568, 54), self.selection == i, GOLD, 20)
        u.box((674, 168, 566, 454), PANEL, EDGE)
        u.text("Dispositivos conectados", 699, 191, 24, TEAL, True)
        devices = self.controls.device_label()
        if len(devices) > 105:
            devices = devices[:102] + "…"
        end = u.paragraph(devices, 699, 235, 516, 22 if u.large else 20, MUTED)
        y = max(327, end+20)
        u.text("TECLADO ATUAL", 699, y, 17, GOLD, True)
        names = ("Esquerda", "Direita", "Interagir")
        for i, (action, name) in enumerate(zip(ACTIONS, names)):
            u.text(name, 699, y+37+i*36, 21, INK)
            u.text(self.controls.key_label(action), 941, y+37+i*36, 21, GOLD, True)
        u.paragraph("Controle padrão: direcional ou analógico horizontal + botão 1 (A/✕ em muitos modelos). "
                    "Para usar três botões físicos, escolha remapear controle.", 699, 505, 516, 19, MUTED, leading=1.25)
        u.feedback(self.capture_status or "Todas as telas usam as mesmas três ações. Não é preciso combinar botões.")

    def draw_capture(self):
        u = self.ui
        overlay = pygame.Surface((W, 715), pygame.SRCALPHA)
        overlay.fill((9, 14, 25, 235))
        self.canvas.blit(overlay, (0, 0))
        c = self.controls.capture
        index = len(c["bindings"])
        kind = "controle externo" if c["kind"] == "pad" else "teclado"
        u.box((180, 161, 920, 455), PANEL, GOLD, 18, 2)
        u.text(f"CONFIGURAR {kind.upper()}", 220, 196, 19, GOLD, True)
        u.text(f"{index+1} / 3", 1015, 187, 32, TEAL, True, center=True)
        action = ("ESQUERDA", "DIREITA", "INTERAGIR")[index]
        u.text(f"Ative a entrada para {action}", 220, 263, 34, INK, True)
        text = ("Aperte um botão, mova o direcional ou incline um eixo. Solte antes da próxima ação. "
                "Cada ação precisa de uma entrada diferente." if c["kind"] == "pad" else
                "Aperte a tecla que você quer usar. Escolha três teclas diferentes, uma para cada ação.")
        u.paragraph(text, 220, 337, 832, 26 if u.large else 24, MUTED)
        if c["message"]:
            u.paragraph(c["message"], 220, 464, 832, 22, CORAL)
        hint = ("Espaço cancela. Você também pode tocar em Cancelar na parte inferior." if c["kind"] == "pad" else
                "Para cancelar sem mudar as teclas, toque no botão Cancelar na parte inferior.")
        u.paragraph(hint, 220, 535, 832, 20, MUTED)
