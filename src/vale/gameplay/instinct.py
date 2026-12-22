"""Golpes e temperamentos dos selvagens no combate tático.

O repertório vem de BOOKS, a mesma tabela do jogador. Cada encontro recebe um
temperamento pelo campo "temper" em data/maps.json.
"""
from dataclasses import dataclass, replace
from pygame import Vector2 as V
from vale.gameplay.combat import PSY
from vale.gameplay.skills import BOOKS, COLORS, CONTACT

WINDUP = .85        # aviso mínimo no chão antes de qualquer impacto
POWER = .8          # os selvagens usam os mesmos golpes com menos força
SELF_MOVES = ('Harden', 'Barrier', 'Soft-Boiled', 'Splash')
UNUSED = ('Transform', 'Teleport')
INFLICTS = {
    'Poison Powder': 'poison', 'Toxic Aura': 'poison', 'Thunder Wave': 'paralysis',
    'Sing': 'sleep', 'Sleep Powder': 'sleep', 'Hypnosis': 'sleep',
    'Psychokinesis Aura': 'confusion',
}
DELAYS = ('String Shot', 'Sand Attack')
HELPLESS = ('sleep', 'freeze', 'stun')
# O parceiro sofre versões curtas, seguidas de alguns segundos de imunidade.
PET_TIME = dict(sleep=2.0, freeze=1.8, stun=1.2, paralysis=4.0, confusion=4.0, burn=3.2, poison=3.2)
IMMUNE = 5.0


@dataclass(frozen=True)
class Temper:
    label: str
    notice: float       # distância em que toma a iniciativa (0 = só reage)
    warning: float      # tempo de alerta antes de atacar
    cadence: float      # intervalo entre golpes
    flee: float         # fração de vida em que tenta fugir
    radius: float       # limite do território


TEMPERS = {
    'arisco': Temper('Arisco', 0, .85, 3.8, .30, 210),
    'territorial': Temper('Territorial', 105, 1.7, 3.4, 0, 210),
    'agressivo': Temper('Agressivo', 150, .95, 2.7, 0, 260),
}


def territory(temper):
    from vale.gameplay.wildlife import Territory
    c = TEMPERS[temper]
    return Territory(notice=c.notice, warning=c.warning, radius=c.radius, reach=255,
                     flee_health=c.flee, cadence=c.cadence)


def color(move):
    return COLORS.get(move.element, 'ffe9ab')


def options(g, dist):
    """Golpes que a espécie conhece neste nível, alcança e já recarregou."""
    species, level, hp, top, *_ = g.target_info()
    found = []
    for skill in BOOKS[species]:
        name = skill.name
        if skill.level > level or name in UNUSED or g.ai.ready.get(name, 0) > g.t:
            continue
        if name not in SELF_MOVES and dist > skill.reach:
            continue
        if name in INFLICTS and (g.statuses.get('pet', g.t) or g.t < g.pet_immune):
            continue
        if name == 'Soft-Boiled' and hp * 2 > top:
            continue
        if skill.move.power < 0:
            continue
        found.append(skill)
    return found


def size_of(move):
    """Raio do aviso no chão."""
    return 92 if move.large else 66 if move in CONTACT else 74


def launch(g, dist):
    if g.duel and g.duel.special(g):
        return True
    found = options(g, dist)
    if not found:
        return False
    # Ataques têm preferência; os de efeito entram para variar a luta.
    skill = g.roll.choices(found, [3 if s.move.power else 1.4 for s in found])[0]
    move = skill.move
    g.ai.ready[move.name] = g.t + (skill.cooldown if move.power else max(14, skill.cooldown * 3))
    g.foe_move = move
    g.foe_delay = max(0., WINDUP - move.impact)
    g.foe_aim = g.pet.copy()
    g.foe_sound = True
    g.counter = True
    g.pulse = g.t
    g.next = g.t + g.ai.profile.cadence
    if move.name not in SELF_MOVES:
        from vale.gameplay.tactics import Telegraph
        g.telegraphs.append(Telegraph(g.pet.copy(), size_of(move), g.t, g.t + g.foe_impact, move.name, color(move)))
    if g.net:
        g.net.hunt.cast(g)
    return True


def brace(g):
    """Golpes que o selvagem usa em si mesmo."""
    head = g.foe - V(0, g.wild.rig.tag + 12)
    name = g.foe_move.name
    if name in ('Harden', 'Barrier'):
        g.ai.guard_until = g.t + 4
        g.popup(head, 'DEFESA!', 'd6e2ee', 17, 1.)
    elif name == 'Soft-Boiled':
        gain = g.mend(round(.2 * g.target_max_hp))
        g.popup(head, f'+{gain} HP', '78ffaa', 18)
    else:
        g.popup(head, 'NADA ACONTECEU', 'b9c7d4', 15, 1.)


