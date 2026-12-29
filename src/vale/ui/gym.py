"""Convite, placar e cerimônia dos ginásios."""
from functools import lru_cache
from math import cos, radians, sin
import pygame as pg
from vale.engine.stage import shrink
from pygame import Vector2 as V
from vale.gameplay import gym
from vale.gameplay.combat import ripple, star, unit
from vale.gameplay.capture import shell
from vale.engine.spritesheet import gallery
from vale.ui import duel as talk
from vale.ui.design import (
    GOLD, INK, JADE, MUTED, PAPER, SOFT, badge as ball, box, button, cast, label, paragraph, stage, width,
)

RIVAL = ('dare', 'beaten', 'rematch')     # conversas de treinador, em ui/duel.py
ACCEPT = pg.Rect(700, 584, 330, 48)
LATER = pg.Rect(498, 584, 190, 48)
DONE = pg.Rect(430, 560, 240, 48)


@lru_cache(8)
def portrait(height, who='leader'):
    from vale.engine.motion import Motion
    from vale.actors.actors import RIGS
    im = Motion(RIGS[who], seed=1).pose(0)[0]
    im = im.subsurface(im.get_bounding_rect())
    return shrink(im, (round(im.get_width() * height / im.get_height()), height))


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
    return shrink(s, (size, size))


