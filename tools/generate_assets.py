"""Desenha os sprites originais do MVP. Requer somente Pygame.

As imagens prontas já acompanham o jogo; executar este arquivo é opcional.
"""
import os
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
from pathlib import Path
import pygame

OUT = Path(__file__).resolve().parent.parent / "assets" / "sprites"
OUT.mkdir(parents=True, exist_ok=True)
pygame.display.init()


def rect(s, c, box):
    pygame.draw.rect(s, c, box)


def save(s, name):
    pygame.image.save(s, str(OUT / f"{name}.png"))


# Tear de madeira: moldura, travessas, urdidura e rolos separados.
s = pygame.Surface((112, 120), pygame.SRCALPHA)
rect(s, "#131b2a", (5, 112, 104, 7))
for x in (8, 94):
    rect(s, "#533929", (x, 11, 11, 103))
    rect(s, "#ac7145", (x, 11, 7, 100))
    rect(s, "#d3a269", (x, 13, 3, 96))
    rect(s, "#e7be82", (x-4, 108, 19, 6))
for y in (10, 32, 94):
    rect(s, "#754e33", (5, y, 102, 10))
    rect(s, "#d8ab70", (5, y, 102, 4))
rect(s, "#382e2d", (22, 41, 69, 53))
for x in range(25, 90, 4):
    rect(s, "#d8c29c", (x, 41, 1, 53))
for y in range(45, 92, 6):
    rect(s, "#8d7d65", (24, y, 66, 1))
rect(s, "#f3d9a6", (23, 96, 68, 8))
rect(s, "#ad7046", (19, 102, 77, 5))
rect(s, "#fa947e", (51, 82, 20, 4))
rect(s, "#e9bd75", (57, 77, 6, 14))
rect(s, "#49382b", (0, 43, 8, 24))
rect(s, "#d7a467", (0, 43, 5, 24))
for x, y in ((12, 14), (98, 14), (12, 97), (98, 97)):
    rect(s, "#47362c", (x, y, 3, 3))
save(s, "loom")

# Operadora com 3 poses: cabelo, rosto, roupa, mãos e sapatos legíveis.
for frame in range(3):
    s = pygame.Surface((40, 56), pygame.SRCALPHA)
    rect(s, "#0b1020", (4, 53, 32, 3))
    rect(s, "#332c36", (11, 2, 18, 21))
    rect(s, "#503b45", (8, 6, 24, 13))
    rect(s, "#76514d", (11, 4, 18, 5))
    rect(s, "#efb896", (12, 10, 16, 14))
    rect(s, "#e69f80", (10, 15, 3, 7))
    rect(s, "#e69f80", (27, 15, 3, 7))
    rect(s, "#1a2434", (15, 14, 3, 3))
    rect(s, "#1a2434", (23, 14, 3, 3))
    rect(s, "#ba7471", (18, 20, 6, 2))
    rect(s, "#efb896", (17, 23, 7, 4))
    rect(s, "#3b806f", (10, 27, 21, 17))
    rect(s, "#84dfc7", (13, 28, 15, 15))
    rect(s, "#d7e9d5", (17, 27, 7, 8))
    rect(s, "#e6e5cf", (10, 27, 5, 18))
    rect(s, "#b3cbbd", (26, 27, 5, 18))
    rect(s, "#e6e5cf", (6, 29, 5, 12))
    rect(s, "#b3cbbd", (30, 29, 5, 12))
    rect(s, "#efb896", (6, 41, 5, 5))
    rect(s, "#efb896", (30, 41, 5, 5))
    rect(s, "#f2c46e", (23, 32, 4, 4))
    rect(s, "#27354b", (12, 44, 8, 9))
    rect(s, "#33465c", (22, 44, 7, 9))
    offset = -2 if frame == 1 else 2 if frame == 2 else 0
    rect(s, "#f4e6c7", (10 + offset, 51, 10, 3))
    rect(s, "#a6b5b7", (22 - offset, 51, 10, 3))
    save(s, f"operator_{frame}")

# Armário do ENIAC; estados e componentes são sobrepostos pela interface.
s = pygame.Surface((52, 86), pygame.SRCALPHA)
rect(s, "#0a101b", (2, 3, 49, 80))
rect(s, "#38475a", (0, 0, 48, 80))
rect(s, "#718394", (0, 0, 48, 4))
rect(s, "#a0b0b6", (0, 0, 3, 80))
rect(s, "#1a2739", (6, 8, 36, 16))
rect(s, "#d6d7bf", (9, 11, 30, 9))
rect(s, "#4b5e71", (6, 28, 36, 45))
for x in (9, 20, 31):
    rect(s, "#182337", (x, 31, 7, 21))
    rect(s, "#9db6bc", (x+1, 32, 5, 12))
    rect(s, "#f2c46e", (x+2, 38, 3, 5))
    rect(s, "#182337", (x, 46, 7, 5))
    rect(s, "#af9f83", (x+1, 51, 2, 3))
for y in (61, 65, 69):
    rect(s, "#1a2635", (10, y, 28, 2))
for x in (7, 36):
    rect(s, "#132135", (x, 80, 6, 6))
save(s, "eniac_panel")

for lit in (False, True):
    s = pygame.Surface((20, 38), pygame.SRCALPHA)
    rect(s, "#a5c8cb", (5, 2, 10, 3))
    rect(s, "#a5c8cb", (3, 5, 14, 22))
    rect(s, "#243b4d", (5, 7, 10, 18))
    rect(s, "#f2c46e" if lit else "#5a5360", (7, 11, 6, 12))
    rect(s, "#fff0bc" if lit else "#7e7376", (9, 13, 2, 8))
    rect(s, "#7f8a9a", (4, 27, 12, 6))
    for x in (5, 9, 13):
        rect(s, "#ccbc9c", (x, 33, 2, 5))
    save(s, "tube_on" if lit else "tube_off")

s = pygame.Surface((48, 36), pygame.SRCALPHA)
rect(s, "#62492f", (1, 5, 46, 30))
rect(s, "#f2dbac", (0, 1, 44, 30))
rect(s, "#fff0ce", (0, 1, 44, 3))
for row, holes in enumerate(((1, 0, 1, 1, 0, 0), (0, 1, 0, 0, 1, 0), (1, 1, 1, 0, 1, 1))):
    for col, hole in enumerate(holes):
        if hole:
            rect(s, "#253046", (5 + col*6, 7 + row*7, 3, 4))
save(s, "card")

for name, color in (("stamp_loom", "#f2c46e"), ("stamp_eniac", "#84dfc7")):
    s = pygame.Surface((64, 64), pygame.SRCALPHA)
    pygame.draw.circle(s, color, (32, 32), 30, 3)
    pygame.draw.circle(s, color, (32, 32), 24, 1)
    if name == "stamp_loom":
        for row, width in enumerate((1, 3, 5, 3, 1)):
            rect(s, color, (32-width*3, 17+row*6, width*6, 5))
    else:
        rect(s, color, (24, 17, 16, 25))
        rect(s, "#20283b", (28, 21, 8, 17))
        rect(s, color, (30, 26, 4, 10))
        for x in (25, 31, 37):
            rect(s, color, (x, 43, 2, 5))
    save(s, name)

pygame.quit()
print(f"Sprites gerados em {OUT}")
