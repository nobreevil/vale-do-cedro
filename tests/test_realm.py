"""Clãs, mercado, missões, conquistas, ranking, chefes e invasões: regras do servidor e telas."""
import _bootstrap
import copy
from datetime import date, timedelta
import time

from vale.net import clans, events, feats, ledger, market, protocol as net, social, vault
from vale.net.accounts import Accounts, Seat
from vale.net.link import Link
from vale.net.server import Host
from vale.net.world import World

from vale.game import Game, Growth, V, ensure_display, p
from vale.net.online import Online
from vale.net.realm import Form
from vale.ui import focus, atlas, chat, hub, people, realm as ui
from vale.world import vale

ensure_display()
GOOD = dict(p=[0, 0], q=[0, 0], f=2, g=1, w=0, u=0, r='', k='squirtle', l=5, s=0, a=1, h=100, m='')
CASH = str(ledger.COINS)
saves = {}


def hero(starter='squirtle', coins=9000):
    """Progresso guardado, com um Pidgey a mais."""
    pr = Growth.begin(None, starter, lambda data: saves.__setitem__('x', data))
    pr.add_captured('pidgey', 7)
    pr.pack[ledger.COINS], pr.pack[0] = coins, 50
    pr.save()
    return copy.deepcopy(saves['x'])


w, box, disk = World(seed=5, hour=12), {}, Accounts()
w.friends.store = disk


def enter(name, x=0, y=0, data=None, seat=None):
    box[name] = []
    if not disk.find(name):
        disk.create(name, '0' * 32, '0' * 64)
    me = w.join(name, net.PLAIN, box[name].append)
    me.seat = seat or Seat(disk, name)
    if data:
        me.seat.data = me.seat.first = data
        me.seat.dirty = True
        me.seat.flush()
    assert w.receive(me, dict(t='state', s=GOOD | dict(p=[x, y], q=[x, y])))
    w.feats.hello(me)
    w.market.count(me)
    return me


def got(name, kind):
    return [m for m in box[name] if m['t'] == kind]


def money(me):
    return me.seat.data['pack'][ledger.COINS]


def ok(me, msg):
    """Envia e devolve (deu certo, motivo)."""
    assert w.receive(me, msg), msg
    q = got(me.name, 'sold')[-1]
    return bool(q['ok']), q['why']


ana, beto, caio = enter('Ana', data=hero()), enter('Beto', 60, 0, hero('charmander', 5000)), enter('Caio', 90, 0, hero('pikachu', 100))
bird = next(q['uid'] for q in ana.seat.data['instances'] if q['line'] == 'pidgey')

# ----- mercado
sell = dict(t='market', k='sell', o=dict(mon=[bird], pack={}, stones={}), price=1000)
for bad in (dict(t='market'), dict(t='market', k='store'), sell | dict(price=0), sell | dict(price=1.5), sell | dict(price=True), sell | dict(price=market.TOP + 1),
            sell | dict(o=social.empty()), sell | dict(o=dict(mon=[], pack={CASH: 5}, stones={})), sell | dict(o=dict(mon=[bird], pack={'0': 1}, stones={})),
            dict(t='market', k='see', tab='x', page=0, o=0), dict(t='market', k='see', tab='mon', page='0', o=0), dict(t='market', k='see', tab=[], page=0, o=0)):
    assert not w.receive(ana, bad), bad
