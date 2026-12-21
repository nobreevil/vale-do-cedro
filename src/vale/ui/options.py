"""Settings overlay shared by the title screen and the in-game pause menu.

Coordinates use the 1100x660 design space. Every clickable rect is produced by
`row_rect() and controls()` so drawing and mouse hit-testing never drift apart.
"""

import pygame as p
from pygame import Vector2 as V
from vale import controls
from vale.ui import interface as ux

ROWS = (
    ("music", "Música e ambiente", "slider"),
    ("sfx", "Volume dos efeitos", "slider"),
    ("effects", "Tremor e efeitos de luz", "toggle"),
    ("auto_attack", "Auto-ataque em combate", "toggle"),
    ("fullscreen", "Tela cheia", "toggle"),
    ("show_fps", "Mostrar FPS", "toggle"),
    ("always_run", "Correr sempre", "toggle"),
    ("keys", "Teclas e controle", "page"),
)
PX, PY, PW, PH = 250, 66, 600, 528
ROW_Y0, PITCH = 178, 41
BACK = p.Rect(628, 514, 184, 50)
STEP = 0.1
SHEET = p.Rect(160, 58, 780, 584)
BACK_KEYS = p.Rect(720, 556, 190, 40)
RESET = p.Rect(300, 556, 190, 40)
TABS = [p.Rect(520, 82, 130, 34), p.Rect(658, 82, 130, 34)]


def key_rect(i):
    col, line = divmod(i, 12)
    return p.Rect(186 + 368 * col, 136 + 34 * line, 360, 31)


