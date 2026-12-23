"""Golpes e temperamentos dos selvagens no combate tático.

O repertório vem de BOOKS, a mesma tabela do jogador. Cada encontro recebe um
temperamento pelo campo "temper" em data/maps.json.
"""
from contextlib import contextmanager
from dataclasses import dataclass, replace
from pygame import Vector2 as V
from vale.gameplay.combat import PSY
from vale.gameplay import career, rules
from vale.gameplay.rules import DELAYS, IMMUNE, INFLICTS, PET_TIME, WINDUP
from vale.gameplay.skills import BOOKS, COLORS, CONTACT

POWER = .6          # os selvagens usam os mesmos golpes com menos força
SELF_MOVES = ('Harden', 'Barrier', 'Soft-Boiled', 'Splash')
UNUSED = ('Transform', 'Teleport')
HELPLESS = ('sleep', 'freeze', 'stun')
CAST = ('foe_move', 'foe_delay', 'foe_aim', 'foe_sound', 'counter', 'pulse')     # um golpe do selvagem
COMBO = .3          # chance de emendar um segundo golpe
JAB_REACH = 235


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
    found, bare = [], g.exposed     # contra Kaio, só golpes de dano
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
        if skill.move.power < 0 or not skill.move.power and bare:
            continue
        found.append(skill)
    return found


def size_of(move):
    """Raio do aviso no chão."""
    return 92 if move.large else 66 if move in CONTACT else 74


@contextmanager
def lens(g, blow):
    """Põe nos campos de Game um golpe do selvagem lançado antes do atual."""
    kept = {name: getattr(g, name) for name in CAST}
    for name in CAST:
        setattr(g, name, blow[name])
    try:
        yield
        for name in CAST:
            blow[name] = getattr(g, name)
    finally:
        for name, value in kept.items():
            setattr(g, name, value)


def held(g):
    """O golpe atual do selvagem, se ainda está no ar."""
    return {name: getattr(g, name) for name in CAST} if g.t - g.pulse < g.foe_duration else None


def echoes(g):
    """Resolve os golpes anteriores do selvagem que ainda não chegaram."""
    safe = not g.exposed
    for blow in list(g.foe_blows):
        with lens(g, blow):
            if g.foe_sound and g.t - g.pulse >= g.foe_delay:
                g.foe_sound = False
                if g.counter:
                    g.audio(g.foe_move.sound)
            if g.counter and g.hp and g.standing and g.t - g.pulse >= g.foe_impact:
                g.foe_strike()
        if not g.active or not g.hp:
            g.foe_blows = []
            return
        if safe and g.exposed:      # o último parceiro caiu: o golpe em preparo perdeu o aviso e não vale contra o treinador
            g.counter, g.foe_blows = False, []
            g.telegraphs.clear()
            return
    g.foe_blows = [b for b in g.foe_blows if g.t - b['pulse'] < b['foe_delay'] + b['foe_move'].duration]


def mark_of(g):
    """O aviso no chão do golpe que está chegando."""
    left = [q for q in g.telegraphs if not q.resolved]
    exact = [q for q in left if abs(q.impact - g.pulse - g.foe_impact) < .05]
    if exact or g.foe_blows or g.foe_move.name in SELF_MOVES:
        return exact[-1] if exact else None
    return g.telegraphs[-1] if g.telegraphs else None


def jab(g, dist):
    """Ataque básico: rápido, fraco e sem aviso, entre um golpe e outro."""
    if (not g.active or not g.standing or g.duel and (g.duel.live or getattr(g.duel, 'lane', None) or g.t < g.duel.exposed) or g.t < g.foe_jab
            or g.counter or g.t - g.pulse < g.foe_impact + .15 or dist > JAB_REACH):
        return
    from vale.gameplay import mob
    crowd = len(mob.fighting(g)) + (not g.lensed)
    if not g.foe_jab:               # acabou de entrar na luta
        g.foe_jab = g.t + .5 + .6 * g.roll.random()
        return
    g.foe_jab = g.t + rules.JAB * g.foe_tempo * (.9 + .25 * g.roll.random()) * (1 + .9 * max(0, crowd - 1))
    from vale.catalog import get_catalog
    from vale.gameplay.tactics import AutoShot
    kind = get_catalog().species[g.target_info()[0]]['types'][0]
    actor = g.hero if g.exposed else g.companion
    g.foe_shots.append(AutoShot(g.foe - V(0, g.wild.rig.tag * .5), g.prey - V(0, actor.rig.tag * .5), g.t, .26,
                                COLORS.get(kind, 'ffe6a0'), 0, None, mark=g.spawns.selected, element=kind))


def prick(g, shot):
    """O ataque básico do selvagem alcança o parceiro ou Kaio."""
    from vale.gameplay import peril
    from vale.gameplay.tactics import compute_damage
    if not g.standing or g.t < g.dodge_invuln:
        return
    g.sparks.append((V(shot.dst), shot.color, g.t))
    if g.exposed:
        peril.nick(g)
        return
    af, al, ast = g._tactical_stats(False)
    df, dl, dst = g._tactical_stats(True)
    from vale.gameplay import gear
    res = compute_damage(rules.JAB_POWER, shot.element, 'special' if shot.element == 'water' else 'physical', af, al, ast, df, dst,
                         weather_rain=0 if g.sheltered else g.weather.rain, rng=g.roll, defender_level=dl, wild=True, force_crit=False, foe_held=gear.both(g.progress.instance()),
                         defender_hp_ratio=g.life / max(1, g.progress.max_hp),
                         boost=career.guard(g.progress.journal, shot.element))
    damage = round(res.amount * .5) if g.t < g.guard_until else res.amount
    g.life = max(0, g.life - damage)
    if damage:
        g.popup(g.pet - V(38, g.companion.rig.tag - 14), f'-{damage}', 'ffb0d4', 15, .6)
    if g.life == 0:
        peril.begin(g)


