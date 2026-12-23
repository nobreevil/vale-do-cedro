"""Confere o progresso que um jogo envia antes de o servidor guardar.

Duas perguntas: o arquivo faz sentido, e o ganho cabe no tempo que passou? O
combate ainda é calculado pelos jogos, então os limites são folgados. Eles
barram um arquivo editado, não um jogo modificado com paciência.
"""
from vale.catalog import get_catalog
from vale.gameplay import breeding, gear
from vale.gameplay.contracts import Journal
from vale.gameplay.pokemon import BOX_CAPACITY, MAX_PARTY, NATURES, NUM_BOXES, STAT_KEYS, default_ivs, xp_for_level

STARTERS = ('pikachu', 'charmander', 'squirtle', 'bulbasaur')
START_LEVEL = 5
MANY = 10 ** 7
COINS = 4                       # posição das moedas na bolsa
LONG = 3 * 3600                 # tempo máximo contado de uma vez
FREE_XP, XP = 12000, 90         # folga inicial e ganho por segundo
FREE_CASH, CASH = 12000, 120
FREE_ITEMS, ITEMS = 400, 4
FREE_NEW, NEW = 4, 1 / 6        # Pokémon novos
FREE_SHINY = 2                  # de ovo ou de pescaria, que o jogo sorteia
NEW_XP = 45000                  # experiência com que um Pokémon capturado pode chegar


def whole(v, top=MANY):
    return type(v) is int and 0 <= v <= top


def words(raw, many, size=60):
    return isinstance(raw, list) and len(raw) <= many and all(isinstance(q, str) and len(q) <= size for q in raw)


def counts(raw, many=60, top=MANY):
    return isinstance(raw, dict) and len(raw) <= many and all(isinstance(k, str) and len(k) <= 40 and whole(v, top) for k, v in raw.items())


def individual(q):
    from vale.gameplay.boost import MAX_BOOST
    from vale.gameplay.tms import MAX_CUSTOM_SLOTS, TM_BY_MOVE
    cat = get_catalog()
    raw_tms = q.get('tms') if isinstance(q, dict) else None
    tms_ok = (
        raw_tms is None
        or (isinstance(raw_tms, dict) and len(raw_tms) <= MAX_CUSTOM_SLOTS
            and all(isinstance(k, str) and k.isdigit() and 0 <= int(k) < 10 and v in TM_BY_MOVE for k, v in raw_tms.items()))
    )
    return (isinstance(q, dict) and isinstance(q.get('uid'), str) and 0 < len(q['uid']) <= 40
            and (q.get('line') in cat.partner_lines) and whole(q.get('xp_total'), 10 ** 6)
            and isinstance(q.get('ivs'), dict) and set(q['ivs']) == set(STAT_KEYS) and all(whole(v, 31) for v in q['ivs'].values())
            and isinstance(q.get('nature'), str) and q['nature'] in NATURES and type(q.get('shiny')) is bool
            and (q.get('box') is None or whole(q['box'], NUM_BOXES - 1))
            and (q.get('start_level') is None or whole(q['start_level'], 100))
            and (q.get('nickname') is None or isinstance(q['nickname'], str) and len(q['nickname']) <= 12)
            and isinstance(q.get('captured_at'), str) and len(q['captured_at']) <= 80
            and (q.get('evolved_form') is None or isinstance(q['evolved_form'], str) and q['evolved_form'] in cat.species)
            and (q.get('held') is None or isinstance(q['held'], str) and q['held'] in gear.slots())
            and (q.get('held_y') is None or isinstance(q['held_y'], str) and q['held_y'] in gear.slots() and gear.slot_of(q['held_y']) == 'y')
            and (q.get('boost') is None or whole(q['boost'], MAX_BOOST))
            and tms_ok)


def sound(data):
    """Motivo da recusa, ou '' se a forma está certa."""
    bad = 'O progresso enviado está incompleto.'
    if not isinstance(data, dict) or data.get('version') != 2:
        return bad
    team, party = data.get('instances'), data.get('party')
    if not (isinstance(team, list) and 0 < len(team) <= MAX_PARTY + NUM_BOXES * BOX_CAPACITY + 20 and all(map(individual, team))):
        return bad
    known = {q['uid'] for q in team}
    if len(known) != len(team) or not words(party, MAX_PARTY) or not party or not set(party) <= known or data.get('partner') not in party:
        return bad
    size = len(get_catalog().items)
    for field in ('pack', 'vault'):
        if not (isinstance(data.get(field), list) and len(data[field]) == size and all(map(whole, data[field]))):
            return bad
    if not (counts(data.get('stones')) and counts(data.get('baits')) and (data.get('tms') is None or counts(data.get('tms')))
            and counts(data.get('xp'), 400) and words(data.get('stored'), 200)
            and all(words(data.get(k), 400) for k in ('cleared', 'badges', 'seen', 'caught', 'claimed'))
            and data.get('starter') in STARTERS and all(isinstance(data.get(k), dict) for k in ('journal', 'session', 'respawns'))):
        return bad
    if not (isinstance(data.get('eggs'), list) and len(data['eggs']) <= breeding.CARRY and all(map(breeding.good_egg, data['eggs']))
            and breeding.good_nursery(data.get('nursery'), data['stored'])):
        return bad
    return ''


