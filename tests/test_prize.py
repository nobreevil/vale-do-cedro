"""Captura: suspense por raridade, comemoração, cartão, cena do Shiny e tempos iguais no servidor."""
import _bootstrap  # noqa: F401

from test_bodies import fell
from test_mob import group, run
from vale.catalog import get_catalog
from vale.engine import corpse
from vale.game import V, p
from vale.gameplay import bodies, mob, prize, rules
from vale.paths import AUDIO_DIR
from vale.ui import evolve, interface as ux, trophy

# ----- raridade e tempos: o resultado não aparece antes da hora e o servidor usa a mesma conta
tier = rules.prize_tier
assert (tier('pidgey'), tier('snorlax'), tier('dratini'), tier('pidgey', True)) == (0, 1, 1, 2)
rare = sum(tier(k) for k in get_catalog().species)
assert 40 < rare < 90, rare
for key, shiny in (('pidgey', False), ('snorlax', False), ('pidgey', True)):
    for won in (False, True):
        q = bodies.Throw('pokeball', 0., V(), won, tier=tier(key, shiny))
        assert abs(q.result + q.show - rules.ball_time(key, shiny, won)) < 1e-6
    good, bad = (bodies.Throw('pokeball', 0., V(), w, tier=tier(key, shiny)) for w in (True, False))
    assert good.beat == bad.beat and abs(good.result - bad.result - good.beat) < 1e-6, 'até o fim da espera não dá para saber'
assert rules.ball_time('pidgey', False, True) < 3.1 < rules.ball_time('snorlax', False, True) < rules.ball_time('pidgey', True, True) < 5.6
for key in ('hush0', 'hush1', 'hush2', 'won_rare', 'won_shiny'):
    assert (AUDIO_DIR / f'{key}.wav').exists(), key


def catch(species, shiny, won=True, known=False, busy=False):
    """Captura um corpo e devolve o jogo no instante do resultado, com os sons tocados."""
    g, pack = group('squirtle', 30, foes=20)
    g.active = True
    body = fell(g, pack[0])
    body.species, body.shiny, body.balls = species, shiny, 5 if shiny else 1
    for sp in pack[1:]:
        if busy:
            mob.enter(g, sp)
        else:
            sp.alive = False
    g.active = busy
    g.pos = body.pos + V(-100, 0)
    g.progress.pack[0] = 9
    if known:
        g.progress.caught.add(species)
    heard = []
    g.audio = heard.append
    run(g, .5)
    dice, g.roll.random = g.roll.random, lambda: 0. if won else .9999
    assert bodies.toss(g, body)
    g.roll.random = dice
    cast = body.throw
    assert run(g, 8, lambda: g.t - cast.born >= cast.result + .02)
    return g, body, cast, heard


# ----- comum: rápido, sem batida e sem cartão se a espécie já é conhecida
g, body, cast, heard = catch('pidgey', False, known=True)
assert heard.count('rock') == 3 and 'won' in heard and not any(k.startswith('hush') for k in heard)
assert prize.card(g) is None and not g.trophies and any(q.text == 'CAPTURADO!' for q in g.popups)

# ----- espécie nova ganha cartão, dentro da tela e longe do meio
g, body, cast, heard = catch('pidgey', False)
box = trophy.card_rect(g)
assert box and p.Rect(0, 0, 1100, 660).contains(box) and not box.colliderect((400, 200, 300, 260)) and box in ux.hud_rects(g)
assert prize.marks(g.prize) == 'Espécie nova' and g.t - g.joy < .1
g.draw()
run(g, prize.SHOW + .2)
assert trophy.card_rect(g) is None

# ----- raro: batida entre os balanços, vinheta própria, e a luta não para
g, body, cast, heard = catch('snorlax', False, busy=True)
assert [k for k in heard if k in ('rock', 'hush0', 'hush1', 'hush2')] == ['rock', 'hush0', 'rock', 'hush1', 'rock', 'hush2']
assert 'won_rare' in heard and 'won' not in heard and prize.marks(g.prize) == 'Raro e espécie nova'
assert g.active and not g.trophies and not g.trophy, 'raro não abre cena'
clock = g.t
for _ in range(20):
    g.life = g.progress.max_hp
    g.step(1 / 60, V())
    g.draw()
