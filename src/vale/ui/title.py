"""Start screen: animated forest backdrop, logo, Continue / New game / Settings / Quit."""

from math import sin
from pathlib import Path
import pygame as p
from pygame import Vector2 as V
from vale.ui import interface as ux
from vale.ui.options import OptionsMenu
from vale.gameplay.progress import STARTERS, START_LEVEL

W, H = 1100, 660
BTN_X, BTN_W, BTN_H, BTN_Y0, BTN_PITCH = 68, 340, 52, 298, 64
CONFIRM_OK = p.Rect(352, 392, 190, 48)
CONFIRM_NO = p.Rect(558, 392, 190, 48)


class TitleScreen:
    def __init__(self, save_path=None, settings=None, on_change=None, audio=None):
        self.save_path = Path(save_path) if save_path else None
        self.settings = settings
        self.on_change = on_change
        self.audio = audio or (lambda key: None)
        self.t = 0.0
        self.sel = 0
        self.focus = 0.0
        self.result = None
        self.picking = False
        self.starter = self.starters[0]
        self.confirm = False
        self.options = None
        self.summary = self._summary()
        self.items = (["continue"] if self.summary else []) + ["new", "options", "quit"]
        self._bg = None
        self._grade = None

    LABELS = {
        "continue": "Continuar",
        "new": "Novo jogo",
        "options": "Configurações",
        "quit": "Sair",
    }

    def _summary(self):
        if not self.save_path or not self.save_path.exists():
            return None
        try:
            from vale.gameplay.progress import Growth

            g = Growth(self.save_path)
            if g.error:
                return None
            n = len(g.instances)
            return f"{g.form.capitalize()} Nv. {g.level}   •   {n} Pokémon"
        except Exception:
            return None

    def button_rect(self, i):
        return p.Rect(BTN_X, BTN_Y0 + BTN_PITCH * i, BTN_W, BTN_H)

    # ----- input ------------------------------------------------------------
    def choose(self, i):
        self.sel = i
        item = self.items[i]
        self.audio("accept")
        if item == "continue":
            self.result = "continue"
        elif item == "new":
            if self.save_path and self.save_path.exists():
                self.confirm = True
            else:
                self.picking = True
                self.confirm = False
        elif item == "options":
            self.options = OptionsMenu(self.settings, self.on_change, self.audio)
        else:
            self.result = "quit"

    starters = STARTERS
    pick_button = p.Rect(380, 501, 340, 53)

    def select(self, i):
        if self.starter != self.starters[i]:
            self.audio("tick")
            self.starter = self.starters[i]

    def key(self, k):
        if self.result is not None:
            return
        if self.picking:
            if k in (p.K_RETURN, p.K_SPACE):
                self.audio("accept")
                self.result = "new"
            elif k == p.K_ESCAPE:
                self.picking = False
                self.audio("dismiss")
            elif k in (p.K_a, p.K_d, p.K_LEFT, p.K_RIGHT):
                delta = -1 if k in (p.K_LEFT, p.K_a) else 1
                self.select(
                    (self.starters.index(self.starter) + delta) % len(self.starters)
                )
            elif p.K_1 <= k < p.K_1 + len(self.starters):
                self.select(k - p.K_1)
            return
        if self.options is not None:
            self.options.key(k)
            if self.options.closed:
                self.options = None
            return
        if self.confirm:
            if k in (p.K_RETURN, p.K_SPACE):
                self.picking = True
                self.confirm = False
            elif k == p.K_ESCAPE:
                self.confirm = False
            return
        if k in (p.K_UP, p.K_w):
            self.sel = (self.sel - 1) % len(self.items)
            self.audio("tick")
        elif k in (p.K_DOWN, p.K_s):
            self.sel = (self.sel + 1) % len(self.items)
            self.audio("tick")
        elif k in (p.K_RETURN, p.K_SPACE):
            self.choose(self.sel)
        elif k == p.K_ESCAPE:
            self.sel = len(self.items) - 1

    def click(self, q):
        q = V(q)
        if self.picking:
            if self.pick_button.collidepoint(q):
                self.key(p.K_RETURN)
            elif p.Rect(193, 563, 180, 45).collidepoint(q):
                self.key(p.K_ESCAPE)
            for i in range(len(self.starters)):
                if self.pick_rect(i).collidepoint(q):
                    self.select(i)
            return
        if self.options is not None:
            self.options.click(q)
            if self.options.closed:
                self.options = None
            return
        if self.confirm:
            if CONFIRM_OK.collidepoint(q):
                self.picking = True
                self.confirm = False
            elif CONFIRM_NO.collidepoint(q):
                self.confirm = False
            return
        for i in range(len(self.items)):
            if self.button_rect(i).collidepoint(q):
                self.choose(i)
                return

    def pointer(self, cursor):
        if self.picking or self.options or self.confirm:
            return
        for i in range(len(self.items)):
            if self.button_rect(i).collidepoint(cursor):
                if self.sel != i:
                    self.audio("tick")
                self.sel = i
                break

    def step(self, dt):
        self.t += dt
        self.focus += (self.sel - self.focus) * min(1, dt * 19)

    def backdrop(self):
        if self._bg is None:
            im = p.image.load(ux.DIR / "vale.png").convert()
            self._bg = p.transform.smoothscale_by(
                im, max(1150 / im.get_width(), 704 / im.get_height())
            )
            self._grade = p.Surface((W, H), p.SRCALPHA)
            for x in range(W):
                k = max(0, 1 - (x / 675) ** 2)
                self._grade.fill((5, 21, 42, int(216 * k)), (x, 0, 1, H))
            self.logo = wordmark()
        return self._bg

    @staticmethod
    def pick_rect(i):
        return p.Rect(66 + 245 * i, 170, 233, 286)

    def draw_starters(self, s, cursor):
        from vale.engine.motion import Motion
        from vale.actors.actors import RIGS

        ux.shade(s, 145)
        ux.card(s, 38, 43, 1024, 572, ux.INK, 30, 239, ux.EDGE)
        ux.badge(s, 448, 82, 11)
        ux.label(s, 562, 82, "PRAÇA DO CEDRO", 16, ux.JADE, title=True)
        ux.label(s, 550, 121, "Quem vai com você?", 34, ux.PAPER, title=True)
        ux.label(
            s,
            550,
            154,
            f"Escolha um parceiro de nível {START_LEVEL} para começar a jornada.",
            17,
            ux.MUTED,
        )
        palettes = {
            "pikachu": ("ffdb67", "403529", "Thunder Wave paralisa o adversário."),
            "charmander": (
                "ff9970",
                "472c36",
                "Ember pode deixar o adversário queimado.",
            ),
            "squirtle": (
                "7ed6ff",
                "163450",
                "Dança da Chuva fortalece os golpes de água.",
            ),
            "bulbasaur": ("76e6ae", "153636", "Síntese recupera até 30% da vida."),
        }
        for i, species in enumerate(self.starters):
            tint, base, _ = palettes[species]
            r = self.pick_rect(i)
            x = r.centerx
            selected = self.starter == species
            border = (
                ux.GOLD if selected else tint if r.collidepoint(cursor) else ux.EDGE
            )
            ux.card(s, *r, border, 21)
            ux.card(s, *r.inflate(-6, -6), base, 18)
            types = ux.get_catalog().species[species]["types"]
            kind = " / ".join(ux.TYPES[k][0] for k in types)
            ux.label(s, x, 198, kind, 16, tint, title=True)
            if selected:
                ux.badge(s, r.right - 23, 198, 11)
            for j, amount in enumerate((0.12, 0.22, 0.08)):
                color = ux.C(base).lerp(ux.C(tint), amount)
                p.draw.ellipse(
                    s, color, (x - 90 + 18 * j, 323 + 3 * j, 180 - 36 * j, 26 - 6 * j)
                )
            actor = Motion(RIGS[species], 2, seed=23)
            img = actor.pose(self.t)[0]
            art = img.subsurface(img.get_bounding_rect())
            art = p.transform.scale_by(
                art, (115 if selected else 99) / art.get_height()
            )
            s.blit(
                art, art.get_rect(midbottom=(x, 337 + round(2 * sin(self.t * 3 + i))))
            )
            ux.label(s, x, 371, species.capitalize(), 26, title=True)
            skills = [
                skill for skill in ux.BOOKS[species] if skill.level <= START_LEVEL
            ]
            for j, skill in enumerate(skills):
                icon = ux.skill_art(skill.name, skill.move.element, 36)
                s.blit(
                    icon,
                    icon.get_rect(center=(x + 46 * j - 23 * (len(skills) - 1), 416)),
                )
        ux.label(s, 550, 478, palettes[self.starter][2], 18, ux.PAPER)
        self.cursor = cursor
        ux.button(
            s, self, *self.pick_button, "Escolher " + self.starter.capitalize(), True
        )
        ux.label(s, 206, 585, "Esc   Voltar", 16, ux.MUTED, "midleft")
        ux.label(
            s,
            892,
            585,
            "1–4   Escolher     Enter   Confirmar",
            16,
            ux.MUTED,
            "midright",
        )

    def draw(self, s, cursor=V()):
        bg = self.backdrop()
        s.blit(
            bg, (-int((bg.get_width() - W) * (0.58 + 0.23 * sin(self.t * 0.075))), -22)
        )
        # A flock crossing the distant peaks, at a slower speed than the foreground.
        for i in range(7):
            x = round((self.t * 44 + 644 - i * 21) % 1300 - 80)
            y = round(107 + abs(i - 3) * 11 + 8 * sin(self.t + i))
            wing = round(4 * sin(self.t * 9 + i * 1.4))
            p.draw.lines(
                s,
                (33, 66, 94),
                False,
                [
                    (x - 8, y + wing),
                    (x - 3, y - 1),
                    (x, y + 2),
                    (x + 4, y - 1),
                    (x + 8, y + wing),
                ],
                2,
            )
        for i in range(15):
            x = round((i * 331 + self.t * 60 + 23 * sin(i + self.t * 2)) % 1160 - 30)
            y = round((i * 157 + self.t * 47 + 27 * sin(i * 4 + self.t * 2)) % 735 - 30)
            a = V(7 + i % 7, 0).rotate(115 * sin(i + self.t))
            b = a.rotate(90) * (0.36 * sin(4 * self.t + i))
            q = V(x, y)
            p.draw.polygon(s, ux.C("97bd3e"), [q - a, q + b, q + a])
            p.draw.polygon(s, ux.C("e5ed6a"), [q - a, q - b, q + a])
        s.blit(self._grade, (0, 0))
        for i in range(33):
            t = self.t
            x = round((137 * i + 13 * t + 17 * sin(i + t)) % 1110)
            y = round((87 * i - 10 * t + 21 * sin(i * 3 + t * 0.8)) % 670)
            k = sin(t * 1.5 + i * 73)
            if k > 0:
                p.draw.circle(s, ux.C("fff7a9"), (x, y), round(2 * k))
                if i % 4 == 0 and k > 0.8:
                    ux.star(s, V(x, y), 5 * k, "fff9c1")
        if self.picking:
            self.draw_starters(s, cursor)
            return
        s.blit(self.logo, (40, 44 + round(2 * sin(self.t * 1.4))))
        if self.summary:
            ux.badge(s, 82, 268, 11)
            ux.label(
                s, 102, 268, "Kaio    /    " + self.summary, 16, ux.PAPER, "midleft"
            )
        else:
            ux.label(s, 70, 267, "Sua jornada começa aqui.", 18, ux.PAPER, "midleft")
        for i, item in enumerate(self.items):
            r = self.button_rect(i)
            chosen = i == self.sel
            c = ux.INK if chosen else ux.PAPER
            ux.card(
                s,
                *r,
                ux.GOLD if chosen else "102038",
                r=17,
                alpha=255 if chosen else 207,
                stroke=None if chosen else "405569",
            )
            ux.symbol(
                s,
                {
                    "continue": "play",
                    "new": "plus",
                    "options": "settings-2",
                    "quit": "log-out",
                }[item],
                r.x + 30,
                r.centery,
                22,
                c,
            )
            ux.label(
                s, r.x + 56, r.centery, self.LABELS[item], 20, c, "midleft", chosen
            )
            if chosen:
                ux.symbol(
                    s,
                    "arrow-right",
                    r.right - 30 + round(3 * sin(self.t * 4)),
                    r.centery,
                    24,
                    c,
                )
        cy = round(BTN_Y0 + BTN_H / 2 + BTN_PITCH * self.focus)
        img = p.transform.rotozoom(ux.ball(28), -180 * self.focus, 0.51)
        s.blit(img, img.get_rect(center=(42, cy)))
        for i, (key, txt) in enumerate([("W / S", "Escolher"), ("Enter", "Confirmar")]):
            x = 92 + i * 151
            ux.chip(s, x, 604, key)
            ux.label(s, x + 35, 604, txt, 15, ux.PAPER, "midleft")
        if self.confirm:
            ux.shade(s)
            ux.sheet(s, 307, 209, 486, 258)
            ux.heading(s, 352, 240, "Novo jogo", "plus")
            ux.label(
                s,
                352,
                313,
                "Substituir o progresso de Kaio?",
                21,
                ux.PAPER,
                "midleft",
                True,
            )
            ux.label(
                s,
                352,
                350,
                self.summary or "O arquivo atual não pôde ser lido.",
                16,
                ux.MUTED,
                "midleft",
            )
            for r, txt, on in (
                (CONFIRM_OK, "Enter    Substituir", True),
                (CONFIRM_NO, "Esc    Cancelar", False),
            ):
                ux.card(
                    s,
                    *r,
                    ux.RED if on else ux.SLATE,
                    12,
                    255,
                    ux.PAPER if r.collidepoint(cursor) else None,
                )
                ux.label(s, *r.center, txt, 16, ux.INK if on else ux.PAPER, title=True)
        if self.options is not None:
            self.options.draw(s, cursor)


def wordmark():
    # Two-layer hand-set lockup, ball for the final O, on an upward baseline.
    im = ux.blank(1010, 440)
    f = p.font.Font(ux.DIR / "Outfit950.ttf", 242)
    f.set_italic(True)
    small = p.font.Font(ux.DIR / "Outfit950.ttf", 114)
    small.set_italic(True)
    for ft, txt, x, y, col in [
        (small, "VALE DO", 111, 4, ux.PAPER),
        (f, "CEDR", 18, 69, ux.GOLD),
    ]:
        ink = ft.render(txt, True, ux.C("082039"))
        for dx in (-8, 0, 8):
            for dy in (-6, 5, 18):
                im.blit(ink, (x + dx, y + dy))
        im.blit(ft.render(txt, True, ux.C(col)), (x, y))
    ux.badge(im, 820, 222, 98)
    ux.star(im, V(919, 115), 37, "ffffff")
    ux.star(im, V(963, 167), 15, ux.GOLD)
    im = im.subsurface(im.get_bounding_rect())
    return p.transform.rotozoom(im, 5, 0.409)