assert not ok(ana, sell | dict(o=dict(mon=['squirtle'], pack={}, stones={})))[0], 'o inicial não sai'
assert not ok(ana, sell | dict(o=dict(mon=['nada'], pack={}, stones={})))[0]
assert ok(ana, sell)[0] and bird not in {q['uid'] for q in ana.seat.data['instances']}, 'o Pokémon fica com o servidor'
assert got('Ana', 'traded')[-1]['give']['mon'] == [bird] and ana.seat.epoch == 1
assert not ok(ana, sell)[0], 'não anuncia duas vezes'
w.receive(beto, dict(t='market', k='see', tab='mon', page=0, q='PIDG', o=0))
page = got('Beto', 'stall')[-1]
assert len(page['w']) == 1 and page['w'][0][1:3] == ['Ana', 1000] and page['w'][0][3]['uid'] == bird
w.receive(beto, dict(t='market', k='see', tab='mon', page=0, q='onix', o=0))
assert not got('Beto', 'stall')[-1]['w']
lot = page['w'][0][0]
buy = dict(t='market', k='buy', id=lot, price=1000)
assert not ok(beto, buy | dict(price=1))[0], 'o preço precisa ser o mostrado'
assert not ok(caio, buy)[0] and money(caio) == 100, 'sem moedas'
assert not ok(ana, buy)[0], 'não compra de si'
seat, had = ana.seat, money(ana)
w.leave(ana)                                    # a venda vale com o dono fora
assert ok(beto, buy)[0] and money(beto) == 4000 and sum(q['line'] == 'pidgey' for q in beto.seat.data['instances']) == 2
assert not ok(caio, buy)[0], 'só uma pessoa leva'
new = got('Beto', 'traded')[-1]['get']['mon'][0]
assert new['uid'] != bird and new['ivs'], 'identificador novo'
ana = enter('Ana', seat=seat)
assert got('Ana', 'box')[-1]['n'] == 1 and money(ana) == had
assert ok(ana, dict(t='market', k='take'))[0] and money(ana) == had + 950, 'a taxa é de 5%'
assert not ok(ana, dict(t='market', k='take'))[0] and money(ana) == had + 950, 'a entrega sai uma vez só'
# Retirar, limite, prazo e o que fica gravado.
for i in range(market.LOTS):
    assert ok(ana, dict(t='market', k='sell', o=dict(mon=[], pack={'0': 1}, stones={}), price=10 + i))[0]
assert not ok(ana, dict(t='market', k='sell', o=dict(mon=[], pack={'1': 1}, stones={}), price=10))[0]
balls = ana.seat.data['pack'][0]
mine = next(q for q in w.market.book['lots'] if q['by'] == 'Ana')
assert not ok(beto, dict(t='market', k='drop', id=mine['id']))[0], 'só o dono retira'
assert ok(ana, dict(t='market', k='drop', id=mine['id']))[0] and ana.seat.data['pack'][0] == balls + 1
assert market.Market(w).book == w.market.book, 'o mercado sobrevive ao servidor fechar'
for q in w.market.book['lots']:
    q['at'] -= market.LAST + 5
w.market.wait = 0
w.market.tick(.1)
assert not w.market.book['lots'] and w.market.box('Ana')['pack'] == {'0': market.LOTS - 1}, 'o que venceu volta'
assert ok(ana, dict(t='market', k='take'))[0] and ana.seat.data['pack'][0] == balls + market.LOTS
# Com o PC cheio, moedas e itens chegam e o Pokémon continua esperando.
w.market.mail('Ana', vault.empty(50, mon=[dict(new, uid='pidgey~aaaaaaaa')]))
room, vault.ROOM = vault.ROOM, len(ana.seat.data['instances'])
had = money(ana)
assert not ok(ana, dict(t='market', k='take'))[0] and money(ana) == had + 50 and len(w.market.box('Ana')['mon']) == 1 and not w.market.box('Ana')['pack']
vault.ROOM = room
assert ok(ana, dict(t='market', k='take'))[0] and money(ana) == had + 50 and not w.market.box('Ana')
# Uma volta depois da queda recebe o que faltou, com o aviso.
assert all(len(q) == 4 for q in ana.seat.log) and ledger.sound(ana.seat.data) == ''
assert ana.seat.put(hero(), ['a', 1], ana.seat.epoch - 1) is None, 'progresso de antes da compra não vale'