def fresh(data):
    """Um personagem novo começa do zero, como em Novo jogo."""
    q = data['instances'][0]
    return (len(data['instances']) == 1 and q['line'] == data['starter'] and q['xp_total'] == xp_for_level(START_LEVEL)
            and q['ivs'] == default_ivs(15) and not q['shiny'] and not q['start_level'] and not q.get('evolved_form')
            and data['pack'] == get_catalog().journey_pack and not any(data['vault']) and not data['stones']
            and not any(data['baits'].values()) and not data.get('tms') and not data['badges'] and not data['cleared']
            and Journal.load(data['journal']).level == 1 and not data['eggs'] and not data['nursery'] and not data['claimed']
            and not q.get('held') and not q.get('held_y') and not q.get('boost') and not q.get('tms'))


def shinies(data):
    return sum(q['shiny'] for q in data['instances'] + data.get('eggs', []))


def excess(old, new, seconds, lucky=0):
    """Motivo da recusa se o ganho não cabe no tempo, ou ''. `lucky` são os Shiny capturados à vista do servidor."""
    if old is None:
        return '' if fresh(new) else 'O personagem online começa do zero.'
    seconds = max(0., min(LONG, seconds))
    same = lambda a, b: all(a.get(k) == b.get(k) for k in ('line', 'ivs', 'nature', 'shiny', 'start_level'))
    had = {q['uid']: q for q in old['instances']}
    gain = extra = 0
    for q in new['instances']:
        before = had.get(q['uid'])
        if before and same(before, q):
            gain += max(0, q['xp_total'] - before['xp_total'])      # desmaiar custa experiência
        else:
            extra += 1
            gain += max(0, q['xp_total'] - NEW_XP)
    def purse(d):
        out = [a + b for a, b in zip(d['pack'], d['vault'])]
        for q in d['instances']:
            for hkey in ('held', 'held_y'):
                if q.get(hkey):
                    out[gear.slots()[q[hkey]]] += 1     # equipado também conta
        return out
    grown = [b - a for a, b in zip(purse(old), purse(new))]
    items = sum(max(0, v) for i, v in enumerate(grown) if i != COINS) + sum(
        max(0, v - old['stones'].get(k, 0)) for k, v in new['stones'].items())
    if (gain > FREE_XP + XP * seconds or extra > FREE_NEW + NEW * seconds
            or grown[COINS] > FREE_CASH + CASH * seconds or items > FREE_ITEMS + ITEMS * seconds):
        return 'O servidor recusou um ganho rápido demais.'
    if shinies(new) > shinies(old) + lucky + FREE_SHINY:
        return 'O servidor recusou um Shiny que ele não viu aparecer.'
    # O nível do treinador também dá prêmio e força: sobe no mesmo ritmo do resto.
    a, b = Journal.load(old['journal']), Journal.load(new['journal'])
    if (b.xp - a.xp > FREE_XP + XP * seconds or sum(b.practice.values()) - sum(a.practice.values()) > FREE_ITEMS + ITEMS * seconds):
        return 'O servidor recusou um ganho rápido demais.'
    if not set(old['claimed']) <= set(new['claimed']):
        return 'Um prêmio já recebido não volta.'
    return ''


def renew(data):
    """Completa um progresso guardado antes de existirem os itens e campos mais novos."""
    if not isinstance(data, dict):
        return data
    size = len(get_catalog().items)
    new = dict(eggs=[], nursery={}, claimed=[], tms={}) | data
    for field in ('pack', 'vault'):
        if isinstance(new.get(field), list):
            new[field] = new[field] + [0] * (size - len(new[field]))
    return new


# ----- trocas entre jogadores ----------------------------------------------
def size():
    return len(get_catalog().items)


def lacking(data, give):
    """Motivo para esta oferta não valer, ou ''."""
    known = {q['uid'] for q in data['instances']}
    if not set(give['mon']) <= known:
        return 'O servidor ainda está guardando seu progresso. Tente de novo.'
    if data['starter'] in give['mon']:
        return 'O primeiro parceiro não pode ser trocado.'
    if data['partner'] in give['mon']:
        return 'O parceiro em campo não pode ser trocado.'
    if set(give['mon']) & set(data.get('nursery', {}).get('pair', ())):
        return 'Quem está na creche não pode ser trocado.'
    if any(data['pack'][int(k)] < n for k, n in give['pack'].items()) or any(data['stones'].get(k, 0) < n for k, n in give['stones'].items()):
        return 'Faltam itens na mochila para esta oferta.'
    return ''


def crowded(data, give, get):
    if len(data['instances']) - len(give['mon']) + len(get['mon']) > MAX_PARTY + NUM_BOXES * BOX_CAPACITY:
        return 'não há lugar no PC.'
    return ''


def swap(data, give, get):
    """O progresso depois da troca. O original não muda."""
    gone, new = set(give['mon']), dict(data)
    team = [dict(q) for q in data['instances'] if q['uid'] not in gone]
    party = [u for u in data['party'] if u not in gone]
    stored = [u for u in data['stored'] if u not in gone]
    xp = {k: v for k, v in data['xp'].items() if k not in gone}
    for q in get['mon']:
        q = dict(q, box=None)
        if len(party) < MAX_PARTY:
            party.append(q['uid'])
        else:
            full = [sum(o['box'] == b for o in team) for b in range(NUM_BOXES)]
            q['box'] = next((b for b, n in enumerate(full) if n < BOX_CAPACITY), NUM_BOXES - 1)
            stored.append(q['uid'])
        team.append(q)
        xp[q['uid']] = q['xp_total']
    pack, stones = list(data['pack']), dict(data['stones'])
    for part, way in ((give, -1), (get, 1)):
        for k, n in part['pack'].items():
            pack[int(k)] = max(0, pack[int(k)] + way * n)
        for k, n in part['stones'].items():
            stones[k] = max(0, stones.get(k, 0) + way * n)
    new.update(instances=team, party=party, stored=stored, xp=xp, pack=pack, stones={k: n for k, n in stones.items() if n})
    return new
