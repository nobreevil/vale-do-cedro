"""Duelo entre jogadores: regras no servidor, equipe devolvida intacta e dois jogos lutando de verdade."""
import _bootstrap
import time

from vale.gameplay.pokemon import default_ivs, xp_for_level
from vale.net import arena, protocol as net
from vale.net.accounts import Accounts, Seat
from vale.net.link import Link
from vale.net.server import Host
from vale.net.world import World
from vale.game import Game, Growth, V, ensure_display, p
from vale.gameplay import party
from vale.net.online import Online
from vale.ui import people, versus as board
from vale.world import vale

ensure_display()
GOOD = dict(p=[0, 0], q=[0, 0], f=2, g=1, w=0, u=0, r='', k='squirtle', l=5, s=0, a=1, h=100, m='')

# ----- regras, só o servidor
w, box = World(seed=11), {}


def mon(uid, line, level):
    return dict(uid=uid, line=line, xp_total=xp_for_level(level), ivs=default_ivs(15), nature='Dócil')


def enter(name, x, *team):
    box[name] = []
    me = w.join(name, net.PLAIN, box[name].append)
    me.seat = Seat(Accounts(), name)
    me.seat.data = dict(pack=[0] * 9, instances=list(team), party=[q['uid'] for q in team])
    move(me, x)
    return me


def move(me, x, y=0, **more):
    me.steps.pos = None
    assert w.receive(me, dict(t='state', s=GOOD | dict(p=[x, y], q=[x, y]) | more))


def got(name, kind):
    return [m for m in box[name] if m['t'] == 'vs' and m['k'] == kind]


def note(name):
    return [m['text'] for m in box[name] if m['t'] == 'note'][-1]


def wait(seconds):
    for _ in range(round(seconds / .05)):
        w.tick(.05)


def duel(a, b):
    assert w.receive(a, dict(t='ask', kind='duel', to=b.id)) and w.receive(b, dict(t='answer', kind='duel', to=a.id, yes=True))
    return w.arena.of(a)


def use(me, key, uid, aim):
    before = len(got(me.name, 'no'))
    assert w.receive(me, dict(t='use', m=key, u=uid, x=aim[0], y=aim[1]))
    return len(got(me.name, 'no')) == before


a = enter('Ana', 0, mon('a1', 'squirtle', 30), mon('a2', 'squirtle', 12))
b = enter('Beto', 150, mon('b1', 'squirtle', 14), mon('b2', 'squirtle', 10))
c = enter('Caio', 300, mon('c1', 'squirtle', 9))
move(b, 900)
assert w.receive(a, dict(t='ask', kind='duel', to=b.id)) and 'mais perto' in note('Ana')
move(b, 150)
assert not w.receive(a, dict(t='swap')) and w.receive(a, dict(t='dodge')), 'fora de um duelo nada acontece'
saved = [str(p.seat.data) for p in (a, b)]
m = duel(a, b)
start = got('Ana', 'start')[0]
assert m.cap == 14 and start['mine'] == [['a1', 80], ['a2', 78]] and [q[1] for q in start['foes']] == [14, 10] and not got('Caio', 'start')
assert 'vão duelar' in note('Caio')
w.receive(c, dict(t='ask', kind='duel', to=a.id))
assert 'já está em um duelo' in note('Caio')
w.receive(c, dict(t='ask', kind='trade', to=a.id))
assert 'Espere o duelo' in note('Caio') or 'trocar' in note('Caio')
assert not use(a, 'water_gun', 'a1', (150, 0)), 'antes da contagem'
wait(arena.COUNT + .1)
A, B = m.a, m.b

# Golpe válido: aviso ao rival, impacto depois do aviso, dano igual para os dois e para quem assiste.
assert use(a, 'water_gun', 'a1', (150, 0))
cast = got('Beto', 'cast')[-1]
assert cast['m'] == 'water_gun' and [q['m'] for q in box['Caio'] if q['t'] == 'use'] == ['water_gun']
wait(.8)
assert not got('Beto', 'hit'), 'o aviso dura pelo menos 0,85 s'
wait(.4)
hit = got('Beto', 'hit')[-1]
assert hit == got('Ana', 'hit')[-1] == got('Caio', 'hit')[-1] and hit['to'] == b.id and 0 < hit['n'] < 40 and B.cur.hp == B.cur.top - hit['n'] == hit['hp']
# Golpes que não valem.
assert not use(a, 'water_gun', 'a1', (150, 0)), 'recarga'
wait(6)
for key, uid in (('psychic', 'a1'), ('water_gun', 'a2'), ('transform', 'a1'), ('nada', 'a1')):
    assert not use(a, key, uid, (150, 0)), key
