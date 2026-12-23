"""Histórias dos moradores: do começo ao fim, com todas as escolhas, uma vez só e sem perder o avanço."""
import json
import os
import sys
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / 'src')]
import pygame as p
from pygame import Vector2 as V

from vale.game import Game, ensure_display
from vale.gameplay import career, contracts, gear, stories
from vale.gameplay.pokemon import xp_for_level
from vale.gameplay.progress import Growth
from vale.net import ledger
from vale.ui import atlas, goals, tale
from vale.world import indoors, vale

ensure_display()
folder = TemporaryDirectory()
save = Path(folder.name) / 'save.json'


def play(path=None, level=20, pr=None):
    if pr is None:
        pr = Growth.begin(path, 'squirtle')
        pr.instances['squirtle'].xp_total = pr.total['squirtle'] = xp_for_level(level)
        pr.lesson = None
        pr.refresh()
    g = Game(pr, tactical=True)
    g.audio = lambda *_: None
    vale.start(g)
    g.hour = 11.
    return g


def stand(g, at):
    """Chega perto de um ponto por chão livre."""
    spot = next(at + V(0, r).rotate(a) for r in (46, 60, 74) for a in range(0, 360, 30) if g.field.free(at + V(0, r).rotate(a)))
    vale.arrive(g, spot)
    g.step(1 / 30, V())


def reach(g, q):
    """Vai até o lugar da etapa e aperta Enter, como um jogador."""
    s = stories.step_of(g, q)
    if s.beat:
        vale.arrive(g, vale.point(80, -41))
        while stories.step_of(g, q) is s:
            before = stories.kills(g, q)
            stories.victory(g, 'geodude')
            assert stories.kills(g, q) == before
            stories.victory(g, s.beat[0])
        return False
    if s.room:
        vale.arrive(g, vale.door(s.room))
        g.keydown(p.K_RETURN)
        assert g.room == s.room, (g.room, s.room)
        g.indoor = V(550, 420)
        g.draw()
    elif s.who in g.residents:
        stand(g, g.residents[s.who][1])
    elif s.who:
        for _ in range(12):
            g.step(1 / 30, V())
        vera = next(t for t in g.travelers if t.key == s.who)
        stand(g, stories.where(g, q))
        assert vera.pos and vera.pos.distance_to(g.pos) < 90
    else:
        stand(g, stories.vpoint(s.spot))
    if s.night:
        g.hour = 21.
    g.keydown(p.K_RETURN)
    assert g.tale and g.tale.story is q and g.window(), (q.key, stories.stage(g, q))
    return True


def finish(g, pick):
    """Lê as falas e escolhe `pick` quando há escolha."""
    for _ in range(30):
        if not g.tale:
            return
        g.draw()
        t = g.tale
        g.keydown(p.K_1 + pick if t.deciding else p.K_RETURN)
    raise AssertionError('conversa sem fim')


def tell(g, q, picks, reload=False):
    picks = list(picks)
    while not stories.done(g, q):
        s, n = stories.step_of(g, q), stories.stage(g, q)
        if reach(g, q):
            finish(g, picks.pop(0) if s.choices and s.choices is not stories.ACCEPT else 0)
            if g.room:
                g.keydown(p.K_ESCAPE)
        g.hour = 11.
        assert stories.stage(g, q) == n + 1, (q.key, n)
        assert g.trip is None if stories.done(g, q) else g.trip and g.trip.name == q.title
        if reload:
            pr = Growth(g.progress.path)
            assert pr.cleared == g.progress.cleared
            g = play(pr=pr)
            assert stories.stage(g, q) == n + 1
            g.trip = None
            stories.guide(g, q) if not stories.done(g, q) else None
    return g


