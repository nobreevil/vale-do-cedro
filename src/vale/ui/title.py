"""Start screen: animated forest backdrop, logo, Continue / New game / Settings / Quit."""
from math import sin
from pathlib import Path
import pygame as p
from pygame import Vector2 as V
from vale.ui import interface as ux
from vale.ui.options import OptionsMenu
from vale.actors.actors import RIGS
from vale.engine.motion import Motion
from vale.catalog import get_catalog
from vale.paths import map_path

W, H = 1100, 660
BTN_X, BTN_W, BTN_H, BTN_Y0, BTN_PITCH = 390, 320, 48, 318, 60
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
        self.result = None
        self.confirm = False
        self.options = None
        self.summary = self._summary()
        self.items = (['continue'] if self.summary else []) + ['new', 'options', 'quit']
        self._bg = None
        self._grade = None
        self.actors = [
            (Motion(RIGS['trainer'], 1, seed=11), V(122, 566), V(1, .35)),
            (Motion(RIGS['blastoise'], 1, seed=23), V(246, 592), V(1, .25)),
            (Motion(RIGS['stantler'], 3, seed=47), V(950, 584), V(-1, .3)),
            (Motion(RIGS['squirtle'], 1, seed=5), V(826, 604), V(-1, .5)),
        ]
        for actor, _, face in self.actors:
            actor.look(face)

    LABELS = {'continue': 'Continuar', 'new': 'Novo jogo', 'options': 'Configurações', 'quit': 'Sair'}

    def _summary(self):
        if not self.save_path or not self.save_path.exists():
            return None
        try:
            from vale.gameplay.progress import Growth
            g = Growth(self.save_path)
            if g.error:
                return None
            n = len(g.instances)
            return f'{g.form.capitalize()} Nv. {g.level}   •   {n} Pokémon'
        except Exception:
            return None

    def button_rect(self, i):
        return p.Rect(BTN_X, BTN_Y0 + BTN_PITCH * i, BTN_W, BTN_H)

    # ----- input ------------------------------------------------------------
    def choose(self, i):
        self.sel = i
        item = self.items[i]
        self.audio('clinic' + str(i % 3))
        if item == 'continue':
            self.result = 'continue'
        elif item == 'new':
            if self.summary:
                self.confirm = True
            else:
                self.result = 'new'
        elif item == 'options':
            self.options = OptionsMenu(self.settings, self.on_change, self.audio)
        else:
            self.result = 'quit'

    def key(self, k):
        if self.options is not None:
            self.options.key(k)
            if self.options.closed:
                self.options = None
            return
        if self.confirm:
            if k in (p.K_RETURN, p.K_SPACE):
                self.result = 'new'
            elif k == p.K_ESCAPE:
                self.confirm = False
            return
        if k in (p.K_UP, p.K_w):
            self.sel = (self.sel - 1) % len(self.items)
        elif k in (p.K_DOWN, p.K_s):
            self.sel = (self.sel + 1) % len(self.items)
        elif k in (p.K_RETURN, p.K_SPACE):
            self.choose(self.sel)
        elif k == p.K_ESCAPE:
            self.sel = len(self.items) - 1

    def click(self, q):
        q = V(q)
        if self.options is not None:
            self.options.click(q)
            if self.options.closed:
                self.options = None
            return
        if self.confirm:
            if CONFIRM_OK.collidepoint(q):
                self.result = 'new'
            elif CONFIRM_NO.collidepoint(q):
                self.confirm = False
            return
        for i in range(len(self.items)):
            if self.button_rect(i).collidepoint(q):
                self.choose(i)
                return

    def step(self, dt):
        self.t += dt
        for actor, _, _ in self.actors:
            actor.react(dt)

    # ----- drawing ----------------------------------------------------------
    def backdrop(self):
        if self._bg is None:
            src = p.image.load(map_path(get_catalog().maps['trilha_cedro']['image'])).convert()
            self._bg = src
        return self._bg

    def draw(self, s, cursor=V()):
        bg = self.backdrop()
        span = max(1, bg.get_width() - W)
        x = (sin(self.t * 0.045) * 0.5 + 0.5) * span
        s.blit(bg, (-round(x), -250))
        # Golden-hour grade + vignette so the logo and menu stay readable.
        if self._grade is None:
            self._grade = p.Surface((W, H), p.SRCALPHA)
            self._grade.fill((14, 22, 30, 92))
        s.blit(self._grade, (0, 0))
        s.fill((255, 226, 190), special_flags=p.BLEND_RGB_MULT)
        top = p.Surface((W, 300), p.SRCALPHA)
        for yy in range(300):
            a = int(190 * (1 - yy / 300) ** 1.4)
            top.fill((6, 14, 30, a), (0, yy, W, 1))
        s.blit(top, (0, 0))
        bot = p.Surface((W, 160), p.SRCALPHA)
        for yy in range(160):
            bot.fill((6, 14, 22, int(150 * (yy / 160) ** 1.6)), (0, yy, W, 1))
        s.blit(bot, (0, H - 160))
        # Characters on the trail.
        for actor, pos, _ in self.actors:
            img = actor.pose(self.t)[0]
            cut = img.subsurface(img.get_bounding_rect())
            big = p.transform.scale_by(cut, 2)
            sh = p.Surface((round(big.get_width() * .72), 20), p.SRCALPHA)
            p.draw.ellipse(sh, (12, 16, 8, 84), sh.get_rect())
            s.blit(sh, sh.get_rect(center=(pos.x, pos.y - 2)))
            s.blit(big, big.get_rect(midbottom=(round(pos.x), round(pos.y))))
        # Logo.
        bob = 3 * sin(self.t * 1.6)
        ux.badge(s, 550, round(70 + bob), 30)
        ux.label(s, 550, 148, 'VALE DO CEDRO', 64, 'ffe27a', title=True)
        ux.label(s, 550, 200, 'Uma aventura Pokémon em tempo real', 20, ux.GOLD)
        ux.filigree(s, 550, 236, 420)
        # Menu.
        if not self.confirm and self.options is None:
            for i, item in enumerate(self.items):
                r = self.button_rect(i)
                hover = r.collidepoint(cursor)
                ux.panel(s, r.x, r.y, r.w, r.h, 'on' if hover else 'green' if i == self.sel else 'base')
                ux.label(s, r.centerx, r.centery, self.LABELS[item], 20, ux.PAPER if i == self.sel else ux.GOLD, title=True)
                if i == self.sel:
                    ux.gem(s, r.x + 22, r.centery, 6, ux.JADE)
                    ux.gem(s, r.right - 22, r.centery, 6, ux.JADE)
            if self.summary:
                ux.chip(s, 550, BTN_Y0 - 22, 'Jogo salvo:  ' + self.summary, ux.JADE)
            ux.label(s, 550, 636, '↑ ↓  escolher     •     Enter  confirmar     •     clique com o mouse', 14, ux.MUTED)
        ux.label(s, 1086, 646, 'v0.5', 12, ux.MUTED, 'midright')
        if self.confirm:
            ux.shade(s, 140)
            ux.panel(s, 322, 250, 456, 214)
            ux.label(s, 550, 292, 'Começar um novo jogo?', 26, ux.GOLD, title=True)
            ux.label(s, 550, 334, 'O progresso salvo será substituído.', 16, ux.PAPER)
            ux.label(s, 550, 358, self.summary or '', 14, ux.MUTED)
            for r, txt, on in ((CONFIRM_OK, 'Enter   Confirmar', True), (CONFIRM_NO, 'Esc   Cancelar', False)):
                ux.panel(s, r.x, r.y, r.w, r.h, 'on' if r.collidepoint(cursor) else 'red' if on else 'base')
                ux.label(s, r.centerx, r.centery, txt, 16, ux.PAPER)
        if self.options is not None:
            self.options.draw(s, cursor)
