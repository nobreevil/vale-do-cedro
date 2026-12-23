"""Shiny: raro, forte, difícil de capturar e caro, com as mesmas regras no jogo e no servidor."""
import _bootstrap
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from vale.game import Growth, V, ensure_display
from arena import arena
from vale.catalog import get_catalog
from vale.engine.shiny import COLORS
from vale.gameplay import bodies, capture, fishing, rules
from vale.gameplay.pokemon import SHINY_EGG, SHINY_WILD, default_ivs, roll_wild_traits
from vale.gameplay.party import portrait
from vale.gameplay.spawns import WildSpawn
from vale.net import ledger, market, protocol as net
from vale.net.accounts import Accounts, Seat
from vale.net.world import World

ensure_display()

# ----- raridade
dice = Random(7)
found = sum(roll_wild_traits(dice)['shiny'] for _ in range(60000))
assert SHINY_WILD <= 1 / 1000 and SHINY_EGG <= 1 / 1000 and 6 <= found <= 45, found
best = SHINY_WILD * capture.chain_bonuses(99)['shiny_mult'] * max(q['shiny_mult'] for q in fishing.BAITS.values())
assert best <= 1 / 450, 'nem a melhor pescaria torna um Shiny comum'


class Lucky(Random):
    """Um dado que sempre daria Shiny."""
    def random(self):
        return 0.


spec = dict(id='x', species='pidgey', level_range=[20, 20], route=[[0, 0], [9, 0]])
sp = WildSpawn(spec, 1, Lucky(1))
assert not sp.shiny, 'abrir o jogo de novo não sorteia outro Shiny'
calm = sp.max_hp / (1 + .005 * (sp.traits['ivs']['hp'] - 15))
sp.spawn(Lucky(1), 1.)
assert sp.shiny and min(sp.traits['ivs'].values()) >= 20

# ----- força
assert sp.max_hp > 2.4 * calm
traits = dict(level=30, ivs=default_ivs(15), nature='Dócil', shiny=False)
for k, v in rules.wild_stats('pidgey', traits).items():
    assert rules.wild_stats('pidgey', traits | dict(shiny=True))[k] == round(v * 1.2)

# ----- captura
for ball in ('pokeball', 'greatball', 'ultraball', 'safariball'):
    plain, rare = (rules.body_chance(ball, 'pidgey', True, 'sleep', q) for q in (False, True))
    assert 0 < rare < .1 and rare < plain / 10, (ball, plain, rare)
    plain, rare = (capture.catch_chance(ball, 5, True, 'sleep', shiny=q) for q in (False, True))
    assert 0 < rare < .1 and rare < plain / 10, (ball, plain, rare)
assert capture.catch_chance('masterball', 100, shiny=True) == rules.body_chance('masterball', 'pidgey', shiny=True) == 1

with TemporaryDirectory() as d:
    g = arena(Growth(Path(d) / 'save.json'), tactical=True)
    sp = WildSpawn(spec, 1, Lucky(1))
    sp.spawn(Lucky(1), g.t)
    sp.pos.update(g.pet + V(90, 0))
    g.spawns.spawns.append(sp)
    g.spawns.herald(g)
    assert sp.heralded and 'Shiny' in g.note and any(q.text == 'SHINY!' for q in g.popups)
    g.note = ''
    g.spawns.herald(g)
    assert not g.note, 'o aviso sai uma vez só'
    g.spawns.focus(g, sp)
    g.hp = 0
    g.down()
    sp.respawn_at = 1e9
    body = g.bodies[0]
    assert body.shiny and body.balls == rules.SHINY_BALLS == 5 and body.until - g.t > 40
    g.roll.random = lambda: .99
    for left in (4, 3, 2, 1, 0):        # o corpo aguenta cinco Pokébolas
        for _ in range(20):
            g.step(1 / 30, V())
        g.progress.pack[0] = 9
        assert bodies.toss(g, body), left
        while body.throw:
            g.step(1 / 30, V())
            if not int(g.t * 30) % 20:
                g.draw()
        assert body.balls == left and (body in g.bodies) == (left > 0)
    assert not bodies.nearest(g)

