"""Desafios de ginásio: convite, equipe do líder, investida e insígnia.

A equipe, a ordem e as proibições vêm de duel.py. Aqui ficam só as regras do líder
e a recompensa única.
"""
from dataclasses import replace
from math import floor
from pygame import Vector2 as V
from vale.gameplay import duel, economy, rules
from vale.gameplay.combat import MOVES_BY_ID, fade
from vale.gameplay.instinct import color
from vale.gameplay.tactics import Telegraph
from vale.world import leste

GYMS = {
    'pewter': dict(
        who='leader', leader='Brock', field=1, city='Pewter', badge='Insígnia Pedra', team=(('geodude', 11), ('onix', 13)),
        coins=600, balls=3, xp=250, element='rock', weak=('rock', 'ground'),
        kaio=(80.6, -13.4), pet=(81.6, -14.3), foe=((81.5, -17.6),),
        quote='Rocha não tem pressa. Espera, avança e só então mostra onde é fraca.',
        tip='Onix investe em linha reta. Esquive para o lado e ataque enquanto ele se recupera.',
        need='Falta um golpe de Água ou Planta. Procure Oddish em Pallet ou pesque Poliwag no lago.',
        praise='Brock reconhece a sua vitória. Pewter vai lembrar disso.',
    ),
    'cerulean': dict(
        who='misty', leader='Misty', field=1, city='Cerulean', badge='Insígnia Cascata', team=(('staryu', 20), ('starmie', 23)),
        coins=1200, balls=4, xp=600, element='water', weak=('water',),
        kaio=(111, 67.7), pet=(112, 66.6), foe=((112, 63.4),),
        quote='Água nunca bate duas vezes no mesmo lugar. Você consegue ler a maré?',
        tip='A Maré de Starmie cobre duas das três raias. Esquive para a raia seca e ataque quando a onda passar.',
        need='Falta um golpe de Planta ou Elétrico. Bellsprout vive nos juncos da Rota 24.',
        praise='Misty ficou sem fôlego. Cerulean inteira ouviu a torcida.',
    ),
    'vermilion': dict(
        who='surge', leader='Lt. Surge', field=1, city='Vermilion', badge='Insígnia Trovão', team=(('voltorb', 24), ('pikachu', 25), ('raichu', 28)),
        coins=2000, balls=5, xp=1100, element='electric', weak=('electric',),
        kaio=(111, 99.7), pet=(112, 98.6), foe=((112, 95.4),),
        quote='No navio eu aprendi uma coisa, recruta: quem fica parado leva choque!',
        tip='A Descarga de Raichu acende metade das faixas de cobre e, depois, a outra metade. Troque de faixa e volte.',
        need='Um Pokémon de Terra não sente choque. Diglett vive na caverna, a leste da cidade.',
        praise='O Tenente bate continência. A Insígnia Trovão é sua.',
    ),
    'celadon': dict(
        who='erika', leader='Erika', field=1, city='Celadon', badge='Insígnia Arco-Íris', team=(('tangela', 30), ('victreebel', 32), ('vileplume', 35)),
        coins=2800, balls=6, xp=1600, element='grass', weak=('grass',),
        kaio=(111, 157.5), pet=(112, 156.4), foe=((112, 153.2),),
        quote='A natureza floresce devagar, mas suas raízes rompem qualquer pedra.',
        tip='A Tempestade de Pétalas varre duas faixas do jardim. Esquive para a faixa livre e contra-ataque!',
        need='Golpes de Fogo, Gelo ou Voador vencem o jardim de Celadon. Vulpix e Growlithe vivem na Rota 7.',
        praise='Erika sorri entre as pétalas. A Insígnia Arco-Íris brilha em suas mãos.',
    ),
    'saffron': dict(
        who='sabrina', leader='Sabrina', field=1, city='Saffron', badge='Insígnia Pântano', team=(('kadabra', 36), ('mr-mime', 38), ('alakazam', 41)),
        coins=3600, balls=6, xp=2200, element='psychic', weak=('psychic',),
        kaio=(111, 176.5), pet=(112, 175.4), foe=((112, 172.2),),
        quote='Eu já vi o resultado desta batalha. Prove que você pode mudar o futuro.',
        tip='Alakazam alterna ondas psíquicas pelas faixas da arena. Mantenha o ritmo na esquiva!',
        need='Pokémon Fantasma ou Sombrio têm vantagem contra Psíquico. Gastly e Haunter vivem em Lavender.',
        praise='Sabrina fecha os olhos em respeito. Você superou a previsão dela e conquistou a Insígnia Pântano!',
    ),
    'fuchsia': dict(
        who='koga', leader='Koga', field=1, city='Fuchsia', badge='Insígnia Alma', team=(('koffing', 40), ('muk', 42), ('weezing', 45)),
        coins=4400, balls=7, xp=2800, element='poison', weak=('poison',),
        kaio=(111, 195.5), pet=(112, 194.4), foe=((112, 191.2),),
        quote='Nas sombras do dojo ninja, um único descuido basta para o veneno vencer.',
        tip='A Névoa Tóxica de Weezing cobre faixas inteiras. Saia do gás com Espaço e puna na abertura!',
        need='Golpes de Terra ou Psíquico atravessam as defesas de Koga.',
        praise='Koga curva a cabeça em respeito ninja. A Insígnia Alma é sua!',
    ),
    'cinnabar': dict(
        who='blaine', leader='Blaine', field=1, city='Ilha Cinnabar', badge='Insígnia Vulcão', team=(('rapidash', 45), ('magmar', 47), ('arcanine', 50)),
        coins=5400, balls=8, xp=3600, element='fire', weak=('fire',),
        kaio=(111, 214.5), pet=(112, 213.4), foe=((112, 210.2),),
        quote='Hahaha! Espero que tenha trazido gelo, porque este vulcão vai entrar em erupção!',
        tip='A Erupção de Arcanine rasga a arena em duas ondas incandescentes. Esquive para o corredor frio!',
        need='Água e Rocha apagam o calor de Cinnabar. Lapras e Tentacruel nadam na Rota 19.',
        praise='Blaine aplaude com entusiasmo! Todas as 8 Insígnias de Kanto estão ao seu alcance!',
    ),
    'indigo': dict(
        who='lance', leader='Campeão Lance', field=1, city='Planalto Índigo', badge='Insígnia Índigo', team=(('gyarados', 52), ('aerodactyl', 54), ('dragonite', 58)),
        coins=10000, balls=10, xp=6000, element='dragon', weak=('dragon',),
        kaio=(111, 233.5), pet=(112, 232.4), foe=((112, 229.2),),
        quote='Você atravessou toda Kanto para chegar ao Planalto Índigo. Mostre-me o poder dos seus Pokémon!',
        tip='Dragonite desencadeia a Fúria do Dragão em rajadas alternadas. Domine a esquiva e vença a Liga!',
        need='Golpes de Gelo, Fada ou Dragão são decisivos contra os dragões de Lance.',
        praise='Histórico! Lance proclama você o novo Campeão da Liga Pokémon de Kanto!',
    ),
}
EXPOSED = 2.8       # Onix se recupera: janela para contra-atacar
OPENING = 1.5       # dano recebido nessa janela
STURDY = .14        # Robustez: fração máxima da vida perdida por golpe
LANE = 50           # meia largura da linha da investida
CHARGE = replace(MOVES_BY_ID['dig'], name='Investida', power=30, element='rock',
                 release=.95, impact=1.3, sustain=.2, recovery=.4, sound='rock')
