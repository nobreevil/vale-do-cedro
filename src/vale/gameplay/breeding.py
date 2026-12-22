"""Creche de Viridian: pares, ovos, herança e nascimento. Sem pygame.

`Growth.nursery` guarda o par que ficou na creche e o tempo até o próximo ovo.
`Growth.eggs` são os ovos que Kaio carrega, que chocam com a distância andada.
Os pais continuam no PC, marcados: enquanto o par está na creche eles não podem ser
retirados, soltos nem trocados.
"""
from functools import lru_cache
import json

from vale.catalog import get_catalog
from vale.gameplay.pokemon import (BOX_CAPACITY, MAX_PARTY, NATURE_NAMES, NATURES, NUM_BOXES, SHINY_EGG, STAT_KEYS)
from vale.paths import data_path

CARRY = 3               # ovos que Kaio leva ao mesmo tempo
PRICE = 400             # moedas por ovo entregue
SAME, KIN = 240., 360.  # segundos de jogo até o ovo: mesma família, só o mesmo grupo
PACE = 120              # distância até nascer, por ponto do total de atributos da espécie
LEVEL = 5
SHINY = SHINY_EGG
STRIDE = 60             # um salto maior que isso num passo é viagem, não caminhada


@lru_cache(None)
def _before():
    raw = json.loads(data_path('evolutions.json').read_text(encoding='utf-8'))
    out = {q['to']: k for k, q in raw['level'].items()}
    for k, q in raw['stone'].items():
        out.update({to: k for to in q.values()})
    return out


@lru_cache(None)
def base(form):
    """Primeira forma da família."""
    while form in _before():
        form = _before()[form]
    return form


@lru_cache(None)
def groups(form):
    raw = json.loads(data_path('breeding.json').read_text(encoding='utf-8'))['groups']
    return frozenset(k for k, names in raw.items() if base(form) in names)


def match(a, b):
    """(espécie do filhote, segundos até o ovo) para duas formas, ou None se não combinam."""
    if a == b == 'ditto':
        return None
    if 'ditto' in (a, b):
        other = b if a == 'ditto' else a
        return (base(other), KIN) if groups(other) else None
    if not groups(a) & groups(b):
        return None
    return base(a), SAME if base(a) == base(b) else KIN


def need(species):
    return PACE * sum(get_catalog().species[species]['base_stats'].values())


# ----- o par ---------------------------------------------------------------------
def pair(progress):
    return tuple(progress.nursery.get('pair', ()))


def form_of(progress, uid):
    from vale.gameplay.rules import lines
    return progress.instances[uid].compute(lines())[3]


def candidates(progress, first=None):
    """Quem pode ficar na creche. Com `first`, só quem combina com ele."""
    out = [u for u in progress.instances if u != progress.key and u not in pair(progress) and u != first
           and (form_of(progress, u) == 'ditto' or groups(form_of(progress, u)))]
    if first:
        a = form_of(progress, first)
        out = [u for u in out if match(a, form_of(progress, u))]
    return out


def leave(progress, a, b):
    """Deixa o par na creche. Devolve (deu certo, aviso)."""
    if pair(progress):
        return False, 'A creche já cuida de um par.'
    if a == b or a not in progress.instances or b not in progress.instances:
        return False, 'Escolha dois Pokémon.'
    if progress.key in (a, b):
        return False, 'O parceiro em campo fica com você.'
    found = match(form_of(progress, a), form_of(progress, b))
    if not found:
        return False, 'Esses dois não combinam.'
    for uid in (a, b):
        if uid not in progress.stored:
            ok, why = progress.store_to_box(uid, progress._first_open_box())
            if not ok:
                return False, why
    progress.nursery = dict(pair=[a, b], left=found[1])
    progress.save()
    return True, f'{progress.name(a)} e {progress.name(b)} ficaram na creche.'


def fetch(progress):
    """Encerra a estadia. O par continua guardado no PC."""
    if not pair(progress):
        return False, ''
    progress.nursery = {}
    progress.save()
    return True, 'O par voltou para o PC.'


def lay(progress, rng):
    """Sorteia o filhote do par."""
    a, b = (progress.instances[u] for u in pair(progress))
    species = match(form_of(progress, a.uid), form_of(progress, b.uid))[0]
    held = {a.held, b.held}
    ivs = {k: rng.randint(0, 31) for k in STAT_KEYS}
    for k in rng.sample(STAT_KEYS, 5 if 'destiny_knot' in held else 3):
        ivs[k] = int(rng.choice((a, b)).ivs.get(k, 15))
    keep = [q.nature for q in (a, b) if q.held == 'everstone']
    shiny = rng.random() < SHINY
    return dict(species=species, ivs=ivs, nature=rng.choice(keep) if keep else rng.choice(NATURE_NAMES), shiny=shiny, left=need(species))