assert w.receive(a, dict(t='use', m='support', u='a1', x=0, y=0)) and B.cur.hp == hit['hp']
# Sair da área e esquivar.
hp = B.cur.hp
assert use(a, 'water_gun', 'a1', (150, 0))
move(b, 150, 130)
wait(1.3)
assert B.cur.hp == hp and got('Beto', 'miss')
move(b, 150)
wait(6)
assert use(a, 'water_gun', 'a1', (150, 0))
wait(.8)
w.receive(b, dict(t='dodge'))
wait(.5)
assert B.cur.hp == hp and len(got('Beto', 'miss')) == 2
w.receive(b, dict(t='dodge'))
assert w.t - B.slip > .4, 'a esquiva também recarrega'
# Mira falsa: o aviso cai onde o rival está.
wait(6)
use(a, 'water_gun', 'a1', (5000, 5000))
assert [got('Beto', 'cast')[-1][k] for k in 'xy'] == [150, 0]
wait(1.3)
assert B.cur.hp < hp
# Troca: vale depois do intervalo e protege quem está entrando.
w.receive(b, dict(t='swap', u='b2'))
assert B.cur.uid == 'b2' and got('Ana', 'swap')[-1]['i'] == 1 and got('Ana', 'swap')[-1]['by'] == b.id
w.receive(b, dict(t='swap', u='b1'))
assert B.cur.uid == 'b2' and got('Beto', 'no')
# Nocaute: quem não escolhe recebe o próximo sozinho.
w.arena.hurt(m, B, 999, 'tackle')
assert not B.cur.hp and w.arena.of(a)
assert not use(b, 'tackle', 'b2', (0, 0))
wait(arena.PICK + .1)
assert B.cur.uid == 'b1' and B.cur.hp
wait(2)
w.arena.afflict(m, B, 'burn')
hp = B.cur.hp
wait(4)
assert hp - B.cur.hp == 12 and B.status is None, 'queimadura curta'
w.arena.hurt(m, B, 999, 'tackle')
assert got('Ana', 'end')[-1]['win'] == a.id == got('Beto', 'end')[-1]['win'] and not w.arena.matches
assert 'Ana venceu' in note('Caio') and [str(p.seat.data) for p in (a, b)] == saved, 'nada muda no que está guardado'

# Outros fins: desistência, afastamento, prédio, saída, tempo e bloqueio.
for end, win in ((lambda: w.receive(a, dict(t='yield')), b), (lambda: move(a, -900), b), (lambda: move(b, 150, r='centro'), a)):
    box['Ana'].clear()
    move(a, 0), move(b, 150)
    m = duel(a, b)
    wait(4)
    end()
    wait(.1)
    assert got('Ana', 'end')[-1]['win'] == win.id and not w.arena.matches
move(a, 0), move(b, 150)
m = duel(a, b)
wait(4)
w.arena.hurt(m, m.a, 5, 'tackle')
for _ in range(620):
    w.tick(1)
assert got('Ana', 'end')[-1]['win'] == b.id, 'no fim do tempo vence quem está melhor'
duel(a, b)
w.receive(a, dict(t='block', name='Beto'))
assert got('Ana', 'end')[-1]['win'] == 0
w.receive(b, dict(t='ask', kind='duel', to=a.id))
assert 'não está aceitando' in note('Beto')
w.receive(a, dict(t='unblock', name='Beto'))
duel(a, b)
w.leave(b)
assert got('Ana', 'end')[-1]['win'] == a.id

# ----- dois jogos de verdade
host = Host('127.0.0.1', 0)
games = []
for name, starter in (('Ana', 'squirtle'), ('Beto', 'charmander')):
    link = Link('127.0.0.1', host.port, name, net.PLAIN, 'pinheiro', True)
    pr = Growth.begin(None, starter, link.save)
    pr.lesson = None
    pr.add_captured('pidgey', 7)
    pr.save()
    g = Game(pr, tactical=True)
    g.audio = lambda *_: None
    vale.start(g)
    Online(link, name, net.PLAIN).start(g)
    games.append(g)