def soften(g, amount, shot=False):
    if g.duel:
        amount = g.duel.endure(g, amount)
    if amount and g.t < g.ai.guard_until:
        amount = max(1, round(amount * .6))
    from vale.gameplay.tutorial import spare
    return spare(g, amount, shot)


def afflict(g, kind):
    from vale.gameplay.tactics import STATUS_META
    if g.life <= 0 or g.t < g.pet_immune or g.statuses.get('pet', g.t):
        return False
    effect = g.statuses.apply('pet', kind, g.t, PET_TIME[kind])
    g.pet_immune = effect.expires + IMMUNE
    if kind in HELPLESS:
        g.goal = None
    g.popup(g.pet - V(-26, g.companion.rig.tag + 34), STATUS_META[kind][0], effect.color, 16, 1.2)
    return True


def helpless(g):
    effect = g.statuses.get('pet', g.t) if g.tactical else None
    return effect if effect and effect.kind in HELPLESS else None


def land(g):
    """Aplica o golpe que alcançou o parceiro. Retorna o dano causado."""
    from vale.gameplay.tactics import compute_damage, effectiveness_label, move_category, move_status_chance
    move = g.foe_move
    head = g.pet - V(0, g.companion.rig.tag + 8)
    if not move.power:
        if move.name in INFLICTS:
            afflict(g, INFLICTS[move.name])
        elif move.name in DELAYS:
            for skill in g.book:
                key = g.progress.key, skill.move
                g.cooldowns[key] = max(g.cooldowns.get(key, 0), g.t + 1.6)
            g.auto_ready = max(g.auto_ready, g.t + 1.6)
            g.popup(head - V(0, 44), 'ATRASADO!', 'e8dcae', 16, 1.)
        return 0
    af, al, ast = g._tactical_stats(False)
    df, dl, dst = g._tactical_stats(True)
    power = move.power if move == PSY else round(move.power * POWER)
    rain = 0 if g.sheltered else g.weather.rain
    res = compute_damage(power, move.element, move_category(move), af, al, ast, df, dst,
                         weather_rain=rain, attacker_burned=g.statuses.has('foe', 'burn', g.t), rng=g.roll,
                         defender_level=dl, wild=True)
    damage = round(res.amount * .5) if g.t < g.guard_until else res.amount
    g.life = max(0, g.life - damage)
    if move.name == 'Absorb':
        g.mend(damage // 2)
    if damage:
        big = res.crit or res.effectiveness > 1
        g.popup(head + V(-78 if big else -66, 2), f'-{damage}', 'ff5e7c' if big else 'ff82c8', 30 if big else 22)
        if res.crit:
            g.popup(head - V(0, 66), 'CRÍTICO!', 'ff9a7a', 20, 1.05)
    label = effectiveness_label(res.effectiveness)
    if label:
        text, tint = label
        g.popup(head - V(0, 44), text, 'ff9a7a' if res.effectiveness > 1 else tint, 18 if res.effectiveness > 1 else 15, 1.05)
    chance = move_status_chance(move.name)
    if damage and chance and g.roll.random() < chance[1]:
        afflict(g, chance[0])
    return damage


def on_trail(g):
    """O caminho aberto é seguro: ali nenhum selvagem toma a iniciativa."""
    from vale.world import vale
    return vale.here(g.pos) and vale.world().material(g.pos) in (1, 2)


def provoke(g, spawns):
    """O selvagem mais próximo que percebe o jogador assume o encontro."""
    from vale.world.east import inside
    if (not g.tactical or g.active or g.pending or g.counter or g.attempt or not g.life or g.caught
            or g.duel or g.field.busy or g.herd.selected or g.t < g.calm_until or on_trail(g)):
        return
    near = []
    for sp in spawns.spawns:
        if sp is spawns.selected or not sp.alive or not sp.ai.profile.notice or g.sleeping(sp.actor):
            continue
        dist = min(sp.pos.distance_to(g.pos), sp.pos.distance_to(g.pet))
        if dist < sp.ai.profile.notice and inside(sp.pos) == inside(g.pos):
            if sp.remote:
                g.net.hunt.claim(sp)
                continue
            near.append((dist, sp))
    if near and g.ai.state not in ('Alerta', 'Retorno'):
        sp = min(near, key=lambda e: e[0])[1]
        spawns.focus(g, sp)
        from vale.world import moon, vale
        way = 'Afaste-se' if inside(g.pos) and vale.region(g.pos) != moon.NAME else 'Volte à trilha'
        g.msg(f'{sp.species.capitalize()} está em alerta!   •   {way} ou prepare-se')
