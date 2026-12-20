"""Settings overlay shared by the title screen and the in-game pause menu.

Coordinates use the 1100x660 design space. Every clickable rect is produced by
`OptionsMenu.layout()` so drawing and mouse hit-testing never drift apart.
"""
import pygame as p
from pygame import Vector2 as V
from vale.ui import interface as ux

ROWS = (
    ('music', 'Volume do ambiente', 'slider'),
    ('sfx', 'Volume dos efeitos', 'slider'),
    ('effects', 'Tremor e efeitos de luz', 'toggle'),
    ('auto_attack', 'Auto-ataque ao entrar em combate', 'toggle'),
    ('fullscreen', 'Tela cheia', 'toggle'),
    ('show_fps', 'Mostrar FPS', 'toggle'),
)
PX, PY, PW, PH = 280, 96, 540, 470
ROW_Y0, PITCH = 212, 46
BACK = p.Rect(430, 498, 240, 46)
STEP = 0.1


class OptionsMenu:
    def __init__(self, settings, on_change=None, audio=None):
        self.settings = settings
        self.on_change = on_change
        self.audio = audio
        self.sel = 0
        self.closed = False

    # ----- layout ---------------------------------------------------------
    @staticmethod
    def row_rect(i):
        y = ROW_Y0 + PITCH * i
        return p.Rect(306, y - 20, 488, 40)

    @staticmethod
    def controls(i):
        y = ROW_Y0 + PITCH * i
        kind = ROWS[i][2]
        if kind == 'slider':
            return {'minus': p.Rect(566, y - 14, 30, 28), 'bar': p.Rect(606, y - 4, 96, 8), 'plus': p.Rect(712, y - 14, 30, 28)}
        return {'pill': p.Rect(676, y - 14, 106, 28)}

    # ----- behaviour ------------------------------------------------------
    def _changed(self, key):
        if self.audio:
            self.audio('clinic1')
        if self.on_change:
            self.on_change(key)

    def adjust(self, i, direction):
        key, _, kind = ROWS[i]
        if kind == 'slider':
            before = self.settings.data[key]
            self.settings.nudge(key, STEP * direction)
            if self.settings.data[key] != before:
                self._changed(key)
        else:
            self.settings.toggle(key)
            self._changed(key)

    def key(self, k):
        if k in (p.K_ESCAPE, p.K_o, p.K_BACKSPACE):
            self.closed = True
        elif k in (p.K_UP, p.K_w):
            self.sel = (self.sel - 1) % len(ROWS)
        elif k in (p.K_DOWN, p.K_s):
            self.sel = (self.sel + 1) % len(ROWS)
        elif k in (p.K_LEFT, p.K_a):
            self.adjust(self.sel, -1)
        elif k in (p.K_RIGHT, p.K_d):
            self.adjust(self.sel, 1)
        elif k in (p.K_RETURN, p.K_SPACE):
            if ROWS[self.sel][2] == 'toggle':
                self.adjust(self.sel, 1)
            else:
                self.adjust(self.sel, 1 if self.settings.data[ROWS[self.sel][0]] < 1 else -10)
        return True

    def click(self, q):
        q = V(q)
        if BACK.collidepoint(q) or not p.Rect(PX, PY, PW, PH).collidepoint(q):
            self.closed = True
            return
        for i in range(len(ROWS)):
            if not self.row_rect(i).collidepoint(q):
                continue
            self.sel = i
            c = self.controls(i)
            if 'minus' in c:
                if c['minus'].collidepoint(q):
                    self.adjust(i, -1)
                elif c['plus'].collidepoint(q):
                    self.adjust(i, 1)
                elif c['bar'].inflate(0, 22).collidepoint(q):
                    key = ROWS[i][0]
                    self.settings.set(key, round((q.x - c['bar'].x) / c['bar'].w * 10) / 10)
                    self._changed(key)
            else:
                self.adjust(i, 1)
            return

    # ----- drawing --------------------------------------------------------
    def draw(self, s, cursor=V()):
        ux.shade(s, 120)
        ux.panel(s, PX, PY, PW, PH)
        ux.label(s, 550, 140, 'Configurações', 32, ux.GOLD, title=True)
        ux.filigree(s, 550, 174, 330)
        for i, (key, text, kind) in enumerate(ROWS):
            r = self.row_rect(i)
            y = r.centery
            hover = r.collidepoint(cursor)
            ux.panel(s, r.x, r.y, r.w, r.h, 'green' if i == self.sel else 'on' if hover else 'base')
            ux.label(s, 326, y, text, 16, ux.PAPER if i == self.sel else ux.MUTED, 'midleft')
            c = self.controls(i)
            val = self.settings.data[key]
            if kind == 'slider':
                for name, sym in (('minus', '-'), ('plus', '+')):
                    b = c[name]
                    ux.panel(s, b.x, b.y, b.w, b.h, 'on' if b.collidepoint(cursor) else 'base')
                    ux.label(s, b.centerx, b.centery, sym, 18, ux.GOLD)
                ux.meter(s, c['bar'].x, c['bar'].y, c['bar'].w, c['bar'].h, val, ux.JADE if val > 0 else ux.RED)
                ux.label(s, 786, y, f'{round(val * 100)}%', 15, ux.PAPER, 'midright')
            else:
                b = c['pill']
                p.draw.rect(s, ux.C('2bb98f' if val else '3a4357'), b, border_radius=14)
                p.draw.rect(s, ux.C('c9fff0' if val else '7d8aa3'), b, 2, border_radius=14)
                ux.label(s, b.centerx, b.centery, 'Ligado' if val else 'Desligado', 14, ux.PAPER)
        ux.label(s, 550, 476, '↑ ↓  escolher     •     ← →  ajustar     •     Enter  alternar', 13, ux.MUTED)
        ux.panel(s, BACK.x, BACK.y, BACK.w, BACK.h, 'on' if BACK.collidepoint(cursor) else 'green')
        ux.label(s, BACK.centerx, BACK.centery, 'Esc    Voltar', 16, ux.PAPER)
