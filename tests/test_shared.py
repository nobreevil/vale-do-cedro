"""Mundo compartilhado: os mesmos selvagens, a mesma vida, uma captura só e golpes vistos por todos."""
import _bootstrap
from pathlib import Path
import runpy
import tempfile
import time

from vale.gameplay.pokemon import default_ivs, xp_for_level
from vale.net import protocol as net
from vale.net.accounts import Accounts, Seat
from vale.net.wilds import ALERT, CALM, FIGHT, table
from vale.gameplay import rules
from vale.net.world import World

ROOT = Path(__file__).resolve().parents[1]
GOOD = dict(p=[0, 0], q=[0, 0], f=2, g=1, w=0, u=0, r='', k='squirtle', l=5, s=0, a=1, h=100, m='')

# A lista do servidor acompanha o mapa.
tool = runpy.run_path(str(ROOT / 'tools/world/shared_wilds.py'))
assert tool['text']() == (ROOT / 'data/wilds.json').read_text(encoding='utf-8'), 'rode tools/world/shared_wilds.py'
assert tool['places']() == (ROOT / 'data/places.json').read_text(encoding='utf-8'), 'rode tools/world/shared_wilds.py'
assert len({q['id'] for q in table()}) == len(table()) > 40

# ----- regras do servidor, sem rede
w = World(seed=5, hour=12)
W = w.wilds
box = {}


def enter(name, x, y, **more):
    box[name] = []
    me = w.join(name, net.PLAIN, box[name].append)
    me.seat = Seat(Accounts(), name)
    me.seat.data = dict(pack=[3] * 9, instances=[dict(uid='u', line='squirtle', xp_total=xp_for_level(20), ivs=default_ivs(15), nature='Dócil')])
    stand(me, x, y, **more)
    return me


def stand(me, x, y, **more):
    me.steps.pos = None         # os testes mudam de lugar à vontade
    assert w.receive(me, dict(t='state', s=GOOD | dict(p=[x, y], q=[x, y]) | more))


def got(name, kind):
    return [m for m in box[name] if m['t'] == kind]


def wait(seconds, dt=.1):
    for _ in range(round(seconds / dt)):
        w.tick(dt)


wild = next(q for q in W.all if not q.spec.get('night'))
x, y = wild.spec['home']
send = lambda me, kind, **more: w.receive(me, dict(dict(t=kind, i=wild.i, gen=wild.gen), **more))
a, b = enter('Ana', x + 50, y), enter('Beto', x + 300, y)
assert len(got('Ana', 'wilds')[0]['w']) == len(table())
assert got('Ana', 'wilds')[0]['w'] != got('Beto', 'wilds') and got('Ana', 'wilds')[0]['w'] == got('Beto', 'wilds')[0]['w']
wait(1)
assert wild.own == a.id, 'conduz quem está mais perto'
stand(b, x + 10, y)
wait(1)
assert wild.own == a.id, 'e não troca à toa'
# Só o condutor move, e só dentro do território.
assert w.receive(b, dict(t='lead', w=[[wild.i, wild.gen, x + 9, y, 1, 0]])) and wild.x == x
assert w.receive(a, dict(t='lead', w=[[wild.i, wild.gen, x + 9, y, 1, 1]])) and wild.x == x + 9
w.receive(a, dict(t='lead', w=[[wild.i, wild.gen, x + 5000, y, 1, 1]]))
assert wild.x == x + 9
wait(.2)
assert got('Beto', 'wild')[-1]['w'][-1][3] == x + 9
for bad in ([[1]], [[wild.i, wild.gen, float('nan'), 0, 0, 0]], [[9999, 1, 0, 0, 0, 0]], 'x', [[wild.i, wild.gen, 0, 0, 9, 0]]):
    assert not w.receive(a, dict(t='lead', w=bad)), bad
