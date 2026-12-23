"""Economy, usable items (Poção, Éter, Fruta), Poké Mart catalog and ground loot drops."""
from dataclasses import dataclass, field
from math import sin
from random import Random
import pygame as p
from pygame import Vector2 as V
from vale.catalog import get_catalog
from vale.gameplay import career, evolution, gear

POKEBALL_IDX = 0
POTION_IDX = 1
ETHER_IDX = 2
BERRY_IDX = 3
COIN_IDX = 4
GREATBALL_IDX = 5
ULTRABALL_IDX = 6
SAFARIBALL_IDX = 7

# Items sold at the Poké Mart: (item_idx, price_coins, short_desc)
SHOP_BUY = (
    (POKEBALL_IDX, 100, 'Captura padrão (1,0×)'),
    (GREATBALL_IDX, 300, 'Captura melhorada (1,5×)'),
    (ULTRABALL_IDX, 700, 'Alta precisão (2,0×)'),
    (SAFARIBALL_IDX, 400, 'Bola camuflada (1,5×)'),
    (POTION_IDX, 150, 'Cura +60 HP (ou 35%)'),
    (ETHER_IDX, 200, 'Zera todas as recargas'),
    (BERRY_IDX, 60, '+20% captura e cura leve'),
)

# Sell-back values (coins) for items & rare elemental stones
SELL_ITEMS = (
    (POKEBALL_IDX, 50),
    (GREATBALL_IDX, 150),
    (ULTRABALL_IDX, 350),
    (SAFARIBALL_IDX, 200),
    (POTION_IDX, 75),
    (ETHER_IDX, 100),
    (BERRY_IDX, 30),
)
STONE_SELL_PRICE = 1500

