"""Equipe caída: os selvagens atacam Kaio, que pode fugir, esquivar ou desmaiar e perder algo."""
import _bootstrap  # noqa: F401
from pathlib import Path
from tempfile import TemporaryDirectory
from test_mob import group
from vale.game import V, p
from vale.gameplay import career, economy, mob, peril, session
from vale.net import ledger
from vale.world import vale


def drop(g):
    """O último parceiro cai com o próximo golpe."""
    g.active, g.life, g.next = True, 1, 0
    g.goal = None
    for _ in range(60 * 8):
        g.step(1 / 60, V())
        g.dodge_invuln = -1
        if not g.life:
            return
    raise AssertionError('o parceiro não caiu')


def run(g, seconds, d=None, test=lambda: False):
    for _ in range(round(seconds * 60)):
        g.step(1 / 60, d or V())
        if test():
            return True
    return False


# Um parceiro de reserva de pé: nada muda, Kaio não é alvo.
g, pack = group(count=1)
g.progress.add_captured('oddish', 9)
drop(g)
assert not g.exposed and g.whiteout_age is None and g.vigor == career.VIGOR
run(g, 5)
assert g.vigor == career.VIGOR

# Sem ninguém: o selvagem mira em Kaio, com o aviso de sempre.
g, pack = group(count=1)
g.progress.pack[economy.COIN_IDX] = 1000
g.progress.instances['squirtle'].xp_total += 60
g.progress.total['squirtle'] += 60
g.progress.refresh()
level, xp, need = g.progress.level, g.progress.instances['squirtle'].xp_total, g.progress.need
drop(g)
assert g.exposed and g.active and g.whiteout_age is None and g.vigor == career.VIGOR
fell = g.t
run(g, 1.1)
assert 0 < peril.recalled(g) < 1
g.draw()      # o parceiro caído volta para a Pokébola
assert run(g, 8, test=lambda: g.telegraphs)
assert g.t - fell >= peril.WARNING - .05 and peril.recalled(g) == 1 and g.telegraphs[0].center.distance_to(g.pos) < 1 and g.telegraphs[0].impact - g.t > .8
g.draw()
g.foe_jab, g.foe_shots, g.vigor = g.t + 99, [], career.VIGOR     # só o golpe com aviso
assert run(g, 3, test=lambda: g.vigor < career.VIGOR)
hit = career.VIGOR - g.vigor
assert peril.LEAST <= hit <= peril.MOST and g.whiteout_age is None
g.draw()
assert 'Esquivar' in __import__('vale.ui.interface', fromlist=['x']).message(g, True, True)

# Esquivar e sair da marca salvam.
now = g.vigor
assert run(g, 8, test=lambda: any(not t.resolved and t.impact - g.t < .2 for t in g.telegraphs))
at = g.pos.copy()
assert g.dodge() and not g.dodge()
run(g, .6)
assert g.vigor == now and g.pos.distance_to(at) > 50

# Kaio cai: perde moedas e experiência, sem descer de nível, e acorda no Centro.
assert run(g, 60, test=lambda: g.whiteout_age is not None)
assert g.vigor == 0 and g.progress.pack[economy.COIN_IDX] == 900
lost = xp - g.progress.instances['squirtle'].xp_total
assert 0 < lost <= round(peril.XP * need) and g.progress.level == level and g.loss == (100, lost)
assert '100 moedas' in peril.bill(g.loss)
g.draw()
run(g, 3)
g.draw()
assert g.vigor == career.VIGOR and g.life == g.progress.max_hp and not g.active and g.loss is None and '100 moedas' in g.note
assert g.pos.distance_to(vale.door(vale.nearest(g.pos)[1])) < 5
run(g, 2)
assert g.progress.pack[economy.COIN_IDX] == 900, 'cobra uma vez só'

# Fugir: longe o bastante o selvagem desiste, e a vida volta com descanso.
g, pack = group(count=1)
drop(g)
g.sprint = True
assert g.pace() > 1
g.vigor, g.hurt_at = 40, g.t
away = (g.pos - g.foe).normalize()
for _ in range(60 * 12):
    side = next((q for q in (away.rotate(a) for a in (0, 30, -30, 60, -60, 90, -90)) if g.field.free(g.pos + q * 30)), away)
    g.step(1 / 60, side)
    if not g.active:
        break
assert not g.active and g.whiteout_age is None and g.exposed and 'escapou' in g.note
run(g, 1)
g.vigor, g.hurt_at, g.calm_until = 40, g.t - 7, g.t + 99
run(g, 2)
assert g.vigor > 55

# Em grupo, todos se voltam contra Kaio.
g, pack = group(count=4)
for sp in pack[1:]:
    mob.enter(g, sp)
drop(g)
who = set()
for _ in range(60 * 12):
    g.step(1 / 60, V())
    g.vigor = 100
    who |= {round(t.start, 2) for t in mob.warnings(g) if t.center.distance_to(g.pos) < 1}
    if len(who) > 4:
        break
assert len(who) > 4 and g.exposed

# Duelos não passam por aqui: perder só encerra o desafio.
g, _ = group(count=1)
g.duel = object()
g.life = 0
assert not g.exposed
g.duel = None

# Nas aulas de Carvalho a queda não custa nada.
g, _ = group(count=1)
g.progress.lesson, g.progress.pack[economy.COIN_IDX] = 1, 500
assert peril.lose(g) == (0, 0) and economy.coins(g.progress) == 500 and peril.bill((0, 0)) == ''

# A vida de Kaio é salva, e o servidor aceita a perda de experiência.
assert session.clean({'vigor': 37}) == {'vigor': 37} and session.clean({'vigor': 0}) == {} and session.clean({'vigor': 'x'}) == {}
with TemporaryDirectory() as d:
    from vale.gameplay.progress import Growth
    import json
    path = Path(d) / 's.json'
    pr = Growth.begin(path, 'squirtle')
    pr.add_captured('pidgey', 9)
    pr.instances['squirtle'].xp_total = pr.total['squirtle'] = 60
    pr.save()
    old = json.loads(path.read_text(encoding='utf-8'))
    new = json.loads(json.dumps(old))
    for q in new['instances']:
        q['xp_total'] = 0
    many = json.loads(json.dumps(new))
    assert ledger.excess(old, many, 1) == ''
print('Kaio em perigo OK')
