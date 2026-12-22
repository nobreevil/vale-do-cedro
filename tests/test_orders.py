"""Convivência: bloquear, silenciar, denunciar, comandos de quem cuida do servidor e troca de senha."""
import _bootstrap
import json
from pathlib import Path
import tempfile
import time

from vale.net import orders, protocol as net
from vale.net.accounts import Accounts
from vale.net.link import Link
from vale.net.server import Host, main
from vale.net.world import World
from vale.game import Game, Growth, V, ensure_display, p
from vale.net.online import Online
from vale.settings import Settings
from vale.ui import hub, people, secret
from vale.world import vale

ensure_display()
GOOD = dict(p=[0, 0], q=[0, 0], f=2, g=1, w=0, u=0, r='', k='squirtle', l=5, s=0, a=1, h=100, m='')
folder = tempfile.TemporaryDirectory()
w, box = World(seed=3), {}
store = w.friends.store = Accounts(folder.name)
for name in ('Ana', 'Beto', 'Caio Lima'):
    store.create(name, 'ab' * 16, 'cd' * 32)


def enter(name, **more):
    box[name] = []
    me = w.join(name, net.PLAIN, box[name].append, **more)
    assert w.receive(me, dict(t='state', s=GOOD))
    return me


def got(name, kind):
    return [m for m in box[name] if m['t'] == kind]


def say(me, text):
    assert w.receive(me, dict(t='say', text=text))


def wait(seconds=9):
    for _ in range(round(seconds / .1)):
        w.tick(.1)


a, b, c = enter('Ana', admin=True), enter('Beto'), enter('Caio Lima')
assert got('Ana', 'welcome')[0]['admin'] == 1 and got('Beto', 'welcome')[0]['admin'] == 0

# Bloqueio: some a conversa nos dois sentidos, os convites e a amizade, e continua depois de sair.
w.receive(b, dict(t='friend', name='Caio Lima')), w.receive(c, dict(t='friend', name='Beto'))
assert got('Beto', 'friends')[-1]['who']
for bad in (dict(t='block'), dict(t='report', name='Beto'), dict(t='report', name='Beto', why='1'), dict(t='report', name='Beto', why=99)):
    assert not w.receive(c, bad), bad
assert w.receive(c, dict(t='block', name='beto'))
assert got('Caio Lima', 'friends')[-1]['blocks'] == ['Beto'] and got('Beto', 'friends')[-1] == dict(t='friends', who=[], asks=[], blocks=[])
say(b, 'oi'), say(c, 'olá')
assert [m['text'] for m in got('Caio Lima', 'say')] == ['olá'] and [m['text'] for m in got('Beto', 'say')] == ['oi'] and len(got('Ana', 'say')) == 2
for kind in ('group', 'trade', 'duel'):
    w.receive(b, dict(t='ask', kind=kind, to=c.id))
w.receive(b, dict(t='friend', name='Caio Lima')), w.receive(b, dict(t='whisper', name='Caio Lima', text='ei'))
assert not got('Caio Lima', 'ask') and not got('Caio Lima', 'whisper') and got('Caio Lima', 'friends')[-1]['asks'] == []
w.leave(c)
c = enter('Caio Lima')
assert got('Caio Lima', 'friends')[-1]['blocks'] == ['Beto']
w.receive(c, dict(t='unblock', name='Beto'))
w.receive(b, dict(t='ask', kind='group', to=c.id))
assert got('Caio Lima', 'ask')
wait()

# Denúncia: guardada com as falas públicas, avisada ao administrador e com limite.
assert w.receive(c, dict(t='report', name='Beto', why=0))
row = json.loads((Path(folder.name) / 'denuncias.jsonl').read_text(encoding='utf-8'))
assert row['de'] == 'Caio Lima' and row['sobre'] == 'Beto' and row['falas'] == ['oi'] and row['motivo'] == orders.WHY[0]
assert 'Denúncia' in got('Ana', 'note')[-1]['text'] and not any('Denúncia de' in m['text'] for m in got('Beto', 'note'))
for _ in range(5):
    w.receive(c, dict(t='report', name='Beto', why=1))
assert len(w.orders.last(99)) == orders.REPORTS and 'várias denúncias' in got('Caio Lima', 'note')[-1]['text']

# Comandos: só para administradores e nunca aparecem na conversa.
n = len(got('Caio Lima', 'say'))
say(b, '/expulsar Caio Lima')
assert c.id in w.players and 'só para quem cuida' in got('Beto', 'note')[-1]['text']
say(a, '/nada')
assert 'desconhecido' in got('Ana', 'note')[-1]['text']
say(a, '/ajuda')
assert any('/clima' in m['text'] for m in got('Ana', 'note')[-len(orders.HELP):])
say(a, '/denuncias')
assert 'Beto' in got('Ana', 'note')[-1]['text']
say(a, '/hora 21'), say(a, '/clima tempestade'), say(a, '/hora 99'), say(a, '/clima neve')
assert int(w.hour) == 21 and w.sky == 'Tempestade'
wait(.1)
assert got('Beto', 'sky')[-1]['sky'] == 'Tempestade'
say(a, '/avisar O servidor reinicia às 22h')
assert got('Beto', 'note')[-1]['text'].endswith('reinicia às 22h') and got('Beto', 'note')[-1]['loud']
say(a, '/silenciar beto 5')
say(b, 'posso falar?')
assert len(got('Caio Lima', 'say')) == n and 'não pode falar' in got('Beto', 'note')[-1]['text']
w.leave(b)
b = enter('Beto')
say(b, 'e agora?')
assert len(got('Caio Lima', 'say')) == n, 'sair e voltar não tira o silêncio'
say(a, '/silenciar Beto 0')
say(b, 'voltei')
assert len(got('Caio Lima', 'say')) == n + 1
say(a, '/expulsar Caio Lima')
assert c.id not in w.players and 'retirado' in got('Caio Lima', 'no')[-1]['why']
say(a, '/banir Beto 3')
assert b.id not in w.players and 'suspensa até' in got('Beto', 'no')[-1]['why'] and store.find('Beto')['ban'] > time.time() + 86400 * 2
say(a, '/desbanir beto')
assert not store.find('Beto')['ban']
say(a, '/banir Ana')
assert a.id in w.players and not store.find('Ana').get('ban')
folder.cleanup()

