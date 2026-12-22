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


def of(item, key, default=1.):
    return effect(item).get(key, default)


def name(item):
    return get_catalog().items[slots()[item]]['name'] if item in slots() else ''


def about(item):
    return get_catalog().items[slots()[item]]['description'] if item in slots() else ''


def power(item, element, category):
    """Quanto o item aumenta um golpe deste tipo."""
    q = effect(item)
    fits = q.get('element', element) == element and q.get('category', category) == category
    return q.get('power', 1.) if fits else 1.


# ----- na mochila do jogador ----------------------------------------------------
def owned(progress):
    """[(identificador, quantidade)] dos itens equipáveis na mochila."""
    return [(k, progress.pack[i]) for k, i in slots().items() if i < len(progress.pack) and progress.pack[i]]


def equip(progress, uid, item):
    """Põe `item` no Pokémon, ou tira com None. O anterior volta para a mochila."""
    inst = progress.instances.get(uid)
    if inst is None or item == inst.held:
        return False, ''
    if item is not None and (item not in slots() or progress.pack[slots()[item]] <= 0):
        return False, 'Esse item não está na mochila.'
    mega = of(item, 'mega', None)
    if mega and get_catalog().megas[mega]['base'] != progress.form_of(uid):
        return False, f"Só {get_catalog().megas[mega]['base'].capitalize()} usa a {name(item)}."
    if inst.held:
        progress.pack[slots()[inst.held]] += 1
    if item:
        progress.pack[slots()[item]] -= 1
    old, inst.held = inst.held, item
    if of(item, 'still', False) and not inst.evolved_form:
        inst.evolved_form = progress.form_of(uid)       # fica nesta forma; sem a pedra, evolui ao subir de nível
    progress.refresh()
    progress.save()
    return True, f'{progress.name(uid)} agora usa {name(item)}.' if item else f'{name(old)} voltou para a mochila.'


def feed(g, dt):
    """Restos: o parceiro em campo recupera vida enquanto o jogo anda."""
    if g.t == getattr(g, 'fed_at', None) or g.versus or g.area:
        return
    g.fed_at = g.t
    share = of(g.progress.instance().held, 'regen', 0.)
    if not share or not 0 < g.life < g.progress.max_hp:
        g.hunger = 0.
        return
    g.hunger = getattr(g, 'hunger', 0.) + dt
    if g.hunger >= PULSE:
        g.hunger -= PULSE
        g.life = min(g.progress.max_hp, g.life + max(1, round(share * g.progress.max_hp)))