def ready(progress):
    return bool(pair(progress)) and progress.nursery['left'] <= 0


def pick(progress, rng):
    """Kaio paga e leva o ovo. O par começa outro."""
    if not ready(progress):
        return False, 'Ainda não há ovo.'
    if len(progress.eggs) >= CARRY:
        return False, f'Você já carrega {CARRY} ovos.'
    if progress.pack[4] < PRICE:
        return False, f'O cuidado custa {PRICE} moedas.'
    progress.pack[4] -= PRICE
    progress.eggs.append(lay(progress, rng))
    a, b = pair(progress)
    progress.nursery['left'] = match(form_of(progress, a), form_of(progress, b))[1]
    progress.save()
    return True, 'Ovo guardado. Ande com ele até nascer.'


# ----- tempo e passos ---------------------------------------------------------------
def wait(progress, dt):
    """Passa o tempo do par. True quando o ovo acabou de aparecer."""
    left = progress.nursery.get('left', 0)
    if left <= 0:
        return False
    progress.nursery['left'] = max(0., left - dt)
    return not progress.nursery['left']


def walk(progress, far):
    for q in progress.eggs:
        q['left'] = max(0., q['left'] - far)


def due(progress):
    """Posição do ovo pronto para nascer, ou None. Sem lugar no PC ele espera."""
    if len(progress.instances) >= MAX_PARTY + NUM_BOXES * BOX_CAPACITY:
        return None
    return next((i for i, q in enumerate(progress.eggs) if q['left'] <= 0), None)


def hatch(progress, i):
    """O filhote nasce e entra na equipe ou no PC. Devolve (uid, destino)."""
    q = progress.eggs.pop(i)
    progress.cleared.add('egg')
    return progress.add_captured(q['species'], LEVEL, ivs=q['ivs'], nature=q['nature'], shiny=q['shiny'], location='Creche de Viridian')


# ----- progresso salvo ------------------------------------------------------------------
def _number(v, top):
    return type(v) in (int, float) and 0 <= v <= top


def good_egg(q):
    """Um ovo com valores possíveis. Vale para o arquivo e para o servidor."""
    cat = get_catalog().species
    return (isinstance(q, dict) and set(q) == {'species', 'ivs', 'nature', 'shiny', 'left'} and isinstance(q['species'], str)
            and q['species'] in cat and base(q['species']) == q['species'] and bool(groups(q['species']))
            and isinstance(q['ivs'], dict) and set(q['ivs']) == set(STAT_KEYS) and all(type(v) is int and 0 <= v <= 31 for v in q['ivs'].values())
            and isinstance(q['nature'], str) and q['nature'] in NATURES and type(q['shiny']) is bool and _number(q['left'], need(q['species'])))


def good_nursery(q, stored):
    """Creche vazia, ou um par que está mesmo no PC."""
    if q == {}:
        return True
    return (isinstance(q, dict) and set(q) == {'pair', 'left'} and isinstance(q['pair'], list) and len(q['pair']) == 2
            and all(isinstance(u, str) and u in stored for u in q['pair']) and q['pair'][0] != q['pair'][1] and _number(q['left'], KIN))


# ----- no jogo ---------------------------------------------------------------------------
def tick(g, dt):
    """Chamado por Game.step. Conta tempo e passos só com o jogo andando."""
    pr = g.progress
    last, g.egg_pos = getattr(g, 'egg_pos', None), (g.pos.x, g.pos.y)
    if not (pr.nursery or pr.eggs) or g.paused or g.room or g.area or g.versus or g.t == getattr(g, 'egg_at', None):
        return
    g.egg_at = g.t
    if pr.nursery and wait(pr, dt):
        g.msg('Creche   •   Seu par tem um ovo!')
        g.audio('clinic1')
    if last and pr.eggs:
        far = ((g.pos.x - last[0]) ** 2 + (g.pos.y - last[1]) ** 2) ** .5
        if far <= STRIDE:
            walk(pr, far)
    if pr.eggs and not (g.active or g.duel or g.window() or g.attempt or g.swapping or g.bag or g.growing is not None
                        or g.field.busy or g.fishing.active or g.whiteout_age is not None or not g.life) and (i := due(pr)) is not None:
        from vale.ui import nursery
        nursery.born(g, i)

