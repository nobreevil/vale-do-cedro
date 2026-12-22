"""Convite, placar e cerimônia dos ginásios."""
from functools import lru_cache
import pygame as pg
from pygame import Vector2 as V
from vale.gameplay import gym
from vale.gameplay.combat import ripple, star, unit
from vale.gameplay.capture import shell
from vale.engine.spritesheet import gallery
from vale.ui import duel as talk
from vale.ui.design import (
    GOLD, INK, JADE, MUTED, PAPER, SOFT, badge as ball, box, button, cast, label, paragraph, stage,
)

RIVAL = ('dare', 'beaten', 'rematch')     # conversas de treinador, em ui/duel.py
ACCEPT = pg.Rect(700, 584, 330, 48)
LATER = pg.Rect(498, 584, 190, 48)
DONE = pg.Rect(430, 560, 240, 48)


@lru_cache(4)
def portrait(height):
    from vale.actors.residents import atlas, PEOPLE
    from vale.engine.motion import Motion
    from vale.actors.actors import RIGS
    im = Motion(RIGS['leader'], seed=1).pose(0)[0]
    im = im.subsurface(im.get_bounding_rect())
    return pg.transform.smoothscale(im, (round(im.get_width() * height / im.get_height()), height))


@lru_cache(4)
def stone(size, won=True):
    """Insígnia Pedra: octógono lapidado, com a mesma luz do alto do jogo."""
    n = size * 4
    s = pg.Surface((n, n), pg.SRCALPHA)
    c = V(n / 2, n / 2)

    def ring(r):
        return [c + V(r * n / 2, 0).rotate(22.5 + 45 * i) for i in range(8)]
    tones = ['c3ccd6', '8b96a5', '6e7988', '5b6675', '7a8594', 'a7b2bf', 'dfe6ec', 'eef3f6'] if won else ['34475c'] * 8
    pg.draw.polygon(s, '#1b2632', ring(1))
    a, b = ring(.92), ring(.56)
    for i in range(8):
        pg.draw.polygon(s, '#' + tones[i], [a[i], a[(i + 1) % 8], b[(i + 1) % 8], b[i]])
    pg.draw.polygon(s, '#aab5c1' if won else '#2a3b4f', b)
    pg.draw.polygon(s, '#cfd8e0' if won else '#30435a', [b[4], b[5], b[6], b[7]])
    return pg.transform.smoothscale(s, (size, size))


def key(g, k):
    if g.trial in RIVAL:
        return talk.key(g, k)
    if g.trial == 'offer' and k in (pg.K_1, pg.K_RETURN, pg.K_KP_ENTER):
        if g.life > 0:
            gym.start(g)
        else:
            g.audio('dismiss')
    elif k in (pg.K_ESCAPE, pg.K_RETURN, pg.K_KP_ENTER):
        gym.leave(g)


def click(g, q, button):
    if button != 1:
        return
    if g.trial in RIVAL:
        return talk.click(g, q)
    if g.trial == 'offer':
        if ACCEPT.collidepoint(q):
            key(g, pg.K_1)
        elif LATER.collidepoint(q):
            key(g, pg.K_ESCAPE)
    elif DONE.collidepoint(q):
        key(g, pg.K_ESCAPE)


def draw(g, s):
    if g.trial in RIVAL:
        return talk.draw(g, s)
    cfg = gym.GYMS['pewter']
    won = 'pewter' in g.progress.badges
    if g.trial == 'offer':
        stage(s, 'rock', 540, 400)
        im = stone(300)
        im.set_alpha(70)
        s.blit(im, im.get_rect(center=(120, 170)))
        cast(s, portrait(430), midbottom=(222, 622))
        label(s, 566, 66, 'Brock', 62, PAPER, 'midleft', True, True)
        label(s, 556, 112, 'Líder do Ginásio de Pewter', 22, GOLD, 'midleft', True, True)
        quote = ('Boa luta aquela! Quer uma revanche? Só pela experiência, sem novo prêmio.' if won else
                 'Rocha não tem pressa. Espera, avança e só então mostra onde é fraca.')
        paragraph(s, 548, 152, quote, 500, 20, PAPER, 27)
        for i, (species, level) in enumerate(cfg['team']):
            x = 540 + i * 262
            art = gallery(species, 2, 116, 116)
            cast(s, art, midbottom=(x + 56, 348))
            label(s, x + 118, 292, species.capitalize(), 28, PAPER, 'midleft', True, True)
            label(s, x + 118, 320, f'Nv. {level}', 20, GOLD, 'midleft', True, True)
        label(s, 498, 394, 'Como vencer', 24, PAPER, 'midleft', True, True)
        y = paragraph(s, 490, 424, 'Onix investe em linha reta. Esquive para o lado e ataque enquanto ele se recupera.', 550, 17, SOFT, 23)
        paragraph(s, 484, y + 8, gym.advice(g), 550, 17, JADE, 23)
        button(s, g, *LATER, 'Esc    Agora não')
        button(s, g, *ACCEPT, '1    Aceitar desafio', True)
        return
    first = g.trial == 'badge'
    stage(s, 'rock', 1600, 1500)
    c = V(550, 214)
    if g.effects:
        rays = pg.Surface(s.get_size(), pg.SRCALPHA)
        for i in range(12):
            a = i * 30 + g.clock * 9
            pg.draw.polygon(rays, (255, 236, 180, 26), [c, c + V(980, 0).rotate(a - 5), c + V(980, 0).rotate(a + 5)])
        s.blit(rays, (0, 0))
        for i in range(10):
            star(s, c + V(136 + 8 * (i % 3), 0).rotate(i * 36 + g.clock * 24), 9, 'ffe9a0')
    im = stone(210)
    s.blit(im, im.get_rect(center=c))
    label(s, 550, 380, 'Insígnia Pedra conquistada!' if first else 'Revanche vencida!', 52, PAPER, title=True, tall=True)
    label(s, 550, 426, 'Brock reconhece a sua vitória. Pewter vai lembrar disso.' if first else
          'Você está mais forte. Volte quando quiser.', 19, SOFT)
    if first:
        for i, (n, name) in enumerate(((cfg['coins'], 'moedas'), (cfg['balls'], 'Great Balls'), (cfg['xp'], 'XP'), ('1/8', 'insígnias'))):
            label(s, 340 + 140 * i, 476, n if i == 3 else f'+{n}', 34, GOLD, title=True, tall=True)
            label(s, 340 + 140 * i, 506, name, 16, SOFT)
    button(s, g, *DONE, 'Enter    Continuar', True)


