"""Settings overlay shared by the title screen and the in-game pause menu.

Coordinates use the 1100x660 design space. Every clickable rect is produced by
`row_rect() and controls()` so drawing and mouse hit-testing never drift apart.
"""

import pygame as p
from pygame import Vector2 as V
from vale import controls
from vale.ui import focus
from vale.ui import interface as ux

ROWS = (
    ("music", "Música e ambiente", "slider"),
    ("sfx", "Volume dos efeitos", "slider"),
    ("effects", "Tremor e efeitos de luz", "toggle"),
    ("auto_attack", "Auto-ataque em combate", "toggle"),
    ("fullscreen", "Tela cheia", "toggle"),
    ("show_fps", "Mostrar FPS", "toggle"),
    ("always_run", "Correr sempre", "toggle"),
    ("crisp", "Imagem em alta definição", "toggle"),
    ("keys", "Teclas e controle", "page"),
)
PX, PY, PW, PH = 250, 66, 600, 528
ROW_Y0, PITCH = 143, 43
BACK = p.Rect(640, 536, 190, 42)
STEP = 0.1
SHEET = p.Rect(160, 58, 780, 584)
BACK_KEYS = p.Rect(732, 584, 190, 42)
RESET = p.Rect(178, 584, 190, 42)
TABS = [p.Rect(650, 62, 136, 42), p.Rect(790, 62, 136, 42)]


def key_rect(i):
    rows = max(15, (len(controls.ACTIONS) + 1) // 2)
    pitch = min(31, (BACK_KEYS.y - 122) // rows)
    col, line = divmod(i, rows)
    return p.Rect(170 + 384 * col, 118 + pitch * line, 376, max(20, pitch - 1))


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

    def open_keys(self):
        self.page, self.cell, self.note = 0, 0, ""

    # ----- layout ---------------------------------------------------------
    @staticmethod
    def row_rect(i):
        y = ROW_Y0 + PITCH * i
        return p.Rect(251, y - 21, 598, 42)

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
        return {"pill": p.Rect(772, y - 12, 54, 24)}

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
            self.cell = (self.cell + {p.K_UP: -1, p.K_DOWN: 1, p.K_LEFT: -15, p.K_RIGHT: 15}[k]) % len(names)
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
        self.cursor = cursor
        ux.sheet(s, *SHEET)
        ux.heading(s, 178, 62, "Teclas e controle", "claw")
        ux.rule(s, SHEET.x + 1, 105, SHEET.w - 2)
        for i, (r, text) in enumerate(zip(TABS, ("Teclado", "Controle"))):
            ux.tab(s, r, text, i == self.page, r.collidepoint(cursor))
        if self.page:
            for i, (button, use) in enumerate(controls.PAD_HELP):
                y = 132 + 34 * i
                ux.label(s, 190, y, button, 16, ux.GOLD, "midleft", True)
                ux.label(s, 430, y, use, 16, ux.PAPER, "midleft")
                ux.rule(s, 178, y + 16, 744)
        else:
            for i, (action, (text, _)) in enumerate(controls.ACTIONS.items()):
                r = key_rect(i)
                ux.hot(s, r, i == self.cell, r.collidepoint(cursor))
                ux.label(s, r.x + 16, r.centery, text, 16, ux.PAPER, "midleft")
                wait = action == self.waiting
                name = "Aperte…" if wait else controls.of(action)
                changed = controls.keys[action] != controls.DEFAULT[action]
                ux.label(s, r.right - 16, r.centery, name, 16, ux.GOLD if wait or changed else ux.SOFT, "midright", True)
            ux.button(s, self, *RESET, "Restaurar padrão")
        hint = self.note or ("Aperte a nova tecla ou Esc para cancelar" if self.waiting
                             else "Clique numa ação para trocar a tecla." if not self.page else "")
        if hint:
            ux.label(s, 550, 604, hint, 14, ux.GOLD if self.note or self.waiting else ux.MUTED)
        ux.button(s, self, *BACK_KEYS, "Esc    Voltar", True)

    def draw(self, s, cursor=V()):
        self.cursor = cursor
        ux.shade(s, 160)
        if self.page is not None:
            self.draw_page(s, cursor)
            return
        ux.sheet(s, PX, PY, PW, PH)
        ux.heading(s, 268, 70, "Configurações", "gear")
        ux.label(s, 830, 91, "Salva sozinho", 14, ux.MUTED, "midright")
        ux.rule(s, PX + 1, 118, PW - 2)
        for i, (key, text, kind) in enumerate(ROWS):
            r = self.row_rect(i)
            y = r.centery
            val = self.settings.data.get(key)
            on = i == self.sel
            ux.hot(s, r, on, r.collidepoint(cursor))
            ux.label(s, 274, y, text, 17, ux.PAPER, "midleft", on)
            b = self.controls(i)
            if kind == "slider":
                focus.drop(r)
                for k, ch in (("minus", "–"), ("plus", "+")):
                    focus.mark(b[k])
                    ux.label(s, *b[k].center, ch, 23, ux.GOLD if b[k].collidepoint(cursor) else ux.PAPER)
                a = b["bar"]
                ux.meter(s, *a, val, ux.GOLD)
                s.fill(ux.C(ux.PAPER), (round(a.x + a.w * val) - 3, y - 9, 6, 18))
                ux.label(s, 826, y, f"{round(val*100)}%", 16, ux.PAPER, "midright")
            elif kind == "page":
                ux.label(s, 826, y, "Abrir", 16, ux.GOLD, "midright", True)
            else:
                pill = b["pill"]
                ux.label(s, pill.x - 12, y, "Ligado" if val else "Desligado", 15, ux.PAPER if val else ux.MUTED, "midright")
                ux.card(s, *pill, ux.GOLD if val else "000000", 0, 255 if val else 140, ux.HAIR)
                s.fill(ux.C(ux.INK if val else ux.MUTED), (pill.right - 25 if val else pill.x + 4, pill.y + 4, 21, pill.h - 8))
        ux.caption(s, 274, 557, "Setas    Escolher e ajustar", 14, ux.MUTED, "midleft")
        ux.button(s, self, *BACK, "Esc    Voltar", True)
