"""Contas: senha que não viaja, personagem no servidor, cópias em disco e progresso conferido."""
import _bootstrap
import json
from pathlib import Path
import socket
import tempfile
import time

from vale.net import accounts, ledger, protocol as net
from vale.net.link import Link
from vale.net.server import Host

# ----- a prova da senha
key = accounts.client_key('cedro alto', 'ab' * 16)
stored = accounts.stored_key(key)
proof = accounts.prove(key, 'Ana', '1' * 32, '2' * 32)
assert accounts.proven(stored, 'ANA', '1' * 32, '2' * 32, proof)
assert not accounts.proven(stored, 'Ana', '1' * 32, '3' * 32, proof), 'uma prova antiga não serve de novo'
assert not accounts.proven(stored, 'Ana', '1' * 32, '2' * 32, stored) and not accounts.proven(stored, 'Ana', '', '', None)

from vale.game import Game, Growth, V, ensure_display, p
from vale.gameplay import session
from vale.gameplay.pokemon import xp_for_level
from vale.net.online import Online
from vale.settings import Settings
from vale.ui.title import TitleScreen
from vale.world import vale

ensure_display()


def grab(growth):
    out = []
    growth.sink = out.append
    growth.save()
    return json.loads(json.dumps(out[0]))


# ----- o que o servidor aceita guardar
born = grab(Growth.begin(None, 'charmander'))
assert not ledger.sound(born) and not ledger.excess(None, born, 0)
assert ledger.excess(None, grab(Growth()), 0), 'não dá para trazer a equipe do modo sozinho'
for field, value in (('pack', [1]), ('pack', [-1] * 9), ('instances', []), ('party', ['x']), ('partner', 'x'), ('version', 1),
                     ('stones', {'a': 'b'}), ('starter', 'mewtwo'), ('instances', [{}]), ('cleared', [1]), ('session', None)):
    assert ledger.sound(born | {field: value}), field
assert ledger.sound([]) and ledger.sound(None)
grown = json.loads(json.dumps(born))
grown['instances'][0]['xp_total'] += 9000
assert not ledger.excess(born, grown, 60)
grown['instances'][0]['xp_total'] += 400000
assert ledger.excess(born, grown, 60)
assert ledger.excess(born, born | dict(pack=[0, 0, 0, 0, 10 ** 6, 0, 0, 0, 0]), 60)
assert ledger.excess(born, born | dict(pack=[0, 0, 0, 0, 0, 0, 0, 0, 5000]), 60)
herd = [born['instances'][0] | dict(uid=f'charmander#{i}') for i in range(40)]
assert not ledger.sound(born | dict(instances=born['instances'] + herd)) and ledger.excess(born, born | dict(instances=born['instances'] + herd), 60)


def wait(test, seconds=8):
    end = time.monotonic() + seconds
    while not test() and time.monotonic() < end:
        time.sleep(.01)
    return test()


