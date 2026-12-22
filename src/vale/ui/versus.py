"""Duelo entre jogadores na tela: placar, contagem, escolha do próximo e resultado."""
import pygame as pg

from vale.gameplay import party
from vale.net.versus import RESULT
from vale.ui.gym import ball
from vale.ui.design import GOLD, JADE, PAPER, SOFT, blank, box, button, fit, label

QUIT = pg.Rect(706, 64, 180, 26)


def pips(s, x, y, alive, total, step):
    """Pokébolas de quem ainda está de pé. `step` diz para que lado crescem."""
    for i in range(total):
        at = x + step * i
        if i < alive:
            ball(s, at, y, 8)
        else:
            pg.draw.circle(s, '#6d727a', (at, y), 8, 2)


def board(s, y, a, b, x, z):
    """Placar com os dois nomes, no alto da tela."""
    box(s, 330, y, 440, 44, 226)
    for name, (alive, total), at, side, anchor in ((a, x, 346, 1, 'midleft'), (b, z, 754, -1, 'midright')):
        label(s, at, y + 13, name, fit(name, 170, 17), PAPER, anchor, True)
        pips(s, at + 8 * side, y + 31, alive, total, 20 * side)
    label(s, 550, y + 22, '×', 26, GOLD, title=True)


def corner(s, x, name, alive, total):
    """Lado de um duelista, ao lado do quadro do alvo."""
    box(s, x, 14, 180, 44, 214)
    label(s, x + 10, 27, name, fit(name, 160, 16), PAPER, 'midleft', True)
    pips(s, x + 18, 45, alive, total, 20)


def standing(g):
    alive = sum(party.stats(g, u)[1] > 0 for u in party.roster(g) if u in g.versus.tops)
    return alive, len(g.versus.tops)


def draw(g, s):
    """Chamado depois do resto da interface do campo."""
    net = g.net
    if not net or g.hidden or g.window():
        return
    d = g.versus
    if d:
        total = len(d.roster)
        corner(s, 214, net.name, *standing(g))
        corner(s, 706, d.name, total - d.fallen, total)
        if d.phase == 'count':
            n = max(1, -(-int(d.wait * 100) // 100))
            band(s, 136, 150)
            label(s, 550, 194, n, 108, GOLD, title=True, tall=True)
            label(s, 550, 264, f'Níveis limitados a {d.cap}. Ninguém perde nada neste duelo.', 17, PAPER)
        elif g.life:
            box(s, *QUIT, 200)
            button(s, g, *QUIT, 'Desistir do duelo' if not d.sure else 'Desistir mesmo?')
        return
    q = net.result
    if q:
        age = net.t - q['at']
        if age > RESULT:
            net.result = None
        else:
            won = q['win'] == net.id
            band(s, 136, 124)
            title = 'Vitória!' if won else f"{q['name']} venceu" if q['win'] else 'Duelo encerrado'
            label(s, 550, 182, title, 58, JADE if won else GOLD if not q['win'] else PAPER, title=True, tall=True)
            label(s, 550, 232, (q['why'] + ' ' if q['why'] else '') + 'Sua equipe voltou como estava.', 17, SOFT)
        return
    for (a, b), (x, y, _) in list(net.rings.items())[:1]:
        if not g.active and not g.duel and a in net.people and b in net.people:
            board(s, 14, net.people[a][0], net.people[b][0], x, y)


def band(s, y, h):
    im = blank(1100, h)
    for x in range(1100):
        im.fill((10, 11, 14, round(205 * (1 - abs(x - 550) / 550) ** .7)), (x, 0, 1, h))
    s.blit(im, (0, y))


def click(g, q):
    """Desistir pede um segundo toque."""
    d = g.versus
    if not d or d.phase != 'fight' or not g.life or not QUIT.collidepoint(q):
        return False
    if d.sure:
        g.net.link.send(dict(t='yield'))
    d.sure = not d.sure
    g.audio('tick')
    return True
