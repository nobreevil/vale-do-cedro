"""Desenho dos golpes dos selvagens, com a arte e as cores do golpe usado."""
from pygame import Vector2 as V
from vale.engine.forest import C, dot
from vale.engine.kanto import effect
from vale.gameplay.combat import (
    HYDRO, WAVE, SURGE, fade, light, ripple, star, tide, unit, water,
)
from vale.gameplay.growth_fx import pulse_attack
from vale.gameplay.instinct import SELF_MOVES, color, lens
from vale.gameplay.skills import CONFUSE, CONTACT, MIND, RAY, special


def age_of(g):
    return g.t - g.pulse - g.foe_delay


def lunge(g):
    """Investida até a marca no chão, com volta à posição real."""
    move, age = g.foe_move, age_of(g)
    if move not in CONTACT or g.foe_aim is None or not g.active or not 0 <= age < move.duration:
        return V()
    way = g.foe_aim - g.foe
    if way.length() < 1:
        return V()
    k = fade(age, move.release, move.impact) * (1 - fade(age, move.impact + .07, move.duration))
    return way.normalize() * max(0, way.length() - g.wild.rig.shadow[0] - 17) * k


def center_of(g):
    return g.foe_aim - g.cam - V(0, g.companion.rig.tag * .5)


def echoes(s, g, f, ports):
    """Golpes do mesmo selvagem lançados antes e ainda no ar."""
    for blow in g.foe_blows:
        with lens(g, blow):
            draw(s, g, f, ports)


def draw(s, g, f, ports):
    move, age = g.foe_move, age_of(g)
    since = g.t - g.pulse
    if g.foe_aim is None or not 0 <= since < g.foe_duration + .2:
        return
    tint = color(move)
    body = f - V(0, g.wild.rig.tag * .5)
    sources = [f + pt for pt in ports] or [body]
    # Preparação visível desde o aviso no chão, para dar tempo de esquivar.
    if since < g.foe_delay + move.release:
        k = unit(since / max(.05, g.foe_delay + move.release))
        for j in range(8):
            star(s, body + V(46 * (1 - k) + 10, 0).rotate(j * 45 + since * 210), 3 + 4 * k, tint)
        if g.effects:
            light(s, body, 62, tuple(v // 3 for v in C(tint)[:3]), k)
    if age < 0:
        return
    dt = age - move.impact
    if move.name == 'Investida':
        # Poeira nos dois lados do corpo durante o avanço.
        if -.35 < dt < .3:
            for j in range(10):
                u = (age * 3 + j / 10) % 1
                dot(s, ['b99b78', 'd8bd96', '8c735c'][j % 3], f.x + (30 + 46 * u) * (1 if j % 2 else -1),
                    f.y - 26 * u, max(2, 9 * (1 - u)))
        effect(s, move, center_of(g), (dt + .05) / .48, 150)
        return
    if move.name in SELF_MOVES:
        effect(s, move, body, (dt + .05) / .48, 94)
        if 0 <= dt < .5:
            ripple(s, f, 62 * unit(dt / .5), tint)
        return
    center = center_of(g)
    if move == WAVE:
        tide(s, sources, g.foe_aim - g.cam, age, g.effects)
        return
    if move == HYDRO:
        water(s, sources, center, age)
        return
    if move == SURGE:
        pulse_attack(s, sources, center, age, g.effects)
        return
    if move not in CONTACT and move.release <= age < move.impact:
        k = (age - move.release) / (move.impact - move.release)
        source = sum(sources, V()) / len(sources)
        for j in range(5):
            dot(s, tint, *source.lerp(center, max(0, k - j * .07)), 7 - j)
        effect(s, move, source.lerp(center, k), .3, 48)
    if move in CONTACT or move in (RAY, CONFUSE, MIND):
        special(s, move, sources, body, center, age, g.effects)
    effect(s, move, center, (dt + .05) / .48, 150 if move.large else 88)
    if 0 <= dt < .35:
        ripple(s, g.foe_aim - g.cam, 58 * unit(dt / .35), tint)
