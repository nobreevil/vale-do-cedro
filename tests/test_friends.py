"""Amigos e conversa privada: lista guardada no servidor, pedidos com o outro fora do mundo e telas."""
import _bootstrap
from pathlib import Path
import tempfile
import time

from vale.net import friends, protocol as net
from vale.net.accounts import Accounts
from vale.net.link import Link
from vale.net.server import Host
from vale.net.world import World
from vale.game import Game, Growth, V, ensure_display, p
from vale.net.online import Online
from vale.ui import people
from vale.world import vale

ensure_display()
GOOD = dict(p=[0, 0], q=[0, 0], f=2, g=1, w=0, u=0, r='', k='squirtle', l=5, s=0, a=1, h=100, m='')

# ----- só o servidor
w, box = World(seed=3), {}
store = w.friends.store = Accounts()
for name in ('Ana', 'Beto', 'Caio'):
    store.create(name, 'ab' * 16, 'cd' * 32)


def enter(name):
    box[name] = []
    me = w.join(name, net.PLAIN, box[name].append)
    assert w.receive(me, dict(t='state', s=GOOD))
    return me


def last(name, kind='friends'):
    return next((m for m in reversed(box[name]) if m['t'] == kind), None)


def wait(seconds=9):
    for _ in range(round(seconds / .1)):
        w.tick(.1)


def do(me, kind, name, **more):
    return w.receive(me, dict(dict(t=kind, name=name), **more))


a = enter('Ana')
for bad in (dict(t='friend'), dict(t='friend', name=5), dict(t='whisper', name='x', text='oi'), dict(t='unfriend', name=[])):
    assert not w.receive(a, bad), bad
do(a, 'friend', 'Ninguem')
do(a, 'friend', 'ANA')
assert len([m for m in box['Ana'] if 'Não existe' in m.get('text', '')]) == 2
do(a, 'friend', 'beto')                     # o Beto está fora do mundo
assert 'enviado a Beto' in last('Ana', 'note')['text'] and last('Ana')['who'] == []
wait()
do(a, 'friend', 'Beto')
assert 'ainda não respondeu' in last('Ana', 'note')['text']
b = enter('Beto')
assert last('Beto')['asks'] == ['Ana'], 'o pedido esperou por ele'
do(b, 'whisper', 'Ana', text='oi')
assert not last('Ana', 'whisper') and 'Só amigos' in last('Beto', 'note')['text']
do(b, 'friend', 'Ana')
assert last('Beto')['asks'] == [] and last('Beto')['who'][0][:2] == ['Ana', a.id] and last('Ana')['who'][0][:2] == ['Beto', b.id]
wait()
c = enter('Caio')
do(b, 'whisper', 'ana', text='segredo')
assert last('Ana', 'whisper') == dict(t='whisper', name='Beto', text='segredo', mine=0) and last('Beto', 'whisper')['mine'] == 1
assert not last('Caio', 'whisper') and not last('Caio', 'say')
for _ in range(9):
    do(b, 'whisper', 'Ana', text='x')
assert sum(m['t'] == 'whisper' for m in box['Ana']) == 5, 'mesmo limite da conversa'
w.receive(b, dict(t='state', s=GOOD | dict(p=[900, 0], l=9)))
wait()
assert last('Ana')['who'] == [['Beto', b.id, 'squirtle', 9, [900, 0], '']]
w.leave(b)
assert last('Ana')['who'][0][:2] == ['Beto', 0]
do(a, 'whisper', 'Beto', text='oi')
assert 'não está no Vale' in last('Ana', 'note')['text']
do(c, 'friend', 'Ana')
do(a, 'unfriend', 'Caio')
assert last('Ana')['asks'] == [] and last('Ana')['who'][0][0] == 'Beto', 'recusar não mexe nos amigos'
do(a, 'unfriend', 'Beto')
b = enter('Beto')
assert last('Beto')['who'] == [] and last('Ana')['who'] == [], 'desfazer vale para os dois'


# ----- dois jogos de verdade
def until(test, seconds=9):
    end = time.monotonic() + seconds
    while not test() and time.monotonic() < end:
        for g in games:
            g.step(1 / 60, V())
        time.sleep(.004)
    return test()


