"""Máquina de Boost (+1 a +50) estilo PokeXGames: usa Pedras Elementais e moedas.

Sem pygame no núcleo (o servidor e o jogo compartilham as mesmas contas).
`draw_boost_aura()` desenha a aura visual progressiva no campo quando pygame está ativo.
"""
from math import cos, pi, sin
from vale.catalog import get_catalog
from vale.gameplay import economy, evolution

MAX_BOOST = 50

# Pedra primária determinística por tipo para a Máquina de Boost
_PRIMARY_STONE = {
    'fire': 'fire_stone',
    'dragon': 'fire_stone',
    'water': 'water_stone',
    'ice': 'water_stone',
    'electric': 'thunder_stone',
    'grass': 'leaf_stone',
    'bug': 'leaf_stone',
    'poison': 'leaf_stone',
    'normal': 'moon_stone',
    'fairy': 'moon_stone',
    'flying': 'moon_stone',
    'rock': 'rock_stone',
    'ground': 'rock_stone',
    'steel': 'rock_stone',
    'psychic': 'psychic_stone',
    'ghost': 'darkness_stone',
    'dark': 'darkness_stone',
    'fighting': 'punch_stone',
}


def clamp_boost(val) -> int:
    try:
        return max(0, min(MAX_BOOST, int(val)))
    except (TypeError, ValueError):
        return 0


def stone_for_form(form: str) -> str:
    """Pedra Elemental principal usada para dar Boost nesta espécie."""
    entry = get_catalog().body(form)
    for t in entry.get('types', ('normal',)):
        if t in _PRIMARY_STONE:
            return _PRIMARY_STONE[t]
    return 'moon_stone'


def next_cost(form: str, current_boost: int) -> tuple[str, int, int]:
    """Retorna (stone_id, qtd_pedras, moedas) para subir de `current_boost` para +1."""
    b = clamp_boost(current_boost)
    stone_id = stone_for_form(form)
    stones_need = 1 + (b // 10)          # 1 (+1..+10), 2 (+11..+20), ..., 5 (+41..+50)
    coins_need = 250 * (b + 1)
    return stone_id, stones_need, coins_need


def hp_mult(boost: int) -> float:
    """+1,2% de vida máxima por ponto de Boost (+60% no +50)."""
    return 1.0 + 0.012 * clamp_boost(boost)


def stat_mult(boost: int) -> float:
    """+1,0% nos atributos por ponto de Boost (+50% no +50)."""
    return 1.0 + 0.010 * clamp_boost(boost)


def tempo_mult(boost: int) -> float:
    """Reduz recargas em 0,3% por Boost (até -15% no +50)."""
    return max(0.85, 1.0 - 0.003 * clamp_boost(boost))


def aura_tier(boost: int) -> tuple[int, str, tuple[int, int, int]]:
    """Retorna (nível_aura 0..4, hex, rgb) conforme o patamar do Boost."""
    b = clamp_boost(boost)
    if b <= 0:
        return 0, 'ffffff', (255, 255, 255)
    if b < 15:
        return 1, '7ee6ff', (126, 230, 255)     # ciano suave (+1..+14)
    if b < 30:
        return 2, '6ef5a4', (110, 245, 164)     # esmeralda (+15..+29)
    if b < 50:
        return 3, 'd58aff', (213, 138, 255)     # violeta radiante (+30..+49)
    return 4, 'ffe066', (255, 224, 102)         # dourado mestre (+50)


def apply_boost(progress, uid: str) -> tuple[bool, str]:
    """Aplica +1 de Boost no Pokémon `uid`, gastando Pedra Elemental e moedas."""
    inst = progress.instances.get(uid)
    if inst is None:
        return False, 'Pokémon não encontrado.'
    cur = clamp_boost(getattr(inst, 'boost', 0))
    if cur >= MAX_BOOST:
        return False, f'{progress.name(uid)} já está no Boost máximo (+{MAX_BOOST})!'
    form = progress.form_of(uid)
    stone_id, s_need, c_need = next_cost(form, cur)
    from vale.gameplay import ranch as ranch_mod
    if ranch_mod.has_generator(progress):
        c_need = max(1, round(c_need * ranch_mod.BOOST_DISCOUNT))
    s_name = evolution.STONES[stone_id]['name']
    if progress.stone_count(stone_id) < s_need:
        return False, f'Precisa de {s_need}× {s_name} (tem {progress.stone_count(stone_id)}).'
    if economy.coins(progress) < c_need:
        return False, f'Precisa de {c_need} moedas.'
    progress.stones[stone_id] = progress.stone_count(stone_id) - s_need
    if progress.stones[stone_id] <= 0:
        progress.stones.pop(stone_id, None)
    progress.pack[economy.COIN_IDX] -= c_need
    inst.boost = cur + 1
    progress.refresh()
    progress.save()
    return True, f'{progress.name(uid)} subiu para Boost +{inst.boost}!'


def draw_boost_aura(surface, pos_sc, height: float, boost: int, t: float):
    """Desenha aura progressiva de Boost ao redor dos pés do Pokémon no campo."""
    tier, _, rgb = aura_tier(boost)
    if tier <= 0:
        return
    import pygame as pg
    rx = round(34 + tier * 5 + 3 * sin(t * (3.2 + tier)))
    ry = max(10, round(rx * 0.34))
    ring_s = pg.Surface((rx * 2 + 8, ry * 2 + 8), pg.SRCALPHA)
    alpha = 46 + tier * 18
    pg.draw.ellipse(ring_s, (*rgb, alpha), (4, 4, rx * 2, ry * 2), 2 if tier < 3 else 3)
    if tier >= 3:
        pg.draw.ellipse(ring_s, (255, 250, 210, 95), (9, 7, max(4, rx * 2 - 10), max(4, ry * 2 - 6)), 1)
    surface.blit(ring_s, ring_s.get_rect(center=(round(pos_sc.x), round(pos_sc.y))))
    sparks = 2 + tier
    for i in range(sparks):
        ang = t * (2.0 + tier * 0.45) + i * (2 * pi / sparks)
        sx = round(pos_sc.x + cos(ang) * (rx * 0.85))
        sy = round(pos_sc.y - 6 - ((t * 28 + i * 17) % max(24, round(height * 0.72))))
        r = 2 if tier < 4 else 3
        pg.draw.circle(surface, (*rgb, 200), (sx, sy), r)
        if tier >= 3:
            pg.draw.circle(surface, (255, 255, 255), (sx, sy), 1)
