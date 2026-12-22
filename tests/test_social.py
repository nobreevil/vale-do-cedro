"""Grupo e troca entre jogadores: regras do servidor, queda no meio da troca e telas."""
import _bootstrap
import copy
import json
from pathlib import Path
import tempfile
import time

from vale.net import ledger, protocol as net, social
from vale.net.link import Link
from vale.net.server import Host
from vale.net.world import World

from vale.game import Game, Growth, V, ensure_display, p
from vale.gameplay import session
from vale.net.online import Online
from vale.ui import chat, focus, interface as ux, people, trade
from vale.world import vale

ensure_display()
GOOD = dict(p=[0, 0], q=[0, 0], f=2, g=1, w=0, u=0, r='', k='squirtle', l=5, s=0, a=1, h=100, m='')

# ----- forma das ofertas
ok = dict(mon=['a'], pack={'4': 10}, stones={'fire_stone': 1})
assert social.clean_offer(ok) == ok
for bad in (None, {}, ok | dict(mon=['a', 'a']), ok | dict(mon=list('abcde')), ok | dict(pack={'4': 0}), ok | dict(pack={'4': -5}), ok | dict(pack={'99': 1}),
            ok | dict(pack={'x': 1}), ok | dict(pack={'4': 1.5}), ok | dict(pack={'4': True}), ok | dict(stones={'fire_stone': 10 ** 9}),
            ok | dict(stones={f's{i}': 1 for i in range(11)}), ok | dict(mon=[7])):
    assert social.clean_offer(bad) is None, bad

# ----- grupo, só o servidor
w, box = World(seed=5, hour=12), {}


def enter(name, x, y, **more):
    box[name] = []
    me = w.join(name, net.PLAIN, box[name].append)
    assert w.receive(me, dict(t='state', s=GOOD | dict(p=[x, y], q=[x, y]) | more))
    return me


def got(name, kind):
    return [m for m in box[name] if m['t'] == kind]


def wait(seconds):
    for _ in range(round(seconds / .1)):
        w.tick(.1)


def pair(a, b):
    assert w.receive(a, dict(t='ask', kind='group', to=b.id)) and w.receive(b, dict(t='answer', kind='group', to=a.id, yes=True))


wild = next(q for q in w.wilds.all if not q.spec.get('night'))
x, y = wild.spec['home']
a, b, c = enter('Ana', x + 40, y), enter('Beto', x + 90, y), enter('Caio', x + 5000, y)
assert w.receive(b, dict(t='answer', kind='group', to=a.id, yes=True)) and not got('Beto', 'group'), 'ninguém entra sem convite'
assert w.receive(a, dict(t='ask', kind='group', to=b.id)) and got('Beto', 'ask')[-1] == dict(t='ask', kind='group', id=a.id)
w.receive(b, dict(t='answer', kind='group', to=a.id, yes=False))
assert not got('Beto', 'group') and 'recusou' in got('Ana', 'note')[-1]['text']
pair(a, b)
assert got('Ana', 'group')[-1]['who'] == [['Ana', a.id], ['Beto', b.id]] == got('Beto', 'group')[-1]['who']
for bad in (dict(t='ask', kind='x', to=b.id), dict(t='ask', kind='group', to='1'), dict(t='answer', kind='group'), dict(t='agree', rev='1'), dict(t='offer', o=5)):
    assert not w.receive(a, bad), bad