TIDE = replace(MOVES_BY_ID['surf'], name='Maré', power=30, release=1.1, impact=1.5, sustain=.3, recovery=.4)
VOLTS = replace(MOVES_BY_ID['thunder'], name='Descarga', power=24, release=1.1, impact=1.4, sustain=.2, recovery=.3)


class Lane(Telegraph):
    """Faixa de perigo entre Onix e o fim da investida."""

    def __init__(self, start, end, aim, now):
        super().__init__(V(aim), LANE, now, now + CHARGE.impact, CHARGE.name, color(CHARGE))
        self.start_point, self.end = V(start), V(end)

    def outside(self, pos):
        way = self.end - self.start_point
        k = max(0, min(1, (pos - self.start_point).dot(way) / max(1, way.length_squared())))
        return pos.distance_to(self.start_point + way * k) > LANE + 12


class Bands(Telegraph):
    """Faixas verticais de perigo na arena: a maré de Starmie e o cobre de Raichu."""
    slack = 0           # folga nas bordas. No cobre não há: a emenda entre duas faixas não é abrigo

    def __init__(self, bands, top, bottom, aim, now, move, width):
        super().__init__(V(aim), width / 2, now, now + move.impact, move.name, color(move))
        self.bands, self.top, self.bottom, self.width = bands, top, bottom, width

    def outside(self, pos):
        return not (self.top <= pos.y <= self.bottom and any(a + self.slack <= pos.x < b - self.slack for a, b in self.bands))

    def escape(self, pos):
        """Lado da faixa livre mais próxima."""
        for d in range(0, 400, 6):
            for side in (1, -1):
                if self.outside(pos + V(side * d, 0)):
                    return V(side, 0)
        return V(1, 0)