# A tabela: lugares livres, destinos, gente com fala, prêmio possível e tudo cabe no texto do servidor.
g = play()
world = vale.world()
places = {q[0] for q in atlas.PLACES}
from vale.actors.actors import RIGS
from vale.world import travelers
for q in stories.STORIES:
    assert q.city in places and q.giver in stories.CAST and q.prizes[-1].flag == ''
    flags = {c.flag for s in q.steps for c in s.choices if c.flag}
    assert flags and all(k.flag in flags for k in q.prizes[:-1]), q.key
    assert all(len(stories.mark(q, f)) <= 60 for f in flags)
    for s in q.steps:
        assert sum(map(bool, (s.who, s.room, s.spot, s.beat))) == 1, (q.key, s.goal)
        for line in (*s.lines, *s.short, *(x for c in s.choices for x in c.lines)):
            assert not line[0] or line[0] in stories.CAST
            assert len(line) < 3 or line[2].lstrip('!') in flags
        if s.spot:
            at = vale.point(*s.spot)
            assert world.free(at) and any(world.free(at + V(0, 60).rotate(a)) for a in range(0, 360, 30))
        if s.who:
            assert s.who in g.residents or s.who in travelers.LINES, s.who
        if s.room:
            assert indoors.tables()[s.room]['who'] in RIGS
    for k in q.prizes:
        assert stories.reward(k)
        for i, n in k.items:
            assert isinstance(i, int) or gear.slots()[i]
    for key, text in q.after.items():
        assert key in stories.CAST and (isinstance(text, str) or '' in text)

career.grow = lambda *_: None       # o nível de treinador também paga moedas: aqui só conta o prêmio

# Todas as histórias, com todas as combinações de escolha.
for q in stories.STORIES:
    asks = [range(len(s.choices)) for s in q.steps if s.choices and s.choices is not stories.ACCEPT]
    got = set()
    for i, picks in enumerate(product(*asks)):
        g = play(save if i == 0 else None)
        pr = g.progress
        pr.pack[stories.BERRY] = 6
        coins = pr.pack[4]
        g = tell(g, q, picks, reload=i == 0)
        pr = g.progress
        k = stories.prize(g, q)
        assert pr.pack[4] == coins + k.coins, q.key
        got.add(k)
        if k.stone:
            assert pr.stone_count(k.stone) == 1
        used = {'encomenda': 3, 'caterpie': 1 - picks[0]}.get(q.key, 0)
        assert pr.pack[stories.BERRY] == 6 - used, (q.key, picks, pr.pack[stories.BERRY])
        # Acabou: o prêmio não se repete e quem participou lembra da história.
        for who in q.after:
            if who in g.residents:
                pack = list(pr.pack)
                stand(g, g.residents[who][1])
                g.message = ''
                g.keydown(p.K_RETURN)
                if g.tale:      # outra história da mesma pessoa
                    g.tale = None
                assert pr.pack == pack
        assert ledger.words(sorted(pr.cleared), 400), 'o servidor aceita as marcas'
    assert got == set(q.prizes), (q.key, 'todo prêmio se alcança')

# As marcas e o prêmio passam pela conferência do servidor.
pr = Growth.begin(Path(folder.name) / 'conta.json', 'squirtle')
born = json.loads(Path(pr.path).read_text())
pr.lesson = None
g = play(pr=pr)
pr.pack[stories.BERRY] = 3
g = tell(g, stories.BY_KEY['encomenda'], [0])
pr.save()
grown = json.loads(Path(pr.path).read_text())
assert not ledger.sound(ledger.renew(grown)), ledger.sound(ledger.renew(grown))
assert not ledger.excess(ledger.renew(born), ledger.renew(grown), 300)

# Recusar não começa nada. Fechar no meio não perde nem adianta.
g = play()
q = stories.BY_KEY['encomenda']
reach(g, q)
finish(g, 1)
assert stories.stage(g, q) == 0 and not g.trip
reach(g, q)
g.keydown(p.K_ESCAPE)
assert not g.tale and stories.stage(g, q) == 0
reach(g, q)
finish(g, 0)
reach(g, q)
g.keydown(p.K_RETURN)
assert g.tale.deciding
g.keydown(p.K_ESCAPE)
assert g.tale, 'uma decisão sem "Agora não" espera a resposta'
g.keydown(p.K_1)
assert stories.stage(g, q) == 2 and stories.chose(g, q, 'verdade')
g.keydown(p.K_ESCAPE)
assert not g.tale and stories.stage(g, q) == 2
# Faltam frutas: a moradora avisa e nada é cobrado.
g.progress.pack[stories.BERRY] = 2
reach(g, q)
assert g.tale.finish is None
finish(g, 0)
assert stories.stage(g, q) == 2 and g.progress.pack[stories.BERRY] == 2