assert not send(a, 'hit', m=7) and not send(a, 'hit', m='tackle', most=-4) and not send(a, 'hit') and not send(a, 'cast', m=5, x=0, y=0)
assert not send(a, 'fx', k='sleep') and not w.receive(a, dict(t='hit', i=True, gen=1, m='tackle')) and not send(a, 'ball', m='bola infinita')
hit = lambda me, n: W.hurt(me, wild, 'tackle', n)


def use(me, key, uid='u'):
    assert w.receive(me, dict(t='use', m=key, u=uid, x=wild.x, y=wild.y))


def blow(me, key, after=.5, **more):
    """Golpe completo de um parceiro. Devolve o dano que o servidor contou."""
    use(me, key)
    wait(after)
    assert send(me, 'hit', m=key, **more)
    return got(me.name, 'hurt')[-1]['n']


# O juiz: só vale golpe que o parceiro guardado conhece, já recarregado, ao alcance e lançado antes.
assert send(a, 'hit', m='water_gun') and got('Ana', 'hurt')[-1]['n'] == 0, 'acerto sem golpe'
wild.hp = 999
one = blow(a, 'water_gun', .7)
assert 5 < one < (135 if got('Ana', 'hurt')[-1]['c'] else 90) and wild.hp == 999 - one and got('Beto', 'hurt')[-1]['n'] == one, one
send(a, 'hit', m='water_gun')
assert got('Ana', 'hurt')[-1]['n'] == 0, 'um golpe não acerta duas vezes'
assert blow(a, 'water_gun') == 0, 'ainda recarregando'
wait(5)
assert blow(a, 'water_gun', .7, most=4) == 4, 'aula de Carvalho: bate mais fraco'
wait(5)
assert blow(a, 'psychic') == 0 and blow(a, 'hydro_cannon') == 0, 'golpes que Squirtle não tem'
use(a, 'tackle', 'outro')
wait(.5)
send(a, 'hit', m='tackle')
assert got('Ana', 'hurt')[-1]['n'] == 0, 'parceiro que a conta não tem'
stand(a, x + 800, y)
assert blow(a, 'water_gun', .7) == 0, 'longe do alcance'
stand(a, x + 50, y)
wait(3)
shots = [blow(a, 'shot', .3) for _ in range(12)]
assert 2 <= sum(map(bool, shots)) <= 4, shots
assert not got('Ana', 'back')
# Queimadura e veneno contam no servidor, e a defesa do selvagem também.
W.afflict(a, wild, 'burn')
hp = wild.hp
assert got('Beto', 'fx')[-1]['k'] == 'burn'
wait(7)
assert hp - wild.hp == 6 * 3 and wild.status is None, hp - wild.hp
wild.guard = w.t + 2
assert blow(a, 'water_gun', .7) <= round(90 * .6)
send(a, 'mend', n=50)
assert wild.hp < 999 - one and wild.hp == got('Ana', 'hurt')[-1]['hp'], 'curar exige um golpe que cure'

# Passos: correr pode, atravessar o mapa não. Portas e arenas são viagens do próprio jogo.
walker = enter('Rita', 0, 0)
walk = lambda *q: w.receive(walker, dict(t='state', s=GOOD | dict(p=list(q), q=list(q))))
for i in range(60):
    wait(.1)
    walk(26 * i, 0)
assert not got('Rita', 'back') and walker.state['p'] == [26 * 59, 0]
walk(9000, 0)
assert got('Rita', 'back')[-1]['p'] == [26 * 59, 0] and walker.state['p'] == [26 * 59, 0]
wait(3)
from vale.net.referee import places
walk(*places()[0])
assert walker.state['p'] == places()[0], 'porta conhecida'
walk(*places()[-1])
assert walker.state['p'] == places()[0], 'mas não uma atrás da outra'
w.receive(walker, dict(t='state', s=GOOD | dict(p=places()[0], q=[0, 0])))
assert walker.state['q'] == places()[0], 'o parceiro não fica sozinho do outro lado do mapa'
w.leave(walker)
wild.hp, wild.threat, wild.own, wild.flags = wild.top, {}, a.id, 0