pair(b, c)
w.receive(a, dict(t='say', text='oi grupo', g=1))
assert got('Caio', 'say')[-1]['g'] == 1
wait(1)
assert {q[0] for q in got('Caio', 'mates')[-1]['w']} == {a.id, b.id}, 'vê o grupo mesmo longe'
d, e = enter('Davi', x, y), enter('Eva', x, y)
pair(a, d)
w.receive(a, dict(t='ask', kind='group', to=e.id))
assert 'cheio' in got('Ana', 'note')[-1]['text'] and not got('Eva', 'ask')
w.receive(d, dict(t='part'))
assert got('Davi', 'group')[-1]['who'] == []
# A experiência: quem lutou, quem acompanhou por perto e ninguém de longe.
gen = wild.gen
w.wilds.hurt(a, wild, 'tackle', wild.hp)
last = got('Beto', 'fell')[-1] if got('Beto', 'fell') else None
assert last and last['by'] == [a.id] and sorted(last['group']) == [[a.id, 110], [b.id, 60]], last
# Queda de conexão: o lugar fica guardado por um tempo.
w.leave(b)
assert ['Beto', 0] in got('Ana', 'group')[-1]['who']
b = enter('Beto', x, y)
assert ['Beto', b.id] in got('Ana', 'group')[-1]['who'] == got('Beto', 'group')[-1]['who']
w.leave(b)
wait(social.GRACE + 2)
assert [q[0] for q in got('Ana', 'group')[-1]['who']] == ['Ana', 'Caio']
w.leave(c)
wait(social.GRACE + 2)
assert got('Ana', 'group')[-1]['who'] == [] and not w.social.groups


# ----- dois jogos de verdade
def until(test, seconds=9):
    end = time.monotonic() + seconds
    while not test() and time.monotonic() < end:
        for g in games:
            g.step(1 / 60, V())
        time.sleep(.004)
    return test()


def purse(g):
    pr = g.progress
    return sorted(pr.instances), pr.pack[:], dict(pr.stones)


