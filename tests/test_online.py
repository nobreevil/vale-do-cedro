"""Mundo online: protocolo, servidor real, dois jogos se vendo, conversa e janelas que não param o mundo."""
import _bootstrap
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time

from vale.net import protocol as net
from vale.net.link import Link
from vale.net.server import Host
from vale.net.world import World

ROOT = Path(__file__).resolve().parents[1]

# O servidor roda numa máquina sem tela: nada de pygame ou numpy.
code = "import sys;sys.path.insert(0,'src');import vale.net.server;print([m for m in('pygame','numpy') if m in sys.modules])"
assert subprocess.run([sys.executable, '-c', code], cwd=ROOT, capture_output=True, text=True).stdout.strip() == '[]'

# ----- o que vem da rede é conferido
GOOD = dict(p=[1, 2], q=[3, 4], f=2, g=1, w=1, u=0, r='', k='squirtle', l=5, s=0, a=1, h=100, m='')
assert net.clean_state(GOOD)['p'] == [1, 2]
for bad in (dict(p=[float('nan'), 0]), dict(p=[1]), dict(p=['a', 1]), dict(f=8), dict(f=True), dict(r='../x'), dict(k=5),
            dict(l=0), dict(h=101), dict(h=None), dict(l=10**9), dict(m='Voo'), dict(q=None), dict(p=[float('inf'), 1])):
    assert net.clean_state(GOOD | bad) is None, bad
assert net.clean_state([]) is None and net.decode(b'[1]') is None and net.decode(b'\xff{') is None
assert net.clean_name('  Ana   Lia ') == 'Ana Lia' and net.clean_name('João-2') == 'João-2'
assert not any(map(net.clean_name, ('', 'A', '1234', 'x' * 15, 'a<b>', None, 7)))
assert net.clean_text(' oi\n\x00 você\u202e ') == 'oi você' and len(net.clean_text('a' * 999)) == net.TEXT_MAX
assert net.address('10.0.0.5') == ('10.0.0.5', net.PORT) and net.address('casa.net:80') == ('casa.net', 80)
assert not any(map(net.address, ('', 'a b', 'x:0', 'x:99999', 'x:y', '-/')))

# ----- regras do mundo, sem rede
w = World(seed=3, hour=23.999)
box = {}
def enter(name):
    box[name] = []
    return w.join(name, net.PLAIN, box[name].append)
def kinds(name, kind):
    return [m for m in box[name] if m['t'] == kind]
a, b, c = map(enter, ('Ana', 'Beto', 'Cris'))
for who, x, room in ((a, 0, ''), (b, 400, ''), (c, 9000, '')):
    assert w.receive(who, dict(t='state', s=GOOD | dict(p=[x, 0], r=room)))
w.tick(.1)
assert [i for i, _ in kinds('Ana', 'near')[-1]['on']] == [b.id], 'só quem está por perto'
n = len(box['Ana'])
w.tick(.1)
assert len(box['Ana']) == n, 'parado não gasta rede'
w.receive(b, dict(t='state', s=GOOD | dict(p=[400, 0], r='care')))
w.tick(.1)
assert kinds('Ana', 'near')[-1]['off'] == [b.id], 'quem entrou numa sala some da rua'
w.receive(a, dict(t='state', s=GOOD | dict(p=[5000, 0], r='care')))
w.tick(.1)
assert kinds('Ana', 'near')[-1]['on'][0][0] == b.id, 'na mesma sala os dois se veem'
for i in range(9):
    w.receive(c, dict(t='say', text=f'oi {i}'))
assert len(kinds('Ana', 'say')) == 5 and kinds('Cris', 'note'), 'limite de mensagens seguidas'
assert not w.receive(c, dict(t='dinheiro')) and not w.receive(c, dict(t='state', s=3))
w.tick(5)
assert 0 <= w.hour < 1 and kinds('Beto', 'sky')
seen = set()
for _ in range(2000):
    w.tick(1)
    seen.add(w.sky)
assert len(seen) == 4
w.leave(c)
w.leave(c)
assert len(kinds('Ana', 'leave')) == 1

# ----- servidor de verdade
from vale.game import Game, Growth, V, ensure_display, p
from vale.net.online import DELAY, Online, place
from vale.gameplay import pokemon
from vale.settings import Settings
from vale.ui.gate import FIELDS, HOST, JOIN, Gate
from vale.ui.title import TitleScreen
from vale.world import vale

ensure_display()
host = Host('127.0.0.1', 0)
assert not host.error and Host('127.0.0.1', host.port).error, 'a porta já está ocupada'
KEY = '0123456789abcdef' * 2
ASH, KAIO, NEZUKO = (1, 3, 0, 6, 0, 0, 2, 0, 0, 0), (0, 1, 4, 0, 0, 0, 9, 9, 0, 6), (6, 0, 0, 8, 3, 0, 5, 1, 0, 2)


def until(test, *games, seconds=8, d=None):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        for i, g in enumerate(games):
            g.step(1 / 60, d if d is not None and i == 0 else V())
        if test():
            return True
        time.sleep(1 / 120)
    return False