# ----- clãs
make = dict(t='clan', k='make', name='Cedro Azul', tag='caz', color=2)
for bad in (make | dict(color=99), make | dict(color='1'), dict(t='clan', k='x'), dict(t='clan', k='give', n=-5), dict(t='clan', k='give', n=True), dict(t='clan', k='rank', name='Beto', up=1)):
    assert not w.receive(ana, bad), bad
assert not ok(caio, make)[0], 'fundar custa moedas'
assert not ok(ana, make | dict(tag='x'))[0] and not ok(ana, make | dict(name='!'))[0]
had = money(ana)
assert ok(ana, make)[0] and money(ana) == had - clans.COST
assert got('Ana', 'clan')[-1]['c']['tag'] == 'CAZ' and got('Beto', 'tags')[-1]['w'][-1][:3] == [ana.id, 'CAZ', 2]
assert not ok(beto, make | dict(name='Outro'))[0], 'sigla repetida'


def bring(a, b, yes=True):
    assert w.receive(a, dict(t='ask', kind='clan', to=b.id))
    return got(b.name, 'ask') and w.receive(b, dict(t='answer', kind='clan', to=a.id, yes=yes))


bring(beto, ana)
assert 'não está em um clã' in got('Beto', 'note')[-1]['text']
bring(ana, beto)
bring(ana, caio)
cedar = w.clans.of('Beto')
assert cedar is w.clans.of('Caio') is w.clans.of('Ana') and cedar['members'] == dict(Ana=[2, 0], Beto=[0, 0], Caio=[0, 0])
w.receive(beto, dict(t='say', text='oi clã', c=1))
assert got('Caio', 'say')[-1]['c'] == 1
eva = enter('Eva')
w.receive(beto, dict(t='say', text='só nós', c=1))
assert not got('Eva', 'say')
w.receive(beto, dict(t='ask', kind='clan', to=eva.id))
assert not got('Eva', 'ask'), 'membro comum não convida'
w.receive(beto, dict(t='clan', k='kick', name='Caio'))
w.receive(beto, dict(t='clan', k='kick', name='Ana'))
assert len(cedar['members']) == 3
w.receive(ana, dict(t='clan', k='rank', name='Beto', up=True))
w.receive(beto, dict(t='clan', k='rank', name='Caio', up=True))
assert cedar['members']['Beto'][0] == 1 and cedar['members']['Caio'][0] == 0, 'só o líder muda cargos'
w.receive(beto, dict(t='clan', k='note', text='Treino às 20h'))
assert got('Caio', 'clan')[-1]['c']['note'] == 'Treino às 20h'
had = money(ana)
assert ok(ana, dict(t='clan', k='give', n=1000))[0] and money(ana) == had - 1000 and clans.level(cedar['xp']) == 2 == w.clans.bonus(beto)
assert not ok(ana, dict(t='clan', k='give', n=10 ** 6))[0] and cedar['xp'] == 1000
assert clans.level(0) == 1 and clans.level(clans.step(10)) == 10 == clans.level(10 ** 9) and clans.level(clans.step(5) - 1) == 4
w.receive(beto, dict(t='clan', k='kick', name='Caio'))
assert w.clans.of('Caio') is None and got('Caio', 'clan')[-1]['c'] is None
w.receive(ana, dict(t='clan', k='quit'))
assert cedar['members'] == {'Beto': [2, 0]}, 'o oficial herda a liderança'
assert clans.Clans(w).all == w.clans.all
w.receive(beto, dict(t='clan', k='quit'))
assert not w.clans.all, 'sem ninguém o clã acaba'

# ----- missões do dia, conquistas e ranking
real = feats.today
day = date(2030, 5, 6)
feats.today = lambda: day
card = w.feats.fresh(ana)
table = [q.spec for q in w.wilds.all]
assert feats.jobs('Ana', day, 7, table) == feats.jobs('ana', day, 7, table) and len(card['jobs']) == 3
for n in range(60):         # todo dia, para qualquer nível, o pedido existe no mapa
    for top in (5, 12, 40):
        for q in feats.jobs('Ana', day + timedelta(n), top, table):
            assert q['k'] != 'foe' or any(s['species'] == q['a'] and s['levels'][0] <= top + 2 for s in table)
