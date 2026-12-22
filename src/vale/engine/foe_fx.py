"""Golpes dos selvagens: investida, preparo e o desenho de engine/strikes.py."""
from pygame import Vector2 as V
from vale.engine import strikes
from vale.gameplay.combat import WAVE, WAVE_X, WAVE_Y, fade, unit
from vale.gameplay.instinct import lens
from vale.gameplay.skills import CONTACT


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
    body = f - V(0, g.wild.rig.tag * .5)
    sources = [f + pt for pt in ports] or [body]
    center, foot = center_of(g), g.foe_aim - g.cam
    # Preparação visível desde o aviso no chão, para dar tempo de esquivar.
    if age < 0:
        strikes.frame(g.t)
        k = unit(since / max(.05, g.foe_delay))
        tone = strikes.ink(move.element)[1]
        strikes.glow(s, body, 22 + 30 * k, tone, .2 + .4 * k)
        for j in range(6):
            strikes.drop(s, body + V(44 * (1 - (k * 2 + j / 6) % 1) + 6, 0).rotate(j * 60 + since * 160), 2.2 * k, *strikes.ink(move.element)[:2])
        return
    if move == WAVE:
        strikes.surge(s, g.t, sources, foot, age, WAVE_X, WAVE_Y)
        return
    strikes.draw(s, g.t, move, sources, body, center, foot, age, g.effects)