with tempfile.TemporaryDirectory() as folder:
    host, games = Host('127.0.0.1', 0, folder=Path(folder) / 'mundo'), []

    def play(name, starter, new=True):
        q = Link('127.0.0.1', host.port, name, net.PLAIN, 'senha segura', new)
        end = time.monotonic() + 8
        while q.status == 'connecting' and time.monotonic() < end:
            time.sleep(.01)
        assert q.status == 'on', q.why
        pr = Growth(data=q.progress, sink=q.save) if q.progress else Growth.begin(None, starter, q.save)
        pr.lesson = None
        g = Game(pr, tactical=True)
        g.audio, g.auto_attack = lambda *k: None, False
        vale.start(g)
        Online(q, name, net.PLAIN).start(g)
        games.append(g)
        return g

    ana, beto = play('Ana', 'charmander'), play('Beto', 'squirtle')
    A, B = ana.net, beto.net
    assert until(lambda: A.peers and B.peers)
    people.show(ana, B.id)
    ana.draw()
    ana.keydown(p.K_c)
    assert not A.chat.typing, 'mensagem privada só para amigos'
    ana.click(V(people.BOND.center), 1)
    assert until(lambda: 'Ana' in B.ties.hails)
    assert people.visible(beto)[2] == 'Ana'
    beto.draw()
    beto.keydown(p.K_r)
    beto.keydown(p.K_RETURN)
    assert until(lambda: 'Beto' in A.ties.friends and 'Ana' in B.ties.friends) and B.ties.panel is None
    ana.keydown(p.K_TAB)
    assert A.ties.tab == 1 and people.chosen(ana)[2] == 'Beto'
    assert until(lambda: A.ties.friends['Beto'].form == 'squirtle', 6) and A.ties.friends['Beto'].place == 'Pallet'
    ana.draw()
    ana.keydown(p.K_c)
    assert A.chat.typing and A.chat.to == 'Beto' and not ana.window()
    A.chat.step(0)
    ana.type('oi só você')
    ana.draw()
    ana.press(p.K_RETURN)
    assert until(lambda: any(q[2] == 'whisper' for q in B.chat.lines))
    assert B.said < 0 and A.said < 0, 'sem balão na cabeça'
    beto.draw()
    # Tab passa por todos os destinos e volta.
    beto.keydown(p.K_o)
    seen = []
    for _ in range(2):
        beto.press(p.K_TAB)
        seen.append(B.chat.channel)
        beto.draw()
    assert seen == ['Ana', '']
    beto.press(p.K_ESCAPE)
    # Fora do mundo, o amigo continua na lista, inclusive depois de o servidor reabrir.
    B.close()
    games.remove(beto)
    assert until(lambda: not A.ties.friends['Beto'].uid)
    people.show(ana)
    A.ties.tab = 1
    ana.draw()
    ana.keydown(p.K_c)
    assert not A.chat.typing
    ana.keydown(p.K_t)
    A.close()
    games.clear()
    host.stop()
    host = Host('127.0.0.1', 0, folder=Path(folder) / 'mundo')
    ana = play('Ana', 'charmander', False)
    A = ana.net
    assert until(lambda: 'Beto' in A.ties.friends)
    # Lista cheia, nomes longos e páginas.
    from vale.net.ties import Friend
    for i in range(20):
        A.ties.friends[f'Jogador Lon{i}'] = Friend(f'Jogador Lon{i}', 50 + i if i % 2 else 0, 'pidgey', 30, (0, 0), '')
    people.show(ana)
    people.turn(ana, 1)
    for _ in range(22):
        ana.keydown(p.K_DOWN)
        ana.draw()
    # Desfazer pede um segundo toque.
    A.ties.panel = next(i for i, q in enumerate(people.people(ana)) if q[2] == 'Beto')
    ana.keydown(p.K_f)
    ana.draw()
    assert A.ties.sure == 'Beto' and 'Beto' in A.ties.friends
    ana.keydown(p.K_f)
    assert until(lambda: 'Beto' not in A.ties.friends)
    A.close()
    host.stop()
print('Amigos: ok')