class Duel(duel.Duel):
    theme = 'ginasio'
    gym = True
    ace = None              # espécie que usa o golpe de assinatura
    sturdy = STURDY
    thick = 1.25, 1         # vida extra do último Pokémon e dos outros

    def __init__(self, g, key='pewter'):
        super().__init__(g, key, GYMS[key])
        self.lane, self.turns = None, 0
        self.splash = None      # (faixas, instante) do último golpe em faixas, para o desenho
        self.first = key not in g.progress.badges

    def away(self, g):
        return False            # a arena é fechada

    def enter(self, g):
        super().enter(g)
        g.weather.transition('Limpo', .1)

    def bulk(self, species):
        return self.thick[species != self.ace]

    def send(self, g):
        self.lane, self.turns = None, 0
        super().send(g)

    def endure(self, g, amount):
        """Robustez segura golpes muito fortes. A janela de recuperação soma depois."""
        if not amount:
            return amount
        amount = min(amount, round(self.foe.max_hp * self.sturdy))
        return round(amount * OPENING) if g.t < self.exposed else amount

    def special(self, g):
        """O último Pokémon abre com a assinatura do líder e a repete a cada três golpes."""
        if self.foe.species != self.ace:
            return False
        self.turns += 1
        return self.turns % 3 == 1 and self.sign(g)

    def sign(self, g):
        return False

    def begin(self, g, move, tg, rest):
        """Põe a assinatura no ar com o aviso `tg`."""
        self.lane = tg
        g.telegraphs.append(tg)
        g.foe_move, g.foe_delay, g.foe_aim = move, 0., g.pet.copy()
        g.foe_sound = g.counter = True
        g.pulse = g.t
        g.next = g.t + move.impact + rest

    def open_up(self, g):
        self.lane = None
        self.exposed = g.t + EXPOSED
        g.popup(g.foe - V(0, 212 if self.ace == 'onix' else g.wild.rig.tag + 60), 'EXPOSTO!   +50% de dano', 'ffe259', 18, 1.6)

    def cut(self, g):
        """Sono ou atordoamento interrompem a assinatura."""
        if self.lane and self.foe.alive and not g.counter and g.t < self.lane.impact:
            self.lane = None
            return True
        return not self.lane or not self.foe.alive

    def win(self, g):
        self.phase = 'done'
        g.duel = None
        g.hall = self.key
        g.trial = 'badge' if self.first else 'again'
        if self.first:
            g.progress.badges.append(self.key)
            economy.add_coins(g.progress, self.cfg['coins'])
            g.progress.pack[economy.GREATBALL_IDX] += self.cfg['balls']
            g.progress.save()
        g.audio('won')


