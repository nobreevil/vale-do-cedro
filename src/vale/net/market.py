"""Mercado entre jogadores, no servidor.

Quem vende entrega na hora: o Pokémon ou o item sai do personagem e fica com o
servidor até alguém comprar, o dono desistir ou o prazo acabar. O pagamento e o que
voltou esperam na caixa de entregas, então vale com o dono fora do mundo.
"""
from secrets import token_hex
import time

from vale.catalog import get_catalog
from vale.gameplay import rules
from vale.net import ledger, social, vault
from vale.net.protocol import plain

LOTS = 8                    # anúncios por conta
FEE = .05                   # parte da venda que fica com o mercado
LAST = 3 * 86400            # prazo de um anúncio
TOP = 5_000_000             # maior preço
SHINY_FLOOR = 100_000       # menor preço de um Shiny
PAGE = 6
TABS = ('mon', 'item', 'mine')


def shape(q):
    """(forma, nível) de um Pokémon guardado."""
    who = rules.Fighter(q)
    return who.form, who.level


def floor(mon):
    """Menor preço aceito para este Pokémon, ou para um item (None)."""
    return SHINY_FLOOR if mon and mon['shiny'] else 1


class Market:
    def __init__(self, world):
        self.world = world
        self.data = None
        self.wait = 0.

    @property
    def store(self):
        return self.world.friends.store

    @property
    def book(self):
        if self.data is None:
            raw = self.store.read(vault.SHARED, 'mercado') if self.store else None
            self.data = raw or dict(n=0, lots=[], box={})
        return self.data

    def save(self):
        if self.store:
            try:
                self.store.write(vault.SHARED, 'mercado', self.book)
            except OSError:
                self.store.failed = True

    # ----- caixa de entregas ------------------------------------------------------
    def mail(self, name, goods):
        """Guarda para a pessoa receber quando quiser."""
        box = self.book['box']
        key = name.casefold()
        box[key] = vault.join(box.get(key) or vault.empty(), goods)
        self.save()
        me = self.world.named(name)
        if me:
            self.count(me)

    def box(self, name):
        return self.book['box'].get(name.casefold())

    def count(self, me):
        me.send(dict(t='box', n=int(bool(self.box(me.name)))))

    def deliver(self, me, goods, text):
        """Entrega agora ou, se não der, deixa na caixa."""
        if vault.change(self.world, me, goods, text=text):
            self.mail(me.name, goods)
            vault.note(me, text + ' Está em Entregas, no Mercado.')

    # ----- mensagens ------------------------------------------------------------------
    def receive(self, me, msg):
        call = getattr(self, 'on_' + msg['k'], None) if msg.get('k') in ('see', 'sell', 'buy', 'drop', 'take') else None
        return bool(call) and call(me, msg)

    def on_see(self, me, msg):
        tab, page, q, cheap = msg.get('tab'), msg.get('page'), plain(msg.get('q', ''), 20).casefold(), msg.get('o')
        if tab not in TABS or type(page) is not int or cheap not in (0, 1):
            return False
        rows = [lot for lot in self.book['lots'] if (lot['by'] == me.name if tab == 'mine' else bool(lot['mon']) == (tab == 'mon'))]
        rows = [lot for lot in rows if q in self.title(lot).casefold()]
        rows.sort(key=(lambda lot: (lot['price'], lot['id'])) if cheap else lambda lot: -lot['id'])
        pages = max(1, -(-len(rows) // PAGE))
        page = max(0, min(pages - 1, page))
        now = time.time()
        box = self.box(me.name)
        me.send(dict(t='stall', tab=tab, page=page, pages=pages, box=vault.words(box) if box else '', mine=sum(lot['by'] == me.name for lot in self.book['lots']),
                     w=[[lot['id'], lot['by'], lot['price'], lot['mon'], lot['pack'], lot['stones'], max(0, round((lot['at'] + LAST - now) / 3600))]
                        for lot in rows[page * PAGE:page * PAGE + PAGE]]))
        return True

    @staticmethod
    def title(lot):
        if lot['mon']:
            q = lot['mon']
            return f"{shape(q)[0]} {q.get('nickname') or ''}" + (' shiny' if q['shiny'] else '')
        if lot['pack']:
            return get_catalog().items[int(next(iter(lot['pack'])))]['name']
        return 'pedra ' + next(iter(lot['stones'])).replace('_', ' ')

    def told(self, me, why, good=''):
        me.send(dict(t='sold', ok=int(not why), why=why or good))
        return True

    def on_sell(self, me, msg):
        offer, price = social.clean_offer(msg.get('o')), msg.get('price')
        if offer is None or type(price) is not int or not 1 <= price <= TOP:
            return False
        if len(offer['mon']) + len(offer['pack']) + len(offer['stones']) != 1 or str(ledger.COINS) in offer['pack']:
            return False
        if sum(lot['by'] == me.name for lot in self.book['lots']) >= LOTS:
            return self.told(me, f'Você já tem {LOTS} anúncios.')
        why = vault.blocked(self.world, me, give=offer)
        if why:
            return self.told(me, why)
        mon = next((dict(q) for q in me.seat.data['instances'] if q['uid'] in offer['mon']), None)
        if price < floor(mon):
            return self.told(me, f'Um Shiny vale pelo menos {floor(mon)} moedas.')
        if vault.change(self.world, me, give=offer, text='Seu anúncio está no Mercado.'):
            return True
        self.book['n'] += 1
        self.book['lots'].append(dict(id=self.book['n'], by=me.name, at=round(time.time()), price=price, mon=mon, pack=offer['pack'], stones=offer['stones']))
        self.save()
        return self.told(me, '', 'Anúncio criado.')

    def lot(self, msg):
        return next((q for q in self.book['lots'] if q['id'] == msg.get('id')), None)

    @staticmethod
    def goods(lot):
        """O que sai do anúncio. O Pokémon ganha um identificador novo, como nas trocas."""
        mon = [lot['mon'] | dict(uid=f"{lot['mon']['line']}~{token_hex(4)}", box=None)] if lot['mon'] else []
        return dict(mon=mon, pack=dict(lot['pack']), stones=dict(lot['stones']))

    def on_buy(self, me, msg):
        lot = self.lot(msg)
        if not lot or msg.get('price') != lot['price']:
            return self.told(me, 'Esse anúncio não está mais aqui.')
        if lot['by'] == me.name:
            return self.told(me, 'Esse anúncio é seu.')
        why = vault.change(self.world, me, self.goods(lot), vault.empty(lot['price']), 'Compra concluída no Mercado.')
        if why:
            return self.told(me, why)
        self.book['lots'].remove(lot)
        paid = max(1, lot['price'] - int(lot['price'] * FEE))
        self.mail(lot['by'], vault.empty(paid))
        self.world.feats.count(lot['by'], 'sale')
        seller = self.world.named(lot['by'])
        if seller:
            vault.note(seller, f'{me.name} comprou o seu anúncio. {paid} moedas estão em Entregas, no Mercado.')
        return self.told(me, '', 'Compra concluída.')

    def on_drop(self, me, msg):
        """Desiste de vender."""
        lot = self.lot(msg)
        if not lot or lot['by'] != me.name:
            return self.told(me, 'Esse anúncio não está mais aqui.')
        why = vault.change(self.world, me, self.goods(lot), text='O anúncio voltou para você.')
        if why:
            return self.told(me, why)
        self.book['lots'].remove(lot)
        self.save()
        return self.told(me, '', 'Anúncio retirado.')

    def on_take(self, me, msg):
        box = self.box(me.name)
        if not box:
            return self.told(me, 'Nenhuma entrega esperando.')
        # Moedas e itens primeiro, depois um Pokémon por vez: falta de lugar no PC não prende o resto.
        why = ''
        while not why and (box['pack'] or box['stones'] or box['mon']):
            some = box | dict(mon=[]) if box['pack'] or box['stones'] else box | dict(mon=box['mon'][:1])
            why = vault.change(self.world, me, some, text=f'Entrega recebida: {vault.words(some)}.')
            if not why:
                box = dict(mon=box['mon'], pack={}, stones={}) if box['pack'] or box['stones'] else box | dict(mon=box['mon'][1:])
        if why:
            self.book['box'][me.name.casefold()] = box
        else:
            del self.book['box'][me.name.casefold()]
        self.save()
        if why:
            return self.told(me, why)
        self.count(me)
        return self.told(me, '', 'Entrega recebida.')

    # ----- passagem do tempo --------------------------------------------------------------
    def tick(self, dt):
        self.wait -= dt
        if self.wait > 0:
            return
        self.wait = 30.
        old = [q for q in self.book['lots'] if time.time() - q['at'] > LAST]
        for lot in old:
            self.book['lots'].remove(lot)
            self.mail(lot['by'], self.goods(lot))