def lane(s, tg, cam, now):
    """Faixa no chão que se enche até o instante da investida."""
    a, b = tg.start_point - cam, tg.end - cam
    way = b - a
    if way.length() < 1:
        return
    side = way.normalize().rotate(90)
    side = V(side.x * tg.radius, side.y * tg.radius * .62)
    k = unit((now - tg.start) / (tg.impact - tg.start))
    veil = pg.Surface(s.get_size(), pg.SRCALPHA)
    pg.draw.polygon(veil, (255, 96, 70, 58), [a - side, b - side, b + side, a + side])
    tip = a + way * k
    pg.draw.polygon(veil, (255, 128, 74, 92), [a - side, tip - side, tip + side, a + side])
    for i in range(1, 6):
        q = a + way * (i / 6)
        head = way.normalize() * 13
        pg.draw.lines(veil, (255, 236, 190, 190 if i / 6 < k else 90), False,
                      [q - head + side * .42, q, q - head - side * .42], 4)
    pg.draw.polygon(veil, (255, 214, 140, 225), [a - side, b - side, b + side, a + side], 2)
    s.blit(veil, (0, 0))


def field(g, s):
    """Pokébola do líder, janela de recuperação e transição de entrada."""
    d = g.duel
    if not d:
        return
    for spot in d.spots[:len(d.wave)] if d.phase == 'send' and 0 <= d.age else ():
        k = unit(d.age / .8)
        source = g.residents[d.cfg['who']][1] - g.cam - V(0, 45)
        q = source.lerp(spot - g.cam, k) - V(0, 90 * k * (1 - k) * 4 * .5)
        if k < 1:
            im = shell()
            s.blit(im, im.get_rect(center=q))
        else:
            u = unit((d.age - .8) / .3)
            for i in range(10):
                star(s, spot - g.cam - V(0, 20) + V(20 + 56 * u, 0).rotate(i * 36), 13 * (1 - u) + 3, 'ff9aa2' if i % 2 else 'ffffff')
            ripple(s, spot - g.cam, 74 * u, 'ffd0c0')
    if g.active and g.t < d.exposed:
        left = (d.exposed - g.t) / gym.EXPOSED
        q = g.foe - g.cam
        for i in range(5):
            a = V(1, 0).rotate(i * 72 + g.t * 190)
            star(s, q + V(a.x * 46, a.y * 15 - g.wild.rig.tag * .82), 9, 'ffe259')
        pg.draw.rect(s, '#2b2018', (q.x - 42, q.y + 34, 84, 8))
        pg.draw.rect(s, '#ffe259', (q.x - 40, q.y + 36, max(1, round(80 * left)), 4))


def score(g, s):
    d = g.duel
    if not d or d.phase == 'intro':
        return
    team = d.cfg['team']
    w = 74 + 24 * len(team)
    box(s, 704, 14, w, 34)
    label(s, 716, 30, d.cfg['leader'], 15, PAPER, 'midleft', True)
    for i in range(len(team)):
        x = 778 + 24 * i
        if i < d.fallen:
            pg.draw.circle(s, '#6d727a', (x, 31), 8, 2)
        else:
            ball(s, x, 31, 8)


def curtain(g, s):
    d = g.duel
    if d and d.phase == 'intro':
        k = 1 - abs(d.age - .5) / .5
        veil = pg.Surface(s.get_size(), pg.SRCALPHA)
        veil.fill((8, 12, 22, round(255 * unit(k * 1.4))))
        s.blit(veil, (0, 0))