# ----- cores: toda espécie tem a sua, e o retrato não troca de fundo
for key in get_catalog().species:
    assert key in COLORS, key
for size in (40, 48, 64, 160):
    one, two = (portrait("charizard", "square", size, q) for q in (False, True))
    a, b = round(size * .12), round(size * .47)
    assert one.get_at((a, a)) == two.get_at((a, a)) and one.get_at((b, b)) != two.get_at((b, b)), size

# ----- servidor
w, box = World(seed=5, hour=12), []
assert not any(q.traits['shiny'] for q in w.wilds.all)
me, other = w.join('Ana', net.PLAIN, box.append), w.join('Beto', net.PLAIN, (heard := []).append)
seat = me.seat = Seat(Accounts(), 'Ana')
raw = {}
pr = Growth.begin(None, 'squirtle', lambda data: raw.update(data))
pr.pack[0] = 50
gem, _ = pr.add_captured('pidgey', 7, shiny=True)
pr.save()
seat.data = seat.first = raw
wild = next(q for q in w.wilds.all if not q.spec.get('night') and not q.spec.get('event'))
w.wilds.born(wild, True, 1)
assert wild.traits['shiny'] and wild.top == rules.wild_top(wild.traits['level'], wild.traits['ivs']['hp'], True)
boss = next(q for q in w.wilds.all if q.spec.get('event') == 'boss')
assert not any(w.wilds.born(boss, False, 1).traits['shiny'] for _ in range(20)), 'chefe nunca é Shiny'
x, y = wild.spec['home']
assert w.receive(me, dict(t='state', s=dict(p=[x + 40, y], q=[x + 40, y], f=2, g=1, w=0, u=0, r='', k='squirtle', l=5, s=0, a=1, h=100, m='')))
w.rng = Random(4)
send = lambda kind, **more: w.receive(me, dict(t=kind, i=wild.i, gen=wild.gen, **more))
wild.threat, wild.back = {me.id: wild.top}, 0
w.wilds.fall(wild)
body = w.wilds.bodies[wild.i, wild.gen]
w.rng.random = lambda: .99
send('ball', m='pokeball')
assert body.balls == 4 and not seat.lucky and box[-1]['ok'] and not box[-1]['s']
send('ball', m='pokeball')
assert body.balls == 4 and not box[-1]['ok'], 'uma Pokébola por vez'
body.busy = 0
w.rng.random = lambda: 0.
send('ball', m='pokeball')
assert seat.lucky == 1 and not w.wilds.bodies and not any('Shiny' in q.get('text', '') for q in heard)
for _ in range(60):             # o suspense do Shiny dura mais de 5 s
    w.tick(.1)
assert any('capturou' in q.get('text', '') for q in heard), 'todos ficam sabendo quando a Pokébola fecha'

# Um progresso com Shiny demais é recusado.
one = next(q for q in raw['instances'] if q['uid'] == gem)
more = lambda n: raw | dict(instances=raw['instances'] + [dict(one, uid=f'p{i}') for i in range(n)])
assert not ledger.excess(raw, more(2), 60) and ledger.excess(raw, more(3), 60)
assert not ledger.excess(raw, more(3), 60, lucky=1)

# ----- mercado
sell = dict(t='market', k='sell', o=dict(mon=[gem], pack={}, stones={}))
last = lambda: [q for q in box if q['t'] == 'sold'][-1]
w.friends.store = Accounts()
w.receive(me, sell | dict(price=market.SHINY_FLOOR - 1))
assert not last()['ok'] and str(market.SHINY_FLOOR) in last()['why']
w.receive(me, sell | dict(price=market.SHINY_FLOOR))
assert last()['ok'], last()
assert market.floor(None) == market.floor(dict(shiny=False)) == 1
print('Shiny raro, forte, difícil e caro OK')
