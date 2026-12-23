"""Conversa do mundo online: janela no canto, balões e nomes sobre os jogadores."""
from functools import lru_cache

import pygame as pg
from pygame import Vector2 as V

from vale import controls
from vale.net.clans import COLORS
from vale.net.protocol import TEXT_MAX
from vale.ui import focus
from vale.ui.design import (GOLD, HAIR, INK, JADE, MUTED, PAPER, SOFT, blank, box, caption, card, clip, fit, label, width, wrap)

X, W = 14, 326
BASE = 644              # base da janela com a barra de golpes fechada
KEEP = 60               # mensagens guardadas
FADE = 9.               # segundos até a mensagem sumir com o chat fechado
SHOWN, OPEN = 4, 9      # linhas com o chat fechado e aberto
ROW = 20
SIZE = 15
INKS = dict(say=PAPER, mine=PAPER, note=MUTED, group='a9ecb4', whisper='dcc0ff', clan='ffcf8f')


class Chat:
    def __init__(self, net):
        self.net = net
        self.count = 0          # mensagens recebidas, para o aviso de não lidas
        self.lines = []         # (nome, texto, tipo, instante)
        self.grouped = False    # fala só com o grupo
        self.clanned = False    # ou só com o clã
        self.to = ''            # ou só com este amigo
        self.last = ''          # último amigo de conversa privada
        self.text = None        # mensagem em edição, ou None
        self.fresh = False      # ignora a letra da tecla que abriu a conversa
        self.t = self.held = 0.
        self.sent, self.at = [], 0

    @property
    def typing(self):
        return self.text is not None

    def add(self, name, text, kind='say'):
        if text:
            self.count += 1
            self.lines = (self.lines + [(name, text, kind, self.t)])[-KEEP:]

    def private(self, name, text, mine=False):
        self.last = name
        self.add(f'Para {name}' if mine else f'{name}, só para você', text, 'whisper')

    def channels(self):
        """Com quem dá para falar: '' é todo o Vale."""
        ties = self.net.ties
        return [''] + ['grupo'] * ties.grouped + ['clã'] * bool(self.net.realm.clan) + [n for n in dict.fromkeys((self.to, self.last)) if n in ties.friends]

    @property
    def channel(self):
        return self.to or ('grupo' if self.grouped and self.net.ties.grouped else 'clã' if self.clanned and self.net.realm.clan else '')

    def turn(self):
        names = self.channels()
        now = names[(names.index(self.channel) + 1) % len(names)] if self.channel in names else ''
        self.grouped, self.clanned, self.to = now == 'grupo', now == 'clã', '' if now in ('grupo', 'clã') else now

    def write(self, g, name):
        """Abre a conversa privada com um amigo."""
        self.to, self.grouped, self.clanned = name, False, False
        self.open(g)

    def open(self, g=None):
        self.text, self.fresh, self.at = '', True, len(self.sent)
        if g:
            g.audio('tick')

    def key(self, g, k):
        if k == pg.K_ESCAPE:
            self.text = None
        elif k in (pg.K_RETURN, pg.K_KP_ENTER):
            text, self.text = self.text.strip(), None
            if text:
                if self.to:
                    self.net.whisper(self.to, text)
                else:
                    self.net.say(text, self.channel == 'grupo', self.channel == 'clã')
                self.sent = (self.sent + [text])[-20:]
        elif k == pg.K_TAB:
            self.turn()
            g.audio('tick')
        elif k == pg.K_BACKSPACE:
            self.text, self.held = self.text[:-1], -.4
        elif k in (pg.K_UP, pg.K_DOWN) and self.sent:
            self.at = max(0, min(len(self.sent), self.at + (1 if k == pg.K_DOWN else -1)))
            self.text = self.sent[self.at] if self.at < len(self.sent) else ''

    def type(self, text):
        if self.typing and not self.fresh:
            self.text = (self.text + ''.join(c for c in text if c.isprintable()))[:TEXT_MAX]

    def step(self, dt):
        """Chamado depois das teclas do quadro."""
        self.t += dt
        self.fresh = False
        if self.typing and pg.display.get_init() and pg.key.get_pressed()[pg.K_BACKSPACE]:
            self.held += dt
            while self.held > .04:
                self.held -= .04
                self.text = self.text[:-1]
        else:
            self.held = 0.

    # ----- janela ----------------------------------------------------------
    def rows(self):
        """Linhas prontas, da mais antiga para a mais nova: (nome, trecho, cor, idade)."""
        out = []
        for name, text, kind, at in reversed(self.lines):
            head = f'{name}: ' if name else ''
            for i, row in enumerate(reversed(fold(head, text))):
                out.append((row, kind, name, self.t - at))
            if len(out) >= OPEN:
                break
        return out[::-1]

    def top(self, g):
        """Altura livre abaixo da equipe."""
        from vale.ui import interface as ux
        from vale.ui import people
        return max([14] + [r.bottom for _, r in ux.team_rects(g)] + [r.bottom for _, r in people.rects(g)]) + 12

    def draw(self, g, s, base=None, high=None):
        from vale.ui import interface as ux
        if base is None:
            base = BASE if g.room else 570
        high = self.top(g) if high is None else high
        rows = self.rows()
        room = max(1, (base - 34 - high) // ROW)
        if self.typing:
            rows = rows[-min(OPEN, room):]
            y = base - 32 - ROW * len(rows)
            if rows:
                box(s, X, y - 8, W, ROW * len(rows) + 10, 214)
            field = pg.Rect(X, base - 30, W, 30)
            ink = {'': GOLD, 'grupo': INKS['group'], 'clã': INKS['clan']}.get(self.channel, INKS['whisper'])
            card(s, *field, INK, 0, 240, ink)
            focus.typing(field)
            side = 'Tab    ' + ({'': 'Todos', 'grupo': 'Grupo', 'clã': 'Clã'}.get(self.channel) or f'Só {self.to}') if len(self.channels()) > 1 else ''
            used = width(side, 13) + 34 if side else 24
            text = self.text + ('|' if self.t % 1 < .55 else '')
            if self.text:
                while width(text, 16) > W - used:
                    text = text[1:]
                label(s, X + 10, field.centery - 1, text, 16, PAPER, 'midleft')
            else:
                label(s, X + 10, field.centery - 1, text, 16, PAPER, 'midleft')
                label(s, X + 18, field.centery - 1, {'': 'Fale com todos no Vale', 'grupo': 'Fale com o grupo', 'clã': 'Fale com o clã'}.get(self.channel) or 'Mensagem privada', 15, MUTED, 'midleft')
            if side:
                caption(s, X + W - 10, field.centery - 1, side, 13, ink, 'midright')
            for i, row in enumerate(rows):
                self.line(s, X + 10, y + ROW * i, row)
            return
        rows = [q for q in rows if q[3] < FADE][-min(SHOWN, room):]
        y = base - 26 - ROW * len(rows)
        if rows:
            old = min(1, FADE - min(q[3] for q in rows))
            box(s, X, y - 8, W, ROW * len(rows) + 10, round(176 * old))
        for i, row in enumerate(rows):
            self.line(s, X + 10, y + ROW * i, row, min(1, FADE - row[3]))
        self.status(s, base)

    def line(self, s, x, y, row, alpha=1.):
        parts, kind, name, _ = row
        head, text = parts
        layer = s if alpha >= 1 else blank(W, ROW)
        at = (x, y + ROW // 2) if layer is s else (0, ROW // 2)
        if head:
            label(layer, *at, head, SIZE, GOLD if kind == 'mine' else INKS['whisper'] if kind == 'whisper' else JADE, 'midleft', True)
        label(layer, at[0] + (width(head, SIZE, True) if head else 0), at[1], text, SIZE, INKS[kind], 'midleft')
        if layer is not s:
            layer.set_alpha(round(255 * max(0, alpha)))
            s.blit(layer, (x, y))

    def status(self, s, base):
        net = self.net
        if net.on:
            n = net.count
            text, c = f"{controls.of('chat')}    Conversar", SOFT
            side = f'{n} no Vale' if n > 1 else 'Só você no Vale'
        else:
            text, c = 'Reconectando' if net.link.status != 'closed' else 'Fora do mundo online', 'ffb39c'
            side = ''
        w = 26 + width(text.replace('    ', '  '), 14, True) + (width(side, 14) + 22 if side else 0)
        box(s, X, base - 22, w, 22, 176)
        pg.draw.circle(s, '#8fdc98' if net.on else '#e8564a', (X + 11, base - 11), 4)
        caption(s, X + 22, base - 11, text, 14, c, 'midleft')
        if side:
            label(s, X + w - 8, base - 11, side, 14, MUTED, 'midright')


@lru_cache(200)
def fold(head, text):
    """Quebra a fala em linhas. Palavras maiores que a janela também se partem."""
    room, first = W - 22, width(head, SIZE, True)
    words, rows, now = [], [], ''
    for word in text.split():
        while width(word, SIZE) > room - first:
            n = len(word)
            while n > 1 and width(word[:n], SIZE) > room - first:
                n -= 1
            words.append(word[:n])
            word = word[n:]
        words.append(word)
    for word in words:
        limit = room - (first if not rows else 0)
        if now and width(f'{now} {word}', SIZE) > limit:
            rows.append(now)
            now = word
        else:
            now = f'{now} {word}'.strip()
    rows.append(now)
    return [(head if i == 0 else '', row) for i, row in enumerate(rows)]


# ----- sobre os jogadores ----------------------------------------------------
def nameplate(s, at, name, own=False, mate=False, mark=('', 0, ''), level=0):
    """`level` é o nível do treinador e `mark` traz a sigla do clã, a cor dela e o título."""
    x, y = round(at.x), round(at.y)
    tag, color, title = mark
    if title:
        label(s, x, y, title, 12, SOFT)
        y -= 14
    side = width(f'[{tag}] ', 15, True) if tag else 0
    more = width(f'  {level}', 13) if level else 0
    x -= (side + width(name, 15, True) + more) // 2
    if tag:
        label(s, x, y, f'[{tag}]', 15, COLORS[color], 'midleft', True)
    label(s, x + side, y, name, 15, GOLD if own else JADE if mate else PAPER, 'midleft', True)
    if level:
        label(s, x + side + width(name, 15, True), y, f'  {level}', 13, SOFT, 'midleft')


def talk(s, said, panels=()):
    """Balões de (cabeça, texto, idade). O mais novo fica junto de quem fala e os outros sobem."""
    placed = []
    for at, text, age in sorted(said, key=lambda q: q[2]):
        life = 4 + len(text) * .045
        if not text or not 0 <= age < life:
            continue
        rows = [clip(q, 230, 16) for q in wrap(text, 230, 16)][:4]
        w, h = max(width(q, 16) for q in rows) + 24, 21 * len(rows) + 12
        x = max(w // 2 + 6, min(s.get_width() - w // 2 - 6, round(at.x)))
        r = pg.Rect(x - w // 2, round(at.y) - h - 8, w, h)
        hit = r.collidelist(list(panels))
        if hit != -1:       # desliza para fora do painel enquanto ainda aponta para quem fala
            side = panels[hit]
            r.x = side.left - w - 6 if r.centerx < side.centerx else side.right + 6
            if not r.x + 10 <= at.x <= r.right - 10:
                continue
        while (hit := r.collidelist([q[0].inflate(0, 14) for q in placed])) != -1:
            r.bottom = placed[hit][0].top - 8
        if r.top < 4 or r.collidelist(list(panels)) != -1:
            continue
        placed.append((r, rows, at, min(1, age / .12, (life - age) / .4)))
    for r, rows, at, alpha in reversed(placed):
        im = blank(r.w, r.h + 9)
        card(im, 0, 0, r.w, r.h, INK, alpha=232, stroke=HAIR)
        tip = max(10, min(r.w - 10, round(at.x) - r.x))
        pg.draw.polygon(im, '#' + INK, [(tip - 6, r.h - 1), (tip + 6, r.h - 1), (tip, r.h + 7)])
        for i, row in enumerate(rows):
            label(im, r.w // 2, 16 + 21 * i, row, 16)
        im.set_alpha(round(255 * alpha))
        s.blit(im, r)


def field(g, s):
    """Nomes e falas no campo, sem passar por baixo dos painéis."""
    from vale.ui import interface as ux
    net = g.net
    if g.window():
        return
    panels = g.panels_below(ux.hud_rects(g)) if not g.hidden else []
    near = s.get_rect().inflate(120, 160)
    said = []
    for q in net.visible():
        at = q.pos - g.cam
        if near.collidepoint(at):
            head = at - V(0, crown(q.state['m'], q.hero))
            if not any(r.collidepoint(head) for r in panels):
                nameplate(s, head, q.name, mate=q.name in net.ties.mates, mark=net.realm.mark(q.id), level=q.state['n'])
            said.append((head - V(0, 8), q.text, net.t - q.said))
        if q.pet and q.state['a'] and not q.state['m'] and (g.t - q.busy < 5 or q.state['h'] < 100):
            by = q.pet_pos - g.cam
            if near.collidepoint(by) and not any(r.collidepoint(by - V(0, q.pet.rig.tag)) for r in panels):
                ux.tag(s, by, q.pet.rig.tag, q.form.capitalize(), q.state['h'] / 100, ux.hover_actor(g, by, q.pet))
    if not g.hidden:
        head = g.pos - g.cam - V(0, crown(g.field.mode, g.hero))
        nameplate(s, head, net.name, True, mark=net.realm.mark(net.id), level=g.progress.journal.level)
        said.append((head - V(0, 8), net.text, net.t - net.said))
    talk(s, said, panels)


def crown(mode, hero):
    """Altura do nome acima dos pés, a pé ou montado."""
    return 14 + (150 if mode == 'Fly' else 104 if mode else hero.rig.tag)


def indoors(g, s, people):
    """O mesmo dentro das salas: (posição, jogador vizinho ou None)."""
    said = []
    for at, q in people:
        who, head = q or g.net, V(at) - V(0, 150)
        nameplate(s, head, who.name, q is None, mark=g.net.realm.mark(who.id))
        said.append((head - V(0, 8), who.text, g.net.t - who.said))
    talk(s, said)