with tempfile.TemporaryDirectory() as folder:
    host, games = Host('127.0.0.1', 0, folder=Path(folder) / 'mundo'), []

    def play(name, starter, new=True, prepare=None):
        q = Link('127.0.0.1', host.port, name, net.PLAIN, 'senha segura', new)
        end = time.monotonic() + 8
        while q.status == 'connecting' and time.monotonic() < end:
            time.sleep(.01)
        assert q.status == 'on', q.why
        pr = Growth(data=q.progress, sink=q.save) if q.progress else Growth.begin(None, starter, q.save)
        pr.lesson = None
        g = Game(pr, tactical=True)
        g.audio = lambda *k: None
        g.auto_attack = False
        vale.start(g)
        Online(q, name, net.PLAIN).start(g)
        g.link = q
        if q.progress:
            session.restore(g)
        games.append(g)
        return g

    def store(g):
        """Espera o servidor guardar o progresso atual."""
        g.progress.save()
        assert until(lambda: g.link.kept >= g.link.n, 12), g.link.denied

    def tap(g, *keys):
        for k in keys:
            g.keydown(k)

    ana, beto = play('Ana', 'charmander'), play('Beto', 'squirtle')
    ties = ana.net.ties
    assert until(lambda: ana.net.peers and beto.net.peers)
    for g, kind in ((ana, 'pidgey'), (beto, 'rattata')):
        store(g)
        g.mon = g.progress.add_captured(kind, 8, shiny=kind == 'pidgey')[0]
        g.progress.rename(g.mon, 'Vento' if kind == 'pidgey' else 'Dente')
        g.progress.add_stone('fire_stone', 2)
        store(g)

    def ask(kind, a, b):
        people.show(a, b.net.id)
        tap(a, p.K_RETURN if kind == 'group' else p.K_t)
        assert until(lambda: b.net.ties.asks), kind
        a.net.ties.panel = None
        assert people.visible(b)
        b.draw()
        tap(b, p.K_r, p.K_RETURN)

    ask('group', ana, beto)
    assert until(lambda: ties.mates and beto.net.ties.mates) and list(ties.mates) == ['Beto']
    assert until(lambda: ties.near(ana)), 'o grupo está perto'
    ana.draw()
    assert people.rects(ana) and ana.net.chat.top(ana) > people.rects(ana)[-1][1].bottom
    ana.net.say('só nós', True)
    assert until(lambda: any(q[2] == 'group' for q in beto.net.chat.lines))

    # Só a Ana derruba o selvagem: os dois ganham, e só ela recebe o saque.
    assert until(lambda: ana.net.hunt.ready and beto.net.hunt.ready)
    sp = next(q for q in ana.net.hunt.all if q.id == 'campina')
    for me in host.server.world.players.values():
        me.steps.allow = lambda *a: True       # o teste muda os dois de lugar
    for g, off in ((ana, -90), (beto, 90)):
        g.pos = sp.pos + V(off, 0)
        g.pet = g.pos + V(20, 20)
        g.calm_until = g.t + 99
    until(lambda: False, .8)
    was = [(g.progress.total[g.progress.key], len(g.loot)) for g in games]
    top = host.server.world.wilds.all[sp.net]
    host.loop.call_soon_threadsafe(host.server.world.wilds.hurt, host.server.world.named('Ana'), top, 'tackle', top.hp)
    assert until(lambda: all(g.progress.total[g.progress.key] > q[0] for g, q in zip(games, was)))
    gain = [g.progress.total[g.progress.key] - q[0] for g, q in zip(games, was)]
    assert gain[0] > gain[1] and abs(gain[1] / gain[0] - 60 / 110) < .05, gain
    assert len(ana.loot) == was[0][1] + 1 and len(beto.loot) == was[1][1]
    until(lambda: not (ana.active or beto.active or ana.growing is not None or beto.growing is not None), 6)

    ask('trade', ana, beto)
    assert until(lambda: ties.deal and beto.net.ties.deal)
    assert ana.window() and ana.modal() and beto.window()
    A, B = ties.deal, beto.net.ties.deal
    ana.draw()
    assert len(focus.marks) > 3 and not focus.lost(), (focus.marks, focus.lost(), ana.front(), ana.growing)
    assert ana.progress.starter not in trade.mons(ana) and trade.mons(ana) == [ana.mon]
    tap(ana, p.K_RETURN)                                    # oferece o Pidgey
    assert until(lambda: B.theirs['mon']) and B.theirs['mon'][0]['nickname'] == 'Vento'
    tap(ana, p.K_c)
    assert until(lambda: A.ok[0] and B.ok[1])
    tap(beto, p.K_RETURN)
    assert until(lambda: A.theirs['mon'] and not A.ok[0]), 'mudar a oferta desfaz a confirmação'
    tap(beto, p.K_TAB)
    rows = trade.goods(beto)
    beto.net.ties.deal.row = next(i for i, q in enumerate(rows) if q[1] == '4')
    tap(beto, p.K_7, p.K_5)                                 # 75 moedas digitadas
    beto.net.ties.deal.row = next(i for i, q in enumerate(rows) if q[1] == 'fire_stone')
    tap(beto, p.K_RETURN)
    assert until(lambda: A.theirs['pack'] == {'4': 75} and A.theirs['stones'] == {'fire_stone': 1})
    trade.put(beto, 'pack', '4', 10 ** 8)
    assert beto.net.ties.deal.mine['pack']['4'] == beto.progress.pack[4], 'nunca mais do que tem'
    trade.put(beto, 'pack', '4', 75)
    assert until(lambda: A.theirs['pack'] == {'4': 75})
    tap(ana, p.K_c)
    assert not A.ok[0], 'é preciso ver a oferta nova antes'
    # O servidor recusa o que a tela não oferece.
    seat = lambda name: host.server.seats[host.server.accounts.key(name)][2]
    for bad in (dict(mon=[ana.progress.starter], pack={}, stones={}), dict(mon=['nada'], pack={}, stones={}), dict(mon=[], pack={'4': 90000}, stones={})):
        before = len(ana.net.chat.lines)
        ties.send('offer', o=bad)
        assert until(lambda: len(ana.net.chat.lines) > before), bad
    assert until(lambda: A.mine['mon'] == [ana.mon])
    for g in games:
        g.draw()
    was = purse(ana), purse(beto)
    assert until(lambda: trade.ready(ana) and trade.ready(beto))
    tap(ana, p.K_c)
    tap(beto, p.K_c)
    assert until(lambda: A.done and B.done)
    for g in games:
        g.draw()
    now = purse(ana), purse(beto)
    assert ana.mon not in now[0][0] and beto.mon not in now[1][0]
    assert now[0][1][4] == was[0][1][4] + 75 and now[1][1][4] == was[1][1][4] - 75
    assert now[0][2] == {'fire_stone': 3} and now[1][2] == {'fire_stone': 1}
    new = next(q for q in beto.progress.instances.values() if q.line == 'pidgey')
    assert new.nickname == 'Vento' and new.shiny and new.uid in beto.progress.party_uids and 'pidgey' in beto.progress.caught
    assert ana.progress.party_uids == [ana.progress.starter, next(q.uid for q in ana.progress.instances.values() if q.line == 'rattata')]
    tap(ana, p.K_ESCAPE)
    assert ties.deal is None
    for g, name in ((ana, 'Ana'), (beto, 'Beto')):
        store(g)
        assert not g.link.denied and sorted(q['uid'] for q in seat(name).data['instances']) == purse(g)[0]
        assert seat(name).data['pack'] == g.progress.pack and not seat(name).log
    # Um progresso de antes da troca não desfaz a troca.
    old = json.loads(json.dumps(seat('Ana').data))
    assert seat('Ana').put(old, ['a' * 32, 1], 0) is None

    # Cancelar, afastar-se e cair.
    tap(beto, p.K_ESCAPE)
    ask('trade', beto, ana)
    assert until(lambda: ties.deal)
    tap(ana, p.K_ESCAPE)
    assert until(lambda: not ties.deal and not beto.net.ties.deal) and purse(ana) == now[0]
    ask('trade', beto, ana)
    assert until(lambda: ties.deal)
    here = ana.pos.copy()
    ana.pos = here + V(social.FAR + 200, 0)
    assert until(lambda: not ties.deal and not beto.net.ties.deal), 'afastar-se cancela'
    ana.pos = here
    until(lambda: False, .6)
    # A conexão cai entre a troca no servidor e o aviso ao jogo.
    ask('trade', beto, ana)
    assert until(lambda: ties.deal and beto.net.ties.deal)
    B = beto.net.ties.deal
    B.row = 0
    tap(beto, p.K_RETURN)
    assert until(lambda: ties.deal.theirs['mon'] and trade.ready(ana) and trade.ready(beto))
    tap(ana, p.K_c)
    assert until(lambda: B.ok[1])
    receive, ana.net.receive = ana.net.receive, lambda m: None if m['t'] == 'traded' else receive(m)
    tap(beto, p.K_c)
    assert until(lambda: B.done)
    assert not any(q.line == 'pidgey' for q in ana.progress.instances.values())
    ana.net.receive = receive
    ana.link.sock.shutdown(2)
    assert until(lambda: any(q.line == 'pidgey' for q in ana.progress.instances.values()), 14), 'a troca chega quando a conexão volta'
    assert until(lambda: ana.net.on and ties.mates), 'e o grupo continua'
    store(ana)
    assert not seat('Ana').log and sum(q.line == 'pidgey' for q in ana.progress.instances.values()) == 1
    # Entrar de novo traz o que foi trocado.
    end = purse(ana)
    ana.net.close()
    games.remove(ana)
    ana = play('Ana', 'charmander', False)
    assert purse(ana) == end

    # Telas: muitos jogadores, nomes longos e convite por clique.
    for i in range(12):
        ana.net.people[900 + i] = (f'Jogador Longo{i}'[:14], net.PLAIN)
    people.show(ana)
    for _ in range(14):
        tap(ana, p.K_DOWN)
        ana.draw()
    tap(ana, p.K_ESCAPE)
    assert ana.net.ties.panel is None
    ana.net.ties.asks = [(900, 'group', ana.net.t)]
    ana.click(V(people.NO.center), 1)
    assert not ana.net.ties.asks
    for g in games:
        g.net.close()
    host.stop()

# Fora do mundo online nada disso aparece.
g = Game(Growth.begin(None, 'bulbasaur'), tactical=True)
vale.start(g)
g.keydown(p.K_r)
assert g.net is None and not g.window() and 'people' not in [q[0] for q in __import__('vale.ui.hub', fromlist=['x']).items(g)]
g.draw()
print('Social: ok')