# Quem bate num selvagem calmo vira o alvo dele. A vida é uma só.
top = wild.hp
hit(b, 10)
assert wild.own == b.id and wild.flags & FIGHT and wild.hp == top - 10
assert got('Ana', 'hurt')[-1]['hp'] == top - 10
hit(a, 12)
assert wild.own == b.id, 'não troca de alvo por pouco'
hit(a, 16)
assert wild.own == a.id, 'mas se vira contra quem machuca mais'
stand(a, x + 50, y, a=0)
wait(1)
assert wild.own == b.id, 'parceiro caído solta o selvagem para quem continua de pé'
stand(a, x + 50, y)
stand(b, x + 5000, y)
wait(1)
assert wild.own == a.id
hp = wild.hp
send(b, 'hit', m='tackle')
assert wild.hp == hp and got('Beto', 'hurt')[-1]['n'] == 0, 'longe demais não acerta'
w.receive(a, dict(t='lead', w=[[wild.i, wild.gen, x, y, 1, 0]]))
wait(CALM + 1)
assert wild.hp == top and not wild.threat, 'sem luta, a vida volta'

# Pokébola: só no corpo, com preferência de quem derrotou, e uma por vez.
stand(b, x + 60, y)
send(a, 'ball', m='pokeball')
assert 'primeiro' in got('Ana', 'held')[-1]['why'], 'de pé não se captura'
luck, old = w.rng.random, wild.gen
throw = lambda who: w.receive(who, dict(t='ball', i=wild.i, gen=old, m='pokeball'))
hit(a, wild.top)
assert not wild.alive and got('Beto', 'fell')[-1] == dict(t='fell', i=wild.i, gen=old, by=[a.id], group=[], body=1, k='')
w.rng.random = lambda: .999
throw(b)
assert not got('Beto', 'held')[-1]['ok'] and 'derrotou' in got('Beto', 'held')[-1]['why']
throw(a)
assert got('Ana', 'held')[-1]['ok'] and not got('Ana', 'held')[-1]['s'] and got('Beto', 'toss')[-1]['by'] == a.id
throw(a)
assert got('Ana', 'held')[-1]['gone'], 'uma Pokébola por corpo'
wait(wild.spec['respawn'] + 1)
assert wild.alive and wild.gen == old + 1 and got('Ana', 'born')[-1]['w'] == got('Beto', 'born')[-1]['w']

# Passada a preferência, qualquer um pode. Sem Pokébola guardada, ninguém.
stand(a, x + 50, y)
stand(b, x + 60, y)
old = wild.gen
hit(a, wild.top)
wait(rules.BODY_OWNER + .5)
w.rng.random = lambda: 0.
b.seat.thrown = {}
b.seat.data['pack'] = [0] * 9
throw(b)
assert 'mochila' in got('Beto', 'held')[-1]['why'], 'sem Pokébola guardada'
b.seat.data['pack'] = [1] * 9
throw(b)
assert got('Beto', 'held')[-1]['ok'] and got('Beto', 'held')[-1]['s'] and b.hands.fresh[wild.spec['species']]
old, w.rng.random = wild.gen, luck
wait(wild.spec['respawn'] + 1)
old = wild.gen
hit(a, wild.top)
wait(rules.BODY_TIME + 2)
throw(a)
assert got('Ana', 'held')[-1]['gone'], 'o corpo some com o tempo'
stand(a, x + 50, y)
stand(b, x + 60, y)

