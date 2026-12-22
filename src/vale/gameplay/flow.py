"""Combate contínuo: vários golpes do parceiro no ar ao mesmo tempo e ataque básico entre eles.

O golpe mais recente usa os campos de `Game`. Os lançados antes, ainda no ar, ficam em
`g.flow`, e `lens` põe cada um nos campos de `Game` por um instante. Assim impacto,
desenho e luz são os mesmos para todos, como `mob.lens` faz com os selvagens.
"""
from contextlib import contextmanager
from types import SimpleNamespace

from pygame import Vector2 as V

from vale.gameplay import rules
from vale.gameplay.skills import CONTACT, lunge

SLOT = ('attack', 'cast_move', 'hit', 'pending', 'damage', 'last_result', 'impact_position', 'wave_center',
        'last_hits', 'status_due', 'mark', 'where')
QUEUE, KEEP = 4, 1.6        # golpes em espera e por quanto tempo


def on(g):
    return g.tactical and not g.legacy


def gap(move):
    """Tempo até o próximo golpe poder sair."""
    return rules.chain(move.release, move.impact, move in CONTACT)


def ready(g):
    """O parceiro já pode lançar outro golpe?"""
    if not on(g):
        return g.t - g.hit >= g.move.duration
    return g.t - g.cast_at >= gap(g.move)


def loaded(g):
    """Algum golpe do parceiro ainda não chegou."""
    return bool(g.pending or on(g) and (g.status_due or any(b.pending or b.status_due for b in g.flow)))


def flying(g, move):
    """O golpe está no ar ou na fila."""
    return (g.move == move and g.t - g.hit < move.duration or any(b.cast_move == move for b in g.flow)
            or any(g.book[i].move == move for i, _ in g.queue if i < len(g.book)))


def clear(g):
    g.flow.clear()
    g.queue.clear()


def push(g):
    """Guarda o golpe que ainda está no ar para o próximo ocupar o lugar."""
    if on(g) and g.active and g.t - g.hit < g.move.duration:
        g.rebound = lunge(g, g.t - g.hit), g.t
        g.flow.append(SimpleNamespace(**{name: getattr(g, name) for name in SLOT}))


@contextmanager
def lens(g, blow):
    kept = {name: getattr(g, name) for name in SLOT}
    for name in SLOT:
        setattr(g, name, getattr(blow, name))
    try:
        yield
        for name in SLOT:
            setattr(blow, name, getattr(g, name))
    finally:
        for name, value in kept.items():
            setattr(g, name, value)


def follow(g, slot):
    """O golpe acompanha o alvo dele, mesmo que o jogador já tenha trocado de alvo."""
    target = g.spawns.selected
    if slot.mark is target:
        slot.where = g.foe.copy()
    elif slot.mark is not None and slot.mark.alive and slot.impact_position is None:
        slot.where = slot.mark.pos.copy()
    if slot.mark is not target and slot.impact_position is None and slot.where is not None:
        slot.impact_position = V(slot.where)


CLOSE, ROOM, TETHER = 190, 150, 250     # quando vai atrás, onde para e quanto se afasta de Kaio


def chase(g):
    """(deslocamento, quanto andar) do parceiro em luta, ou None para apenas seguir Kaio."""
    if g.charge is not None and not g.active and g.life and not g.attempt and g.goal is None:
        way = g.foe - g.pet         # ordem de ataque a um alvo distante
        return way, max(0, way.length() - 150)
    if not on(g) or not g.active or not g.hp or g.goal is not None or not g.life or g.caught or g.attempt:
        return None
    apart = g.pet.distance_to(g.pos)
    way = g.foe - g.pet
    if way.length() > CLOSE and g.foe.distance_to(g.pos) < TETHER + ROOM:
        ahead = g.pet + way.normalize() * 12
        if apart < TETHER or ahead.distance_to(g.pos) < apart:
            return way, way.length() - ROOM
    if apart < TETHER + 10:
        return V(), 0           # em posição: não volta para trás de Kaio no meio da luta
    return None


def assault(g):
    """Cumpre a ordem de ataque assim que o alvo fica ao alcance."""
    if g.charge is None:
        return
    if g.active or g.charge is not g.spawns.selected or not g.charge.alive or not g.life or g.foe.distance_to(g.pos) > 520:
        g.charge = None
    elif g.pet.distance_to(g.foe) <= 200 and g.pos.distance_to(g.foe) <= 400 and ready(g):
        dist = g.pet.distance_to(g.foe)
        able = [k for k, s in enumerate(g.book) if s.level <= g.progress.level and s.move.power > 0 and g.ready_in(s) <= 0 and dist <= s.reach]
        if able:
            g.cast(max(able, key=lambda k: g.book[k].reach))


def step(g):
    """Resolve os golpes em ordem de lançamento e solta o próximo da fila."""
    if not on(g):
        g.resolve()
        return
    if not g.active or g.hit < 0:
        g.flow.clear()
    for blow in list(g.flow):
        follow(g, blow)
        with lens(g, blow):
            g.resolve()
        if not g.active:            # caiu o último alvo
            clear(g)
            g.pending, g.status_due, g.hit, g.impact_position = 0, False, -10, None
            return
    g.flow = [b for b in g.flow if g.t - b.hit < length(b)]
    follow(g, g)
    g.resolve()
    g.queue = [q for q in g.queue if g.t < q[1]] if g.active and g.life and g.hp else []
    if g.queue and ready(g):
        g.cast(g.queue.pop(0)[0])


def length(blow):
    return blow.cast_move.duration if blow.cast_move else 0


def wait(g, index):
    """O jogador apertou a tecla antes da hora: o golpe entra na fila."""
    if len(g.queue) < QUEUE and all(i != index for i, _ in g.queue):
        g.queue.append((index, g.t + KEEP))
