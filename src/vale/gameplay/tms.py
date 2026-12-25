"""Catálogo de TMs (Technical Machines) / Move Tutor estilo PokeXGames.

Permite personalizar até 2 slots de golpe de qualquer Pokémon usando TMs compradas no Poké Mart.
O módulo principal não depende de pygame para funcionar igualmente no jogo e no servidor.
"""
from dataclasses import dataclass
from vale.catalog import get_catalog
from vale.gameplay import economy

MAX_CUSTOM_SLOTS = 2


@dataclass(frozen=True)
class TM:
    id: str
    code: str
    move_id: str
    name: str
    element: str
    price: int
    reach: int
    cooldown: float
    types: frozenset[str]   # frozenset({'any'}) ou tipos compatíveis
    desc: str


TM_LIST: tuple[TM, ...] = (
    TM('tm_flamethrower', 'TM35', 'flamethrower', 'Lança-Chamas', 'fire', 900, 270, 5.5,
       frozenset({'fire', 'dragon', 'normal'}), 'Feixe de fogo intenso (15% Queimadura).'),
    TM('tm_ice_beam', 'TM13', 'ice_beam', 'Raio de Gelo', 'ice', 900, 275, 6.0,
       frozenset({'water', 'ice', 'psychic', 'normal'}), 'Raio glacial (20% Congelar).'),
    TM('tm_thunderbolt', 'TM24', 'thunderbolt', 'Choque do Trovão', 'electric', 900, 270, 5.5,
       frozenset({'electric', 'psychic', 'steel', 'normal'}), 'Descarga rápida (15% Paralisar).'),
    TM('tm_surf', 'TM03', 'surf', 'Surf', 'water', 750, 260, 6.5,
       frozenset({'water', 'ice', 'ground', 'normal'}), 'Onda em área que atinge vários alvos.'),
    TM('tm_solar_beam', 'TM22', 'solar_beam', 'Raio Solar', 'grass', 1100, 290, 9.0,
       frozenset({'grass', 'fire', 'bug', 'fairy'}), 'Rajada solar de altíssimo poder.'),
    TM('tm_psychic', 'TM29', 'psychic', 'Psíquico', 'psychic', 950, 280, 6.5,
       frozenset({'psychic', 'ghost', 'fairy', 'poison'}), 'Onda mental de alto dano.'),
    TM('tm_earthquake', 'TM26', 'earthquake', 'Terremoto', 'ground', 1100, 250, 8.0,
       frozenset({'ground', 'rock', 'fighting', 'dragon', 'fire'}), 'Abalo sísmico devastador.'),
    TM('tm_sludge_bomb', 'TM36', 'sludge_bomb', 'Bomba de Lodo', 'poison', 850, 260, 5.5,
       frozenset({'poison', 'grass', 'bug', 'ghost'}), 'Lodo tóxico (30% Veneno).'),
    TM('tm_shadow_ball', 'TM30', 'shadow_ball', 'Bola Sombria', 'ghost', 900, 265, 5.5,
       frozenset({'ghost', 'psychic', 'dark', 'normal'}), 'Esfera espectral veloz.'),
    TM('tm_rock_slide', 'TM48', 'rock_slide', 'Avalanche de Pedras', 'rock', 800, 255, 6.0,
       frozenset({'rock', 'ground', 'fighting', 'fire'}), 'Chuva de rochas contra o alvo.'),
    TM('tm_body_slam', 'TM08', 'body_slam', 'Pancada Corporal', 'normal', 700, 210, 5.0,
       frozenset({'any'}), 'Investida pesada (25% Paralisar) • Universal.'),
    TM('tm_hyper_beam', 'TM15', 'hyper_beam', 'Hiper Raio', 'normal', 1400, 300, 12.0,
       frozenset({'any'}), 'Feixe supremo devastador • Universal.'),
)

TMS: dict[str, TM] = {t.id: t for t in TM_LIST}
TM_BY_MOVE: dict[str, TM] = {t.move_id: t for t in TM_LIST}


def compatible(tm_id: str, form: str) -> bool:
    """Retorna True se a espécie `form` pode aprender esta TM."""
    tm = TMS.get(tm_id)
    if tm is None:
        return False
    if 'any' in tm.types:
        return True
    sp_types = set(get_catalog().body(form).get('types', ('normal',)))
    return bool(sp_types & tm.types)


