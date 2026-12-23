"""Caça ao estilo PokeXGames: quem cai fica no chão e a Pokébola é lançada no corpo.

A luta não para. Cada corpo aceita uma Pokébola, certa ou errada, e some sozinho
depois de um tempo. O Shiny aguenta algumas tentativas. No mundo online o corpo é um
só para todos e o servidor sorteia o resultado (`net/wilds.py`); aqui ele só aparece.

O desenho do corpo é o próprio `faint.Fallen`, que fica em cena enquanto `stay` durar.
"""
from dataclasses import dataclass

from pygame import Vector2 as V

from vale.engine import faint
from vale.gameplay import capture, career, rules
from vale.gameplay.combat import fade

REACH = 420         # até onde Kaio lança
NEAR = 330          # distância em que o botão já indica o corpo
FLY, SUCK = .36, .34            # voo da Pokébola e sucção do corpo
ROCK = .34                      # duração de cada balanço
SHOW = .75                      # resultado na tela


@dataclass
class Throw:
    ball: str
    born: float
    src: V
    won: bool
    mine: bool = True
    told: int = 0

    @property
    def rocks(self):
        return 3 if self.won else 2

    @property
    def result(self):
        return FLY + SUCK + .12 + ROCK * self.rocks


@dataclass
class Body:
    species: str
    level: int
    traits: dict
    shiny: bool
    fall: faint.Fallen
    until: float
    balls: int                      # Pokébolas que ainda aceita
    status: str | None = None
    key: tuple | None = None        # (número, geração) no mundo online
    mine: bool = True               # online: este jogador tem preferência
    free_at: float = 0.             # online: quando qualquer um pode lançar
    throw: Throw | None = None
    asked: float = -9.

    @property
    def pos(self):
        return self.fall.pos


def on(g):
    """A captura é no corpo? Os roteiros antigos ainda capturam o alvo vivo."""
    return g.tactical and not g.legacy


def lay(g, fallen, key=None, mine=True, traits=None, kind=None):
    """O derrotado do momento vira corpo no chão."""
    species, level, _, _, shiny, own = g.target_info()
    stay = rules.BODY_SHINY if shiny else rules.BODY_TIME
    fallen.stay = stay
    body = Body(species, level, dict(traits or own), shiny, fallen, g.t + stay, rules.SHINY_BALLS if shiny else 1, kind,
                key, mine, g.t + (0 if mine else rules.BODY_OWNER))
    g.bodies.append(body)
    return body


def waiting(g, body):
    return body.throw is None and g.t < body.until - .4 and g.t - body.fall.born > faint.FALL * .6 and g.t >= body.free_at


def nearest(g, reach=REACH):
    """Corpo que a próxima Pokébola acerta. O Shiny passa na frente dos outros."""
    from vale.world.east import inside
    near = [b for b in g.bodies if waiting(g, b) and b.pos.distance_to(g.pos) <= reach and inside(b.pos) == inside(g.pos)]
    return min(near, key=lambda b: (not b.shiny, b.pos.distance_to(g.pos)), default=None)


def pick(g, pt):
    """Corpo embaixo do cursor, em unidades do mundo."""
    near = [b for b in g.bodies if waiting(g, b) and abs(pt.x - b.pos.x) < 46 and -46 < pt.y - b.pos.y < 20]
    return min(near, key=lambda b: b.pos.distance_to(pt), default=None)


def odds(g, body, ball, berry=False):
    from vale.gameplay import tutorial
    chance = rules.body_chance(ball, body.species, berry, body.status, body.shiny, career.skill(g.progress.journal, 'rastreador'))
    # Na aula de Carvalho a primeira captura quase sempre dá certo.
    return max(.85, chance) if tutorial.active(g) and not g.net else chance


