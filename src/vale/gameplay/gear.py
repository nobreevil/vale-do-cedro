"""Itens que um Pokémon carrega, sem pygame: o jogo e o servidor fazem as mesmas contas.

Os itens ficam em data/items.json com `category: held` e o efeito em `effect`:
`power` (com `element` ou `category`), `crit`, `haste`, `hp`, `guard`, `regen`, `xp`,
`coins`, `breed` e `mega` (pedra de uma espécie só, que não se vende em loja). Um item novo que use estes nomes já vale em todo lugar.
"""
from functools import lru_cache

from vale.catalog import get_catalog

CRIT = .0625
PULSE = 2.              # intervalo de quem recupera vida aos poucos


@lru_cache(None)
def slots():
    """Itens equipáveis: identificador -> posição na mochila."""
    return {q['id']: i for i, q in enumerate(get_catalog().items) if q.get('category') == 'held'}


@lru_cache(None)
def effect(item):
    i = slots().get(item)
    return get_catalog().items[i]['effect'] if i is not None else {}


_X_KEYS = frozenset(('power', 'crit', 'guard', 'mega'))


def slot_of(item) -> str:
    """Classifica um held em 'x' (combate/mega) ou 'y' (utilidade/suporte)."""
    eff = effect(item)
    return 'x' if any(k in eff for k in _X_KEYS) else 'y'


def both(item_or_inst) -> tuple:
    """Normaliza um item, par de itens ou PokemonInstance para uma tupla de itens equipados."""
    if item_or_inst is None:
        return ()
    if isinstance(item_or_inst, str):
        return (item_or_inst,) if item_or_inst else ()
    if isinstance(item_or_inst, (tuple, list)):
        return tuple(k for k in item_or_inst if k)
    h1 = getattr(item_or_inst, 'held', None)
    h2 = getattr(item_or_inst, 'held_y', None)
    return tuple(k for k in (h1, h2) if k)


def of(item, key, default=1.):
    items = both(item)
    if not items:
        return default
    if len(items) == 1:
        return effect(items[0]).get(key, default)
    if key == 'crit':
        return max(effect(k).get(key, default) for k in items)
    if key == 'regen':
        return sum(effect(k).get(key, 0.) for k in items)
    if key == 'still':
        return any(effect(k).get(key, False) for k in items)
    if key in ('mega', 'breed'):
        for k in items:
            v = effect(k).get(key)
            if v is not None:
                return v
        return default
    out = 1.
    found = False
    for k in items:
        if key in effect(k):
            out *= effect(k)[key]
            found = True
    return out if found else default


def name(item):
    return get_catalog().items[slots()[item]]['name'] if item in slots() else ''


def about(item):
    return get_catalog().items[slots()[item]]['description'] if item in slots() else ''


def power(item, element, category):
    """Quanto o(s) item(ns) aumenta(m) um golpe deste tipo."""
    mult = 1.
    for k in both(item):
        q = effect(k)
        fits = q.get('element', element) == element and q.get('category', category) == category
        if fits:
            mult *= q.get('power', 1.)
    return mult


# ----- na mochila do jogador ----------------------------------------------------
def owned(progress, slot: str | None = None):
    """[(identificador, quantidade)] dos itens equipáveis na mochila (opcionalmente filtrados por slot 'x'|'y')."""
    return [
        (k, progress.pack[i])
        for k, i in slots().items()
        if i < len(progress.pack) and progress.pack[i] and (slot is None or slot_of(k) == slot)
    ]


def equip_slot(progress, uid, item, slot: str = 'x'):
    """Equipa `item` no slot 'x' (`held`) ou 'y' (`held_y`), ou tira com None."""
    inst = progress.instances.get(uid)
    attr = 'held_y' if slot == 'y' else 'held'
    other_attr = 'held' if slot == 'y' else 'held_y'
    cur = getattr(inst, attr, None) if inst is not None else None
    if inst is None or item == cur:
        return False, ''
    if item is not None:
        if item not in slots() or progress.pack[slots()[item]] <= 0:
            return False, 'Esse item não está na mochila.'
        if slot == 'y' and slot_of(item) != 'y':
            return False, f'{name(item)} vai no Slot X (combate).'
        if getattr(inst, other_attr, None) == item:
            return False, f'{progress.name(uid)} já usa {name(item)} no outro slot.'
    mega = of(item, 'mega', None)
    if mega and get_catalog().megas[mega]['base'] != progress.form_of(uid):
        return False, f"Só {get_catalog().megas[mega]['base'].capitalize()} usa a {name(item)}."
    if cur:
        progress.pack[slots()[cur]] += 1
    if item:
        progress.pack[slots()[item]] -= 1
    old = cur
    setattr(inst, attr, item)
    if of(item, 'still', False) and not inst.evolved_form:
        inst.evolved_form = progress.form_of(uid)
    progress.refresh()
    progress.save()
    tag = ' (Slot Y)' if slot == 'y' else ''
    return True, f'{progress.name(uid)} agora usa {name(item)}{tag}.' if item else f'{name(old)} voltou para a mochila.'


def equip(progress, uid, item):
    """Põe `item` no slot principal (`held`), ou tira com None. O anterior volta para a mochila."""
    return equip_slot(progress, uid, item, 'x')


def feed(g, dt):
    """Restos: o parceiro em campo recupera vida enquanto o jogo anda."""
    if g.t == getattr(g, 'fed_at', None) or g.versus or g.area:
        return
    g.fed_at = g.t
    share = of(both(g.progress.instance()), 'regen', 0.)
    if not share or not 0 < g.life < g.progress.max_hp:
        g.hunger = 0.
        return
    g.hunger = getattr(g, 'hunger', 0.) + dt
    if g.hunger >= PULSE:
        g.hunger -= PULSE
        g.life = min(g.progress.max_hp, g.life + max(1, round(share * g.progress.max_hp)))