@lru_cache(12)
def medal(key, size, won=True):
    """Insígnia de cada ginásio, com facetas claras no alto e escuras embaixo."""
    if key == 'pewter':
        return stone(size, won)
    n = size * 4
    s = pg.Surface((n, n), pg.SRCALPHA)
    c = V(n / 2, n / 2)
    if key == 'cerulean':       # gota
        rim = [V(0, -1)] + [V(.66 * sin(a), .3 - .64 * cos(a)) for a in (radians(50 + 260 * i / 12) for i in range(13))]
        tones = ['bff0ff', '8fdcf6', '6cc6ec', '4aa9da', '358fc4', '2a78ac', '256b9c', '2a78ac', '3a95ca', '58b6e2', '84d5f2', 'aee9fc', 'd9f7ff', 'e9fbff']
        core = '8fdcf6'
    elif key == 'celadon':      # flor arco-íris (8 pétalas)
        rim = [V(0, -(1 if i % 2 == 0 else .72)).rotate(22.5 * i) for i in range(16)]
        tones = ['78f09c', '5ee6ff', 'b88cff', 'ff7ac8', 'ff8c66', 'ffd85e', 'a6f266', '5ce2b8']
        core = 'ffd85e'
    elif key == 'saffron':      # cristal psíquico
        rim = [V(0, -1), V(.72, -.28), V(.56, .62), V(0, 1), V(-.56, .62), V(-.72, -.28)]
        tones = ['f4b8ff', 'd882ff', 'b258e8', '8a3ac4', 'b258e8', 'e49eff']
        core = 'f4b8ff'
    elif key == 'fuchsia':      # coração/alma ninja
        rim = [V(0, -.75), V(.62, -.92), V(.95, -.2), V(0, 1), V(-.95, -.2), V(-.62, -.92)]
        tones = ['ff92c8', 'e65ca8', 'c23c8c', '9a2870', 'c23c8c', 'f078b8']
        core = 'ff92c8'
    elif key == 'cinnabar':     # chama vulcânica
        rim = [V(0, -1), V(.58, -.35), V(.9, .18), V(.48, .92), V(0, .72), V(-.48, .92), V(-.9, .18), V(-.58, -.35)]
        tones = ['fff08a', 'ffc247', 'ff8438', 'e64c2e', 'c43222', 'e64c2e', 'ff8438', 'ffd45a']
        core = 'ff6a2e'
    elif key == 'indigo':       # estrela da Liga Pokémon
        rim = [V(0, -(1 if i % 2 == 0 else .52)).rotate(36 * i) for i in range(10)]
        tones = ['fff6b8', 'ffd85e', 'f2b438', 'd89224', 'f2b438']
        core = '5ee6ff'
    else:                       # raio de sol (vermilion): oito pontas
        rim = [V(0, -(1 if i % 2 == 0 else .66)).rotate(22.5 * i) for i in range(16)]
        tones = ['fff2a8', 'f6c83e', 'e79a2a', 'd98324', 'c87020', 'b8601c', 'a8541c', 'b8601c', 'c87020', 'd98324', 'e79a2a', 'f0b334', 'f6c83e', 'ffe079', 'ffeb97', 'fff6c4']
        core = 'f28a2e'
    outer = [c + q * (n / 2 - 2) for q in rim]
    pg.draw.polygon(s, '#1b2632', outer)
    a = [c + q * n * .455 for q in rim]
    mid = c + (V(0, n * .13) if key == 'cerulean' else V())
    b = [mid + (q - mid) * .55 for q in a]
    for i in range(len(rim)):
        j = (i + 1) % len(rim)
        pg.draw.polygon(s, '#' + (tones[i % len(tones)] if won else '34475c'), [a[i], a[j], b[j], b[i]])
    pg.draw.polygon(s, '#' + (core if won else '2a3b4f'), b)
    if won:
        pg.draw.circle(s, '#ffffff', mid + V(-.1, -.12) * n, n * .035)
    return shrink(s, (size, size))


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
    name = gym.hall(g)
    cfg = gym.GYMS[name]
    won = name in g.progress.badges
    if g.trial == 'offer':
        stage(s, cfg['element'], 540, 400)
        im = medal(name, 300)
        im.set_alpha(70)
        s.blit(im, im.get_rect(center=(120, 170)))
        cast(s, portrait(430, cfg['who']), midbottom=(222, 622))
        label(s, 566, 66, cfg['leader'], 62, PAPER, 'midleft', True, True)
        label(s, 556, 112, f"Líder do Ginásio de {cfg['city']}", 22, GOLD, 'midleft', True, True)
        quote = ('Boa luta aquela! Quer uma revanche? Só pela experiência, sem novo prêmio.' if won else
                 cfg['quote'])
        paragraph(s, 548, 152, quote, 500, 20, PAPER, 27)
        for i, (species, level) in enumerate(cfg['team']):
            tight = len(cfg['team']) > 2
            x = 540 + i * (180 if tight else 262)
            art = gallery(species, 2, 84 if tight else 116, 84 if tight else 116)
            cast(s, art, midbottom=(x + (42 if tight else 56), 348))
            label(s, x + (88 if tight else 118), 292, species.capitalize(), 22 if tight else 28, PAPER, 'midleft', True, True)
            label(s, x + (88 if tight else 118), 320, f'Nv. {level}', 20, GOLD, 'midleft', True, True)
        label(s, 498, 394, 'Como vencer', 24, PAPER, 'midleft', True, True)
        y = paragraph(s, 490, 424, cfg['tip'], 550, 17, SOFT, 23)
        paragraph(s, 484, y + 8, gym.advice(g), 550, 17, JADE, 23)
        button(s, g, *LATER, 'Esc    Agora não')
        button(s, g, *ACCEPT, '1    Aceitar desafio', True)
        return
    first = g.trial == 'badge'
    stage(s, cfg['element'], 1600, 1500)
    c = V(550, 214)
    if g.effects:
        rays = pg.Surface(s.get_size(), pg.SRCALPHA)
        for i in range(12):
            a = i * 30 + g.clock * 9
            pg.draw.polygon(rays, (255, 236, 180, 26), [c, c + V(980, 0).rotate(a - 5), c + V(980, 0).rotate(a + 5)])
        s.blit(rays, (0, 0))
        for i in range(10):
            star(s, c + V(136 + 8 * (i % 3), 0).rotate(i * 36 + g.clock * 24), 9, 'ffe9a0')
    im = medal(name, 210)
    s.blit(im, im.get_rect(center=c))
    label(s, 550, 380, f"{cfg['badge']} conquistada!" if first else 'Revanche vencida!', 52, PAPER, title=True, tall=True)
    label(s, 550, 426, cfg['praise'] if first else
          'Você está mais forte. Volte quando quiser.', 19, SOFT)
    if first:
        for i, (n, name) in enumerate(((cfg['coins'], 'moedas'), (cfg['balls'], 'Great Balls'), (cfg['xp'], 'XP'), (f'{len(g.progress.badges)}/8', 'insígnias'))):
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
    from vale.engine import strikes
    strikes.strip(s, a, b, side, (255, 92, 60), k, foe=True)
    pg.draw.polygon(s, (255, 206, 150), [a - side, b - side, b + side, a + side], 2)
    for i in range(1, 6):
        q = a + way * (i / 6)
        if i / 6 < k:
            head = way.normalize() * 11
            pg.draw.lines(s, (255, 232, 200), False, [q - head + side * .36, q, q - head - side * .36], 3)


