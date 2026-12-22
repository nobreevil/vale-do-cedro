"""Combate contra vários selvagens ao mesmo tempo.

O alvo travado continua nos campos de Game. Cada selvagem que entra na luta guarda
o próprio estado em WildSpawn.fight, e `lens` põe esse estado nos campos de Game
por um instante. Assim a inteligência, os golpes, o dano e o desenho são os mesmos
para o alvo e para o resto do grupo.
"""
from contextlib import contextmanager
from dataclasses import replace
from pygame import Vector2 as V
from vale.gameplay.combat import PSY, WAVE, inside_wave
from vale.gameplay.instinct import HELPLESS, INFLICTS
from vale.gameplay.skills import CONTACT, COLORS, SPIN

ACTOR = dict(wild='actor', foe='pos', hp='hp', ai='ai', route='route', waypoint='waypoint', wait='wait')
FIGHT = dict(next=0., counter=False, pulse=-10, foe_move=PSY, foe_delay=0., foe_aim=None, foe_sound=False, foe_jab=0.)
LISTS = ('telegraphs', 'foe_blows')
OUTER = ('active', 'pending', 'hit', 'impact_position', 'caught')
WARNINGS = 2        # avisos no chão ao mesmo tempo, somando todos
GAP = .55           # intervalo entre dois golpes do grupo
SPACE = 62          # distância entre os corpos
RATIO = .62         # achatamento da área no chão


def fresh():
    return dict(FIGHT, telegraphs=[], foe_blows=[])


def load(g, sp):
    for name, value in (sp.fight or fresh()).items():
        setattr(g, name, value)


def store(g, sp):
    sp.fight = {name: getattr(g, name) for name in (*FIGHT, *LISTS)}


def move_status(g, old, new):
    active = g.statuses._active
    active.pop(new, None)
    if old in active:
        active[new] = active.pop(old)


@contextmanager
def lens(g, sp):
    """Faz de `sp` o alvo durante o bloco e devolve o alvo de antes no fim."""
    names = (*ACTOR, *FIGHT, *LISTS, *OUTER)
    kept = {name: getattr(g, name) for name in names}
    chosen, inner = g.spawns.selected, g.lensed
    status = g.statuses._active.pop('foe', None)
    move_status(g, sp, 'foe')
    for name, own in ACTOR.items():
        setattr(g, name, getattr(sp, own))
    load(g, sp)
    g.spawns.selected, g.lensed = sp, True
    g.active, g.pending, g.hit, g.impact_position, g.caught = sp.engaged, 0, -10, None, False
    try:
        yield
        if sp.alive:
            for name, own in ACTOR.items():
                setattr(sp, own, getattr(g, name))
            store(g, sp)
            sp.engaged = g.active
            move_status(g, 'foe', sp)
    finally:
        g.statuses._active.pop('foe', None)
        if status:
            g.statuses._active['foe'] = status
        for name, value in kept.items():
            setattr(g, name, value)
        g.spawns.selected, g.lensed = chosen, inner


def fighting(g):
    """Selvagens na luta além do alvo principal."""
    return [sp for sp in g.spawns.spawns if sp.alive and sp.engaged and sp is not g.spawns.selected]


def warnings(g):
    """Todos os avisos de golpe ainda não resolvidos, do mais próximo de acertar ao último."""
    found = list(g.telegraphs)
    for sp in g.spawns.spawns:
        if sp.alive and sp.fight and sp is not g.spawns.selected:
            found += sp.fight['telegraphs']
    return sorted((tg for tg in found if not tg.resolved), key=lambda tg: tg.impact)


def enter(g, sp):
    """O selvagem passa a lutar, com um tempo para o jogador perceber."""
    if sp.engaged:
        return
    sp.engaged = True
    sp.fight = fresh()
    sp.fight['next'] = g.t + 1.1 + .7 * g.roll.random()
    sp.ai.state = 'Perseguição'


def scatter(g):
    """Fim do encontro: todos voltam ao próprio território."""
    for sp in g.spawns.spawns:
        if sp.engaged:
            sp.engaged = False
            sp.fight = None
            sp.ai.state = 'Retorno'
            g.statuses.clear(sp)


def follow(g):
    """Sem alvo em luta, o mais próximo do grupo assume."""
    if not g.standing or g.attempt or g.lensed:
        return False
    left = fighting(g)
    if not left:
        return False
    g.spawns.focus(g, min(left, key=lambda sp: sp.pos.distance_to(g.prey)))
    g.active = g.target_locked = True
    return True


def blocked(g, sp):
    """Distância atual até o parceiro ou Kaio se há um corpo logo à frente, senão 0."""
    if not sp.engaged:
        return 0
    target = min(g.bait, key=sp.pos.distance_to)
    dist = sp.pos.distance_to(target)
    bodies = [other.pos for other in fighting(g) if other is not sp] + ([g.foe] if g.active and g.hp else [])
    front = any(q.distance_to(sp.pos) < SPACE + 8 and q.distance_to(target) < dist - 6 for q in bodies)
    return dist if front and dist < 235 else 0


