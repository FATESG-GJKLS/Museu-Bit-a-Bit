"""Percurso físico em uma grade de quatro colunas. N, L, S e O são 0…3."""
WIDTH = 4
DEVICES = {0: ("PC origem", (1,)), 3: ("Roteador", (3, 2)),
           8: ("Servidor", (0, 1)), 11: ("PC destino", (3,))}
CABLES = (1, 2, 4, 5, 6, 7, 9, 10)
ELBOWS = (4, 7)
START = (0, 1, 2, 0, 0, 1, 0, 0)
DIRECTIONS = ("cima", "direita", "baixo", "esquerda")

def ports(cell, turns):
    if cell in DEVICES:
        return DEVICES[cell][1]
    rotation = turns[CABLES.index(cell)]
    shape = (0, 1) if cell in ELBOWS else (0, 2)
    return tuple((side + rotation) % 4 for side in shape)

def trace(turns):
    path = [0]
    incoming = None
    while path[-1] != 11:
        cell = path[-1]
        direction = next(side for side in ports(cell, turns) if side != incoming)
        row, col = divmod(cell, WIDTH)
        dr, dc = ((-1,0),(0,1),(1,0),(0,-1))[direction]
        row, col = row + dr, col + dc
        other = row * WIDTH + col
        incoming = (direction + 2) % 4
        if not (0 <= row < 3 and 0 <= col < WIDTH) or other in path or incoming not in ports(other, turns):
            break
        path.append(other)
    return path

def complete(path):
    return [cell for cell in path if cell in DEVICES] == [0, 3, 8, 11]
