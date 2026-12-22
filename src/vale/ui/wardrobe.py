"""Tela Aparência: skin, tamanho e cores do treinador, com prévia das animações."""
from math import tau
from random import Random
from types import SimpleNamespace

import pygame as p
from pygame import Vector2 as V

from vale.actors import looks
from vale.engine import field_fx, field_sheets
from vale.engine.motion import Motion
from vale.net.protocol import PLAIN, SIZES
from vale.ui import focus
from vale.ui.design import GOLD, INK, MUTED, PAPER, SOFT, button, card, fit, footer, hot, label, stage, symbol, tab

MOVES = ('Parado', 'Andar', 'Ride', 'Fly', 'Surf', 'Teleport')
NAMES = dict(Ride='Montar', Fly='Voar', Surf='Surfar', Teleport='Teleporte')
MOUNTS = dict(Ride=('rapidash', 'stantler'), Fly=('charizard', 'pidgeotto'), Surf=('blastoise', 'wartortle'))
FLOOR = V(394, 508)
TURN = (p.Rect(268, 528, 44, 36), p.Rect(464, 528, 44, 36))
RESET, SHUFFLE, WEAR = p.Rect(596, 530, 152, 42), p.Rect(758, 530, 118, 42), p.Rect(886, 530, 172, 42)