def bands(s, tg, cam, now):
    """Faixas da arena que se enchem de cima para baixo até o impacto."""
    from vale.engine import strikes
    k = unit((now - tg.start) / (tg.impact - tg.start))
    tone = (86, 190, 255) if tg.move_name == 'Maré' else (255, 214, 70)
    for a, b in tg.bands:
        x, half = (a + b) / 2 - cam.x, (b - a) / 2 - 4
        q0, q1 = V(x, tg.top - cam.y), V(x, tg.bottom - cam.y)
        strikes.strip(s, q0, q1, V(half, 0), (255, 92, 60), k, foe=True)
        pg.draw.polygon(s, tone, [q0 - V(half, 0), q1 - V(half, 0), q1 + V(half, 0), q0 + V(half, 0)], 3)


def splash(g, s, d):
    """O golpe em faixas acontecendo: onda que desce a raia ou descarga no cobre."""
    tg, at = d.splash
    age = g.t - at
    if not 0 <= age < .55:
        return
    from random import Random
    from vale.gameplay.combat import light
    k = unit(age / .5)
    for n, (a, b) in enumerate(tg.bands):
        top, h = tg.top - g.cam.y, tg.bottom - tg.top
        x, w = a - g.cam.x, b - a
        if tg.move_name == 'Maré':
            y = top + h * k
            body = pg.Surface((round(w - 8), 74), pg.SRCALPHA)
            for j in range(74):
                pg.draw.line(body, (70, 170 + j // 2, 235, round(210 * (j / 74) * (1 - k * .5))), (0, j), (body.width, j))
            pts = [(i, 62 + 5 * sin(i * .11 + g.t * 14)) for i in range(0, body.width + 8, 8)]
            pg.draw.lines(body, (236, 250, 255, round(255 * (1 - k * .4))), False, pts, 6)
            s.blit(body, (x + 4, y - 62))
        else:
            rng = Random(int(age * 24) * 7 + n)
            fade = 1 - k
            for j in range(2):
                pts = [(x + w / 2 + rng.uniform(-w * .34, w * .34), top + h * i / 9) for i in range(10)]
                pg.draw.lines(s, (255, 214, 70), False, pts, max(1, round(7 * fade)))
                pg.draw.lines(s, (255, 252, 222), False, pts, max(1, round(3 * fade)))
            if g.effects:
                light(s, V(x + w / 2, top + h * rng.random()), 90, (120, 100, 30), fade)


def field(g, s):
    """Pokébola do líder, janela de recuperação e transição de entrada."""
    d = g.duel
    if not d:
        return
    if getattr(d, 'splash', None):
        splash(g, s, d)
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
    name = width(d.cfg['leader'], 15, True)
    w = name + 30 + 24 * len(team)
    box(s, 704, 14, w, 34)
    label(s, 716, 30, d.cfg['leader'], 15, PAPER, 'midleft', True)
    for i in range(len(team)):
        x = 738 + name + 24 * i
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