card['jobs'] = [dict(k='beat', a='', n=2, have=0, pay=200, ok=0), dict(k='foe', a='pidgey', n=1, have=0, pay=250, ok=0), dict(k='catch', a='', n=1, have=0, pay=250, ok=0)]
bird, rat = (next(q for q in w.wilds.all if q.spec['species'] == s) for s in ('pidgey', 'rattata'))


def beat(me, wild, ball=False):
    if not wild.alive:
        w.wilds.born(wild)
    wild.x, wild.y = me.state['p']
    wild.threat = {me.id: wild.top}
    w.wilds.fall(wild)
    if ball:
        dice, w.rng.random = w.rng.random, lambda: 0.
        me.seat.thrown = {}
        w.receive(me, dict(t='ball', i=wild.i, gen=wild.gen, m='pokeball'))
        w.rng.random = dice


assert w.receive(ana, dict(t='feat', k='job', i=0)) and not card['jobs'][0]['ok'], 'sem cumprir não há prêmio'
beat(ana, rat)
beat(ana, bird)
beat(ana, bird, True)
assert [q['have'] for q in card['jobs']] == [2, 1, 1] and card['n'] == dict(card['n'], beat=3, catch=1)
had = money(ana)
w.receive(ana, dict(t='feat', k='all'))
assert money(ana) == had, 'o prêmio do dia espera as três'
for i in (0, 0, 1, 2, 2):
    assert w.receive(ana, dict(t='feat', k='job', i=i))
assert money(ana) == had + 700, 'cada missão paga uma vez'
w.receive(ana, dict(t='feat', k='all'))
w.receive(ana, dict(t='feat', k='all'))
assert money(ana) == had + 700 + 450 and card['streak'] == 1
for n in range(6):
    day += timedelta(1)
    for q in w.feats.fresh(ana)['jobs']:
        q['ok'] = 1
    w.receive(ana, dict(t='feat', k='all'))
assert card['streak'] == 7 and sum(ana.seat.data['stones'].values()) == 1, 'sete dias rendem uma pedra'
day += timedelta(2)
for q in w.feats.fresh(ana)['jobs']:
    q['ok'] = 1
w.receive(ana, dict(t='feat', k='all'))
assert card['streak'] == 1, 'pular um dia recomeça a conta'
card['n']['beat'] = 200
had = money(ana)
w.receive(ana, dict(t='feat', k='title', id='beat2'))
assert card['title'] == ''
for key in ('beat2', 'beat2', 'beat3'):
    assert w.receive(ana, dict(t='feat', k='act', id=key))
assert money(ana) == had + 1500 and card['title'] == 'Treinador Dedicado' and w.feats.marks[ana.id][2] == card['title']
for bad in (dict(t='feat', k='act', id=5), dict(t='feat', k='act', id='nada'), dict(t='feat', k='job', i=9), dict(t='feat', k='board', b='x'), dict(t='feat', k='board', b=[])):
    assert not w.receive(ana, bad), bad
w.receive(ana, dict(t='feat', k='title', id=''))
assert card['title'] == ''
for n in range(5):
    w.feats.won(beto, ana)
