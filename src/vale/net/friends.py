"""Amigos, bloqueios e conversa privada, no servidor.

A lista fica no disco junto da conta, então vale mesmo com o outro fora do mundo.
Mensagens privadas não são guardadas nem registradas.
"""
from vale.net.protocol import clean_name, clean_text

KINDS = ('friend', 'unfriend', 'whisper', 'block', 'unblock', 'report')
MANY, WAITING = 100, 30     # amigos e pedidos sem resposta por conta
EVERY = 4.                  # intervalo dos avisos de lugar e nível


class Friends:
    def __init__(self, world, store=None):
        self.world, self.store = world, store
        self.cards = {}         # nome em minúsculas -> dict(friends, asks), de quem está no mundo
        self.told = {}          # jogador -> última lista enviada
        self.wait = 0.

    # ----- fichas ---------------------------------------------------------------
    def card(self, name):
        key = name.casefold()
        if key in self.cards:
            return self.cards[key]
        raw = (self.store.read(self.store.key(name), 'amigos') if self.store else None) or {}
        card = dict(friends=list(raw.get('friends', [])), asks=list(raw.get('asks', [])), blocks=list(raw.get('blocks', [])))
        if self.world.named(name) or not self.store:
            self.cards[key] = card
        return card

    def change(self, name, add=None, drop=None, ask=None, block=None, free=None):
        """Altera a ficha de um nome, no mundo ou fora dele, e grava."""
        card = self.card(name)
        gone = {q.casefold() for q in (add, drop, ask) if q}
        card['asks'] = [q for q in card['asks'] if q.casefold() not in gone] + ([ask] if ask else [])
        if add or drop:
            card['friends'] = [q for q in card['friends'] if q.casefold() not in gone] + ([add] if add else [])
        if block or free:
            card['blocks'] = [q for q in card['blocks'] if q.casefold() != (block or free).casefold()] + ([block] if block else [])
        if self.store:
            try:
                self.store.write(self.store.key(name), 'amigos', card)
            except OSError:
                self.store.failed = True

    def real(self, name):
        """O nome como a conta foi criada, ou '' se ela não existe."""
        p = self.world.named(name)
        if p:
            return p.name
        account = self.store.find(name) if self.store else None
        return account['name'] if account else ''

    @staticmethod
    def has(names, name):
        return any(q.casefold() == name.casefold() for q in names)

    def barred(self, a, b):
        """Um dos dois bloqueou o outro."""
        return self.has(self.card(a.name)['blocks'], b.name) or self.has(self.card(b.name)['blocks'], a.name)

    # ----- entrada e saída ----------------------------------------------------------
    def hello(self, me):
        self.show(me)
        self.around(me)

    def leave(self, me):
        self.told.pop(me.id, None)
        self.around(me)
        if self.store:
            self.cards.pop(me.name.casefold(), None)

    def around(self, me):
        """Avisa os amigos que estão no mundo."""
        for name in self.card(me.name)['friends']:
            p = self.world.named(name)
            if p and p is not me:
                self.show(p)

    def show(self, me):
        card, who = self.card(me.name), []
        for name in card['friends']:
            p = self.world.named(name)
            if p and p.state:
                st = p.state
                who.append([name, p.id, st['k'], st['l'], [round(v, -2) for v in st['p']], st['r']])
            else:
                who.append([name, p.id if p else 0, '', 0, [0, 0], ''])
        now = who, list(card['asks']), list(card['blocks'])
        if self.told.get(me.id) != now:
            self.told[me.id] = now
            me.send(dict(t='friends', who=who, asks=now[1], blocks=now[2]))

    # ----- mensagens --------------------------------------------------------------------
    def receive(self, me, msg):
        name = clean_name(msg.get('name'))
        if not name:
            return False
        return getattr(self, 'on_' + msg['t'])(me, name, msg)

    def note(self, me, text):
        me.send(dict(t='note', text=text))
        return True

    def on_friend(self, me, name, msg):
        """Pede amizade, ou aceita se o outro já pediu."""
        if not self.world.breath(me):
            return True
        name, mine = self.real(name), self.card(me.name)
        if not name or name == me.name:
            return self.note(me, 'Não existe jogador com esse nome aqui.')
        if self.has(mine['friends'], name):
            return self.note(me, f'{name} já é seu amigo.')
        theirs, p = self.card(name), self.world.named(name)
        if self.has(mine['blocks'], name):
            return self.note(me, f'Você bloqueou {name}. Desbloqueie antes.')
        if self.has(theirs['blocks'], me.name):
            return self.note(me, f'{name} não está aceitando pedidos.')
        if len(mine['friends']) >= MANY or len(theirs['friends']) >= MANY:
            return self.note(me, 'A lista de amigos está cheia.')
        if self.has(mine['asks'], name):
            self.change(me.name, add=name)
            self.change(name, add=me.name)
            self.show(me)
            if p:
                self.show(p)
                self.note(p, f'{me.name} aceitou sua amizade.')
            return self.note(me, f'{name} agora é seu amigo.')
        if self.has(theirs['asks'], me.name):
            return self.note(me, f'{name} ainda não respondeu.')
        if len(theirs['asks']) >= WAITING:
            return self.note(me, f'{name} tem pedidos demais para responder.')
        self.change(name, ask=me.name)
        if p:
            self.show(p)
        return self.note(me, f'Pedido de amizade enviado a {name}.')

    def on_unfriend(self, me, name, msg):
        """Desfaz a amizade ou recusa um pedido. O outro não recebe aviso."""
        name, mine = self.real(name) or name, self.card(me.name)
        if self.has(mine['friends'], name):
            self.change(me.name, drop=name)
            self.change(name, drop=me.name)
            p = self.world.named(name)
            if p:
                self.show(p)
        elif self.has(mine['asks'], name):
            self.change(me.name, drop=name)
        self.show(me)
        return True

    def on_whisper(self, me, name, msg):
        text = clean_text(msg.get('text'))
        if not text:
            return True
        if not self.has(self.card(me.name)['friends'], name):
            return self.note(me, 'Só amigos trocam mensagens privadas.')
        p = self.world.named(name)
        if not p:
            return self.note(me, f'{name} não está no Vale agora.')
        if not self.world.orders.silenced(me) and self.world.breath(me):
            for who, other, mine in ((p, me, 0), (me, p, 1)):
                who.send(dict(t='whisper', name=other.name, text=text, mine=mine))
        return True

    def on_block(self, me, name, msg):
        """Corta conversa, convites e amizade entre os dois. O outro não recebe aviso."""
        name = self.real(name)
        if not name or name == me.name:
            return self.note(me, 'Não existe jogador com esse nome aqui.')
        if len(self.card(me.name)['blocks']) >= MANY:
            return self.note(me, 'A lista de bloqueados está cheia.')
        self.change(me.name, drop=name, block=name)
        self.change(name, drop=me.name)
        self.show(me)
        p = self.world.named(name)
        if p:
            self.show(p)
            self.world.social.part(me, p)
        return self.note(me, f'{name} foi bloqueado. Vocês não recebem mais mensagens nem convites um do outro.')

    def on_unblock(self, me, name, msg):
        self.change(me.name, free=self.real(name) or name)
        self.show(me)
        return True

    def on_report(self, me, name, msg):
        return self.world.orders.report(me, name, msg)

    def tick(self, dt):
        self.wait -= dt
        if self.wait <= 0:
            self.wait = EVERY
            for me in list(self.world.players.values()):
                if self.card(me.name)['friends']:
                    self.show(me)
