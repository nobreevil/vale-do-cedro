"""Desafios de ginásio: convite, equipe do líder, investida e insígnia.

A equipe, a ordem e as proibições vêm de duel.py. Aqui ficam só as regras do líder
e a recompensa única.
"""
from dataclasses import replace
from pygame import Vector2 as V
from vale.gameplay import duel, economy
from vale.gameplay.combat import MOVES_BY_ID, fade
from vale.gameplay.instinct import color
from vale.gameplay.tactics import Telegraph

GYMS = {
    'pewter': dict(
        who='leader', leader='Brock', field=1, badge='Insígnia Pedra', team=(('geodude', 11), ('onix', 13)),
        coins=600, balls=3, xp=250,
        kaio=(80.6, -13.4), pet=(81.6, -14.3), foe=((81.5, -17.6),),
    ),
}
EXPOSED = 2.8       # Onix se recupera: janela para contra-atacar
OPENING = 1.5       # dano recebido nessa janela
STURDY = .14        # Robustez: fração máxima da vida perdida por golpe
LANE = 50           # meia largura da linha da investida
CHARGE = replace(MOVES_BY_ID['dig'], name='Investida', power=30, element='rock',
                 release=.95, impact=1.3, sustain=.2, recovery=.4, sound='rock')


class Lane(Telegraph):
    """Faixa de perigo entre Onix e o fim da investida."""

    def __init__(self, start, end, aim, now):
        super().__init__(V(aim), LANE, now, now + CHARGE.impact, CHARGE.name, color(CHARGE))
        self.start_point, self.end = V(start), V(end)

    def outside(self, pos):
        way = self.end - self.start_point
        k = max(0, min(1, (pos - self.start_point).dot(way) / max(1, way.length_squared())))
        return pos.distance_to(self.start_point + way * k) > LANE + 12


class Duel(duel.Duel):
    theme = 'ginasio'
    gym = True

    def __init__(self, g, key='pewter'):
        super().__init__(g, key, GYMS[key])
        self.lane, self.turns = None, 0
        self.first = key not in g.progress.badges

    def away(self, g):
        return False            # a arena é fechada

    def enter(self, g):
        super().enter(g)
        g.weather.transition('Limpo', .1)

    def bulk(self, species):
        return 1.25 if species == 'onix' else 1

    def send(self, g):
        self.lane, self.turns = None, 0
        super().send(g)

    def endure(self, g, amount):
        """Robustez segura golpes muito fortes. A janela de recuperação soma depois."""
        if not amount:
            return amount
        amount = min(amount, round(self.foe.max_hp * STURDY))
        return round(amount * OPENING) if g.t < self.exposed else amount

    def special(self, g):
        """Onix abre com a investida e a repete a cada três golpes."""
        if self.foe.species != 'onix':
            return False
        self.turns += 1
        if self.turns % 3 != 1:
            return False
        way = (g.pet - g.foe).normalize() if g.pet != g.foe else V(0, 1)
        end = g.foe.copy()
        reach = g.foe.distance_to(g.pet) + 125
        for k in range(1, int(reach / 8) + 1):
            step = g.foe + way * k * 8
            if not g.field.free(step):
                break
            end = step
        self.lane = Lane(g.foe, end, g.pet, g.t)
        g.telegraphs.append(self.lane)
        g.foe_move, g.foe_delay, g.foe_aim = CHARGE, 0., g.pet.copy()
        g.foe_sound = g.counter = True
        g.pulse = g.t
        g.wild.look(way)
        g.next = g.t + CHARGE.impact + EXPOSED
        g.msg('Onix vai investir!   •   Saia da linha com Espaço')
        return True

    def act(self, g):
        lane = self.lane
        if not lane or not self.foe.alive:
            return
        if not g.counter and g.t < lane.impact:     # sono ou atordoamento interrompem
            self.lane = None
            return
        g.foe.update(lane.start_point.lerp(lane.end, fade(g.t, lane.start + CHARGE.release, lane.impact + .12)))
        if g.t >= lane.impact + .12:
            self.lane = None
            self.exposed = g.t + EXPOSED
            g.popup(g.foe - V(0, 212), 'EXPOSTO!   +50% de dano', 'ffe259', 18, 1.6)

    def win(self, g):
        self.phase = 'done'
        g.duel = None
        g.trial = 'badge' if self.first else 'again'
        if self.first:
            g.progress.badges.append(self.key)
            economy.add_coins(g.progress, self.cfg['coins'])
            g.progress.pack[economy.GREATBALL_IDX] += self.cfg['balls']
            g.progress.save()
        g.audio('won')


def advice(g):
    """Dica conforme os golpes que a equipe já conhece."""
    from vale.gameplay import party
    from vale.gameplay.skills import BOOKS
    from vale.gameplay.tactics import type_multiplier
    for key in party.roster(g):
        profile = party.stats(g, key)[0]
        for skill in BOOKS[profile.form]:
            if skill.move.power > 0 and skill.level <= profile.level and type_multiplier(skill.move.element, ('rock', 'ground')) > 1:
                return f'{profile.form.capitalize()} tem vantagem com {skill.name}.'
    return 'Falta um golpe de Água ou Planta. Procure Oddish em Pallet ou pesque Poliwag no lago.'


def start(g):
    duel.start(g, Duel(g))


def leave(g):
    """Fecha o painel. A experiência da insígnia entra depois da cerimônia."""
    badge = g.trial == 'badge'
    g.trial = None
    g.audio('dismiss')
    if badge:
        g.earn(GYMS['pewter']['xp'])