# Sem fruta, essa escolha não vale. O mouse serve igual ao teclado.
q = stories.BY_KEY['caterpie']
g.progress.pack[stories.BERRY] = 0
g.progress.cleared |= {stories.mark(q, i) for i in range(3)}
reach(g, q)
g.keydown(p.K_1)
assert g.tale.deciding
g.click(V(tale.PICKS[1].center), 1)
assert stories.chose(g, q, 'calma')
g.click(V(tale.NEXT.center), 1)
assert not g.tale and stories.stage(g, q) == 4

# O Caterpie segue os passos de Kaio, sem atravessar parede nem ficar para trás.
g.step(1 / 30, V())
assert g.friend.species == 'caterpie'
way, moved = 0, g.friend.pos.copy()
start = g.pos.copy()
g.trip = atlas.trip(q.title, g.pos, stories.where(g, q))
for i in range(900):
    d = g.trip.ahead(g.pos) - g.pos if g.trip else V()
    g.step(1 / 30, d)
    way = max(way, g.friend.pos.distance_to(g.pos))
    assert world.free(g.friend.pos), g.friend.pos
assert g.pos.distance_to(start) > 900 and way < 260 and g.friend.pos.distance_to(moved) > 700, (g.pos.distance_to(start), way)

# De dia o cais fica quieto. No modo sozinho dá para esperar, e o Lapras só vem quando é chamado.
q = stories.BY_KEY['cancao']
g = play()
g.progress.cleared |= {stories.mark(q, i) for i in range(3)}
stand(g, stories.vpoint(q.steps[3].spot))
g.hour = 11.
g.keydown(p.K_RETURN)
assert g.tale.finish is None and [c.flag for c in g.tale.choices] == ['wait', None]
g.keydown(p.K_1)
assert g.hour == 20 and g.tale.finish and g.tale.deciding
g.step(1 / 30, V())
assert [s for _, s, _ in stories.figures(g)] == ['lapras'] and 'cancao' in g.extras
g.tale = None
assert not stories.figures(g)
g.progress.cleared |= {stories.mark(q, i) for i in range(5)}
assert stories.figures(g) and (setattr(g, 'hour', 11.) or not stories.figures(g))

# Conversa aberta para o mundo no modo sozinho, e nenhuma história aparece em luta, desafio ou aula.
g = play()
reach(g, stories.BY_KEY['encomenda'])
t = g.t
for _ in range(10):
    g.step(1 / 30, V(1, 0))
assert g.t == t
g.tale = None
g.progress.lesson = 0
assert not stories.current(g) and not stories.talk(g, 'courier')
assert not stories.open_(Game(Growth(), tactical=True)), 'a equipe de simulação não tem histórias'

# Só conta quem caiu no Monte Lua, pelo mesmo caminho dos contratos.
g = play()
q = stories.BY_KEY['lanterna']
g.progress.cleared.add(stories.mark(q, 0))
foe = 'zubat', 15
vale.arrive(g, vale.point(80, -41))
contracts.victory(g, foe, 1, 1, False)
assert stories.kills(g, q) == 0
contracts.victory(g, foe, 1, 1, True)
assert stories.kills(g, q) == 1

# Sair da gruta por viagem ou desmaio refaz a seta, sem travar o desenho.
g.trip = atlas.trip('Teste', g.pos, vale.point(83, -53))
assert g.trip.inner
vale.arrive(g, vale.point(12, 20))
g.draw()
g.step(1 / 30, V())
assert g.trip and not g.trip.inner

# Janela de histórias: aba, escolha e seta.
g = play()
goals.show(g)
g.draw()
g.click(V(goals.TABS[1].center), 1)
assert g.goal_tab == 1
for i in range(len(stories.STORIES)):
    g.click(V(goals.chapter(i).center), 1)
    g.draw()
    assert g.tale_row == i
g.keydown(p.K_RETURN)
assert g.goals is None and g.trip.name == stories.STORIES[-1].title
print('OK histórias')
