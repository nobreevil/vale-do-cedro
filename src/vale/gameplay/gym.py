"""Desafios de ginásio: convite, equipe do líder, investida e insígnia.

O adversário usa o mesmo WildSpawn, IA e golpes dos selvagens. Este módulo cuida
da ordem da equipe, do que é proibido durante a prova e da recompensa única.
"""
from dataclasses import replace
from pygame import Vector2 as V
from vale.gameplay import economy
from vale.gameplay.combat import MOVES_BY_ID, fade
from vale.gameplay.instinct import color
from vale.gameplay.tactics import Telegraph
from vale.gameplay.wildlife import Territory

GYMS = {
    'pewter': dict(
        leader='Brock', badge='Insígnia Pedra', team=(('geodude', 11), ('onix', 13)),
        coins=600, balls=3, xp=250,
        kaio=(80.6, -13.4), pet=(81.6, -14.3), foe=(81.5, -17.6),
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


class Duel:
    def __init__(self, g, key='pewter'):
        self.key, self.cfg = key, GYMS[key]
        self.phase, self.age, self.index = 'intro', 0., 0
        self.foe = None
        self.lane, self.turns, self.exposed = None, 0, 0.
        self.first = key not in g.progress.badges
        self.spot = None

    def step(self, g, dt):
        self.age += dt
        if self.phase == 'intro':
            if self.spot is None and self.age >= .5:
                self.enter(g)
            if self.age >= 1.:
                self.phase, self.age = 'send', 0.
                g.audio('toss')
        elif self.phase == 'send':
            if self.age >= 1.1:
                self.send(g)
        elif self.phase == 'fight':
            self.charge(g)
            if not self.foe.alive:
                self.index += 1
                self.phase = 'send' if self.index < len(self.cfg['team']) else 'won'
                self.age = -1.1 if self.phase == 'send' else 0.
                self.lane = None
        elif self.phase == 'won' and self.age >= 1.3 and g.life:
            self.win(g)

    def enter(self, g):
        from vale.world import vale
        vale.arrive(g, vale.point(*self.cfg['kaio']))
        g.pet = vale.point(*self.cfg['pet'])
        self.spot = vale.point(*self.cfg['foe'])
        g._cam_pos = g._cam_target()
        g.weather.transition('Limpo', .1)
        for actor, pos in ((g.hero, g.pos), (g.companion, g.pet)):
            actor.look(self.spot - pos)

    def send(self, g):
        from vale.gameplay.pokemon import default_ivs
        from vale.gameplay.spawns import WildSpawn
        species, level = self.cfg['team'][self.index]
        sp = WildSpawn(dict(id=f'gym_{self.key}_{self.index}', species=species, level_range=(level, level),
                            route=[tuple(self.spot)], temper='territorial'), 700 + self.index, g.roll)
        sp.trainer = self.cfg['leader']
        sp.shiny = False
        sp.traits.update(shiny=False, ivs=default_ivs(18), nature='Dócil')
        sp.max_hp = sp.hp = round(sp.max_hp * (1.25 if species == 'onix' else 1))
        sp.ai.profile = Territory(notice=0, radius=900, reach=255, flee_health=0, cadence=3.3, leash=False)
        self.foe = sp
        self.turns = 0
        g.spawns.spawns.append(sp)
        g.spawns.focus(g, sp)
        g.target_locked = g.active = True
        g.next = g.t + 1.6
        g.audio('release')
        g.msg(f"{self.cfg['leader']} enviou {species.capitalize()}!")
        self.phase, self.age = 'fight', 0.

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

    def charge(self, g):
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

    def close(self, g):
        """Encerra sem vitória e retira o Pokémon do líder da arena."""
        g.spawns.release(g)
        if self.foe in g.spawns.spawns:
            g.spawns.spawns.remove(self.foe)
        g.duel = None


def endure(g, amount):
    """Robustez segura golpes muito fortes. A janela de recuperação soma depois."""
    if not amount:
        return amount
    amount = min(amount, round(g.duel.foe.max_hp * STURDY))
    return round(amount * OPENING) if g.t < g.duel.exposed else amount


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
    g.trial = None
    g.duel = Duel(g)
    g.goal = None
    g.bag = False
    g.audio('accept')


def leave(g):
    """Fecha o painel. A experiência da insígnia entra depois da cerimônia."""
    badge = g.trial == 'badge'
    g.trial = None
    g.audio('dismiss')
    if badge:
        g.earn(GYMS['pewter']['xp'])
