"""Entradas e saídas do personagem decididas pelo servidor, e os arquivos que são de todos.

Tudo o que tira ou dá itens a um jogador sem passar por outro (mercado, missões,
chefes, clã) usa `give`, que aplica a mesma troca de `social.py` no personagem
guardado e avisa o jogo por `traded`. Quem está fora recebe pela caixa de entregas.
"""
from vale.catalog import get_catalog
from vale.gameplay.pokemon import BOX_CAPACITY, MAX_PARTY, NUM_BOXES
from vale.net import ledger

SHARED = '_vale'            # nome dos arquivos que não são de uma conta só
ROOM = MAX_PARTY + NUM_BOXES * BOX_CAPACITY


def empty(coins=0, items=None, stones=None, mon=()):
    """Uma lista de entrega. `items` usa os nomes de data/items.json."""
    pack = {str(slot(k)): n for k, n in (items or {}).items() if n}
    if coins:
        pack[str(ledger.COINS)] = coins
    return dict(mon=list(mon), pack=pack, stones={k: n for k, n in (stones or {}).items() if n})


def slot(item):
    return next(i for i, q in enumerate(get_catalog().items) if q['id'] == item)


def join(a, b):
    out = dict(mon=a['mon'] + b['mon'], pack=dict(a['pack']), stones=dict(a['stones']))
    for part in ('pack', 'stones'):
        for k, n in b[part].items():
            out[part][k] = min(ledger.MANY, out[part].get(k, 0) + n)
    return out


MANY_OF = {'Pokébola': 'Pokébolas', 'Poção': 'Poções', 'Éter': 'Éteres', 'Fruta': 'Frutas'}


def plural(name, n):
    """'3 Pokébolas', '1 Great Ball'."""
    return f'{n} {name}' if n == 1 else f"{n} {MANY_OF.get(name, name + 's')}"


def words(goods):
    """'300 moedas, 2 Great Ball' para mostrar ao jogador."""
    items = get_catalog().items
    out = []
    for k, n in goods['pack'].items():
        out.append(plural('moeda' if int(k) == ledger.COINS else items[int(k)]['name'], n))
    out += [f'{n} ' + ('pedra' if n == 1 else 'pedras') + ' de evolução' for n in goods['stones'].values()]
    out += [(q.get('evolved_form') or q['line']).capitalize() for q in goods['mon']]
    return ', '.join(out)


def blocked(world, me, get=None, give=None):
    """Motivo para não mexer no personagem agora, ou ''."""
    seat = me.seat
    if not seat or not seat.data:
        return 'O servidor ainda está guardando seu progresso. Tente de novo.'
    if world.arena.of(me):
        return 'Espere o duelo terminar.'
    if world.social.dealing(me):
        return 'Termine a troca antes.'
    data = seat.data
    if give:
        price = give['pack'].get(str(ledger.COINS), 0)
        if data['pack'][ledger.COINS] < price:
            return 'Faltam moedas na mochila.'
        why = ledger.lacking(data, give)
        if why:
            return why
    if get:
        if len(data['instances']) + len(get['mon']) - len(give['mon'] if give else ()) > ROOM:
            return 'Não há lugar no PC.'
        if any(data['pack'][int(k)] + n > ledger.MANY for k, n in get['pack'].items()):
            return 'A mochila está cheia.'
    return ''


def change(world, me, get=None, give=None, text=''):
    """Dá e tira de uma vez. Devolve o motivo da recusa, ou '' quando deu certo."""
    get, give = get or empty(), give or empty()
    why = blocked(world, me, get, give)
    if why:
        return why
    me.seat.trade(give, get, text)
    me.seat.flush()
    me.send(dict(t='traded', e=me.seat.epoch, give=give, get=get, w=text))
    return ''


def note(me, text):
    me.send(dict(t='note', text=text))
    return True
