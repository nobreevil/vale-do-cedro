"""Carreira do treinador: nível, vocação por tipo e ofício.

Tudo fica no diário (`contracts.Journal`) e é lido pelo jogo e pelo servidor, sem pygame.
O nível vem da experiência somada de todas as lutas. A vocação fortalece dois tipos e não
vale em duelos entre jogadores. O ofício melhora com a prática, uma ação de cada vez.
"""
from dataclasses import dataclass

TIERS = (10, 25, 45, 70, 100)       # níveis em que a patente sobe
RANKS = ('Aprendiz', 'Veterano', 'Especialista', 'Mestre', 'Lenda')
POWER = .03                         # dano a mais por patente, e metade disso em defesa
CRAFT_LEVEL = 15
STEPS = (0, 40, 150, 400, 1000)     # prática que cada grau do ofício pede
VIGOR, PER_LEVEL, VIGOR_MAX = 100, 1.5, 250
PACE, PACE_MAX = .0015, .15
SWITCH = dict(vocation=5000, craft=3000)     # a primeira escolha é de graça
PURSE = 25                          # moedas por nível ganho, vezes o nível


@dataclass(frozen=True)
class Vocation:
    key: str
    name: str
    types: tuple
    motto: str


@dataclass(frozen=True)
class Craft:
    key: str
    name: str
    gain: float         # efeito por grau
    text: str           # o que melhora
    how: str            # como praticar
    give: tuple         # (item, quantidade) gastos na receita
    cost: int
    get: tuple


VOCATIONS = (
    Vocation('brasa', 'Brasa', ('fire', 'dragon'), 'Quem doma o calor não recua.'),
    Vocation('mare', 'Maré', ('water', 'ice'), 'Calma na superfície, força no fundo.'),
    Vocation('raiz', 'Raiz', ('grass', 'bug'), 'O que cresce devagar não cai.'),
    Vocation('trovao', 'Trovão', ('electric', 'steel'), 'Primeiro o clarão, depois o susto.'),
    Vocation('montanha', 'Montanha', ('rock', 'ground'), 'Firme mesmo quando o chão treme.'),
    Vocation('vendaval', 'Vendaval', ('flying', 'normal'), 'Sempre em movimento.'),
    Vocation('punho', 'Punho', ('fighting', 'dark'), 'Treino todo dia, desculpa nenhuma.'),
    Vocation('mente', 'Mente', ('psychic', 'fairy'), 'A luta se decide antes do golpe.'),
    Vocation('sombra', 'Sombra', ('ghost', 'poison'), 'Ninguém vê chegar.'),
)
# Itens pela posição na mochila: 0 Poké Ball, 1 Poção, 2 Éter, 3 Fruta, 5 Great Ball, 6 Ultra Ball.
CRAFTS = (
    Craft('rastreador', 'Rastreador', .04, 'chance de captura', 'Lance Pokébolas nos corpos.', (5, 2), 50, (6, 1)),
    Craft('coletor', 'Coletor', .06, 'moedas do saque', 'Recolha o saque das caçadas.', (3, 4), 0, (0, 3)),
    Craft('medico', 'Médico', .10, 'cura das Poções', 'Use Poções e Frutas.', (3, 3), 20, (1, 2)),
    Craft('criador', 'Criador', .03, 'experiência das lutas', 'Vença selvagens com a equipe.', (1, 2), 0, (2, 1)),
)
BY_KEY = {q.key: q for q in VOCATIONS + CRAFTS}


def tier(level):
    """Patente de 0 a 5."""
    return sum(level >= n for n in TIERS)


def vocation(journal):
    q = BY_KEY.get(journal.vocation)
    return q if isinstance(q, Vocation) else None


def craft(journal):
    q = BY_KEY.get(journal.craft)
    return q if isinstance(q, Craft) else None


def rank(journal, key=None):
    """Grau do ofício, de 1 a 5."""
    done = journal.practice.get(key or journal.craft, 0)
    return sum(done >= n for n in STEPS)


def title(journal):
    q = vocation(journal)
    return f'{RANKS[tier(journal.level) - 1]} da vocação {q.name}' if q and tier(journal.level) else 'Treinador do Vale'


# ----- efeitos ---------------------------------------------------------------
def power(journal, element):
    """Multiplicador do dano dos golpes do tipo da vocação."""
    q = vocation(journal)
    return 1 + POWER * tier(journal.level) if q and element in q.types else 1.