def shots(g):
    """Ataques básicos dos selvagens a caminho."""
    from vale.gameplay import mob
    if not g.standing:
        g.foe_shots = []
    for shot in [q for q in g.foe_shots if g.t - q.born >= q.duration]:
        if shot not in g.foe_shots:
            continue
        g.foe_shots.remove(shot)
        sp = shot.mark
        if sp is g.spawns.selected:
            if g.active and g.hp:
                prick(g, shot)
        elif sp is not None and sp.alive and sp.engaged:
            with mob.lens(g, sp):
                prick(g, shot)


def launch(g, dist):
    last = held(g)
    if last and last['foe_move'] in CONTACT and g.t - g.pulse < g.foe_impact + .15:
        return False                # a investida termina antes do próximo golpe
    if g.duel and g.duel.special(g):
        g.foe_blows += [last] if last else []
        return True
    found = options(g, dist)
    if not found:
        return False
    # Ataques têm preferência; os de efeito entram para variar a luta.
    skill = g.roll.choices(found, [3 if s.move.power else 1.4 for s in found])[0]
    move = skill.move
    g.foe_blows += [last] if last else []
    g.ai.ready[move.name] = g.t + (skill.cooldown if move.power else max(14, skill.cooldown * 1.3)) * g.foe_tempo
    g.foe_move = move
    g.foe_delay = max(0., WINDUP - move.impact)
    g.foe_aim = g.prey.copy()
    g.foe_sound = True
    g.counter = True
    g.pulse = g.t
    g.next = g.t + g.ai.profile.cadence
    if len(found) > 1 and not last and not g.exposed and move not in CONTACT and g.roll.random() < COMBO:
        g.next = g.t + .5           # emenda outro golpe
    if move.name not in SELF_MOVES:
        from vale.gameplay.tactics import Telegraph
        g.telegraphs.append(Telegraph(g.prey.copy(), size_of(move), g.t, g.t + g.foe_impact, move.name, color(move)))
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
    from vale.gameplay import abilities, gear, mob
    cat = move_category(move)
    res = compute_damage(power, move.element, cat, af, al, ast, df, dst,
                         weather_rain=rain, attacker_burned=g.statuses.has('foe', 'burn', g.t), rng=g.roll,
                         defender_level=dl, wild=True, foe_held=gear.both(g.progress.instance()),
                         defender_hp_ratio=g.life / max(1, g.progress.max_hp),
                         boost=career.guard(g.progress.journal, move.element))
    damage = max(1, round(res.amount * mob.share(g) * (.5 if g.t < g.guard_until else 1))) if res.amount else 0
    g.life = max(0, g.life - damage)
    if damage:
        g.pet_struck = g.t
    if move.name == 'Absorb':
        g.mend(damage // 2)
    if damage:
        big = res.crit or res.effectiveness > 1
        g.popup(head + V(-44 if big else -38, 16), f'-{damage}', 'ff5e7c' if big else 'ff82c8', 30 if big else 22)
        if res.crit:
            g.popup(head - V(0, 66), 'CRÍTICO!', 'ff9a7a', 20, 1.05)
    label = effectiveness_label(res.effectiveness)
    if label:
        text, tint = label
        g.popup(head - V(0, 44), text, 'ff9a7a' if res.effectiveness > 1 else tint, 18 if res.effectiveness > 1 else 15, 1.05)
    chance = move_status_chance(move.name)
    if damage and chance and g.roll.random() < chance[1]:
        if not (chance[0] == 'stun' and abilities.ability_of(df).key == 'inner_focus'):
            afflict(g, chance[0])
    # Contact retaliation Abilities (Static, Flame Body, Poison Point)
    if damage and cat == 'physical' and g.hp > 0:
        ret = abilities.contact_retaliation(df)
        if ret and g.roll.random() < ret[1]:
            eff = g.inflict(ret[0])
            from vale.gameplay.tactics import STATUS_META
            g.popup(g.foe + V(0, -g.wild.rig.tag - 22), f'{abilities.ability_of(df).name}! {STATUS_META[eff.kind][0]}', eff.color, 15, 1.15)
    return damage


def on_trail(g):
    """O caminho aberto é seguro: ali nenhum selvagem toma a iniciativa."""
    from vale.world import vale
    return vale.here(g.pos) and vale.world().material(g.pos) in (1, 2)


def provoke(g, spawns):
    """O selvagem mais próximo que percebe o jogador assume o encontro."""
    from vale.world.east import inside
    if (not g.tactical or g.active or g.pending or g.counter or g.attempt or not g.standing or g.caught
            or g.duel or g.field.busy or g.herd.selected or g.t < g.calm_until or on_trail(g)):
        return
    near = []
    for sp in spawns.spawns:
        if sp is spawns.selected or not sp.alive or not sp.ai.profile.notice or sp.pos.distance_squared_to(g.pos) > 810000 or g.sleeping(sp.actor):
            continue
        dist = min(sp.pos.distance_to(pt) for pt in g.bait)
        if dist < sp.ai.profile.notice and inside(sp.pos) == inside(g.pos):
            if sp.remote:
                g.net.hunt.claim(sp)
                continue
            near.append((dist, sp))
    if near and g.ai.state not in ('Alerta', 'Retorno'):
        sp = min(near, key=lambda e: e[0])[1]
        spawns.focus(g, sp)
        inner = inside(g.pos)
        way = 'Afaste-se' if inner and not getattr(inner, 'key', '') else 'Volte à trilha'
        g.msg(f'{sp.species.capitalize()} está em alerta!   •   {way} ou prepare-se')
