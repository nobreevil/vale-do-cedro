"""Settings overlay shared by the title screen and the in-game pause menu.

Coordinates use the 1100x660 design space. Every clickable rect is produced by
`row_rect() and controls()` so drawing and mouse hit-testing never drift apart.
"""

import pygame as p
from pygame import Vector2 as V
from vale.ui import interface as ux

ROWS = (
    ("music", "Volume do ambiente", "slider"),
    ("sfx", "Volume dos efeitos", "slider"),
    ("effects", "Tremor e efeitos de luz", "toggle"),
    ("auto_attack", "Auto-ataque em combate", "toggle"),
    ("fullscreen", "Tela cheia", "toggle"),
    ("show_fps", "Mostrar FPS", "toggle"),
)
PX, PY, PW, PH = 250, 66, 600, 528
ROW_Y0, PITCH = 201, 50
BACK = p.Rect(628, 514, 184, 50)
STEP = 0.1


class OptionsMenu:
    def __init__(self, settings, on_change=None, audio=None):
        self.settings = settings
        self.on_change = on_change
        self.audio = audio
        self.sel = 0
        self.closed = False
        self.drag_index = None

    # ----- layout ---------------------------------------------------------
    @staticmethod
    def row_rect(i):
        y = ROW_Y0 + PITCH * i
        return p.Rect(279, y - 23, 542, 46)

    @staticmethod
    def controls(i):
        y = ROW_Y0 + PITCH * i
        kind = ROWS[i][2]
        if kind == "slider":
            return {
                "minus": p.Rect(566, y - 14, 30, 28),
                "bar": p.Rect(606, y - 4, 96, 8),
                "plus": p.Rect(712, y - 14, 30, 28),
            }
        return {"pill": p.Rect(749, y - 13, 51, 26)}

    # ----- behaviour ------------------------------------------------------
    def _changed(self, key):
        if self.audio:
            self.audio("clinic1")
        if self.on_change:
            self.on_change(key)

    def adjust(self, i, direction):
        key, _, kind = ROWS[i]
        if kind == "slider":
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
            if ROWS[self.sel][2] == "toggle":
                self.adjust(self.sel, 1)
            else:
                self.adjust(
                    self.sel, 1 if self.settings.data[ROWS[self.sel][0]] < 1 else -10
                )
        return True

    def drag(self, x):
        i = self.drag_index
        if i is None:
            return
        b = self.controls(i)["bar"]
        key = ROWS[i][0]
        value = max(0, min(1, round((x - b.x) / b.w, 2)))
        if self.settings.data[key] != value:
            self.settings.set(key, value)
            if self.on_change:
                self.on_change(key)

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
            if "minus" in c:
                if c["minus"].collidepoint(q):
                    self.adjust(i, -1)
                elif c["plus"].collidepoint(q):
                    self.adjust(i, 1)
                elif c["bar"].inflate(0, 22).collidepoint(q):
                    self.drag_index = i
                    self.drag(q.x)
            else:
                self.adjust(i, 1)
            return

    # ----- drawing --------------------------------------------------------
    def draw(self, s, cursor=V()):
        ux.shade(s)
        ux.sheet(s, PX, PY, PW, PH)
        ux.heading(s, 290, 99, "Configurações", "settings-2")
        ux.label(s, 808, 121, "Salvamento automático", 14, ux.JADE, "midright")
        for i, (key, text, kind) in enumerate(ROWS):
            r = self.row_rect(i)
            y = r.centery
            val = self.settings.data[key]
            on = i == self.sel
            ux.card(
                s,
                *r,
                ux.SLATE if on or r.collidepoint(cursor) else ux.BASE,
                10,
                255,
                ux.JADE if on else None,
            )
            ux.symbol(
                s,
                [
                    "audio-lines",
                    "volume-2",
                    "sparkles",
                    "swords",
                    "maximize",
                    "activity",
                ][i],
                309,
                y,
                20,
                ux.JADE if on else ux.MUTED,
            )
            ux.label(s, 334, y, text, 17, ux.PAPER, "midleft")
            b = self.controls(i)
            if kind == "slider":
                for k, ch in [("minus", "–"), ("plus", "+")]:
                    a = b[k]
                    ux.label(
                        s,
                        *a.center,
                        ch,
                        23,
                        ux.GOLD if a.collidepoint(cursor) else ux.PAPER,
                    )
                a = b["bar"]
                ux.meter(s, *a, val, ux.JADE)
                ux.dot(s, ux.PAPER, a.x + a.w * val, y, 7)
                ux.label(s, 803, y, f"{round(val*100)}%", 16, ux.PAPER, "midright")
            else:
                ux.label(
                    s,
                    736,
                    y,
                    "Ativado" if val else "Desativado",
                    14,
                    ux.JADE if val else ux.MUTED,
                    "midright",
                )
                ux.card(s, 749, y - 13, 51, 26, ux.JADE if val else "45556b", 13)
                ux.dot(s, ux.INK if val else ux.PAPER, 786 if val else 763, y, 10)
        ux.label(
            s, 294, 539, "W / S   Navegar      A / D   Ajustar", 15, ux.MUTED, "midleft"
        )
        ux.card(s, *BACK, "fff09e" if BACK.collidepoint(cursor) else ux.GOLD, 13)
        ux.label(s, *BACK.center, "Esc    Voltar", 17, ux.INK, title=True)
