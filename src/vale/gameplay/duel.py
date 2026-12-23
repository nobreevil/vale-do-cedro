"""Duelos com treinadores: convite, equipe em ondas, prêmio único e revanche.

O adversário usa WildSpawn, IA e golpes dos selvagens. `field` diz quantos Pokémon
entram ao mesmo tempo. gym.py estende este duelo com as regras de cada líder.
"""
from pygame import Vector2 as V
from vale.gameplay import economy, mob, rules
from vale.gameplay.wildlife import Territory

LEAVE = 640         # Kaio se afastou tanto do duelo que desistiu
BULK = 1.35         # Pokémon treinado aguenta mais que um selvagem do mesmo nível
TRAINERS = {
    'nico': dict(
        who='nico', leader='Nico', role='Caçador de insetos', team=(('weedle', 11), ('butterfree', 12)), field=1,
        coins=180, xp=60, kaio=(34.4, -55.6), pet=(35.9, -56), foe=((39.3, -56.1),),
        offer='Achei os insetos mais bonitos da Floresta de Viridian! Quer ver como eles lutam?',
        again='Treinei meus insetos desde a última vez. Vamos de novo?',
        lost='Uau! Seu time é muito mais rápido que a minha rede.'),
    'lara': dict(
        who='lara', leader='Lara', role='Trilheira', team=(('pidgey', 12), ('jigglypuff', 12)), field=2,
        coins=240, xp=90, kaio=(37.7, -61.5), pet=(39.1, -61.2), foe=((42.6, -62), (42.3, -60.7)),
        offer='Eu envio meus dois Pokémon juntos. Golpes em área ajudam bastante!',
        again='Pidgey e Jigglypuff estão mais entrosados. Topa outra luta em dupla?',
        lost='Você acertou os dois de uma vez! Preciso separar melhor a minha dupla.'),
    'tadeu': dict(
        who='tadeu', leader='Tadeu', role='Montanhista', team=(('geodude', 13), ('machop', 14)), field=1,
        coins=320, xp=120, kaio=(40.6, -65.9), pet=(39.6, -66.7), foe=((36.2, -67),),
        offer='Quem sobe a montanha precisa de fôlego. Mostre que a sua equipe aguenta!',
        again='A montanha não cansa, e eu também não. Quer mais uma?',
        lost='Isso é que é fôlego! O Monte Lua vai ser fácil para você.'),
    'ivo': dict(
        who='ivo', leader='Ivo', role='Espeleólogo', team=(('zubat', 14), ('onix', 15)), field=1,
        coins=360, xp=140, kaio=(81, -41.5), pet=(82.6, -41.2), foe=((86.6, -41.5),),
        offer='Conheço cada eco desta galeria. Quer descobrir o que se esconde no escuro?',
        again='Onix cavou um túnel novo. Vamos estrear com outro duelo?',
        lost='Nem o eco respondeu desta vez! Siga os braseiros até o lago.'),
    'dalia': dict(
        who='dalia', leader='Dália', role='Naturalista', team=(('paras', 16), ('sandshrew', 16)), field=2,
        coins=420, xp=170, kaio=(76, -51.6), pet=(77.6, -51.5), foe=((81.6, -52.1), (81.3, -50.9)),
        offer='Estudo quem vive no lago. Paras e Sandshrew sempre lutam juntos. Aceita?',
        again='Anotei tudo da última luta. Vamos conferir se funciona?',
        lost='Que anotações! À noite, vá devagar ao salão e veja as Clefairy.'),
    'bruna': dict(
        who='bruna', leader='Bruna', role='Observadora de aves', team=(('pidgeotto', 18), ('fearow', 20)), field=1,
        coins=620, xp=260, kaio=(58.2, 57), pet=(59.6, 57.2), foe=((63, 56.8),),
        offer='Da ponte dá para ver todo o bando. Quer conhecer os meus dois melhores?',
        again='O vento está bom hoje. Vamos voar mais uma vez?',
        lost='Que pontaria! Siga o cabo: a casa do Bill fica no fim da trilha.'),
    'caue': dict(
        who='caue', leader='Cauê', role='Mochileiro', team=(('ekans', 18), ('sandshrew', 18), ('nidorino', 19)), field=2,
        coins=700, xp=300, kaio=(68.7, 59.6), pet=(68, 58.7), foe=((64.4, 58.2), (64.2, 56.8)),
        offer='Viajo com três parceiros e nunca deixo dois parados. Encara?',
        again='Agora eles dormiram bem. Outra luta?',
        lost='Certo, você viaja melhor do que eu!'),
    'gil': dict(
        who='gil', leader='Gil', role='Pescador', team=(('goldeen', 18), ('poliwhirl', 20)), field=1,
        coins=760, xp=320, kaio=(68.6, 65.2), pet=(70, 65.2), foe=((74, 65.2),),
        offer='A Misty me ensinou a pescar treinadores distraídos. Mordeu a isca?',
        again='Peguei o jeito da correnteza. Quer tentar de novo?',
        lost='Escapou da rede! A Misty vai gostar de conhecer você.'),
}
BRIDGE = ('bruna', 'caue', 'gil')