assert w.feats.card('Beto')['n']['duel'] == feats.FOES, 'a mesma pessoa conta até 3 vezes por dia'
w.receive(ana, dict(t='feat', k='board', b='duel'))
assert got('Ana', 'board')[-1]['w'] == [['Beto', 3, 'squirtle', 0]] and got('Ana', 'board')[-1]['me'] == [0, 0]
w.receive(ana, dict(t='feat', k='board', b='team'))
assert {q[0] for q in got('Ana', 'board')[-1]['w']} == {'Ana', 'Beto', 'Caio'} and got('Ana', 'board')[-1]['me'][0]
w.feats.keep()
assert disk.read(disk.key('Ana'), 'feitos')['done'] == ['beat2'] and disk.read(vault.SHARED, 'placar')['Beto']['duel'] == 3
w.feats.erase('Beto')
w.receive(ana, dict(t='feat', k='board', b='dex'))
feats.today = real

# ----- chefes e invasões
assert all(not q.alive for q in w.wilds.all if q.spec.get('event')), 'fora do evento ninguém aparece'
assert w.events.call('boss') and not w.events.call('swarm'), 'um evento por vez'
assert got('Caio', 'event')[-1]['k'] == 'soon'


def wait(seconds, step=.5):
    for _ in range(round(seconds / step)):
        w.tick(step)


wait(events.SOON + 1)
boss = w.events.now['den'][0]
assert boss.alive and boss.top == round(events.LIFE * (1 + events.MORE * (len(w.players) - 1))) == got('Caio', 'born')[-1]['w'][0][10]
hx, hy = boss.spec['home']
for me in (ana, beto, caio, eva):
    me.steps.pos = None
    w.receive(me, dict(t='state', s=GOOD | dict(p=[hx + 50, hy], q=[hx + 50, hy], l=6)))