def guard(journal, element):
    """Multiplicador do dano recebido de golpes do tipo da vocação."""
    q = vocation(journal)
    return 1 - POWER / 2 * tier(journal.level) if q and element in q.types else 1.


def skill(journal, key):
    """Multiplicador do ofício, 1 para quem tem outro."""
    q = craft(journal)
    return 1 + q.gain * rank(journal) if q and q.key == key and journal.level >= CRAFT_LEVEL else 1.


def vigor(journal):
    """Vida do próprio treinador."""
    return min(VIGOR_MAX, round(VIGOR + PER_LEVEL * (journal.level - 1)))


def pace(journal):
    """Corrida mais rápida com o nível."""
    return 1 + min(PACE_MAX, PACE * (journal.level - 1))


# ----- escolhas --------------------------------------------------------------
def price(journal, kind):
    return SWITCH[kind] if getattr(journal, kind) else 0


def refusal(journal, coins, q):
    """Motivo para não poder escolher agora, ou ''."""
    kind = 'vocation' if isinstance(q, Vocation) else 'craft'
    need = TIERS[0] if kind == 'vocation' else CRAFT_LEVEL
    if getattr(journal, kind) == q.key:
        return 'Já é a sua escolha'
    if journal.level < need:
        return f'Treinador no nível {need}'
    if coins < price(journal, kind):
        return f'Trocar custa {price(journal, kind)} moedas'
    return ''


def choose(progress, q):
    """Adota a vocação ou o ofício. A prática de cada ofício fica guardada."""
    from vale.gameplay.economy import COIN_IDX
    j, kind = progress.journal, 'vocation' if isinstance(q, Vocation) else 'craft'
    if refusal(j, progress.pack[COIN_IDX], q):
        return False
    progress.pack[COIN_IDX] -= price(j, kind)
    setattr(j, kind, q.key)
    progress.save()
    return True


def practice(progress, key, n=1):
    """Conta a prática do ofício em uso. Devolve True quando o grau sobe."""
    j = progress.journal
    if j.craft != key or j.level < CRAFT_LEVEL:
        return False
    before = rank(j)
    j.practice[key] = min(STEPS[-1], j.practice.get(key, 0) + n)
    return rank(j) > before


def lack(progress):
    """O que falta para a receita do ofício, ou ''."""
    from vale.gameplay.economy import COIN_IDX
    q = craft(progress.journal)
    if not q:
        return 'Escolha um ofício'
    if progress.pack[q.give[0]] < q.give[1]:
        return 'Faltam itens'
    return 'Faltam moedas' if progress.pack[COIN_IDX] < q.cost else ''


def prepare(progress):
    from vale.gameplay.economy import COIN_IDX
    if lack(progress):
        return False
    q = craft(progress.journal)
    progress.pack[q.give[0]] -= q.give[1]
    progress.pack[COIN_IDX] -= q.cost
    progress.pack[q.get[0]] += q.get[1]
    progress.save()
    return True


# ----- no jogo ---------------------------------------------------------------
def learn(g, key, n=1):
    """Prática durante o jogo, com aviso quando o grau sobe."""
    if not g.legacy and practice(g.progress, key, n):
        q = BY_KEY[key]
        g.audio('won')
        g.journal.add(f'{q.name} no grau {rank(g.progress.journal)}', 'up')
        g.msg(f'{q.name} no grau {rank(g.progress.journal)}   •   +{round(100 * q.gain * rank(g.progress.journal))}% de {q.text}')


def grow(g, before):
    """O treinador subiu de nível: prêmio em moedas, fôlego cheio e aviso do que abriu."""
    from vale.gameplay.economy import COIN_IDX
    from pygame import Vector2 as V
    level = g.progress.journal.level
    if level <= before:
        return
    prize = sum(PURSE * n for n in range(before + 1, level + 1))
    g.progress.pack[COIN_IDX] += prize
    if g.vigor:
        g.vigor = vigor(g.progress.journal)
    g.journal.add(f'Treinador no nível {level}, +{prize} moedas', 'up')
    g.popup(g.pos - V(0, g.hero.rig.tag + 34), f'TREINADOR NV. {level}', 'ffd95e', 22, 1.8)
    if before < TIERS[0] <= level:
        g.msg('Você já pode escolher uma vocação   •   F9    Carreira')
    elif before < CRAFT_LEVEL <= level:
        g.msg('Você já pode aprender um ofício   •   F9    Carreira')
    elif vocation(g.progress.journal) and tier(level) > tier(before):
        g.msg(f'Nova patente: {title(g.progress.journal)}')