def beaten(progress, key):
    return f'duel_{key}' in progress.cleared


class Duel:
    theme = 'treinador'
    gym = False
    live = False        # True no duelo entre jogadores, ver net/versus.py

    def __init__(self, g, key, cfg=None):
        self.key, self.cfg = key, cfg or TRAINERS[key]
        self.phase, self.age, self.index = 'intro', 0., 0
        self.foes, self.spots = [], []
        self.first = not beaten(g.progress, key)
        self.exposed = 0.

    @property
    def foe(self):
        return self.foes[0] if self.foes else None

    @property
    def wave(self):
        return self.cfg['team'][self.index:self.index + self.cfg['field']]

    @property
    def fallen(self):
        return self.index + (sum(not sp.alive for sp in self.foes) if self.phase == 'fight' else 0)

    def step(self, g, dt):
        self.age += dt
        if self.phase == 'intro':
            if not self.spots and self.age >= .5:
                self.enter(g)
            if self.age >= 1.:
                self.phase, self.age = 'send', 0.
                g.audio('toss')
            return
        if self.away(g):
            self.close(g)
            g.audio('dismiss')
            g.msg(f"Você deixou o duelo   •   {self.cfg['leader']} continua por aqui")
        elif self.phase == 'send':
            if self.age >= 1.1:
                self.send(g)
        elif self.phase == 'fight':
            self.act(g)
            if not any(sp.alive for sp in self.foes):
                self.index += len(self.foes)
                self.phase = 'send' if self.index < len(self.cfg['team']) else 'won'
                self.age = -1.1 if self.phase == 'send' else 0.
        elif self.phase == 'won' and self.age >= 1.3 and g.life:
            self.win(g)

    def act(self, g):
        """Regras próprias de cada líder durante a luta."""

    def special(self, g):
        return False

    def endure(self, g, amount):
        return amount

    def away(self, g):
        return g.pos.distance_to(self.spots[0]) > LEAVE

    def enter(self, g):
        from vale.world import vale
        vale.arrive(g, vale.point(*self.cfg['kaio']))
        g.pet = vale.point(*self.cfg['pet'])
        self.spots = [vale.point(*q) for q in self.cfg['foe']]
        g.residents[self.cfg['who']][1].update(vale.point(*vale.SPECIAL[self.cfg['who']][:2]))
        g._cam_pos = g._cam_target()
        for actor, pos in ((g.hero, g.pos), (g.companion, g.pet)):
            actor.look(self.spots[0] - pos)

    def send(self, g):
        from vale.gameplay.pokemon import default_ivs
        from vale.gameplay.spawns import WildSpawn
        self.foes = []
        for i, (species, level) in enumerate(self.wave):
            n = self.index + i
            sp = WildSpawn(dict(id=f'duel_{self.key}_{n}', species=species, level_range=(level, level),
                                route=[tuple(self.spots[i])], temper='territorial'), 700 + n, g.roll)
            sp.trainer = self.cfg['leader']
            sp.shiny = False
            sp.traits.update(shiny=False, ivs=default_ivs(18), nature='Dócil')
            sp.max_hp = sp.hp = round(rules.wild_top(level) * self.bulk(species))
            sp.ai.profile = Territory(notice=0, radius=900, reach=255, flee_health=0, cadence=3.3, leash=False)
            sp.actor.look(g.pet - sp.pos)
            self.foes.append(sp)
            g.spawns.spawns.append(sp)
        g.spawns.focus(g, self.foes[0])
        g.target_locked = g.active = True
        g.next = g.t + 1.6
        for sp in self.foes[1:]:
            mob.enter(g, sp)
        g.audio('release')
        g.msg(f"{self.cfg['leader']} enviou {' e '.join(q[0].capitalize() for q in self.wave)}!")
        self.phase, self.age = 'fight', 0.

    def bulk(self, species):
        return BULK

    def win(self, g):
        self.phase = 'done'
        g.duel = None
        g.trial = 'beaten' if self.first else 'rematch'
        if self.first:
            g.progress.cleared.add(f'duel_{self.key}')
            economy.add_coins(g.progress, self.cfg['coins'])
            g.progress.save()
        g.audio('won')

    def close(self, g):
        """Encerra sem vitória e recolhe os Pokémon do adversário."""
        if g.spawns.selected in self.foes:
            g.spawns.release(g)
        for sp in self.foes:
            g.statuses.clear(sp)
            if sp in g.spawns.spawns:
                g.spawns.spawns.remove(sp)
        g.duel = None


def invite(g, key):
    g.rival = key
    g.trial = 'dare'
    g.audio('open')


def start(g, duel=None):
    mob.scatter(g)
    g.trial = None
    g.duel = duel or Duel(g, g.rival)
    g.goal = g.trip = None
    g.bag = False
    g.audio('accept')


def leave(g):
    """Fecha a conversa. A experiência da primeira vitória entra depois dela."""
    prize = g.trial == 'beaten'
    g.trial = None
    g.audio('dismiss')
    if prize:
        g.earn(TRAINERS[g.rival]['xp'])