def drive(g, sp, dt, allowed):
    """Um passo do selvagem em luta, em alerta ou de volta para casa. False = ronda comum."""
    if not g.tactical or g.herd.selected or g.duel and not getattr(sp, 'trainer', None):
        return False
    if not sp.engaged and sp.ai.state not in ('Retorno', 'Alerta'):
        near = min(sp.pos.distance_to(pt) for pt in g.bait)
        from vale.world.east import inside
        if not (g.active and g.standing and sp.ai.profile.notice and near < sp.ai.profile.notice
                and g.t >= g.calm_until and inside(sp.pos) == inside(g.pos)):
            return False
    if g.attempt:
        # A Pokébola pausa a luta: os prazos andam junto com o relógio.
        if sp.fight:
            sp.fight['pulse'] += dt
            sp.fight['next'] += dt
            for tg in sp.fight['telegraphs']:
                tg.start += dt
                tg.impact += dt
        sp.actor.walking = False
        return True
    from vale.gameplay import instinct
    ahead = [tg for tg in warnings(g) if tg.impact > g.t]
    wall = blocked(g, sp)
    with lens(g, sp):
        effect = g.statuses.get('foe', g.t)
        if effect and effect.kind in HELPLESS:
            g.wild.walking = False
            g.counter = False
            g.telegraphs, g.foe_blows = [], []
        else:
            if g.active and (len(ahead) >= WARNINGS or any(g.t - tg.start < GAP for tg in ahead)):
                g.next = max(g.next, g.t + .2)
            before, profile = g.pulse, g.ai.profile
            if wall:
                # Alguém ocupa o caminho: espera na segunda fila, ainda ao alcance.
                g.ai.profile = replace(profile, hold=max(profile.hold, wall))
            g.ai.step(g, dt, allowed)
            g.ai.profile = profile
            if g.pulse != before:
                g.next += (.3 + .25 * len(fighting(g))) * g.ai.profile.cadence     # em grupo cada um ataca menos
        if g.foe_sound and g.t - g.pulse >= g.foe_delay:
            g.foe_sound = False
            if g.counter:
                g.audio(g.foe_move.sound)
        if g.active:
            instinct.echoes(g)
        if g.counter and g.standing and g.t - g.pulse >= g.foe_impact:
            g.foe_strike()
        if sp.alive:
            g.telegraphs = [tg for tg in g.telegraphs if not tg.resolved and g.t <= tg.impact + .12]
            g.wild.react(dt, g.active, g.hp / g.target_max_hp)
    return True


def spread(g, allowed):
    """Afasta os corpos para o grupo não virar uma pilha."""
    group = fighting(g)
    if not group:
        return
    fixed = [g.foe] if g.active and g.hp else []
    for i, sp in enumerate(group):
        if sp.remote:       # outro jogador conduz
            continue
        for q in fixed + [other.pos for other in group[:i]]:
            gap = sp.pos - q
            size = gap.length()
            if size < SPACE:
                step = (gap / size if size > .5 else V(1, 0).rotate(70 * i)) * min(2.2, SPACE - size)
                if allowed(sp.pos + step):
                    sp.pos += step


# ----- golpes do parceiro ---------------------------------------------------

def reach_of(move):
    """Tipo e tamanho da área do golpe. None para golpes de um alvo só.

    Golpes de contato são precisos e servem para separar um alvo. Os de energia
    estouram em volta dele, e quanto mais fortes, maior a área.
    """
    if move == WAVE:
        return 'wave', 0
    if move.power < 0 or move.name in ('Harden', 'Barrier', 'Soft-Boiled', 'Splash', 'Teleport', 'Transform'):
        return None
    if move == SPIN:
        return 'burst', 125
    if move in CONTACT:
        return None
    if not move.power:
        return ('burst', 110) if move.name in INFLICTS and move.name != 'Thunder Wave' else None
    if SHAPES.get(move) == 'line':
        return 'line', 46
    return 'burst', min(170, 92 + 1.6 * move.power + (24 if move.large else 0))


def _shapes():
    from vale.catalog import get_catalog
    from vale.gameplay.combat import MOVES_BY_ID
    return {MOVES_BY_ID[key]: data.get('shape') for key, data in get_catalog().moves.items()}


SHAPES = _shapes()


def center(g):
    return g.impact_position if g.impact_position is not None and g.t - g.hit < g.move.duration else g.foe