class Brock(Duel):
    ace = 'onix'

    def sign(self, g):
        way = (g.pet - g.foe).normalize() if g.pet != g.foe else V(0, 1)
        end = g.foe.copy()
        reach = g.foe.distance_to(g.pet) + 125
        for k in range(1, int(reach / 8) + 1):
            step = g.foe + way * k * 8
            if not g.field.free(step):
                break
            end = step
        self.begin(g, CHARGE, Lane(g.foe, end, g.pet, g.t), EXPOSED)
        g.wild.look(way)
        g.msg('Onix vai investir!   •   Saia da linha com Espaço')
        return True

    def act(self, g):
        if self.cut(g):
            return
        lane = self.lane
        g.foe.update(lane.start_point.lerp(lane.end, fade(g.t, lane.start + CHARGE.release, lane.impact + .12)))
        if g.t >= lane.impact + .12:
            self.open_up(g)


class Misty(Duel):
    ace = 'starmie'
    sturdy = .1
    thick = 1.7, 1.35

    def sign(self, g):
        """Duas das três raias, sempre com a raia seca ao lado do parceiro."""
        x, y = vale_point(leste.MISTY)
        edges = [x + k * 64 for k in (-3.92, -1.3, 1.3, 3.92)]
        mine = min(2, max(0, sum(g.pet.x > e for e in edges[1:3])))
        dry = 1 if mine != 1 else g.roll.choice((0, 2))
        bands = [(edges[i], edges[i + 1]) for i in range(3) if i != dry]
        tide = Bands(bands, y - 4.6 * 64, y + 4.6 * 64, g.pet, g.t, TIDE, 2.6 * 64)
        tide.slack = 8
        self.begin(g, TIDE, tide, EXPOSED)
        g.wild.look(V(0, 1))
        g.msg('Maré!   •   Uma raia continua seca: esquive para ela com Espaço')
        return True

    def act(self, g):
        if not self.cut(g) and g.t >= self.lane.impact:
            self.splash = self.lane, g.t
            self.open_up(g)


class Surge(Duel):
    ace = 'raichu'
    sturdy = .1
    thick = 1.7, 1.35
    beat = 0                # 1 no primeiro choque, 2 no segundo

    def strips(self, g, parity):
        x, y = vale_point(leste.SURGE)
        w = leste.STRIP * 64
        return [(x + k * w, x + (k + 1) * w) for k in range(-3, 3) if k % 2 == parity], y - 4.6 * 64, y + 4.6 * 64

    def pulse(self, g, move, parity, rest):
        bands, top, bottom = self.strips(g, parity)
        self.begin(g, move, Bands(bands, top, bottom, g.pet, g.t, move, leste.STRIP * 64), rest)

    def sign(self, g):
        x, _ = vale_point(leste.SURGE)
        self.parity = floor((g.pet.x - x) / (leste.STRIP * 64)) % 2
        self.beat = 1
        self.pulse(g, VOLTS, self.parity, 9)
        g.wild.look(V(0, 1))
        g.msg('Descarga!   •   Troque de faixa com Espaço e volte antes do segundo choque')
        return True

    def act(self, g):
        if self.cut(g) or g.t < self.lane.impact:
            return
        self.splash = self.lane, g.t
        if self.beat == 1:
            self.beat = 2
            wait = max(2.9, rules.SLIP * g.tempo + .15)
            self.pulse(g, replace(VOLTS, impact=wait, release=wait - .3), 1 - self.parity, EXPOSED)
        else:
            self.open_up(g)


