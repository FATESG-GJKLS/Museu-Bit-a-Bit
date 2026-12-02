"""Interface em alta resolução e sprites pequenos ampliados sem suavização."""
from pathlib import Path
import pygame

ROOT = Path(__file__).resolve().parent.parent
W, H = 1280, 800
BG = "#111522"
PANEL = "#20283b"
PANEL_LIGHT = "#2b354b"
INK = "#f3efdf"
MUTED = "#b1bdd1"
GOLD = "#f2c46e"
CORAL = "#fa947e"
TEAL = "#84dfc7"
EDGE = "#45516a"
PAPER = "#e7d9b8"
DARK = "#182131"


class Art:
    def __init__(self):
        self.originals = {}
        self.scaled = {}
        for path in (ROOT / "assets" / "sprites").glob("*.png"):
            self.originals[path.stem] = pygame.image.load(str(path)).convert_alpha()

    def draw(self, surface, name, x, y, scale=1, flip=False):
        key = (name, scale, flip)
        if key not in self.scaled:
            source = self.originals[name]
            source = pygame.transform.scale(source, (round(source.get_width() * scale),
                                                     round(source.get_height() * scale)))
            if flip:
                source = pygame.transform.flip(source, True, False)
            self.scaled[key] = source
        surface.blit(self.scaled[key], (round(x), round(y)))


class UI:
    def __init__(self, surface):
        self.s = surface
        self.fonts = {}
        self.large = False
        self.issues = []

    def font(self, size, bold=False):
        key = (size, bold)
        if key not in self.fonts:
            path = ROOT / "assets" / "fonts" / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")
            self.fonts[key] = pygame.font.Font(str(path), size)
        return self.fonts[key]

    def text(self, text, x, y, size=22, color=INK, bold=False, center=False):
        image = self.font(size, bold).render(str(text), True, color)
        rectangle = image.get_rect(midtop=(x, y)) if center else image.get_rect(topleft=(x, y))
        self.s.blit(image, rectangle)
        if not pygame.Rect(0, 0, W, H).contains(rectangle):
            self.issues.append((str(text), tuple(rectangle)))
        return rectangle

    def paragraph(self, text, x, y, width, size=None, color=MUTED, bold=False, leading=1.36):
        size = size or (25 if self.large else 22)
        font = self.font(size, bold)
        lines = []
        for block in text.split("\n"):
            line = ""
            for word in block.split():
                candidate = f"{line} {word}".strip()
                if font.size(candidate)[0] > width and line:
                    lines.append(line)
                    line = word
                else:
                    line = candidate
            lines.append(line)
        for line in lines:
            self.text(line, x, y, size, color, bold)
            y += round(size * leading)
        return y

    def box(self, rect, fill=PANEL, edge=None, radius=14, border=1):
        pygame.draw.rect(self.s, fill, rect, border_radius=radius)
        if edge:
            pygame.draw.rect(self.s, edge, rect, border, border_radius=radius)

    def line(self, start, end, color=EDGE, width=1):
        pygame.draw.line(self.s, color, start, end, width)

    def chip(self, text, rect, selected=False, color=GOLD, size=21):
        self.box(rect, PANEL_LIGHT if selected else PANEL, color if selected else EDGE,
                 radius=10, border=3 if selected else 1)
        self.text(text, rect[0] + rect[2] // 2, rect[1] + (rect[3] - size - 5) // 2,
                  size, color if selected else INK, True, center=True)

    def backdrop(self):
        self.s.fill(BG)
        for x in range(24, W, 32):
            for y in range(20, 710, 32):
                self.s.set_at((x, y), pygame.Color("#242c40"))

    def header(self, section, title, subtitle="", accent=GOLD):
        self.text("MUSEU  BIT A BIT", 40, 22, 17, MUTED, True)
        width = self.font(17, True).size(section)[0]
        self.text(section, 1240-width, 22, 17, accent, True)
        self.text(title, 40, 58, 38, INK, True)
        if subtitle:
            self.text(subtitle, 42, 111, 20, MUTED)
        self.line((40, 145), (1240, 145))

    def footer_rects(self):
        return [pygame.Rect(40, 728, 282, 54), pygame.Rect(336, 728, 282, 54),
                pygame.Rect(632, 728, 608, 54)]

    def footer(self, controls, action="Interagir", capture=False):
        self.line((40, 714), (1240, 714))
        labels = [f"{controls.key_label('left')}   Esquerda",
                  f"{controls.key_label('right')}   Direita",
                  f"{controls.key_label('act')}   {action}"]
        if capture:
            labels = ["←   Esquerda", "→   Direita", "●   Cancelar configuração"]
        for i, (rectangle, label) in enumerate(zip(self.footer_rects(), labels)):
            self.box(rectangle, PANEL_LIGHT if i == 2 else PANEL, GOLD if i == 2 else EDGE, radius=10)
            size = 20
            while size > 14 and self.font(size, True).size(label)[0] > rectangle.w-24:
                size -= 1
            self.text(label, rectangle.centerx, rectangle.y + (54-size-5)//2, size,
                      GOLD if i == 2 else INK, True, center=True)

    def feedback(self, message, good=False):
        self.box((40, 644, 1200, 60), "#203a3b" if good else PANEL, None, 10)
        self.text("GUIA", 58, 663, 17, TEAL if good else GOLD, True)
        self.paragraph(message, 122, 653, 1092, 19, INK, leading=1.2)