def toss(g, body=None):
    """Lança a Pokébola escolhida no corpo indicado ou no mais próximo."""
    body = body or nearest(g)
    if body is None:
        alive = g.active and g.hp or g.target_locked and g.hp
        g.msg('Derrote o selvagem e lance a Pokébola no corpo' if alive else 'Nenhum Pokémon derrotado por perto')
        return False
    if body.pos.distance_to(g.pos) > REACH:
        g.msg('Chegue mais perto do corpo')
        return False
    pr, ball = g.progress, g.progress.selected_ball
    if pr.ball_count(ball) <= 0:
        left = pr.available_balls()
        if not left:
            g.msg('Sem Pokébolas   •   Compre no Poké Mart   •   M   Mapa')
            return False
        ball = left[0]
        pr.select_ball(ball)
    if body.key:
        if g.t - body.asked > 1.5:      # o servidor responde em on_held
            body.asked = g.t
            g.net.hunt.ask(g, body, ball)
        return True
    launch(g, body, ball, g.roll.random() < odds(g, body, ball, g.berry_buff))
    return True


def launch(g, body, ball, won):
    """A Pokébola sai da mão de Kaio."""
    pr = g.progress
    pr.pack[pr.ball_indices()[ball]] -= 1
    pr.save()
    g.berry_buff = False
    g.bag = False
    body.throw = Throw(ball, g.t, g.pos + V(26 if body.pos.x > g.pos.x else -26, -49), won)
    g.tossed = g.t
    g.hero.look(body.pos - g.pos)
    g.audio('toss')


def foreign(g, body, src, ball, won):
    """Pokébola de outro treinador no mundo online."""
    body.throw = Throw(ball, g.t, src, won, False)


def step(g):
    for b in list(g.bodies):
        q = b.throw
        if q is None:
            if g.t >= b.until:
                g.bodies.remove(b)
            continue
        b.fall.tone = capture.BALL_COLORS[q.ball][0]
        b.fall.drawn = fade(g.t - q.born, FLY, FLY + SUCK) - (0 if q.won else fade(g.t - q.born, q.result, q.result + .3))
        b.fall.stay = max(b.fall.stay, g.t - b.fall.born + 1.2)     # não some no meio do lance
        age = g.t - q.born
        near = b.pos.distance_to(g.pos) < 620
        beats = [(FLY, 'beam')] + [(FLY + SUCK + .12 + ROCK * i, 'rock') for i in range(q.rocks)] + [(q.result, 'won' if q.won else 'lost')]
        while q.told < len(beats) and age >= beats[q.told][0]:
            if near:
                g.audio(beats[q.told][1])
            q.told += 1
            if q.told == len(beats):
                settle(g, b)
        if age >= q.result + SHOW:
            b.throw = None
            if q.won or b.balls <= 0:
                b.fall.stay = 0 if q.won else g.t - b.fall.born - .78
                g.bodies.remove(b)
            else:
                b.until = max(b.until, g.t + 4)


def settle(g, b):
    """O resultado apareceu."""
    q = b.throw
    b.balls -= 1
    name = b.species.capitalize()
    if not q.mine:
        return
    career.learn(g, 'rastreador', 3 if q.won else 1)
    if not q.won:
        g.catch_chain = 0
        g.popup(b.pos - V(0, 52), 'ESCAPOU', 'ffa896', 16, .9)
        if b.balls > 0:
            g.msg(f'O {name} Shiny resistiu. Mais {b.balls} ' + ('tentativas' if b.balls > 1 else 'tentativa'))
        return
    from vale.world import east
    uid, dest = g.progress.add_captured(b.species, b.level, ivs=b.traits['ivs'], nature=b.traits['nature'], shiny=b.shiny, rng=g.roll,
                                        location=east.region(g))
    g.catch_chain += 1
    g.popup(b.pos - V(0, 52), 'CAPTURADO!', '8dffb4', 19, 1.2)
    g.earn(round(75 * capture.chain_bonuses(g.catch_chain)['xp_mult']))
    more = f'   •   Série ×{g.catch_chain}!' if g.catch_chain >= 2 else ''
    where = f'entrou na equipe (F{len(g.progress.party_uids)})' if dest == 'party' else f'foi para {dest}'
    g.msg(f'{name} Nv. {b.level} {where}!{more}')