ana, beto = games
clock = [time.monotonic()]


def until(done, seconds=8.):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        for g in games:
            g.step(1 / 60, V())
        if done():
            return True
        time.sleep(max(0, clock[0] + 1 / 60 - time.monotonic()))
        clock[0] = time.monotonic()
    return False


try:
    world = host.server.world
    assert until(lambda: all(g.net.on and g.net.hunt.ready and g.net.peers for g in games))
    for me in world.players.values():
        me.steps.allow = lambda *a: True
    for g, x in ((ana, -100), (beto, 100)):
        vale.arrive(g, vale.door(vale.CITIES[1][1]) + V(x, 130))
    assert until(lambda: all(me.seat.data and len(me.seat.data['party']) == 2 for me in world.players.values()))
    until(lambda: False, .4)
    pidgey = next(u for u in ana.progress.party_uids if u != ana.progress.starter)
    ana.life, ana.reserve[pidgey] = 9, (3, 0)
    ana.cooldowns[ana.progress.key, ana.book[0].move] = ana.t + 500
    kept = dict(ana.cooldowns)
    ana.active = True
    people.show(ana, beto.net.id)
    ana.keydown(p.K_d)
    assert 'Termine' in ana.net.chat.lines[-1][1], 'em luta não se desafia ninguém'
    ana.active = False
    ana.keydown(p.K_d)
    ana.keydown(p.K_ESCAPE)
    assert until(lambda: people.visible(beto))
    beto.draw()
    people.reply(beto, people.visible(beto), True)
    assert until(lambda: ana.versus and beto.versus)
    assert ana.life == ana.progress.max_hp and ana.reserve[pidgey][0] == ana.versus.tops[pidgey], 'todos entram de vida cheia'
    assert not ana.cooldowns
    ana.cast(0)
    assert not ana.cast_move, 'espera a contagem'
    ana.draw()
    for k in (p.K_z, p.K_i, p.K_g, p.K_x, p.K_l, p.K_m, p.K_e):
        ana.keydown(k)
        assert not (ana.bag or ana.board or ana.field.menu or ana.attempt or ana.atlas), k
    from vale.gameplay import session
    assert session.capture(ana)['team'].get(pidgey) != ana.versus.tops[pidgey], 'a vida emprestada não é salva'
    assert until(lambda: ana.versus.phase == beto.versus.phase == 'fight')
    ana.auto_attack = beto.auto_attack = False
    ana.cast(0)
    assert ana.hit > ana.t and until(lambda: beto.telegraphs, 2)
    beto.draw()
    assert until(lambda: beto.life < beto.progress.max_hp and ana.hp == beto.life, 3)
    ana.draw()
    from vale.ui import interface
    keep, ana.hp = ana.hp, 0
    assert 'Beto está escolhendo' in interface.message(ana, True, False)
    ana.hp = keep
    # A troca pede o servidor e os dois jogos mostram o mesmo.
    until(lambda: ana.t - ana.hit > ana.move.duration)
    party.choose(ana, pidgey)
    assert until(lambda: ana.progress.key == pidgey and not ana.swapping and beto.target_info()[0] == 'pidgey' and beto.wild is beto.versus.peer.pet, 5)
    beto.draw()
    assert board.standing(ana) == (2, 2)
    until(lambda: False, .5)
    for _ in range(2):
        ana.click(board.QUIT.center, 1)
    assert until(lambda: not ana.duel and not beto.duel, 3)
    assert ana.life == 9 and ana.progress.key == ana.progress.starter and ana.reserve[pidgey][0] == 3 and ana.cooldowns == kept
    assert ana.progress.max_hp != 0 and not ana.progress.tops and not any(getattr(sp, 'guest', False) for sp in ana.spawns.spawns)
    assert beto.net.result['win'] == beto.net.id and ana.net.result['win'] == beto.net.id
    ana.draw(), beto.draw()
    # Queda da conexão no meio: a equipe volta do mesmo jeito.
    ana.net.ties.invite(ana, beto.net.id, 'duel')
    assert until(lambda: beto.net.ties.asks)
    people.reply(beto, people.visible(beto), True)
    assert until(lambda: ana.versus and beto.versus)
    beto.net.close()
    assert until(lambda: not ana.duel and not beto.duel)
    assert ana.life == 9
finally:
    for g in games:
        g.net.close()
    host.stop()
print('Duelo entre jogadores: ok')