class OptionsMenu:
    def __init__(self, settings, on_change=None, audio=None):
        self.settings = settings
        self.on_change = on_change
        self.audio = audio
        self.sel = 0
        self.closed = False
        self.drag_index = None
        self.page = None        # None, 0 teclado, 1 controle
        self.waiting = None     # ação que espera uma tecla
        self.note = ""

    # ----- layout ---------------------------------------------------------
    @staticmethod
    def row_rect(i):
        y = ROW_Y0 + PITCH * i
        return p.Rect(279, y - 18, 542, 37)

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
        if kind == "page":
            return {}
        return {"pill": p.Rect(749, y - 13, 51, 26)}

    # ----- behaviour ------------------------------------------------------
    def _changed(self, key):
        if self.audio:
            self.audio("tick")
        if self.on_change:
            self.on_change(key)

    def adjust(self, i, direction):
        key, _, kind = ROWS[i]
        if kind == "page":
            self.page, self.cell, self.note = 0, 0, ""
            if self.audio:
                self.audio("open")
            return
        if kind == "slider":
            before = self.settings.data[key]
            self.settings.nudge(key, STEP * direction)
            if self.settings.data[key] != before:
                self._changed(key)
        else:
            self.settings.toggle(key)
            self._changed(key)

    def rebind(self, k):
        action, self.waiting = self.waiting, None
        if k == p.K_ESCAPE:
            self.note = ""
            return
        if not controls.bind(action, k):
            self.note = f"{controls.name(k)} é uma tecla fixa. Escolha outra."
            return
        self.note = f"{controls.ACTIONS[action][0]}: {controls.of(action)}"
        self.settings.save()
        if self.audio:
            self.audio("accept")

    def page_key(self, k):
        names = list(controls.ACTIONS)
        if self.waiting:
            self.rebind(k)
        elif k == p.K_ESCAPE:
            self.page = None
        elif k == p.K_TAB:
            self.page, self.note = 1 - self.page, ""
        elif self.page == 0 and k in (p.K_UP, p.K_DOWN, p.K_LEFT, p.K_RIGHT):
            self.cell = (self.cell + {p.K_UP: -1, p.K_DOWN: 1, p.K_LEFT: -12, p.K_RIGHT: 12}[k]) % len(names)
        elif self.page == 0 and k == p.K_RETURN:
            self.waiting, self.note = names[self.cell], ""

    def page_click(self, q):
        if self.waiting:
            self.waiting = None
            return
        if BACK_KEYS.collidepoint(q) or not SHEET.collidepoint(q):
            self.page = None
        elif self.page == 0 and RESET.collidepoint(q):
            controls.load(None)
            self.settings.save()
            self.note = "Teclas padrão restauradas."
        for i, r in enumerate(TABS):
            if r.collidepoint(q):
                self.page, self.note = i, ""
        if self.page == 0:
            for i, action in enumerate(controls.ACTIONS):
                if key_rect(i).collidepoint(q):
                    self.cell, self.waiting, self.note = i, action, ""

    def key(self, k):
        if self.page is not None:
            self.page_key(k)
            return True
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
            if ROWS[self.sel][2] != "slider":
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
        if self.page is not None:
            self.page_click(q)
            return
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
    def draw_page(self, s, cursor):
        ux.sheet(s, *SHEET)
        ux.heading(s, 186, 78, "Controles", "move-right")
        for i, (r, text) in enumerate(zip(TABS, ("Teclado", "Controle"))):
            ux.card(s, *r, ux.JADE if i == self.page else ux.SLATE, 10)
            ux.label(s, *r.center, text, 15, ux.INK if i == self.page else ux.PAPER, title=True)
        if self.page:
            for i, (button, use) in enumerate(controls.PAD_HELP):
                y = 150 + 31 * i
                ux.card(s, 186, y - 13, 220, 27, ux.SLATE, 8)
                ux.label(s, 296, y, button, 15, ux.JADE)
                ux.label(s, 424, y, use, 16, ux.PAPER, "midleft")
        else:
            for i, (action, (text, _)) in enumerate(controls.ACTIONS.items()):
                r = key_rect(i)
                on = i == self.cell
                ux.card(s, *r, ux.SLATE if on or r.collidepoint(cursor) else ux.BASE, 8, 255, ux.JADE if on else None)
                ux.label(s, r.x + 12, r.centery, text, 15, ux.PAPER, "midleft")
                wait = action == self.waiting
                name = "Aperte…" if wait else controls.of(action)
                changed = controls.keys[action] != controls.DEFAULT[action]
                ux.label(s, r.right - 14, r.centery, name, 15, ux.GOLD if wait or changed else ux.JADE, "midright", True)
            ux.card(s, *RESET, ux.EDGE if RESET.collidepoint(cursor) else ux.SLATE, 11)
            ux.label(s, *RESET.center, "Restaurar padrão", 15)
        hint = self.note or ("Aperte a nova tecla ou Esc para cancelar" if self.waiting
                             else "Clique numa ação para trocar. As setas também movem Kaio." if not self.page else "")
        if hint:
            ux.label(s, 550, 624, hint, 14, ux.GOLD if self.note or self.waiting else ux.MUTED)
        ux.card(s, *BACK_KEYS, "fff09e" if BACK_KEYS.collidepoint(cursor) else ux.GOLD, 12)
        ux.label(s, *BACK_KEYS.center, "Esc    Voltar", 16, ux.INK, title=True)

    def draw(self, s, cursor=V()):
        ux.shade(s)
        if self.page is not None:
            self.draw_page(s, cursor)
            return
        ux.sheet(s, PX, PY, PW, PH)
        ux.heading(s, 290, 99, "Configurações", "settings-2")
        ux.label(s, 808, 121, "Salvamento automático", 14, ux.JADE, "midright")
        for i, (key, text, kind) in enumerate(ROWS):
            r = self.row_rect(i)
            y = r.centery
            val = self.settings.data.get(key)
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
                    "footprints",
                    "move-right",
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
            elif kind == "page":
                ux.label(s, 803, y, "Abrir", 15, ux.GOLD, "midright", True)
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
            s, 294, 539, "Setas   Navegar e ajustar", 15, ux.MUTED, "midleft"
        )
        ux.card(s, *BACK, "fff09e" if BACK.collidepoint(cursor) else ux.GOLD, 13)
        ux.label(s, *BACK.center, "Esc    Voltar", 17, ux.INK, title=True)
