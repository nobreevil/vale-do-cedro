"""O que acontece depois de uma captura: comemoração, cartão e a cena do Shiny.

`rules.prize_tier` diz o peso da captura: 0 comum, 1 raro, 2 Shiny. A luta nunca para por causa disso.
Só o Shiny abre uma cena, e ela espera o sossego (`rise.quiet`), como a da evolução.
"""
from dataclasses import dataclass, field

from pygame import Vector2 as V

from vale.catalog import get_catalog
from vale.gameplay import rise

SHOW = 5.5          # segundos do cartão
HOP = .36           # cada pulinho do parceiro
WORDS = ('CAPTURADO!', 'CAPTURA RARA!', 'SHINY!')
TONES = ('8dffb4', 'ffd76a', 'ffe98a')


@dataclass
class Prize:
    uid: str
    species: str
    level: int
    tier: int
    new: bool
    where: str
    born: float
    calm: float = field(default=0.)


def award(g, body, uid, dest, new, tier):
    """O Pokémon já está guardado. Daqui em diante é festa."""
    where = f'Equipe, F{len(g.progress.party_uids)}' if dest == 'party' else dest
    prize = Prize(uid, body.species, body.level, tier, new, where, g.t)
    g.popup(body.pos - V(0, 68), WORDS[tier], TONES[tier], (19, 23, 25)[tier], (1.2, 1.7, 2.2)[tier])
    if tier or new:
        g.prize = prize
        if g.life:
            g.joy = g.t
    if tier == 2:
        g.trophies.append(prize)


def card(g):
    """A captura que ainda está no cartão, ou None."""
    q = g.prize
    return q if q and 0 <= g.t - q.born < SHOW and q.uid in g.progress.instances else None


def marks(q):
    """O que torna a captura especial, em poucas palavras."""
    return ' e '.join([('', 'raro', 'Shiny')[q.tier]] * bool(q.tier) + ['espécie nova'] * q.new).capitalize().replace('shiny', 'Shiny')


def title(g, q):
    return g.progress.instances[q.uid].nickname or get_catalog().species[q.species]['name']


def tick(g, dt):
    if not g.trophies or g.morphs:
        return
    q = g.trophies[0]
    if q.uid not in g.progress.instances:
        g.trophies.pop(0)
        return
    q.calm = q.calm + dt if rise.quiet(g) and not any(b.throw for b in g.bodies) else 0.
    if q.calm >= rise.CALM:
        from vale.ui import trophy
        g.trophies.pop(0)
        trophy.show(g, q)