with tempfile.TemporaryDirectory() as d:
    folder = Path(d) / 'mundo'
    host = Host('127.0.0.1', 0, folder=folder)
    links = []

    def link(name, password, new=False):
        q = Link('127.0.0.1', host.port, name, net.PLAIN, password, new)
        links.append(q)
        wait(lambda: q.status != 'connecting')
        return q

    def play(q, starter='charmander'):
        progress = Growth(data=q.progress, sink=q.save) if q.progress else Growth.begin(None, starter, q.save)
        progress.lesson = None
        g = Game(progress, tactical=True)
        g.audio = lambda *a: None
        vale.start(g)
        session.restore(g)
        Online(q, q.hello['name'], net.PLAIN).start(g)
        return g

    assert 'Criar conta' in link('Nina', 'pinheiro').why
    first = link('Nina', 'pinheiro', True)
    assert first.status == 'on' and first.progress is None, 'conta nova ainda não tem personagem'
    assert 'dono' in link('NINA', 'outra senha', True).why
    assert link('Nina', 'pinheirO').why == 'Senha incorreta.' and first.status == 'on', 'errar a senha não derruba o dono'

    # O nascimento vai antes do resto, mesmo que o jogo já tenha andado.
    g = play(first)
    g.progress.instance().xp_total += 700
    g.progress.pack[4] += 55
    g.progress.save()
    assert wait(lambda: first.kept == first.n) and not first.denied, first.denied
    uid, _ = g.progress.add_captured('pidgey', 6, shiny=True)
    g.progress.instances[uid].nickname = 'Vento'
    vale.arrive(g, vale.point(19.5, 15.8))
    session.store(g)
    spot = list(g.progress.session['pos'])
    g.net.close()                       # sai logo depois de salvar
    assert wait(lambda: not host.server.seats)
    text = ''.join(q.read_text(encoding='utf-8') for q in folder.glob('*.json'))
    assert 'pinheiro' not in text and first.keys and next(iter(first.keys.values())).hex() not in text

    # O servidor fecha e abre de novo: o personagem continua lá, sem nada no computador do jogador.
    host.stop()
    host = Host('127.0.0.1', 0, folder=folder)
    back = link('nina', 'pinheiro')
    assert back.status == 'on' and back.hello['name'] == 'Nina'
    g = play(back)
    assert g.progress.instances[uid].nickname == 'Vento' and g.progress.instances[uid].shiny
    assert g.progress.instance().xp_total == xp_for_level(5) + 700 and g.progress.pack[4] == 355
    assert g.pos.distance_to(V(spot)) < 40 and not g.progress.path

    # Queda de conexão: o que foi feito nesse meio-tempo chega na volta.
    back.sock.shutdown(socket.SHUT_RDWR)
    assert wait(lambda: back.status == 'lost')
    g.progress.pack[4] += 45
    g.progress.save()
    assert wait(lambda: back.status == 'on' and back.kept == back.n, 12)
    seat = lambda: next(iter(host.server.seats.values()))[2]
    assert seat().data['pack'][4] == 400

    # Um ganho impossível não é guardado, e o jogador fica sabendo.
    g.progress.pack[4] += 10 ** 6
    g.progress.save()
    assert wait(lambda: back.denied)
    g.step(1 / 60, V())
    assert any('não está sendo guardado' in q[1] for q in g.net.chat.lines) and seat().data['pack'][4] == 400
    g.keydown(p.K_ESCAPE)
    g.draw()
    g.keydown(p.K_ESCAPE)
    g.progress.pack[4] = 400
    g.progress.save()
    assert wait(lambda: back.kept == back.n and not back.denied)

    # Entrar em outro computador tira o primeiro, que não volta sobrescrevendo.
    other = link('Nina', 'pinheiro')
    assert other.progress['pack'][4] == 400 and wait(lambda: back.status == 'closed') and 'outra janela' in back.why
    h = play(other)
    h.progress.pack[4] = 410
    h.progress.save()
    assert wait(lambda: other.kept == other.n)
    h.net.close()
    assert wait(lambda: not host.server.seats)
    back.ended.clear()
    back.once = True
    import threading
    back.status = 'lost'
    threading.Thread(target=back._run, daemon=True).start()
    assert wait(lambda: 'outro lugar' in back.why)

    # Senhas erradas seguidas esperam, e quem cuida do servidor pode trocar a senha.
    for _ in range(accounts.TRIES):
        link('Nina', 'chute um')
    assert 'Espere' in link('Nina', 'pinheiro').why
    host.server.accounts.wrong.clear()
    assert accounts.Accounts(folder).renew('nina', 'nova senha') and not accounts.Accounts(folder).renew('Zeca', 'nova senha')
    assert 'incorreta' in link('Nina', 'pinheiro').why
    good = link('Nina', 'nova senha')
    assert good.progress['pack'][4] == 410
    good.close()

    # Tela de entrada: a conta com personagem entra direto, sem escolher o inicial.
    cfg = Settings(Path(d) / 'cfg.json')
    cfg.identify(name='Nina', account=True)
    title = TitleScreen(Path(d) / 'nada.json', cfg)
    title.choose(title.items.index('online'))
    gate = title.gate
    assert not gate.new and gate.at == 'password' and gate.folder == Path(d) / 'mundo-online'
    gate.port = host.port
    gate.step(.01)
    title.type('nova senha')
    title.draw(g.ui)
    title.key(p.K_RETURN)
    wait(lambda: title.step(1 / 60) or title.result)
    assert title.result == 'online' and not title.picking and not gate.password
    assert not (Path(d) / 'nada.json').exists() and 'nova senha' not in (Path(d) / 'cfg.json').read_text()
    # A identidade do servidor fica guardada; outra no mesmo endereço é recusada uma vez, com aviso.
    seal = cfg.net['seals'][gate.place]
    assert seal and Settings(Path(d) / 'cfg.json').net['seals'] == cfg.net['seals']
    gate.drop()
    other = Link('127.0.0.1', host.port, 'Nina', net.PLAIN, 'nova senha', seal='0' * len(seal))
    wait(lambda: other.status == 'closed')
    assert other.strange and other.why
    other.close()
    for q in links:
        q.close()
    host.stop()
print('Contas: ok')