def skin_rect(i):
    return p.Rect(34 + 104 * (i % 2), 98 + 38 * (i // 2), 101, 36)


def move_rect(i):
    return p.Rect(252 + 94 * (i % 3), 104 + 34 * (i // 3), 90, 30)


def row_rect(i):
    return p.Rect(588, 92 + 47 * i, 474, 44)


def swatch(i, j):
    """Cor `j` da linha `i`. A 0 é a original."""
    return p.Rect(738 + 19 * j, 101 + 47 * i, 18, 26)


def size_rect(j):
    return p.Rect(738 + 64 * j, 99 + 47 * 0, 60, 30)


class Wardrobe:
    """`result` recebe a aparência escolhida. Fica None quando a pessoa desiste."""

    def __init__(self, look, audio=lambda key: None):
        self.first = self.look = looks.fixed(look)
        self.audio = audio
        self.result, self.closed = None, False
        self.row, self.move = 0, 0          # linha 0 é a skin, 1 o tamanho, o resto as cores
        self.t, self.face, self.spin = 0., 2, True
        self.actor = Motion(looks.rig(self.look), 2, seed=5)
        self.colors = {self.look[0]: self.look[2:]}     # cores de cada skin nesta visita
        self.dice = Random()

    @property
    def parts(self):
        return looks.options(self.look)

    # ----- escolhas ------------------------------------------------------------
    def set(self, look):
        self.look = looks.fixed(look)
        self.colors[self.look[0]] = self.look[2:]
        self.actor.rig = looks.rig(self.look)
        self.audio('tick')

    def skin(self, i):
        self.row = 0
        self.set((i, self.look[1], *self.colors.get(i, PLAIN[2:])))
        self.row = min(self.row, len(self.parts) + 1)

    def size(self, j):
        self.row = 1
        self.set((self.look[0], j, *self.look[2:]))

    def color(self, part, pick):
        new = list(self.look)
        new[part + 1] = pick
        self.set(new)

    def reset(self):
        self.set((self.look[0], *PLAIN[1:]))

    def shuffle(self):
        new = list(self.look)
        for part, _ in self.parts:
            new[part + 1] = self.dice.randint(0, len(looks.palette(part)))
        self.set(new)

    def accept(self):
        self.result, self.closed = self.look, True
        self.audio('accept')

    def cancel(self):
        self.closed = True
        self.audio('dismiss')

    def turn(self, way):
        self.spin = False
        self.face = (self.face + way) % 8

    # ----- entrada --------------------------------------------------------------
    def key(self, k):
        if k == p.K_ESCAPE:
            self.cancel()
        elif k in (p.K_RETURN, p.K_KP_ENTER):
            self.accept()
        elif k in (p.K_UP, p.K_w, p.K_DOWN, p.K_s):
            self.row = (self.row + (1 if k in (p.K_DOWN, p.K_s) else -1)) % (len(self.parts) + 2)
            self.audio('tick')
        elif k in (p.K_LEFT, p.K_a, p.K_RIGHT, p.K_d):
            way = 1 if k in (p.K_RIGHT, p.K_d) else -1
            if self.row == 0:
                self.skin((self.look[0] + way) % len(looks.SKINS))
            elif self.row == 1:
                self.size(max(0, min(SIZES - 1, self.look[1] + way)))
            else:
                part = self.parts[self.row - 2][0]
                self.color(part, (self.look[part + 1] + way) % (len(looks.palette(part)) + 1))
        elif k in (p.K_q, p.K_e):
            self.turn(1 if k == p.K_e else -1)
        elif k == p.K_TAB:
            self.move = (self.move + 1) % len(MOVES)
            self.audio('tick')
        elif k == p.K_r:
            self.shuffle()
        elif k == p.K_BACKSPACE:
            self.reset()

    def click(self, q):
        for i in range(len(looks.SKINS)):
            if skin_rect(i).collidepoint(q):
                return self.skin(i)
        for i in range(len(MOVES)):
            if move_rect(i).collidepoint(q):
                self.move = i
                return self.audio('tick')
        for r, way in zip(TURN, (-1, 1)):
            if r.collidepoint(q):
                return self.turn(way)
        for j in range(SIZES):
            if size_rect(j).collidepoint(q):
                return self.size(j)
        for i, (part, _) in enumerate(self.parts):
            for j in range(len(looks.palette(part)) + 1):
                if swatch(i + 1, j).collidepoint(q):
                    self.row = i + 2
                    return self.color(part, j)
        for r, act in ((RESET, self.reset), (SHUFFLE, self.shuffle), (WEAR, self.accept)):
            if r.collidepoint(q):
                return act()

    def step(self, dt):
        self.t += dt
        if self.spin:
            self.face = (2 + int(self.t / 1.3)) % 8
        a = self.actor
        a.facing = self.face
        a.walking = MOVES[self.move] in ('Andar', 'Ride', 'Fly', 'Surf')
        a.phase = (a.phase + tau * dt * 1.55) % tau if a.walking else 0.
        a.react(dt)

    # ----- desenho -----------------------------------------------------------------
    def draw(self, s, cursor=V()):
        self.cursor = cursor
        skin = looks.SKINS[self.look[0]]
        stage(s, 'water', 598, 562)
        label(s, 40, 54, 'Aparência', 46, PAPER, 'midleft', True, True)
        for i, q in enumerate(looks.SKINS):
            r, on = skin_rect(i), i == self.look[0]
            hot(s, r, on, r.collidepoint(cursor))
            im = looks.head((i, 2, *self.colors.get(i, PLAIN[2:])), 36)
            s.blit(im, im.get_rect(midbottom=(r.x + 21, r.bottom - 2)))
            label(s, r.x + 41, r.centery, q.name, fit(q.name, 57, 16), GOLD if on else PAPER, 'midleft', True)
        for i, name in enumerate(MOVES):
            r = move_rect(i)
            tab(s, r, NAMES.get(name, name), i == self.move, r.collidepoint(cursor))
        self.model(s)
        for r, way in zip(TURN, 'Q E'.split()):
            hot(s, r, False, r.collidepoint(cursor))
            label(s, r.centerx, r.centery - 1, '<' if way == 'Q' else '>', 22, PAPER, 'center', True)
        label(s, FLOOR.x, 546, skin.name, 26, PAPER, 'center', True, True)
        label(s, FLOOR.x, 570, skin.origin, 14, SOFT)
        self.line(s, 0, 'Tamanho', looks.SIZE_NAMES[self.look[1]], self.row == 1)
        for j in range(SIZES):
            r = size_rect(j)
            hot(s, r, j == self.look[1], r.collidepoint(cursor))
            tall = 12 + 3 * j
            ink = '#' + (GOLD if j == self.look[1] else PAPER)
            p.draw.circle(s, ink, (r.centerx, r.bottom - 2 - tall), 3)
            p.draw.rect(s, ink, (r.centerx - 3, r.bottom - tall + 2, 7, tall - 5), border_radius=2)
        for i, (part, name) in enumerate(self.parts):
            colors, pick = looks.palette(part), self.look[part + 1]
            self.line(s, i + 1, name, 'Original' if not pick else colors[pick - 1][0], self.row == i + 2)
            for j in range(len(colors) + 1):
                r = swatch(i + 1, j)
                over = r.collidepoint(cursor)
                focus.mark(r)
                if j:
                    s.fill(p.Color('#' + colors[j - 1][1]), r.inflate(-2, -2))
                else:       # original: quadro com a diagonal
                    card(s, r.x + 1, r.y + 1, 16, 24, INK, 0, 255, (255, 255, 255, 90))
                    p.draw.line(s, '#' + SOFT, (r.x + 3, r.bottom - 4), (r.right - 4, r.y + 3), 2)
                if j == pick or over:
                    p.draw.rect(s, '#' + (GOLD if j == pick else PAPER), r.inflate(2, 2), 2)
        button(s, self, *RESET, 'Cores originais')
        button(s, self, *SHUFFLE, 'Sortear')
        button(s, self, *WEAR, 'Enter    Usar', True)
        footer(s, (('Setas', 'Escolher'), ('Q e E', 'Girar'), ('Tab', 'Animação'), ('R', 'Sortear'), ('Esc', 'Voltar')))

    def line(self, s, i, name, value, on):
        r = row_rect(i)
        if on:
            card(s, *r, 'ffffff', 0, 22)
            s.fill(p.Color('#' + GOLD), (r.x, r.y, 3, r.h))
        label(s, r.x + 12, r.y + 14, name, fit(name, 134, 17), PAPER, 'midleft', True)
        label(s, r.x + 12, r.y + 32, value, 14, GOLD if on else MUTED, 'midleft')

    def model(self, s):
        move = MOVES[self.move]
        glow = p.Surface((230, 54), p.SRCALPHA)
        p.draw.ellipse(glow, (0, 0, 0, 90), glow.get_rect())
        s.blit(glow, glow.get_rect(center=FLOOR))
        if move in ('Parado', 'Andar'):
            im, foot = looks.big(self.actor, self.look, self.t, 4)
            s.blit(im, (round(FLOOR.x - im.get_width() / 2), round(FLOOR.y - foot)))
        elif move == 'Teleport':
            u = self.t % 2 / 1.16
            if u < 1:
                im = field_sheets.teleport('abra' if field_sheets.exists('Teleport', 'abra') else 'blastoise', u, self.look, self.face, self.actor.pose(self.t)[0], self.actor.rig.anchor)[0]
            else:
                im = looks.big(self.actor, self.look, self.t, 1)[0]
            foot = 112 if u < 1 else self.actor.rig.anchor
            im = p.transform.scale_by(im, 3.4)
            s.blit(im, (round(FLOOR.x - im.get_width() / 2), round(FLOOR.y - foot * 3.4)))
        else:
            self.ride(s, move)

    def ride(self, s, move):
        """A mesma montaria do mapa, com o relógio desta tela."""
        from vale.actors.actors import RIGS
        form = next(q for q in MOUNTS[move] if field_sheets.exists(move, q))
        if getattr(self, 'mount', None) is None or self.mount.rig is not RIGS[form]:
            self.mount = Motion(RIGS[form], 2, seed=7)
        pet = self.mount
        pet.facing, pet.walking, pet.phase = self.face, True, self.actor.phase
        lift = 34 + 4 * p.math.Vector2(1, 0).rotate(self.t * 200).y if move == 'Fly' else 0
        scene = SimpleNamespace(field=SimpleNamespace(mode=move, casting=None, phase=1, exiting=False, start_pet=V(), elevation=lift),
                                companion=pet, progress=SimpleNamespace(form=form), t=self.t, cam=V(), hero=self.actor, look=self.look)
        small = p.Surface((250, 260), p.SRCALPHA)
        q, im, _, foot = field_fx.mount(scene, small, V(125, 210), self.actor.pose(self.t)[0])
        small.blit(im, (125 - im.get_width() / 2, 210 - foot))
        k = 3 if move == 'Surf' else 1.6       # na prancha não há Pokémon para caber
        if move == 'Surf':
            small = small.subsurface((55, 90, 140, 150)).copy()
            s.blit(p.transform.scale_by(small, k), (round(FLOOR.x - 70 * k), round(FLOOR.y - 126 * k)))
            return
        big = p.transform.scale_by(small, k)
        s.blit(big, (round(FLOOR.x - 125 * k), round(FLOOR.y - 214 * k)))