# Itens que o Pokémon carrega. Compra pelo preço da tabela, vende pela metade.
SHOP_GEAR = tuple((i, get_catalog().items[i]['price'], get_catalog().items[i]['description']) for k, i in gear.slots().items() if not gear.of(k, 'mega', None))
SELL_ITEMS += tuple((i, price // 2) for i, price, _ in SHOP_GEAR)

USABLE_HINTS = {
    POTION_IDX: 'Usar: +HP',
    ETHER_IDX: 'Usar: zera CD',
    BERRY_IDX: 'Usar: +20% cap.',
}


@dataclass
class LootDrop:
    pos: V
    born: float
    coins: int = 0
    items: list[tuple[int, int]] = field(default_factory=list)
    ttl: float = 45.0
    collected: bool = False


def coins(progress) -> int:
    return max(0, int(progress.pack[COIN_IDX]))


def add_coins(progress, amount: int):
    progress.pack[COIN_IDX] = max(0, int(progress.pack[COIN_IDX]) + int(amount))
    progress.save()


def buy_item(progress, item_idx: int, qty: int = 1) -> tuple[bool, str]:
    entry = next((row for row in SHOP_BUY + SHOP_GEAR if row[0] == item_idx), None)
    if entry is None or qty <= 0:
        return False, 'Item indisponível.'
    _, price, _ = entry
    total = price * int(qty)
    if coins(progress) < total:
        return False, f'Precisa de {total} moedas.'
    progress.pack[COIN_IDX] -= total
    progress.pack[item_idx] += int(qty)
    progress.save()
    name = get_catalog().item_names[item_idx]
    return True, f'Comprou {qty}× {name} (-{total} moedas)'


def sell_item(progress, item_idx: int, qty: int = 1) -> tuple[bool, str]:
    price = dict(SELL_ITEMS).get(item_idx)
    if price is None or qty <= 0:
        return False, 'Não pode vender este item.'
    if progress.pack[item_idx] < qty:
        return False, 'Quantidade insuficiente.'
    earned = price * int(qty)
    progress.pack[item_idx] -= int(qty)
    progress.pack[COIN_IDX] += earned
    progress.save()
    name = get_catalog().item_names[item_idx]
    return True, f'Vendeu {qty}× {name} (+{earned} moedas)'


def sell_stone(progress, stone_id: str, qty: int = 1) -> tuple[bool, str]:
    if stone_id not in evolution.STONES or qty <= 0:
        return False, 'Pedra inválida.'
    if progress.stone_count(stone_id) < qty:
        return False, 'Sem pedras suficientes.'
    earned = STONE_SELL_PRICE * int(qty)
    progress.stones[stone_id] = progress.stone_count(stone_id) - int(qty)
    if progress.stones[stone_id] <= 0:
        progress.stones.pop(stone_id, None)
    progress.pack[COIN_IDX] += earned
    progress.save()
    name = evolution.STONES[stone_id]['name']
    return True, f'Vendeu {qty}× {name} (+{earned} moedas)'


def use_item(g, item_idx: int) -> tuple[bool, str]:
    """Use Poção, Éter or Fruta on the active partner."""
    pr = g.progress
    if item_idx not in USABLE_HINTS:
        return False, ''
    if pr.pack[item_idx] <= 0:
        name = get_catalog().item_names[item_idx]
        return False, f'Sem {name}.'
    if item_idx == POTION_IDX:
        if g.life <= 0:
            return False, 'Cure no Centro Pokémon primeiro.'
        if g.life >= pr.max_hp:
            return False, 'Vida já está cheia.'
        heal = round(max(60, pr.max_hp * 0.35) * career.skill(pr.journal, 'medico'))
        gained = min(heal, pr.max_hp - g.life)
        g.life += gained
        pr.pack[POTION_IDX] -= 1
        career.learn(g, 'medico', 2)
        pr.save()
        g.audio('heal')
        if hasattr(g, 'statuses'):
            g.statuses.apply('pet', 'heal_buff', g.t, 1.4)
        g.popup(g.pet + V(0, -76), f'+{gained} HP', '76f59e', 20, 1.1)
        return True, f'Poção: +{gained} HP'
    if item_idx == ETHER_IDX:
        key = pr.key
        had_cd = (
            any(v > g.t for (k, _), v in g.cooldowns.items() if k == key)
            or g.support_ready > g.t
            or g.dodge_ready > g.t
        )
        if not had_cd:
            return False, 'Nenhuma recarga ativa.'
        for k_pair in list(g.cooldowns):
            if k_pair[0] == key:
                g.cooldowns[k_pair] = 0.0
        g.support_ready = 0.0
        g.dodge_ready = 0.0
        pr.pack[ETHER_IDX] -= 1
        pr.save()
        g.audio('clinic2')
        g.popup(g.pet + V(0, -76), 'Recargas 0s!', '68cbff', 19, 1.1)
        return True, 'Éter: recargas zeradas!'
    if item_idx == BERRY_IDX:
        if g.berry_buff and g.life >= pr.max_hp:
            return False, 'Fruta já está ativa!'
        g.berry_buff = True
        healed = 0
        if 0 < g.life < pr.max_hp:
            healed = min(25, pr.max_hp - g.life)
            g.life += healed
        if hasattr(g, 'statuses'):
            for bad in ('burn', 'poison', 'paralysis', 'confusion'):
                if g.statuses.has('pet', bad, g.t):
                    g.statuses.clear('pet')
                    break
        pr.pack[BERRY_IDX] -= 1
        career.learn(g, 'medico')
        pr.save()
        g.audio('clinic1')
        label = f'+{healed} HP • +20% Cap.' if healed else '+20% Captura!'
        g.popup(g.pet + V(0, -76), label, 'ff96a8', 18, 1.2)
        return True, f'Fruta usada! ({label})'
    return False, ''


SHINY_COINS = 10        # saque de um Shiny derrotado


def roll_loot(pos: V, level: int, now: float, shiny: bool = False, rng: Random | None = None) -> LootDrop:
    """Create a PXG-style ground loot pouch dropped on wild defeat."""
    r = rng or Random()
    lv = max(1, int(level))
    coin_amt = r.randint(8 + lv * 2, 16 + lv * 3)
    if shiny:
        coin_amt *= SHINY_COINS
    items: list[tuple[int, int]] = []
    if r.random() < 0.35:
        items.append((BERRY_IDX, 1))
    if r.random() < 0.18:
        items.append((POTION_IDX, 1))
    if r.random() < 0.12:
        items.append((POKEBALL_IDX, 1))
    return LootDrop(pos=V(pos), born=now, coins=coin_amt, items=items)


def collect_loot(g, drop: LootDrop) -> str:
    if drop.collected:
        return ''
    drop.collected = True
    parts = []
    if drop.coins:
        found = round(drop.coins * gear.of(gear.both(g.progress.instance()), 'coins') * career.skill(g.progress.journal, 'coletor'))
        g.progress.pack[COIN_IDX] += found
        parts.append(f'+{found} moedas')
    names = get_catalog().item_names
    for idx, qty in drop.items:
        g.progress.pack[idx] += qty
        parts.append(f'+{qty} {names[idx]}')
    career.learn(g, 'coletor')
    g.progress.save()
    msg = ' • '.join(parts)
    if msg:
        g.audio('tick')
        g.popup(drop.pos + V(0, -34), msg, 'ffd95e', 16, 1.25)
        g.msg('Loot: ' + msg)
    return msg


def draw_loot(surface, drop: LootDrop, cam: V, t: float):
    """Draw a bobbing golden loot pouch with warm glint on the ground."""
    pt = drop.pos - cam + V(30, 12)         # ao lado do corpo, sem cobrir
    if not surface.get_rect().inflate(48, 48).collidepoint(pt):
        return
    bob = round(2.5 * sin((t - drop.born) * 4.5))
    x, y = round(pt.x), round(pt.y)
    # Soft ground shadow
    sh = p.Surface((32, 13), p.SRCALPHA)
    p.draw.ellipse(sh, (10, 12, 8, 110), sh.get_rect())
    surface.blit(sh, sh.get_rect(center=(x, y)))
    # Subtle golden sparkle ring
    glow_r = 18 + round(3 * sin(t * 5.0))
    gl = p.Surface((glow_r * 2 + 2, glow_r * 2 + 2), p.SRCALPHA)
    p.draw.circle(gl, (255, 220, 96, 84), (glow_r + 1, glow_r + 1), glow_r)
    p.draw.circle(gl, (255, 244, 178, 120), (glow_r + 1, glow_r + 1), max(6, glow_r - 5), 1)
    surface.blit(gl, gl.get_rect(center=(x, y - 11 + bob)))
    # Leather coin pouch with gold tie & crisp outline
    p.draw.ellipse(surface, p.Color('#2b160a'), (x - 11, y - 18 + bob, 22, 18))
    p.draw.ellipse(surface, p.Color('#c8823c'), (x - 9, y - 16 + bob, 18, 14))
    p.draw.rect(surface, p.Color('#ffe066'), (x - 6, y - 17 + bob, 12, 3), border_radius=1)
    p.draw.polygon(surface, p.Color('#c8823c'), [(x - 5, y - 17 + bob), (x + 5, y - 17 + bob), (x + 3, y - 23 + bob), (x - 3, y - 23 + bob)])
    p.draw.polygon(surface, p.Color('#2b160a'), [(x - 5, y - 17 + bob), (x + 5, y - 17 + bob), (x + 3, y - 23 + bob), (x - 3, y - 23 + bob)], 1)
    p.draw.rect(surface, p.Color('#fff9c4'), (x - 3, y - 12 + bob, 4, 3))
    # Tiny twinkling glint above pouch
    sy = y - 27 + bob + round(2 * sin(t * 7.0))
    p.draw.line(surface, p.Color('#fff8c4'), (x + 6, sy - 3), (x + 6, sy + 3), 1)
    p.draw.line(surface, p.Color('#fff8c4'), (x + 3, sy), (x + 9, sy), 1)
