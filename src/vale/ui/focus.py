"""Navegação dos menus pelo controle.

Cada quadro, o próprio desenho registra onde se pode clicar: `design.button`, `tab` e `hot`
já fazem isso, e uma casa desenhada à mão chama `mark`. O direcional leva o cursor ao alvo mais
perto e A clica nele, então janela nova funciona no controle sem cadastro extra. Um campo de
texto aberto chama `typing`, que mostra o teclado da tela (ui/osk.py) para quem usa controle.
"""
import pygame as p
from pygame import Vector2 as V

SCREEN = p.Rect(0, 0, 1100, 660)
WAY = {p.K_RIGHT: (1, 0), p.K_LEFT: (-1, 0), p.K_DOWN: (0, 1), p.K_UP: (0, -1)}

marks = []          # alvos da janela de cima, na ordem do desenho
chief = None        # botão principal, onde a navegação começa
at = None           # alvo em que o direcional parou
field = None        # campo de texto aberto neste quadro
pad = False         # a última entrada veio do controle


def begin():
    """Uma janela nova cobre a tela: só ela pode ser alcançada."""
    global chief, field
    marks.clear()
    chief = field = None


def mark(r, main=False):
    global chief
    r = p.Rect(r)
    if r.w > 3 and r.h > 3 and SCREEN.collidepoint(r.center) and r not in marks:
        marks.append(r)
    if main:
        chief = r


def drop(r):
    """Tira um alvo que não faz nada sozinho, como a linha de um controle deslizante."""
    if p.Rect(r) in marks:
        marks.remove(p.Rect(r))


def typing(r):
    global field
    field = p.Rect(r)


def _gap(a0, a1, b0, b1):
    return max(0, b0 - a1, a0 - b1)


def cost(a, b, way):
    """Distância de `a` até `b` na direção pedida, ou None se `b` não está para lá."""
    x, y = way
    ahead = (b.centerx - a.centerx) * x + (b.centery - a.centery) * y
    if ahead < 3:
        return None
    if x:
        along, across, off = _gap(a.x, a.right, b.x, b.right), _gap(a.y, a.bottom, b.y, b.bottom), abs(a.centery - b.centery)
        inside = a.x < b.centerx < a.right
    else:
        along, across, off = _gap(a.y, a.bottom, b.y, b.bottom), _gap(a.x, a.right, b.x, b.right), abs(a.centerx - b.centerx)
        inside = a.y < b.centery < a.bottom
    if inside and across:
        return None             # está ao lado, e não na direção pedida
    beside = 400 if across and not along else 0       # só quando não há nada claramente à frente
    return beside + along + 3 * across + .12 * off + .02 * ahead


def step(k):
    """Novo alvo para a seta `k`, ou None quando a janela não tem alvos."""
    global at
    if not marks:
        return None
    if at not in marks:
        at = chief if chief in marks else marks[0]
        return at
    found = [(c, i) for i, r in enumerate(marks) if r != at and (c := cost(at, r, WAY[k])) is not None]
    if found:
        at = marks[min(found)[1]]
    return at


def aimed():
    """Alvo que o botão A clica agora, ou None para usar o Enter da janela."""
    return at if at in marks else None


def forget():
    global at
    at = None


def lost():
    """Alvos da janela atual que o direcional não alcança. Usado nos testes."""
    global at
    everything = list(marks)
    if not everything:
        return []
    at = None
    step(p.K_DOWN)
    seen, queue = {tuple(at)}, [at]
    while queue:
        here = queue.pop()
        for k in WAY:
            at = here
            r = step(k)
            if tuple(r) not in seen:
                seen.add(tuple(r))
                queue.append(r)
    at = None
    return [r for r in everything if tuple(r) not in seen]


def center(r):
    return V(r.center)