assert g.t > clock

# ----- escapou: sem festa
g, body, cast, heard = catch('snorlax', False, won=False)
assert 'lost' in heard and 'won_rare' not in heard and g.prize is None and heard.count('rock') == 2

# ----- pausa congela o suspense, e F8 tira a festa sem tirar o resultado
g, pack = group('squirtle', 30, foes=20)
body = fell(g, pack[0])
mob.scatter(g)
g.active = False
run(g, .5)
bodies.launch(g, body, 'pokeball', True)
g.paused = True
old, clock = body.throw.told, g.t
for _ in range(120):
    g.step(1 / 60, V())
assert body.throw.told == old and g.t == clock
g.paused = False
im = p.Surface((400, 400), p.SRCALPHA)
parties = []
real, corpse.feast = corpse.feast, lambda *a: parties.append(a)
body.throw.tier = 2
g.t = body.throw.born + body.throw.result + .2
for g.effects in (False, True):
    corpse.ball(im, g, body, V(200, 300), body.pos - V(200, 300))
corpse.feast = real
assert len(parties) == 1

# ----- Shiny: a cena espera a luta acabar, para o mundo e devolve o jogo
g, body, cast, heard = catch('pidgey', True, busy=True)
assert len(g.trophies) == 1 and prize.marks(g.prize) == 'Shiny e espécie nova'
for _ in range(180):
    g.life = g.progress.max_hp
    g.step(1 / 60, V())
assert g.trophy is None and g.trophies, 'nunca no meio da luta'
mob.scatter(g)
for sp in g.spawns.spawns:
    sp.alive = False
g.active = False
assert run(g, 12, lambda: g.trophy)
uid = g.trophy.prize.uid
assert g.progress.instances[uid].shiny and g.window() and not g.trophies
g.keydown(p.K_RETURN)
assert g.trophy, 'não some sem querer'
clock = g.t
for _ in range(100):
    g.step(1 / 30, V())
    if not _ % 10:
        g.draw()
assert g.trophy.age > trophy.OPEN and g.t == clock and 'won_shiny' in heard
g.click(V(trophy.GO.center), 1)
assert g.trophy is None and not g.window()
run(g, .3)
assert g.t > clock
trophy.show(g, prize.Prize(uid, 'pidgey', 20, 2, False, 'Box 1', g.t))
g.trophy.age = trophy.OPEN
g.keydown(p.K_y)
assert g.trophy is None and g.summary, 'a ficha abre no Shiny'

# ----- o cartão de nível e o da captura não se cobrem
g, body, cast, heard = catch('snorlax', False)
real, evolve.card_rect = evolve.card_rect, lambda g: p.Rect(702, 54, 226, 60)
trophy.level_rect, keep = evolve.card_rect, trophy.level_rect
assert not trophy.card_rect(g).colliderect(evolve.card_rect(g))
evolve.card_rect, trophy.level_rect = real, keep
# ----- fora da luta a câmera acompanha a Pokébola até ela sair de trás dos painéis
g, pack = group('squirtle', 30, foes=20)
body = fell(g, pack[0])
mob.scatter(g)
for sp in pack:
    sp.alive = False
g.active = g.target_locked = False
run(g, .5)
g.pos = body.pos - V(300, 0)
g.pet = g.pos + V(40, 0)
g._cam_pos = g._cam_target()
bodies.launch(g, body, 'pokeball', True)
run(g, 1.6)
assert g.view[0] * .3 < body.pos.x - g.cam.x < g.view[0] * .72 and g.pos.x - g.cam.x > 60
run(g, 3)
assert not g.bodies and abs(g._cam_pos.x - g._cam_target().x) < 4

print('captura ok')