def refused(name='Zeca', look=net.PLAIN, password='segredo', new=True):
    q = Link('127.0.0.1', host.port, name, look, password, new)
    end = time.monotonic() + 5
    while q.status == 'connecting' and time.monotonic() < end:
        time.sleep(.01)
    q.close() if q.status == 'on' else None
    return q.why


def player(folder, name, look, token, starter):
    g = Game(Growth.begin(Path(folder) / f'{name}.json', starter), tactical=True)
    g.progress.lesson = None
    g.audio = lambda *a: None
    vale.start(g)
    link = Link('127.0.0.1', host.port, name, look, token, True)
    Online(link, name, look).start(g)
    return g


with tempfile.TemporaryDirectory() as d:
    ana, beto = player(d, 'Ana', ASH, KEY, 'squirtle'), player(d, 'Beto', KAIO, KEY[::-1], 'pikachu')
    assert until(lambda: ana.net.peers and beto.net.peers, ana, beto), 'os dois se veem'
    assert ana.net.count == beto.net.count == 2
    assert 'dono' in refused('ANA') and refused('x') and refused(look=77) and refused(look=[77] * 10) and 'incorreta' in refused('Ana', new=False)

    # Lixo na porta não derruba ninguém.
    for junk in (b'GET / HTTP/1.1\r\n\r\n', b'{' * 60000, b'\x00\xff\n', json.dumps(dict(t='hello', v=99)).encode() + b'\n'):
        with socket.create_connection(('127.0.0.1', host.port)) as s:
            s.sendall(junk)

    # Andar de um lado aparece do outro, sem salto e com passada.
    vale.arrive(ana, vale.point(19.5, 15.8))
    until(lambda: False, ana, beto, seconds=.7)
    peer = next(iter(beto.net.peers.values()))
    assert peer.name == 'Ana' and peer.look == ASH and peer.form == 'squirtle'
    steps, last, walked = [], peer.pos.copy(), 0
    end = time.monotonic() + 1.6
    while time.monotonic() < end:
        ana.step(1 / 60, V(1, 0))
        beto.step(1 / 60, V())
        steps.append(peer.pos.distance_to(last))
        last = peer.pos.copy()
        walked += peer.hero.walking
        time.sleep(1 / 60)
    assert sum(steps) > 60 and max(steps) < 24, (sum(steps), max(steps))
    assert walked > len(steps) * .5 and peer.hero.phase
    assert until(lambda: peer.pos.distance_to(ana.pos) < 2 and not peer.hero.walking, ana, beto), 'para no lugar certo'

    # O desenho inclui o vizinho e o nome dele, e cada um usa a própria roupa.
    vale.arrive(beto, ana.pos + V(70, 40))
    until(lambda: False, ana, beto, seconds=.5)
    assert len(beto.net.images(beto, beto.ui)) == 2
    assert ana.hero.rig is not beto.hero.rig and ana.hero.rig is peer.hero.rig
    ana.draw(); beto.draw()

    # Trocar de aparência no meio do jogo aparece para o outro, e sobrevive a uma queda.
    ana.wear(NEZUKO)
    assert until(lambda: peer.look == NEZUKO, ana, beto) and peer.hero.rig is ana.hero.rig
    assert tuple(ana.net.link.hello['look']) == NEZUKO
    beto.draw()

    # Conversa: a letra que abre não entra, o texto chega aos dois e vira balão.
    ana.press(p.K_o); ana.type('o')
    ana.step(1 / 60, V())
    ana.type('Vamos à Rota 3? 😀'[:15])
    before = ana.pos.copy()
    for k in (p.K_w, p.K_i, p.K_1, p.K_ESCAPE)[:3]:
        ana.press(k)
    for _ in range(10):
        ana.step(1 / 60, V(0, 1))
    assert ana.pos == before and not ana.bag, 'digitar não anda nem abre janelas'
    ana.draw()
    ana.press(p.K_RETURN)
    assert until(lambda: any(q[1] == 'Vamos à Rota 3?' for q in beto.net.chat.lines), ana, beto)
    assert not ana.net.chat.typing and peer.text == 'Vamos à Rota 3?' and ana.net.text
    beto.draw()
    ana.press(p.K_RETURN)
    assert ana.net.chat.typing or ana.room or ana.expire > ana.t
    ana.net.chat.text = None

    # Janelas abertas não param o mundo, e o jogador fica parado.
    ana.pos = vale.point(15, 16.4)
    for key, name in ((p.K_ESCAPE, 'paused'), (p.K_TAB, 'dex'), (p.K_m, 'atlas'), (p.K_j, 'goals'), (p.K_y, 'summary'), (p.K_l, 'board')):
        ana.keydown(key)
        assert ana.window(), name
        t, hour, at = ana.t, ana.hour, ana.pos.copy()
        spots = [tuple(sp.pos) for sp in ana.spawns.spawns]
        for _ in range(90):
            ana.step(1 / 30, V(1, 0))
        assert ana.t > t + 2.5 and ana.hour != hour and ana.pos == at, name
        assert spots != [tuple(sp.pos) for sp in ana.spawns.spawns], name
        ana.draw()
        ana.keydown(p.K_ESCAPE)
        assert not ana.window(), name
    solo = Game(Growth.begin(Path(d) / 'solo.json', 'squirtle'), tactical=True)
    vale.start(solo)
    solo.keydown(p.K_ESCAPE)
    t = solo.t
    solo.step(1 / 30, V())
    assert solo.t == t, 'sozinho, a pausa continua parando tudo'
    solo.keydown(p.K_ESCAPE)
    solo.keydown(p.K_o)
    assert 'online' in solo.note

    # A mesma hora e o mesmo clima para os dois.
    host.server.world.sky, host.server.world.clock = 'Chuva', 99
    assert until(lambda: ana.weather.target == beto.weather.target == 'Chuva', ana, beto)
    assert abs(ana.hour - beto.hour) < .2 and abs(ana.hour - host.server.world.hour) < .2

    # Dentro do Centro os dois se encontram; quem ficou na rua não aparece.
    ana.room_note = beto.room_note = ''
    ana.room, ana.indoor = 'vr_care', V(480, 560)
    assert until(lambda: not beto.net.visible(), ana, beto)
    beto.room, beto.indoor = 'vr_care', V(640, 560)
    assert until(lambda: beto.net.visible(place(beto)) and ana.net.visible(place(beto)), ana, beto)
    ana.draw(); beto.draw()
    ana.keydown(p.K_o)
    assert ana.net.chat.typing
    ana.net.chat.text = None
    ana.room = beto.room = None

    # Montaria de outro jogador.
    assert until(lambda: beto.net.visible(), ana, beto)
    peer = beto.net.visible()[0]
    state = dict(GOOD, p=[beto.pos.x + 60, beto.pos.y], q=[beto.pos.x + 60, beto.pos.y])
    for mode, form in (('Ride', 'rapidash'), ('Fly', 'pidgeot'), ('Surf', 'squirtle')):
        for _ in range(3):
            peer.push(net.clean_state(state | dict(m=mode, k=form)), beto.net.t)
            peer.step(beto.net.t + DELAY + 1, 1 / 60)
        assert len(beto.net.images(beto, beto.ui)) == 1, mode
        beto.draw()

    # A conexão cai e volta sozinha, sem duplicar ninguém.
    ana.net.link.sock.shutdown(socket.SHUT_RDWR)
    assert until(lambda: not ana.net.on, ana, beto)
    ana.draw()
    assert until(lambda: ana.net.on and beto.net.count == 2 and beto.net.visible(), ana, beto, seconds=15), (ana.net.link.status, ana.net.id, beto.net.people, beto.net.peers, ana.net.last)
    # Outra janela com a mesma chave assume o lugar, e a antiga não fica brigando.
    again = Link('127.0.0.1', host.port, 'Ana', ASH, KEY)
    assert until(lambda: ana.net.link.status == 'closed', ana, beto) and 'janela' in ana.net.link.why
    assert until(lambda: beto.net.count == 2, ana, beto)
    again.close()
    assert until(lambda: beto.net.count == 1 and not beto.net.peers, ana, beto), 'quem sai some'

    # ----- tela de entrada
    cfg = Settings(Path(d) / 'cfg.json')
    title = TitleScreen(Path(d) / 'nada.json', cfg)
    title.choose(title.items.index('online'))
    gate = title.gate
    gate.port = host.port
    gate.step(.01)
    title.key(p.K_RETURN)
    assert gate.error and not gate.busy, 'pede um nome'
    title.type('Carla')
    title.key(p.K_RETURN)
    assert 'senha' in gate.error and not gate.busy, 'pede uma senha'
    title.type('margarida')
    title.click(FIELDS['server'].center)
    for _ in range(20):
        title.key(p.K_BACKSPACE)
    title.type('127.0.0.1')
    title.click(JOIN.center)
    end = time.monotonic() + 6
    while not title.picking and time.monotonic() < end:
        title.step(1 / 60)
        title.draw(ana.ui)
        time.sleep(.01)
    assert title.picking, 'quem não tem jornada escolhe o inicial'
    title.key(p.K_RETURN)
    assert title.result == 'online' and gate.link.status == 'on'
    gate.drop()
    assert Settings(Path(d) / 'cfg.json').net['name'] == 'Carla' and 'margarida' not in (Path(d) / 'cfg.json').read_text()
    lone = Gate(cfg, port=0)
    lone.fresh, lone.password, lone.new = False, 'margarida', True
    lone.click(HOST.center)
    end = time.monotonic() + 6
    while not lone.ready and time.monotonic() < end:
        lone.step(1 / 60)
        time.sleep(.01)
    assert lone.ready and 'Mundo aberto' in lone.note
    lone.drop()
    for g in (ana, beto):
        g.net.close()
host.stop()
print('Mundo online: ok')