boss.hp = 1
w.receive(ana, dict(t='ball', i=boss.i, gen=boss.gen, m='pokeball'))
assert not got('Ana', 'held')[-1]['ok'] and 'capturados' in got('Ana', 'held')[-1]['why']
boss.hp, boss.own, boss.cure = 100, ana.id, w.t
w.receive(ana, dict(t='mend', i=boss.i, gen=boss.gen, n=9999))
assert boss.hp == 100 + boss.top // 50, 'o chefe se cura pouco'
boss.hp = boss.top
wait(30)
assert boss.alive and w.events.now
a0, b0, c0 = money(ana), money(beto), money(caio)
w.wilds.hurt(beto, boss, 'tackle', 1)               # quase nada: sem prêmio
w.wilds.hurt(caio, boss, 'tackle', boss.top // 3)
caio.state = caio.state | dict(p=[hx + 9000, hy])     # equipe derrotada, longe na hora do prêmio: recebe do mesmo jeito
w.wilds.hurt(ana, boss, 'tackle', boss.hp)
end = got('Eva', 'event')[-1]
assert end['k'] == 'end' and end['win'] and end['who'] == ['Ana', 'Caio'] and w.events.now is None
assert (money(ana) - a0, money(beto) - b0, money(caio) - c0) == (900, 0, 750), 'prêmio pela ajuda'
assert w.feats.card('Caio')['n']['boss'] == 1
wait(60)
assert not boss.alive, 'o chefe não volta sozinho'
w.events.call('swarm')
wait(events.SOON + 1)
now = w.events.now
assert sum(q.alive for q in now['den']) == 5 and now['goal'] == events.WAVE + events.EACH * 4
seat, had = caio.seat, money(caio)
for n in range(now['goal']):
    foe = next(q for q in now['den'] if q.alive)
    for me in (ana, caio)[:1 + (n == 0)]:
        me.state = me.state | dict(p=[foe.x, foe.y])
    foe.threat = {ana.id: foe.top} | ({caio.id: foe.top} if n == 0 else {})
    w.wilds.fall(foe)
    if n == 0:
        w.leave(caio)
    wait(4)
assert w.events.now is None and not any(q.alive for q in now['den'])
assert w.market.box('Caio')['pack'][CASH] == 750 and money(ana) == a0 + 1800, 'quem saiu recebe em Entregas'
w.events.call('swarm')
wait(events.SOON + events.LAST['swarm'] + 2)
assert w.events.now is None and not got('Ana', 'event')[-1]['win'] and not any(q.alive for q in w.wilds.all if q.spec.get('event'))
ana.admin = True
w.receive(ana, dict(t='say', text='/evento chefe'))
assert w.events.now and w.events.now['e'] == 'boss'
lone = World(seed=1)
for _ in range(40):
    lone.tick(100.)
assert lone.events.now is None, 'sem ninguém no mundo não há evento'

# ----- dois jogos de verdade
host = Host('127.0.0.1', 0, World(seed=8, hour=12))
host.server.world.turn = 1e9
world = host.server.world
games = []
for who, starter in (('Nina', 'squirtle'), ('Davi', 'charmander')):
    link = Link('127.0.0.1', host.port, who, net.PLAIN, 'segredo1', True)
    pr = Growth.begin(None, starter, link.save)
    pr.lesson = None
    pr.save()
    g = Game(pr, tactical=True)
    g.audio = lambda *_: None
    g.book_mode = True
    vale.start(g)
    Online(link, who, net.PLAIN).start(g)
    games.append(g)
nina, davi = games


def run(seconds=8., stop=None):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        for g in games:
            g.step(1 / 60, V())
        if stop and stop():
            return True
        time.sleep(.004)
    return stop is None


def do(call):
    host.loop.call_soon_threadsafe(call)


seats = lambda: {me.name: seat for me, _, seat in host.server.seats.values()}
assert run(stop=lambda: all(g.net.on and g.net.hunt.ready and g.net.realm.jobs for g in games) and len(seats()) == 2 and all(s.data for s in seats().values()))
for g in games:             # moedas entregues pelo servidor, como um prêmio
    me = next(q for q in world.players.values() if q.name == g.net.name)
    do(lambda me=me: vault.change(world, me, vault.empty(6000, dict(greatball=5)), text='Presente.'))
coins = lambda g: g.progress.pack[ledger.COINS]
start = coins(nina)
assert run(stop=lambda: all(coins(g) == start + 6000 for g in games))
run(.3)
nr, dr = nina.net.realm, davi.net.realm


def tap(g, *keys):
    for k in keys:
        g.keydown(k)
        run(.05)


def text(g, value):
    g.type(value)


# Fundar o clã pela janela e chamar pelo menu de jogadores.
tap(nina, p.K_F7)
assert nr.panel == 0 and nina.window() and nina.modal()

def pad(g, name):
    """Toda peça clicável da janela é alcançada pelo controle."""
    g.draw()
    assert len(focus.marks) > 3 and not focus.lost(), (name, focus.lost())


for i, name in enumerate(ui.NAMES):
    nr.panel = i
    pad(nina, name)
nr.panel = ui.NAMES.index('Clã')
tap(nina, p.K_RETURN)
assert isinstance(nr.form, Form)
pad(nina, 'fundar')
assert focus.field
text(nina, 'Folha Verde')
tap(nina, p.K_TAB)
text(nina, 'fv')
tap(nina, p.K_RIGHT, p.K_RETURN)
assert run(stop=lambda: nr.clan and dr.mark(nina.net.id)[0] == 'FV'), nr.told
assert coins(nina) == start + 6000 - clans.COST and nr.officer
for g in games:
    g.draw()
tap(nina, p.K_ESCAPE)
assert nr.panel is None
people.show(nina, davi.net.id)
people.more(nina)
assert people.choices(nina)[3] == 'Chamar para o clã'
people.option(nina, 3)
people.close(nina)
assert run(stop=lambda: people.visible(davi))
people.reply(davi, people.visible(davi), True)
assert run(stop=lambda: dr.clan and len(nr.clan['who']) == 2)
davi.net.chat.turn()
assert davi.net.chat.channel == 'clã'
davi.net.say('oi', clan=True)
assert run(stop=lambda: any(q[2] == 'clan' for q in nina.net.chat.lines))
# Anunciar e comprar, com cliques.
tap(nina, p.K_F7)
ui.turn(nina, ui.NAMES.index('Mercado') - nr.panel)
nina.click(ui.SUBS[3].center, 1)
assert ui.selling(nina)
pad(nina, 'vender')
items = ui.rows(nina)
nr.row = next(i for i, q in enumerate(items) if q[2] == 'Great Ball')
have = items[nr.row][3]
nina.click(ui.FOOT[0].center, 1)
run(.05)
nr.form.fields[0].text = ''
text(nina, '3')
tap(nina, p.K_TAB)
text(nina, '9a00')
assert nr.form.values == dict(n=3, price=900)
nina.click(ui.form_rects(nr.form)[3].center, 1)
assert run(stop=lambda: nr.told[1] and 'Anúncio' in nr.told[0]), nr.told
great = 5
assert nina.progress.pack[great] == have - 3
tap(davi, p.K_F7)
ui.turn(davi, ui.NAMES.index('Mercado') - dr.panel)
davi.click(ui.SUBS[1].center, 1)
assert run(stop=lambda: dr.stall and dr.stall['lots'])
had, own = davi.progress.pack[great], coins(davi)
tap(davi, p.K_RETURN)
assert dr.sure and not dr.queue, 'comprar pede confirmação'
tap(davi, p.K_RETURN)
assert run(stop=lambda: davi.progress.pack[great] == had + 3), dr.told
assert coins(davi) == own - 900
assert run(stop=lambda: nr.box)
nina.click(ui.SUBS[0].center, 1)
assert run(stop=lambda: nr.stall and nr.stall['tab'] == 'mon' and nr.stall['box'])
own = coins(nina)
tap(nina, p.K_r)
assert run(stop=lambda: coins(nina) == own + 855 and not nr.box)
assert run(stop=lambda: all(s.data['pack'] == g.progress.pack for g, s in ((g, seats()[g.net.name]) for g in games))), 'jogo e servidor iguais'
# Um Pokémon pela janela, e a busca.
do(lambda: vault.change(world, next(q for q in world.players.values() if q.name == 'Nina'), vault.empty(mon=[dict(new, uid='pidgey~bbbbbbbb')]), text='Presente.'))
assert run(stop=lambda: 'pidgey~bbbbbbbb' in nina.progress.instances)
ui.pick_sub(nina, 3)
nr.row = 0
tap(nina, p.K_RETURN)
nina.draw()
text(nina, '700')
tap(nina, p.K_RETURN)
assert run(stop=lambda: 'pidgey~bbbbbbbb' not in nina.progress.instances)
ui.pick_sub(davi, 0)
tap(davi, p.K_f)
text(davi, 'pidg')
davi.draw()
tap(davi, p.K_RETURN)
assert run(stop=lambda: dr.stall['tab'] == 'mon' and len(dr.stall['lots']) == 1) and dr.query == 'pidg'
# Todas as abas desenham e todo botão cabe na janela, sem sobrepor outro.
for g in games:
    for i in range(len(ui.NAMES)):
        g.net.realm.panel = i
        ui.enter(g)
        for sub in range(max(1, len(ui.subs(g)))):
            ui.pick_sub(g, sub)
            run(.15)
            g.draw()
            rects = [q[0] for q in ui.buttons(g)] + list(ui.pager(g))
            assert all(ui.SHEET.contains(r) for r in rects) and all(r.collidelist(rects[:k] + rects[k + 1:]) == -1 for k, r in enumerate(rects)), ui.NAMES[i]
    ui.close(g)
# O chefe aparece para os dois, com a vida certa, e o mapa marca o lugar.
do(lambda: world.events.call('boss'))
assert run(stop=lambda: nr.event and nr.event['k'] == 'soon' and dr.event)
tap(nina, p.K_F7)
nr.panel = 0
tap(nina, p.K_RETURN)
assert nina.trip and nina.trip.steps.get(nina.trip.start(nina.pos)), 'há caminho a pé até o chefe'
do(lambda: world.events.now.update(until=world.t))
assert run(stop=lambda: nr.event and nr.event['k'] == 'on')
spec = nina.net.hunt.all[next(i for i, q in enumerate(world.wilds.all) if q is world.events.now['den'][0])]
assert spec.alive and spec.titan and spec.max_hp == world.events.now['den'][0].top > 1000
for me in world.players.values():
    me.steps.allow = lambda *_: True
for g, dx in zip(games, (-70, 70)):
    vale.arrive(g, spec.home + V(dx, 60))
assert run(stop=lambda: all(q.state['p'][1] == round(spec.home.y + 60, 1) for q in world.players.values()))
nina.spawns.focus(nina, spec)
nina.target_locked = True
nina.draw()
nina.keydown(p.K_e)
assert not nina.attempt
davi.atlas = 0
davi.draw()
davi.atlas = None
boss = world.events.now['den'][0]
who = {q.name: q for q in world.players.values()}
do(lambda: world.wilds.hurt(who['Davi'], boss, 'tackle', 200))
do(lambda: world.wilds.hurt(who['Nina'], boss, 'tackle', boss.hp))
own = coins(nina)
assert run(stop=lambda: nr.news and coins(nina) >= own + 900 and coins(davi)), nr.news
run(.2)
nina.draw()
assert 'vencido' in nr.news[0] and nina.spawns.selected is not spec
# Todos os caminhos até os eventos existem.
for q in world.events.dens.values():
    route = atlas.Route('evento', V(q[0].spec['home']))
    assert route.steps.get(route.start(vale.point(16, 12.8))), q[0].spec['id']
# Kaio cai no mundo online: a perda chega ao servidor, sem recusa.
nina.life, had, before = 0, coins(nina), {u: q.xp_total for u, q in nina.progress.instances.items()}
nina.reserve = {u: (0, 0) for u in nina.progress.party_uids}
assert nina.exposed
nina.vigor, nina.foe_move = 1, next(s.move for s in nina.book if s.move.power > 0)
nina.take_hit()
assert nina.whiteout_age is not None and coins(nina) == had - round(.1 * had) and any(q.xp_total < before[u] for u, q in nina.progress.instances.items())
assert run(stop=lambda: nina.whiteout_age is None and nina.life > 0 and seats()['Nina'].data['pack'][ledger.COINS] == coins(nina))
assert not nina.net.denied and {q['uid']: q['xp_total'] for q in seats()['Nina'].data['instances']} == {u: q.xp_total for u, q in nina.progress.instances.items()}
nina.keydown(p.K_ESCAPE)
assert nina.paused and [q[0] for q in hub.items(nina)].count('world') == 1 and hub.row(len(hub.items(nina)) - 1).bottom <= 632
hub.choose(nina, [q[0] for q in hub.items(nina)].index('world'))
assert nr.panel is not None and not nina.paused
# Mensagens estranhas do servidor não derrubam o jogo.
for junk in (dict(t='clan', c=5), dict(t='clan', c=dict(name='A')), dict(t='tags', w=[[1], 5]), dict(t='event', k='on'), dict(t='event', k='on', e='boss', s='x'), dict(t='event', k='end', e='boss', s=[]),
             dict(t='feats'), dict(t='feats', jobs=[['foe', 5, 1, 1, 1, 1]], acts=[[[], 1, 1]]), dict(t='stall'), dict(t='stall', page=0, pages=1, mine=0, w=[[1, 'Ana', 5, {}, 5, 5, 5]]), dict(t='board', b=[]),
             dict(t='board', b='team', me=[1, 1], w=[['x']]), dict(t='sold'), dict(t='box'), dict(t='traded', w=5)):
    nina.net.receive(junk)
    nina.draw()
for g in games:
    g.net.close()
host.stop()
print('mundo: clãs, mercado, missões, ranking e eventos ok')
