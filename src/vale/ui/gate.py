"""Entrada no mundo online: nome, aparência e endereço do servidor."""
from math import sin

import pygame as p
from pygame import Vector2 as V

from vale import controls
from vale.actors import looks
from vale.net.link import Link
from vale.net.protocol import NAME_MAX, PLAIN, PORT, address, clean_name
from vale.ui.design import (GOLD, INK, MUTED, PAPER, RED, SOFT, button, card, dot, fit, heading, label, rule, shade, sheet, width)
from vale.ui.wardrobe import Wardrobe

BOX = p.Rect(210, 92, 680, 476)
FIELDS = {'name': p.Rect(236, 192, 300, 42), 'server': p.Rect(236, 278, 300, 42)}
JOIN = p.Rect(236, 500, 200, 46)
HOST = p.Rect(448, 500, 268, 46)
BACK = p.Rect(728, 500, 136, 46)
ORDER = ('name', 'server', 'look')

LOOK = p.Rect(236, 362, 300, 46)


class Gate:
    """`link` fica pronto quando o servidor aceita a entrada."""

    def __init__(self, settings, audio=lambda key: None, port=PORT):
        me = settings.net if settings else {}
        self.settings, self.audio, self.port = settings, audio, port
        self.name, self.server, self.look = me.get('name', ''), me.get('server', '') or '127.0.0.1', looks.fixed(me.get('look', PLAIN))
        self.at = 'name' if not self.name else 'server'
        self.fresh = True
        self.link = self.host = self.wardrobe = None
        self.error, self.note = '', ''
        self.closed = self.ready = False
        self.t = 0.

    @property
    def busy(self):
        return self.link is not None

    # ----- entrada --------------------------------------------------------------
    def type(self, text):
        if self.fresh or self.busy or self.wardrobe or self.at not in FIELDS:
            return
        text = ''.join(c for c in text if c.isprintable())
        setattr(self, self.at, (getattr(self, self.at) + text)[:NAME_MAX if self.at == 'name' else 80])
        self.error = ''

    def key(self, k):
        if self.wardrobe:
            self.wardrobe.key(k)
            return self.fitting()
        if k == p.K_ESCAPE:
            self.cancel()
        elif self.busy:
            return
        elif k in (p.K_RETURN, p.K_KP_ENTER):
            self.dress() if self.at == 'look' else self.join()
        elif k in (p.K_TAB, p.K_DOWN, p.K_UP):
            self.at = ORDER[(ORDER.index(self.at) + (-1 if k == p.K_UP else 1)) % 3]
            self.audio('tick')
        elif k == p.K_BACKSPACE and self.at in FIELDS:
            setattr(self, self.at, getattr(self, self.at)[:-1])

    def click(self, q):
        if self.wardrobe:
            self.wardrobe.click(q)
            return self.fitting()
        if BACK.collidepoint(q):
            return self.cancel()
        if self.busy:
            return
        for name, r in FIELDS.items():
            if r.collidepoint(q):
                self.at = name
        if LOOK.collidepoint(q):
            self.dress()
        if JOIN.collidepoint(q):
            self.join()
        elif HOST.collidepoint(q):
            self.open_world()

    def dress(self):
        self.at, self.wardrobe = 'look', Wardrobe(self.look, self.audio)
        self.audio('tick')

    def fitting(self):
        if self.wardrobe.closed:
            if self.wardrobe.result:
                self.look = self.wardrobe.result
                if self.settings:
                    self.settings.identify(look=list(self.look))
            self.wardrobe, self.at = None, 'server'

    def cancel(self):
        """Desiste da conexão em andamento, ou fecha a janela."""
        busy = self.busy
        self.drop()
        self.closed = not busy
        self.audio('dismiss')

    def drop(self):
        if self.link:
            self.link.close()
        if self.host:
            self.host.stop()
        self.link = self.host = None

    # ----- conexão ----------------------------------------------------------------
    def valid(self):
        name = clean_name(self.name)
        if not name:
            self.error, self.at = 'Escolha um nome de 2 a 14 letras ou números.', 'name'
            self.audio('dismiss')
        return name

    def join(self):
        name, place = self.valid(), address(self.server, self.port)
        if name and not place:
            self.error, self.at = 'Endereço inválido. Exemplo: 192.168.0.10', 'server'
            self.audio('dismiss')
        elif name:
            self.connect(name, *place)

    def open_world(self):
        """Abre o servidor neste computador e entra nele."""
        from vale.net.server import Host, local_address
        name = self.valid()
        if not name:
            return
        self.host = Host(port=self.port)
        if self.host.error:
            self.error, self.host = self.host.error, None
            self.audio('dismiss')
            return
        port = self.host.port
        self.note = 'Mundo aberto. Na sua rede, os amigos entram em ' + local_address() + (f':{port}' if port != PORT else '')
        self.connect(name, '127.0.0.1', port, False)

    def connect(self, name, host, port, keep=True):
        self.name, self.error = name, ''
        token = ''
        if self.settings:
            self.settings.identify(name=name, look=list(self.look), **(dict(server=self.server.strip()) if keep else {}))
            token = self.settings.net['token']
        self.link = Link(host, port, name, self.look, token)
        self.audio('accept')

    def step(self, dt):
        self.t += dt
        self.fresh = False
        if self.wardrobe:
            self.wardrobe.step(dt)
        if self.link and not self.ready:
            if self.link.status == 'on':
                self.ready = True
            elif self.link.status == 'closed':
                why = self.link.why
                self.drop()
                self.error = why
                self.audio('dismiss')

    # ----- desenho --------------------------------------------------------------------
    def draw(self, s, cursor=V()):
        self.cursor = cursor
        if self.wardrobe:
            return self.wardrobe.draw(s, cursor)
        shade(s, 150)
        sheet(s, *BOX)
        heading(s, 236, 106, 'Mundo online', 'map')
        rule(s, 211, 152, 678)
        for key, title in (('name', 'Nome no Vale'), ('server', 'Endereço do servidor')):
            r, on = FIELDS[key], self.at == key and not self.busy
            label(s, r.x, r.y - 14, title, 15, SOFT, 'midleft')
            card(s, *r, INK, 0, 235, GOLD if on else (255, 255, 255, 60))
            text = getattr(self, key)
            size = fit(text or ' ', r.w - 30, 19, False)
            label(s, r.x + 12, r.centery - 1, text, size, PAPER, 'midleft')
            if on and self.t % 1 < .55:
                s.fill(p.Color('#' + GOLD), (r.x + 14 + (width(text, size) if text else 0), r.centery - 10, 2, 20))
        label(s, 236, 348, 'Aparência', 15, SOFT, 'midleft')
        button(s, self, *LOOK, looks.SKINS[self.look[0]].name + ', mudar skin e cores', self.at == 'look' and not self.busy)
        self.model(s)
        x, y = 236, 440
        if self.busy:
            for i in range(3):
                dot(s, GOLD if int(self.t * 4) % 3 == i else MUTED, x + 6 + 14 * i, y + 1, 4)
            label(s, x + 50, y, 'Entrando no Vale', 17, PAPER, 'midleft', True)
        elif self.error:
            label(s, x, y, self.error, fit(self.error, 620, 17), RED, 'midleft', True)
        else:
            label(s, x, y - 10, 'Seus Pokémon e itens são os mesmos do jogo sozinho.', 15, SOFT, 'midleft')
            label(s, x, y + 12, 'Abrir o mundo aqui deixa quem está na sua rede entrar no seu endereço.', 15, MUTED, 'midleft')
        button(s, self, *JOIN, 'Enter    Entrar', not self.busy)
        button(s, self, *HOST, 'Abrir o mundo aqui')
        button(s, self, *BACK, 'Esc    Voltar')

    def model(self, s):
        """Treinador girando com a roupa escolhida."""
        rig = looks.rig(self.look)
        from vale.engine.motion import Motion
        actor = getattr(self, 'actor', None)
        if actor is None or actor.rig is not rig:
            actor = self.actor = Motion(rig, 2, seed=3)
        actor.facing = (2 + int(self.t / 1.1)) % 8
        actor.walking, actor.phase = True, self.t * 5.5 % 6.283
        floor = V(712, 392)
        shadow = p.Surface((130, 34), p.SRCALPHA)
        p.draw.ellipse(shadow, (0, 0, 0, 110), shadow.get_rect())
        s.blit(shadow, shadow.get_rect(center=floor))
        im, foot = looks.big(actor, self.look, 0, 2.6)
        s.blit(im, (round(floor.x - im.get_width() / 2), round(floor.y - foot)))
        if self.name:
            label(s, floor.x, 184 + round(sin(self.t * 2)), self.name, 18, GOLD, 'center', True)
