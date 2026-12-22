"""Golpes dos selvagens: investida, preparo e o desenho de engine/strikes.py."""
from pygame import Vector2 as V
from vale.engine import body as body_fx, strikes
from vale.gameplay.combat import WAVE, WAVE_X, WAVE_Y, unit
from vale.gameplay.instinct import lens
from vale.gameplay.skills import CONTACT

EARLY = .14


def age_of(g):
    return g.t - g.pulse - g.foe_delay


def age_since(g):
    return g.t - g.pulse


def lunge(g):
    """Investida até a marca no chão, com volta à posição real."""
    return sum((dash(g) for _ in returning(g)), dash(g))


def dash(g):
    move, age = g.foe_move, age_of(g)
    if move not in CONTACT or g.foe_aim is None or not g.active or not -EARLY <= age < move.duration or age_since(g) < 0:
        return V()
    way = g.foe_aim - g.foe
    if way.length() < 1:
        return V()
    return body_fx.route(move, age, way, body_fx.gap(g.wild.rig, (g.hero if getattr(g, 'exposed', False) else g.companion).rig, way), early_of(g))


def returning(g):
    """Investidas anteriores que ainda estão voltando quando o próximo golpe já começou."""
    for blow in g.foe_blows:
        if blow['foe_move'] in CONTACT:
            with lens(g, blow):
                if 0 <= age_of(g) < g.foe_move.duration:
                    yield


def early_of(g):
    """No fim do aviso o selvagem já dispara, para a corrida ser vista."""
    return min(EARLY, g.foe_delay)


def stance(g, sp=None):
    """Pose de quem ataca: golpe com nome, ataque básico ou repouso."""
    if not g.active or g.foe_aim is None and not g.foe_shots:
        return body_fx.Stance()
    now = body_fx.Stance()
    if g.foe_aim is not None:
        now = body_fx.of(g.foe_move, g.foe_move in CONTACT, age_of(g), g.foe.distance_to(g.foe_aim),
                         g.wild.rig.hovering, early_of(g), g.foe_delay)
    for _ in returning(g):
        now = body_fx.of(g.foe_move, True, age_of(g), g.foe.distance_to(g.foe_aim), g.wild.rig.hovering, early_of(g), g.foe_delay)
    shots = [g.t - q.born for q in g.foe_shots if q.mark is sp]
    return now + body_fx.jab(min(shots)) if shots else now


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