# Queda: ganha quem ajudou de verdade.
c = enter('Cris', x, y + 80)
hit(c, 1)
hit(a, wild.top // 2)
hit(b, wild.top)
assert sorted(got('Cris', 'fell')[-1]['by']) == [a.id, b.id]

# As Clefairy aparecem para todos à noite, com um só condutor.
ring = [q for q in W.all if q.spec.get('night')]
assert ring and not any(q.alive for q in ring)
stand(a, *ring[0].spec['home'])
stand(b, *ring[2].spec['home'])
w.hour = 21
wait(2)
assert all(q.alive for q in ring) and len({q.own for q in ring}) == 1 and ring[0].own
w.receive(a, dict(t='shy'))
wait(1)
assert not any(q.alive for q in ring)
w.leave(a), w.leave(b), w.leave(c)
wait(1)
assert not any(q.own for q in W.all)

# ----- dois jogos de verdade no mesmo servidor
from vale.game import Game, Growth, V, ensure_display, p
from vale.gameplay import instinct, mob
from vale.net.link import Link
from vale.net.online import Online
from vale.net.server import Host
from vale.world import vale

ensure_display()
host = Host('127.0.0.1', 0)
world = host.server.world


def player(folder, name, token, starter, level=None):
    link = Link('127.0.0.1', host.port, name, net.PLAIN, token, True)
    g = Game(Growth.begin(None, starter, link.save), tactical=True)
    g.progress.lesson = None
    g.audio = lambda *a: None
    vale.start(g)
    if level:
        g.progress.gain(level)
        g.life = g.progress.max_hp
        from vale.actors.actors import RIGS
        from vale.engine.motion import Motion
        g.companion = Motion(RIGS[g.progress.form], 1, seed=23)
    Online(link, name, net.PLAIN).start(g)
    return g


def until(test, *games, seconds=10):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        for g in games:
            g.step(1 / 60, V())
        if test():
            return True
        time.sleep(1 / 240)
    return False


def beside(g, sp, dx):
    at = next(q for r in (dx, dx * .8, dx * 1.2) for k in range(0, 360, 20) if g.field.free(q := sp.pos + V(r, 0).rotate(k)))
    g.pos, g.pet = at.copy(), at.copy()
    g._cam_pos = g._cam_target()
    g.calm_until = g.t + 60


with tempfile.TemporaryDirectory() as d:
    ana, beto = player(d, 'Ana', 'a' * 32, 'squirtle', 4000), player(d, 'Beto', 'b' * 32, 'pikachu', 4000)
    both = ana, beto
    assert until(lambda: ana.net.hunt.ready and beto.net.hunt.ready, *both)
    for me in world.players.values():       # o teste leva os dois de um lado para o outro
        me.steps.allow = lambda *a: True
    look = lambda g: [(q.id, q.gen, q.alive, q.level, q.shiny, str(q.traits)) for q in g.net.hunt.all]
    assert look(ana) == look(beto), 'os mesmos indivíduos nos dois jogos'
    assert not ana.hp and ana.spawns.selected is None, 'o encontro principal virou um selvagem comum'

    def mate(g, sp):
        return g.net.hunt.all[sp.net]

    sp = next(q for q in ana.net.hunt.all if q.id.startswith('bosque') or q.temper == 'arisco' and q.alive)
    beside(ana, sp, 110)
    assert until(lambda: not sp.remote, *both), 'Ana está mais perto e conduz'
    beside(beto, sp, 170)
    beto.pet = beto.pos + V(20, 0)
    twin = mate(beto, sp)
    assert twin.remote
    far, moved, last = 0, 0, twin.pos.copy()
    end = time.monotonic() + 7
    while time.monotonic() < end:
        for g in both:
            g.step(1 / 60, V())
        far = max(far, twin.pos.distance_to(sp.pos))
        assert twin.pos.distance_to(last) < 12, 'sem saltos'
        moved += twin.pos.distance_to(last)
        last = twin.pos.copy()
        time.sleep(1 / 240)
    assert far < 60 and (moved > 5 or sp.pos.distance_to(sp.home) < 1), (far, moved)

    # Beto ataca: a vida cai nos dois jogos e o selvagem vira contra ele.
    beside(beto, sp, 90)
    beto.pet = beto.pos.copy()
    entry = next(e for e in beto.spawns.targets(beto, limit=99) if e['obj'] is twin)
    beto.spawns.lock(beto, entry)
    beto.auto_attack = ana.auto_attack = False
    beto.cast(0)
    assert beto.active and until(lambda: twin.debt, *both), beto.note
    assert until(lambda: sp.truth < sp.max_hp and beto.hp == sp.hp, *both), (beto.hp, sp.hp)
    assert until(lambda: sp.remote and not twin.remote, *both), 'o condutor agora é quem luta'
    peer = next(iter(ana.net.peers.values()))
    assert peer.move is beto.move and peer.busy > 0, 'Ana viu o golpe do parceiro do Beto'
    ana.draw(), beto.draw()
    home = ana.pos.copy()
    for dx in range(300, 1300, 200):        # vizinho na borda da tela ou fora dela
        ana.pos.x = home.x - dx
        ana._cam_pos = ana._cam_target()
        ana.draw()
    ana.pos.update(home)
    ana._cam_pos = ana._cam_target()

    # O golpe do selvagem contra o Beto aparece para a Ana, sem machucar quem não luta.
    before = ana.life
    world.wilds.all[sp.net].hp = sp.max_hp      # ferido, o arisco foge em vez de atacar
    world.wilds.all[sp.net].touch()
    beto.next = 0
    assert until(lambda: sp.fight and sp.fight['foe_aim'] is not None or not sp.alive, *both, seconds=14), 'aviso visível'
    ana.draw()
    until(lambda: False, *both, seconds=1)
    assert ana.life == before

    # Efeito de status vale para os dois.
    if sp.alive:
        host.loop.call_soon_threadsafe(world.wilds.afflict, world.named('Beto'), world.wilds.all[sp.net], 'paralysis')
        assert until(lambda: ana.statuses.get(sp, ana.t) or ana.spawns.selected is sp and ana.statuses.get('foe', ana.t), *both)

    # Os dois derrubam juntos e os dois ganham.
    world.wilds.all[sp.net].hp = 40
    world.wilds.all[sp.net].touch()
    assert until(lambda: sp.truth == 40, *both)
    ana.spawns.focus(ana, sp)
    # Sempre na linha de execução do servidor, a única que pode escrever na conexão.
    deal = lambda name, n: host.loop.call_soon_threadsafe(world.wilds.hurt, world.named(name), world.wilds.all[sp.net], 'tackle', n)
    deal('Ana', 12), deal('Beto', 12)
    assert until(lambda: sp.truth == 16, *both) and ana.hp == beto.hp == 16
    xp = [g.progress.instance().xp_total for g in both]
    beto.wound(400, 'shot')
    assert beto.hp == 1, 'a queda espera o servidor'
    deal('Beto', 400)
    assert until(lambda: not sp.alive and not twin.alive, *both)
    assert all(g.progress.instance().xp_total > old for g, old in zip(both, xp)), 'prêmio para quem ajudou'
    assert ana.fallen and beto.fallen and not ana.hp and not beto.hp
    assert not ana.progress.respawns and until(lambda: not (ana.growing or beto.growing), *both)
    ana.draw(), beto.draw()

    # Volta igual para os dois.
    old = sp.gen
    world.wilds.all[sp.net].back = 0
    assert until(lambda: sp.alive and twin.alive, *both) and sp.gen == twin.gen == old + 1 and sp.traits == twin.traits

    # Captura: o corpo é o mesmo para os dois, e só um leva.
    for g in both:
        g.progress.pack[g.progress.ball_indices()['pokeball']] = 9
        g.progress.save()
        beside(g, sp, 100)
        g.spawns.focus(g, mate(g, sp))
        g.active = True
    until(lambda: False, *both, seconds=2.3)     # a mochila chega ao servidor
    chance, world.rng.random = world.rng.random, lambda: 0.
    owned = [len(g.progress.instances) for g in both]
    for g in both:
        g.bodies.clear()
    ana.keydown(p.K_e)
    assert not ana.bodies, 'de pé não se captura'
    deal('Ana', sp.max_hp)
    assert until(lambda: ana.bodies and beto.bodies, *both)
    until(lambda: False, *both, seconds=.6)
    assert ana.bodies[0].mine and not beto.bodies[0].mine
    ana.keydown(p.K_e)
    assert not ana.bodies[0].throw, 'espera a resposta'
    assert until(lambda: ana.bodies[0].throw and beto.bodies[0].throw, *both), (ana.note, beto.bodies)
    assert beto.bodies[0].throw.won and not beto.bodies[0].throw.mine
    ana.draw(), beto.draw()
    assert until(lambda: not ana.bodies and not beto.bodies, *both, seconds=20)
    assert [len(g.progress.instances) for g in both] == [owned[0] + 1, owned[1]]

    # Falha: o corpo some para os dois e ninguém ganha o Pokémon.
    world.wilds.all[sp.net].back = 0
    assert until(lambda: sp.alive and twin.alive and not ana.growing, *both)
    beto.spawns.focus(beto, twin)
    beto.active = True
    deal('Beto', twin.max_hp)
    world.rng.random = lambda: .999
    assert until(lambda: ana.bodies and beto.bodies, *both)
    until(lambda: False, *both, seconds=.6)
    beto.keydown(p.K_e)
    assert until(lambda: beto.bodies and beto.bodies[0].throw and ana.bodies[0].throw, *both), beto.note
    assert until(lambda: not beto.bodies and not ana.bodies, *both, seconds=50)      # o Shiny fica 45 s no chão
    assert [len(g.progress.instances) for g in both] == [owned[0] + 1, owned[1]]
    world.rng.random = chance

    # Moradores: quem chega depois encontra todos no mesmo ponto da ronda.
    town = vale.door('care') + V(0, 60)
    vale.arrive(ana, town)
    until(lambda: False, *both, seconds=2.5)
    for k in ('gardener', 'scout'):
        ana.residents[k][1].update(vale.point(*vale.ROUNDS[k][0]))
        ana.rounds[k] = 0, 3.
    vale.arrive(beto, town + V(60, 0))
    near = [k for k, (_, q) in ana.residents.items() if q.distance_to(town) < 700]
    apart = lambda: max(ana.residents[k][1].distance_to(beto.residents[k][1]) for k in near)
    assert near and until(lambda: beto.net.folk.heard, *both)
    until(lambda: False, *both, seconds=2)
    worst = 0
    for _ in range(6):
        until(lambda: False, *both, seconds=.5)
        worst = max(worst, apart())
    assert worst < 24 and not ana.net.folk.heard, (worst, near)
    assert all(ana.rounds[k][0] == beto.rounds[k][0] or min(ana.rounds[k][1], beto.rounds[k][1]) < .6 for k in near)
    assert not net.clean_folk([[0, float('inf'), 0, 0, 0]], None) and not net.clean_folk([[0, 0, 0, 9, 0]], None)

    # A conexão do Beto cai: ele segue sozinho e, ao voltar, retoma o mundo de todos.
    import socket
    beto.net.link.sock.shutdown(socket.SHUT_RDWR)
    assert until(lambda: not beto.net.hunt.ready, *both)
    assert not any(q.remote for q in beto.net.hunt.all)
    until(lambda: False, *both, seconds=.5)
    beto.draw()
    assert until(lambda: beto.net.hunt.ready, *both, seconds=15) and look(ana) == look(beto)

    # Sozinho nada muda: o encontro principal existe e a vida é local.
    solo = Game(Growth.begin(Path(d) / 'solo.json', 'squirtle'), tactical=True)
    vale.start(solo)
    solo.wound(30, 'shot')
    assert solo.hp == 70 and solo.net is None
    for g in both:
        g.net.close()
host.stop()
print('Mundo compartilhado: ok')