# ----- servidor e telas de verdade
folder = tempfile.TemporaryDirectory()
host = Host('127.0.0.1', 0, folder=folder.name, owner='Ana')
games = []


def link_of(name, word, new=False):
    link, end = Link('127.0.0.1', host.port, name, net.PLAIN, word, new), time.monotonic() + 8
    while link.status not in ('on', 'closed') and time.monotonic() < end:
        time.sleep(.01)
    return link


def until(done, seconds=8.):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        for g in games:
            g.step(1 / 60, V())
        if done():
            return True
        time.sleep(1 / 240)
    return False


try:
    for name in ('Ana', 'Beto'):
        link = link_of(name, 'pinheiro', True)
        assert link.status == 'on', link.why
        g = Game(Growth.begin(None, 'squirtle', link.save), tactical=True, settings=Settings(None))
        g.audio = lambda *_: None
        g.progress.lesson = None
        vale.start(g)
        Online(link, name, net.PLAIN).start(g)
        games.append(g)
    ana, beto = games
    assert until(lambda: all(g.net.peers for g in games))
    assert ana.net.admin and not beto.net.admin and any('/ajuda' in q[1] for q in ana.net.chat.lines)
    # Silenciar vale só na tela de quem pediu e fica guardado.
    people.show(ana, beto.net.id)
    ana.draw()
    ana.keydown(p.K_b)
    ana.draw()
    ana.keydown(p.K_2)
    assert 'Beto' in ana.net.muted and ana.settings.net['muted'] == ['Beto']
    ana.draw()
    beto.net.say('alguém me ouve?')
    assert until(lambda: any(q[1] == 'alguém me ouve?' for q in beto.net.chat.lines))
    until(lambda: False, .3)
    assert not any(q[1] == 'alguém me ouve?' for q in ana.net.chat.lines) and not next(iter(ana.net.peers.values())).text
    ana.net.mute(ana, 'Beto')
    # Denunciar e bloquear pela janela.
    ana.net.ties.more = 'menu'
    ana.click(people.option_rect(2).center, 1)
    ana.draw()
    ana.click(people.option_rect(1).center, 1)
    assert until(lambda: any('Denúncia sobre Beto' in q[1] for q in ana.net.chat.lines)) and not ana.net.ties.more
    ana.keydown(p.K_b), ana.keydown(p.K_1)
    assert until(lambda: ana.net.ties.blocks == ['Beto'])
    ana.keydown(p.K_LEFT)
    assert ana.net.ties.tab == 2 and people.people(ana)[0][2] == 'Beto'
    ana.draw()
    ana.keydown(p.K_RETURN)
    assert until(lambda: not ana.net.ties.blocks)
    ana.draw()
    ana.keydown(p.K_ESCAPE)
    # Senha: erros claros, troca e entrada com a nova.
    beto.keydown(p.K_ESCAPE)
    beto.draw()
    hub.choose(beto, [q[0] for q in hub.items(beto)].index('secret'))
    box = beto.net.secret
    assert beto.window() and beto.modal()

    def fill(*texts):
        for i, text in enumerate(texts):
            box.at, box.texts[i] = i, ''
            beto.type(text)
        beto.draw()
        beto.press(p.K_RETURN)

    fill('pinheiro', 'abc', 'abc')
    assert 'pelo menos' in box.error
    fill('pinheiro', 'araucaria', 'araucarias')
    assert 'diferentes' in box.error
    fill('errada123', 'araucaria', 'araucaria')
    assert until(lambda: not box.waiting) and 'atual está errada' in box.error
    fill('pinheiro', 'araucaria', 'araucaria')
    assert until(lambda: box.done), box.error
    beto.draw()
    beto.press(p.K_RETURN)
    assert beto.net.secret is None and not any(box.texts)
    beto.net.close()
    games.remove(beto)
    raw = b''.join(q.read_bytes() for q in Path(folder.name).rglob('*') if q.is_file())
    assert b'araucaria' not in raw and b'pinheiro' not in raw
    old, new = link_of('Beto', 'pinheiro'), link_of('Beto', 'araucaria')
    assert old.status == 'closed' and 'incorreta' in old.why and new.status == 'on', (old.why, new.why)
    # Banido não entra, e o jogo mostra o motivo.
    ana.net.say('/banir Beto')
    assert until(lambda: new.status == 'closed') and 'suspensa' in new.why
    again = link_of('Beto', 'araucaria')
    assert again.status == 'closed' and 'suspensa' in again.why
    # Administrador marcado pelo servidor.
    main(['--pasta', folder.name, '--admin', 'beto'])
    assert Accounts(folder.name).find('Beto')['admin'] is True
    main(['--pasta', folder.name, '--tirar-admin', 'beto'])
    assert Accounts(folder.name).find('Beto')['admin'] is False
finally:
    for g in games:
        g.net.close()
    host.stop()
    folder.cleanup()
print('Convivência: ok')