class _SouthLeader(Duel):
    """Líderes do Centro-Sul & Liga Pokémon com golpe assinatura em faixas na arena."""
    sturdy = .1
    thick = 1.75, 1.35
    center_attr = 'ERIKA_CENTER'
    move_id = 'solar_beam'
    move_name = 'Tempestade de Pétalas'
    move_el = 'grass'
    move_power = 34
    warn_text = 'Golpe assinatura!   •   Saia da faixa com Espaço'

    def sign(self, g):
        from vale.world import sul
        x, y = vale_point(getattr(sul, self.center_attr))
        edges = [x + k * 64 for k in (-3.92, -1.3, 1.3, 3.92)]
        mine = min(2, max(0, sum(g.pet.x > e for e in edges[1:3])))
        safe = 1 if mine != 1 else g.roll.choice((0, 2))
        bands = [(edges[i], edges[i + 1]) for i in range(3) if i != safe]
        base = MOVES_BY_ID.get(self.move_id, TIDE)
        mv = replace(base, name=self.move_name, power=self.move_power, element=self.move_el,
                     release=1.05, impact=1.45, sustain=.25, recovery=.4)
        tg = Bands(bands, y - 4.4 * 64, y + 4.4 * 64, g.pet, g.t, mv, 2.6 * 64)
        tg.slack = 8
        self.begin(g, mv, tg, EXPOSED)
        g.wild.look(V(0, 1))
        g.msg(self.warn_text)
        return True

    def act(self, g):
        if not self.cut(g) and g.t >= self.lane.impact:
            self.splash = self.lane, g.t
            self.open_up(g)


class Erika(_SouthLeader):
    ace = 'vileplume'
    center_attr = 'ERIKA_CENTER'
    move_id = 'solar_beam'
    move_name = 'Tempestade de Pétalas'
    move_el = 'grass'
    move_power = 34
    warn_text = 'Tempestade de Pétalas!   •   Esquive para a faixa livre com Espaço'


class Sabrina(_SouthLeader):
    ace = 'alakazam'
    center_attr = 'SABRINA_CENTER'
    move_id = 'psychic'
    move_name = 'Psicocinese'
    move_el = 'psychic'
    move_power = 38
    warn_text = 'Psicocinese!   •   Saia das faixas psíquicas com Espaço'


class Koga(_SouthLeader):
    ace = 'weezing'
    center_attr = 'KOGA_CENTER'
    move_id = 'sludge_bomb'
    move_name = 'Névoa Tóxica'
    move_el = 'poison'
    move_power = 40
    warn_text = 'Névoa Tóxica!   •   Esquive para a faixa limpa com Espaço'


class Blaine(_SouthLeader):
    ace = 'arcanine'
    center_attr = 'BLAINE_CENTER'
    move_id = 'fire_blast'
    move_name = 'Erupção'
    move_el = 'fire'
    move_power = 44
    warn_text = 'Erupção Vulcânica!   •   Esquive para o corredor frio com Espaço'


class Lance(_SouthLeader):
    ace = 'dragonite'
    sturdy = .08
    thick = 2.0, 1.5
    center_attr = 'LANCE_CENTER'
    move_id = 'dragon_pulse'
    move_name = 'Fúria do Dragão'
    move_el = 'dragon'
    move_power = 50
    warn_text = 'Fúria do Dragão!   •   Domine a esquiva com Espaço'


LEADERS = dict(
    pewter=Brock, cerulean=Misty, vermilion=Surge,
    celadon=Erika, saffron=Sabrina, fuchsia=Koga, cinnabar=Blaine, indigo=Lance,
)


def vale_point(c):
    from vale.world import vale
    return vale.point(*c)


def hall(g):
    """Ginásio da conversa aberta."""
    return getattr(g, 'hall', None) or 'pewter'


def advice(g):
    """Dica conforme os golpes que a equipe já conhece."""
    from vale.gameplay import party
    from vale.gameplay.skills import BOOKS
    from vale.gameplay.tactics import type_multiplier
    cfg = GYMS[hall(g)]
    for key in party.roster(g):
        profile = party.stats(g, key)[0]
        for skill in BOOKS[profile.form]:
            if skill.move.power > 0 and skill.level <= profile.level and type_multiplier(skill.move.element, cfg['weak']) > 1:
                return f'{profile.form.capitalize()} tem vantagem com {skill.name}.'
    return cfg['need']


def start(g, key=None):
    g.hall = key or hall(g)
    duel.start(g, LEADERS[g.hall](g, g.hall))


def leave(g):
    """Fecha o painel. A experiência da insígnia entra depois da cerimônia."""
    badge = g.trial == 'badge'
    g.trial = None
    g.audio('dismiss')
    if badge:
        g.earn(GYMS[hall(g)]['xp'])
