"""Start screen: animated forest backdrop, logo, Continue / New game / Settings / Quit."""

from functools import lru_cache
from math import sin
from pathlib import Path
import pygame as p
from pygame import Vector2 as V
from vale.net.accounts import FOLDER
from vale import controls
from vale.ui import focus, osk
from vale.ui import interface as ux
from vale.ui.options import OptionsMenu
from vale.ui.gate import Gate
from vale.gameplay.progress import STARTERS, START_LEVEL

W, H = 1100, 660
BTN_X, BTN_W, BTN_H, BTN_Y0, BTN_PITCH = 60, 330, 52, 330, 58
CONFIRM_OK = p.Rect(330, 398, 212, 46)
CONFIRM_NO = p.Rect(558, 398, 212, 46)
TINTS = dict(pikachu='electric', charmander='fire', squirtle='water', bulbasaur='grass')
TIPS = dict(pikachu='Thunder Wave paralisa o adversário.', charmander='Ember pode deixar o adversário queimado.',
            squirtle='Rain Dance fortalece os golpes de água.', bulbasaur='Synthesis recupera até 30% da vida.')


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
        self.gate = None        # entrada no mundo online
        self.summary = self._summary()
        self.items = (["continue"] if self.summary else []) + ["new", "online", "options", "quit"]
        self._bg = None
        self._grade = None

    LABELS = {
        "continue": "Continuar",
        "new": "Novo jogo",
        "online": "Jogar online",
        "options": "Configurações",
        "quit": "Sair",
    }

    def _summary(self):
        if not self.save_path or not self.save_path.exists():
            return None
        try:
            from vale.gameplay.progress import Growth
            from vale.gameplay import session

            g = Growth(self.save_path)
            if g.error:
                return None
            n = len(g.instances)
            place = session.summary(g)
            return f"{g.form.capitalize()} Nv. {g.level}   •   {n} Pokémon" + (f"   •   {place}" if place else "")
        except Exception:
            return None

    def button_rect(self, i):
        return p.Rect(BTN_X - 6 * i, BTN_Y0 + BTN_PITCH * i, BTN_W, BTN_H)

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
        elif item == "online":
            self.gate = Gate(self.settings, self.audio, folder=self.settings.path.parent / FOLDER if self.settings and self.settings.path else None)
        elif item == "options":
            self.options = OptionsMenu(self.settings, self.on_change, self.audio)
        else:
            self.result = "quit"

    starters = STARTERS
    pick_button = p.Rect(752, 584, 308, 50)
    pick_back = p.Rect(604, 584, 136, 50)

    def select(self, i):
        if self.starter != self.starters[i]:
            self.audio("tick")
            self.starter = self.starters[i]

    def type(self, text):
        if self.gate and not self.picking:
            self.gate.type(text)

    def key(self, k):
        if self.result is not None:
            return
        if self.gate and not self.picking:
            self.gate.key(k)
            if self.gate.closed:
                self.gate = None
            return
        if self.picking:
            if k in (p.K_RETURN, p.K_SPACE):
                self.audio("accept")
                self.result = "online" if self.gate else "new"
            elif k == p.K_ESCAPE:
                self.picking = False
                if self.gate:
                    self.gate.drop()
                    self.gate = None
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

    front = None        # janela em que o controle navegava

    def steer(self, k):
        """Entrada do controle. Devolve onde o cursor deve parar, ou None."""
        front = self.picking, self.confirm, self.gate and (self.gate.wardrobe is not None), self.options and self.options.page
        if front != self.front:
            self.front = front
            focus.forget()
        if osk.on():
            return osk.route(k, self.type, self.key)
        if k in (controls.ERASE, controls.DONE):
            k = p.K_RETURN if k == controls.DONE else None
        elif k in focus.WAY and (r := focus.step(k)):
            self.audio("tick")
            return focus.center(r)
        elif k == p.K_RETURN and (r := focus.aimed()) and not (self.options and self.options.waiting):
            self.click(focus.center(r))
            return
        if k is not None:
            self.key(k)

    def click(self, q):
        q = V(q)
        if self.picking:
            if self.pick_button.collidepoint(q):
                self.key(p.K_RETURN)
            elif self.pick_back.collidepoint(q):
                self.key(p.K_ESCAPE)
            for i in range(len(self.starters)):
                if self.pick_rect(i).collidepoint(q):
                    self.select(i)
            return
        if self.gate:
            self.gate.click(q)
            if self.gate.closed:
                self.gate = None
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
        if self.picking or self.options or self.confirm or self.gate:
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
        if self.gate:
            self.gate.step(dt)
            if self.gate.ready and not self.picking and self.result is None:
                if self.gate.link.progress:
                    self.result = "online"
                else:
                    self.picking = True     # personagem novo escolhe o inicial antes

    def backdrop(self):
        if self._bg is None:
            im = p.image.load(ux.DIR / "vale.png").convert()
            self._bg = p.transform.smoothscale_by(
                im, max(1150 / im.get_width(), 704 / im.get_height())
            )
            self._grade = p.Surface((W, H), p.SRCALPHA)
            ux.poly(self._grade, [(-2, -2), (560, -2), (428, 662), (-2, 662)], (14, 15, 18, 214))
            ux.poly(self._grade, [(560, -2), (567, -2), (435, 662), (428, 662)], ux.GOLD)
            self.logo = wordmark()
        return self._bg

    @staticmethod
    def pick_rect(i):
        return p.Rect(24 + 268 * i, 92, 244, 330)

    @lru_cache(8)
    def column(self, species, on):
        """Faixa inclinada na cor do tipo."""
        im = ux.blank(350, 470)
        c = ux.hue(TINTS[species])
        c = ux.mix(c, "101014", .06 if on else .55)
        ux.poly(im, [(76, 0), (346, 0), (270, 470), (0, 470)], (*ux.C(c)[:3], 255 if on else 235))
        fade = ux.blank(350, 470)
        for y in range(470):
            fade.fill((12, 8, 12, round(150 * (y / 470) ** 2)), (0, y, 350, 1))
        keep = p.mask.from_surface(im).to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0))
        fade.blit(keep, (0, 0), special_flags=p.BLEND_RGBA_MIN)
        im.blit(fade, (0, 0))
        return im

    def draw_starters(self, s, cursor):
        from vale.engine.spritesheet import gallery

        self.cursor = cursor
        s.fill((16, 15, 19))
        focus.begin()
        for i, species in enumerate(self.starters):
            on = species == self.starter
            s.blit(self.column(species, on), (-32 + 278 * i, 0))
        for i, species in enumerate(self.starters):
            r, on = self.pick_rect(i), species == self.starter
            focus.mark(r)
            art = gallery(species, 2 if not on else 1, 250 if on else 190, 250 if on else 190)
            ux.cast(s, art, midbottom=(r.centerx + 8, 372 + round(3 * sin(self.t * 3) if on else 0)))
            size = 34 if on else 26
            half = ux.width(species.capitalize(), size, True, True) / 2
            ux.label(s, r.centerx - half - 8, 411, f"{i+1}", 18, ux.GOLD if on else ux.SOFT, "midright", True, True)
            ux.label(s, r.centerx, 408, species.capitalize(), size, ux.PAPER if on or r.collidepoint(cursor) else ux.SOFT, "center", True, True)
        ux.poly(s, [(-2, 470), (1102, 440), (1102, 662), (-2, 662)], (16, 15, 19, 255))
        ux.poly(s, [(-2, 465), (1102, 435), (1102, 441), (-2, 471)], ux.GOLD)
        species = self.starter
        ux.label(s, 40, 506, "Com quem você vai explorar Kanto?", 38, ux.PAPER, "midleft", True, True)
        x = 40
        for k in ux.get_catalog().species[species]["types"]:
            ux.kind(s, x, 548, k, 70)
            x += 76
        ux.label(s, x + 6, 548, f"{species.capitalize()}, nível {START_LEVEL}", 18, ux.GOLD, "midleft", True)
        ux.label(s, 40, 580, TIPS[species], 18, ux.SOFT, "midleft")
        for j, skill in enumerate(k for k in ux.BOOKS[species] if k.level <= START_LEVEL):
            s.blit(ux.art_of(skill, 42), (752 + 158 * (j % 2), 480 + 48 * (j // 2)))
            ux.label(s, 802 + 158 * (j % 2), 501 + 48 * (j // 2), skill.name, ux.fit(skill.name, 104, 19, True, 13, True), ux.PAPER, "midleft", True, True)
        ux.caption(s, 40, 622, "1 – 4    Selecionar   •   < >    Trocar", 15, ux.MUTED, "midleft")
        ux.button(s, self, *self.pick_back, "Esc    Voltar")
        ux.button(s, self, *self.pick_button, "Enter    Escolher " + species.capitalize(), True)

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
        focus.begin()
        s.blit(self.logo, (52, 66))
        name, *facts = self.summary.split("   •   ") if self.summary else ["Sua jornada começa aqui."]
        ux.label(s, 62, 272, name, 26, ux.PAPER, "midleft", True, True)
        ux.label(s, 60, 300, ", ".join(facts), 17, ux.SOFT, "midleft")
        for i, item in enumerate(self.items):
            r = self.button_rect(i)
            focus.mark(r, i == self.sel)
            on = i == self.sel
            if on:
                ux.poly(s, [(r.x + 6, r.y), (r.right + 5, r.y), (r.right - 1, r.bottom), (r.x, r.bottom)], ux.GOLD)
            ux.label(s, r.x + 22, r.centery - 1, self.LABELS[item], 32, ux.INK if on else ux.PAPER, "midleft", True, True)
        ux.caption(s, 34, 628, "W / S    Escolher   •   Enter    Confirmar", 15, ux.MUTED, "midleft")
        if self.confirm:
            self.cursor = cursor
            ux.shade(s, 160)
            ux.sheet(s, 307, 226, 486, 240)
            ux.label(s, 330, 262, "Começar um novo jogo?", 25, ux.PAPER, "midleft", True)
            ux.paragraph(s, 330, 302, "O progresso atual de Kaio será substituído e não poderá ser recuperado.", 440, 17, ux.SOFT)
            text = ", ".join(self.summary.split("   •   ")[:2]) if self.summary else "O arquivo atual não pôde ser lido."
            ux.label(s, 330, 366, text, 16, ux.GOLD, "midleft", True)
            ux.button(s, self, *CONFIRM_OK, "Enter    Substituir")
            ux.button(s, self, *CONFIRM_NO, "Esc    Cancelar", True)
        if self.gate:
            self.gate.draw(s, cursor)
        if self.options is not None:
            self.options.draw(s, cursor)


def wordmark():
    """Vale do Cedro em itálico condensado, com a Pokébola no lugar do último O."""
    face = lambda n: p.font.Font(ux.FONTS / "BarlowCondensed-ExtraBoldItalic.ttf", n)
    small, big = face(54).render("VALE DO", True, ux.C(ux.PAPER)), face(158).render("CEDR", True, ux.C(ux.PAPER))
    im = ux.blank(big.get_width() + 130, 200)
    im.blit(small, (12, 0))
    im.blit(big, (0, 22))
    ball = p.transform.rotozoom(ux.ball(50), -10, 1)
    im.blit(ball, ball.get_rect(center=(big.get_width() + 50, 122)))
    return im