def covers(g, move, q, foot=0):
    """O ponto está dentro da área do golpe lançado agora contra o alvo?"""
    area = reach_of(move)
    if not area:
        return False
    kind, size = area
    at = center(g)
    if kind == 'wave':
        return inside_wave(q, g.wave_center)
    if kind == 'burst':
        d = q - at
        return (d.x / (size + foot)) ** 2 + (d.y / ((size + foot) * RATIO)) ** 2 <= 1
    way = at - g.pet
    if way.length() < 1:
        return False
    side = way.normalize()
    along = (q - g.pet).dot(side)
    return 0 <= along <= way.length() + 95 and abs((q - g.pet).cross(side)) <= size + foot


def victims(g, move):
    """Outros selvagens alcançados pela área, além do alvo."""
    from vale.gameplay import tutorial
    from vale.world.east import inside
    if not g.tactical or g.herd.selected or tutorial.active(g) and not g.duel or not reach_of(move):
        return []
    return [sp for sp in g.spawns.spawns if sp.alive and sp is not g.spawns.selected and (not g.duel or sp in g.duel.foes)
            and inside(sp.pos) == inside(g.pos) and covers(g, move, sp.pos, 12)]


def strike(g, sp, move):
    """Dano do golpe em um dos atingidos. Retorna 1 se ele caiu."""
    from vale.gameplay import contracts, instinct
    enter(g, sp)
    with lens(g, sp):
        res = g.roll_damage(move)
        res = replace(res, amount=instinct.soften(g, res.amount))
        g.wound(res.amount, move)
        sp.struck, sp.struck_by = g.t, move
        g.show_hit(res, move)
        if g.hp:
            return 0
        target = contracts.encounter(g)
        g.down()
        contracts.victory(g, target)
        return 1


def pelt(g, shot):
    """O ataque básico chega a quem era o alvo quando ele saiu."""
    from vale.gameplay import contracts, instinct
    sp = shot.mark
    if sp is None or not sp.alive or not sp.engaged:
        return
    with lens(g, sp):
        shot.dmg = instinct.soften(g, shot.dmg, True)
        g.wound(shot.dmg, 'shot')
        g.sparks.append((g.foe - V(0, g.wild.rig.tag * .55), shot.color, g.t))
        if not g.judged:
            g.popup(g.foe + V(62, -g.wild.rig.tag + 4), str(shot.dmg), shot.color, 15, .65)
        if not g.hp:
            target = contracts.encounter(g)
            g.down()
            contracts.victory(g, target)


def afflict(g, move):
    """Golpes de efeito em área também alcançam o grupo."""
    for sp in victims(g, move):
        enter(g, sp)
        with lens(g, sp):
            effect = g.inflict(INFLICTS[move.name], by=move)
            g.popup(g.foe - V(0, g.wild.rig.tag), effect.label, effect.color)


def tick(g, sp, kind, damage):
    """Queimadura e veneno em quem não é o alvo principal."""
    from vale.gameplay import contracts
    if not sp.alive or not sp.engaged:
        return
    with lens(g, sp):
        g.wound(damage, kind)
        g.popup(g.foe + V(-66, -g.wild.rig.tag - 6), f'-{damage}', 'ff7e4a' if kind == 'burn' else 'c86eff', 15, .85)
        if not g.hp:
            target = contracts.encounter(g)
            g.down()
            contracts.victory(g, target)


# ----- desenho --------------------------------------------------------------

def floor(s, g, move, k, alpha=1.):
    """Marca no chão a área do golpe. k vai de 0 a 1 até o impacto."""
    import pygame as pg
    from vale.engine.forest import C, blank
    area = reach_of(move)
    if not area or area[0] == 'wave':
        return
    kind, size = area
    rgb = C(COLORS.get(move.element, 'ffe9ab'))[:3]
    at = center(g) - g.cam
    if kind == 'burst':
        w, h = round(size), round(size * RATIO)
        layer = blank(2 * w + 8, 2 * h + 8)
        box = pg.Rect(4, 4, 2 * w, 2 * h)
        pg.draw.ellipse(layer, (*rgb, round(46 * alpha)), box)
        pg.draw.ellipse(layer, (*rgb, round(215 * alpha)), box, 2)
        if k:
            pg.draw.ellipse(layer, (*rgb, round(120 * alpha)), box.scale_by(max(.05, min(1, k))), 3)
        s.blit(layer, at - V(w + 4, h + 4))
        return
    start = g.pet - g.cam
    way = at - start
    if way.length() < 1:
        return
    side = way.normalize()
    end, wide = at + side * 95, side.rotate(90) * size
    wide.y *= RATIO + .2
    points = [start - wide, end - wide, end + wide, start + wide]
    left, top = min(q.x for q in points) - 3, min(q.y for q in points) - 3
    layer = blank(round(max(q.x for q in points) - left) + 4, round(max(q.y for q in points) - top) + 4)
    local = [q - V(left, top) for q in points]
    pg.draw.polygon(layer, (*rgb, round(44 * alpha)), local)
    pg.draw.polygon(layer, (*rgb, round(200 * alpha)), local, 2)
    s.blit(layer, (left, top))