def buy_tm(progress, tm_id: str, qty: int = 1) -> tuple[bool, str]:
    tm = TMS.get(tm_id)
    if tm is None or qty <= 0:
        return False, 'TM indisponível.'
    total = tm.price * int(qty)
    if economy.coins(progress) < total:
        return False, f'Precisa de {total} moedas.'
    progress.pack[economy.COIN_IDX] -= total
    progress.tms[tm_id] = progress.tm_count(tm_id) + int(qty)
    progress.save()
    return True, f'Comprou {qty}× {tm.code} {tm.name} (-{total} moedas)'


def teach(progress, uid: str, slot_idx: int, tm_id: str) -> tuple[bool, str]:
    """Ensina `tm_id` no slot `slot_idx` (0..9) do Pokémon `uid`, consumindo 1 disco TM."""
    inst = progress.instances.get(uid)
    tm = TMS.get(tm_id)
    if inst is None or tm is None:
        return False, 'TM inválida.'
    if progress.tm_count(tm_id) <= 0:
        return False, f'Você não possui {tm.code} {tm.name}.'
    form = progress.form_of(uid)
    if not compatible(tm_id, form):
        return False, f'{progress.name(uid)} não pode aprender {tm.code} {tm.name}.'
    learnset = get_catalog().species[form]['learnset']
    max_slot = min(10, len(learnset))
    if not (0 <= slot_idx < max_slot):
        return False, 'Slot de golpe inválido.'
    skey = str(slot_idx)
    if inst.tms.get(skey) == tm.move_id:
        return False, f'{progress.name(uid)} já usa {tm.name} nesse slot.'
    if skey not in inst.tms and len(inst.tms) >= MAX_CUSTOM_SLOTS:
        return False, f'Limite de {MAX_CUSTOM_SLOTS} TMs por Pokémon (substitua ou restaure um slot).'
    progress.tms[tm_id] = progress.tm_count(tm_id) - 1
    if progress.tms[tm_id] <= 0:
        progress.tms.pop(tm_id, None)
    inst.tms[skey] = tm.move_id
    progress.refresh()
    progress.save()
    return True, f'{progress.name(uid)} aprendeu {tm.name} no slot {slot_idx + 1}!'


def restore_slot(progress, uid: str, slot_idx: int) -> tuple[bool, str]:
    """Restaura o golpe original da espécie no slot `slot_idx`."""
    inst = progress.instances.get(uid)
    skey = str(slot_idx)
    if inst is None or skey not in inst.tms:
        return False, 'Este slot já usa o golpe original.'
    inst.tms.pop(skey, None)
    progress.refresh()
    progress.save()
    return True, f'Slot {slot_idx + 1} restaurado para o golpe original.'


def effective_book(inst, form: str):
    """Retorna a tupla de `Skill` de `form` com eventuais TMs ensinadas em `inst.tms`."""
    from vale.gameplay.combat import MOVES_BY_ID
    from vale.gameplay.skills import BOOKS, Skill
    base = BOOKS[form]
    if inst is None or (not getattr(inst, 'tms', None) and not getattr(inst, 'variant', None)):
        return base
    out = list(base)
    for skey, move_id in (getattr(inst, 'tms', None) or {}).items():
        try:
            idx = int(skey)
        except (TypeError, ValueError):
            continue
        tm = TM_BY_MOVE.get(move_id)
        mv = MOVES_BY_ID.get(move_id)
        if tm and mv and 0 <= idx < len(out):
            # Golpe ensinado por TM já fica liberado no nível 1
            out[idx] = Skill(mv, 1, tm.reach, tm.cooldown)
    variant = getattr(inst, 'variant', None)
    if variant:
        from vale.gameplay import anomalies
        sig = anomalies.signature_skill(variant)
        if sig is not None and all(s.name != sig.name for s in out):
            if len(out) < 10:
                out.append(sig)
            else:
                out[-1] = sig
    return tuple(out)


def tm_icon(element: str, size: int = 30):
    """Desenha ícone de disco TM colorido pelo elemento."""
    import pygame as pg
    from vale.catalog import type_bar_colors
    col = pg.Color('#' + type_bar_colors().get(element, '88c8ff'))
    s = pg.Surface((32, 32), pg.SRCALPHA)
    pg.draw.circle(s, pg.Color('#1a2230'), (16, 16), 14)
    pg.draw.circle(s, col, (16, 16), 12)
    pg.draw.circle(s, pg.Color('#ffffff'), (16, 16), 12, 1)
    pg.draw.arc(s, pg.Color('#ffffff'), (6, 6, 20, 20), 0.4, 1.5, 2)
    pg.draw.circle(s, pg.Color('#1a2230'), (16, 16), 5)
    pg.draw.circle(s, pg.Color('#e6f2ff'), (16, 16), 3)
    return pg.transform.smoothscale(s, (size, size)) if size != 32 else s
