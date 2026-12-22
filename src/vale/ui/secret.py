"""Troca da senha da conta online, aberta pelo menu."""
import pygame as p

from vale.net.accounts import PASS_MAX, PASS_MIN
from vale.ui import focus
from vale.ui.design import GOLD, JADE, MUTED, PAPER, SOFT, button, card, heading, label, shade, sheet

SHEET = p.Rect(360, 150, 380, 350)
FIELDS = [p.Rect(384, 236 + 64 * i, 332, 38) for i in range(3)]
TITLES = ('Senha atual', f'Senha nova, de {PASS_MIN} letras ou mais', 'Repita a senha nova')
SAVE, BACK = p.Rect(384, 444, 162, 40), p.Rect(554, 444, 162, 40)


class Secret:
    """As senhas ficam só nesta janela e na conexão, nunca no disco."""

    def __init__(self, net):
        self.net = net
        self.texts, self.at = ['', '', ''], 0
        self.error, self.waiting, self.done = '', False, False
        self.asked = 0.

    def type(self, text):
        if not self.waiting and not self.done:
            self.texts[self.at] = (self.texts[self.at] + ''.join(c for c in text if c.isprintable()))[:PASS_MAX]

    def save(self, g):
        if self.waiting:
            return
        old, new, again = self.texts
        if not old:
            self.error, self.at = 'Digite a senha atual.', 0
        elif len(new) < PASS_MIN:
            self.error, self.at = f'A senha nova precisa de pelo menos {PASS_MIN} caracteres.', 1
        elif new != again:
            self.error, self.at = 'As duas senhas novas são diferentes.', 2
        elif not self.net.on:
            self.error = 'Sem conexão. Tente de novo daqui a pouco.'
        else:
            self.error, self.waiting, self.asked = '', True, self.net.t
            self.net.link.renew(old, new)
            g.audio('tick')
            return
        g.audio('dismiss')

    def answer(self, g, msg):
        self.waiting = False
        if msg.get('ok'):
            self.done, self.texts = True, ['', '', '']
            g.audio('won')
        else:
            self.error, self.at = str(msg.get('why', ''))[:120], 0
            g.audio('dismiss')

    def key(self, g, k):
        if self.waiting and self.net.t - self.asked > 8:
            self.waiting, self.error = False, 'O servidor não respondeu.'
        if k == p.K_ESCAPE or self.done and k in (p.K_RETURN, p.K_KP_ENTER):
            self.net.secret = None
            g.audio('dismiss')
        elif k == p.K_BACKSPACE and not self.waiting:
            self.texts[self.at] = self.texts[self.at][:-1]
        elif k in (p.K_TAB, p.K_DOWN):
            self.at = (self.at + 1) % 3
        elif k == p.K_UP:
            self.at = (self.at - 1) % 3
        elif k in (p.K_RETURN, p.K_KP_ENTER):
            if self.at < 2:
                self.at += 1
            else:
                self.save(g)

    def click(self, g, q):
        for i, r in enumerate(FIELDS):
            if r.collidepoint(q):
                self.at = i
        if SAVE.collidepoint(q) and not self.done:
            self.save(g)
        elif BACK.collidepoint(q) or self.done and SAVE.collidepoint(q):
            self.key(g, p.K_ESCAPE)

    def draw(self, g, s):
        shade(s)
        sheet(s, *SHEET)
        heading(s, 380, 158, 'Trocar senha', 'gear')
        if self.done:
            label(s, 550, 300, 'Senha trocada!', 26, JADE, title=True)
            label(s, 550, 334, 'Use a senha nova na próxima entrada.', 16, SOFT)
            button(s, g, *BACK, 'Esc    Voltar')
            return
        for i, (r, title, text) in enumerate(zip(FIELDS, TITLES, self.texts)):
            label(s, r.x, r.y - 12, title, 14, SOFT, 'midleft')
            card(s, *r, '101114', 0, 235, GOLD if i == self.at else '4a4f58')
            focus.mark(r)
            if i == self.at and not self.waiting:
                focus.typing(r)
            dots = '•' * min(26, len(text)) + ('|' if i == self.at and self.net.t % 1 < .55 else '')
            label(s, r.x + 12, r.centery, dots, 18, PAPER, 'midleft')
        if self.error or self.waiting:
            label(s, 550, 425, self.error or 'Conferindo…', 14, 'ff9a86' if self.error else MUTED)
        button(s, g, *SAVE, 'Enter    Trocar', True)
        button(s, g, *BACK, 'Esc    Voltar')
