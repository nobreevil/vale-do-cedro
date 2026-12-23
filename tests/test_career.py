"""Carreira do treinador: nível, vocação, ofício, efeitos nos dois lados e a janela."""
import json
import tempfile
from pathlib import Path
from random import Random
from types import SimpleNamespace as NS

import pygame as p

from vale.game import Game, Growth, V, ensure_display
from vale.gameplay import career, peril, rules
from vale.gameplay.contracts import Journal, hunt_xp
from vale.gameplay.pokemon import xp_for_level
from vale.net import ledger
from vale.net.protocol import clean_state
from vale.net.referee import Hands, Steps
from vale.ui import career as ui
from vale.world import vale

ensure_display()

# Curva: até o nível 18 nada mudou, e daí em diante cresce sem saltos.
assert [hunt_xp(n) for n in (3, 7, 10, 18)] == [36, 36, 45, 69]
assert all(0 <= hunt_xp(n + 1) - hunt_xp(n) <= 3 for n in range(1, 100)) and hunt_xp(100) > hunt_xp(50)

# Diário antigo, sem os campos novos, e diário estragado.
j = Journal.load(dict(xp=900, finished=2))
assert (j.vocation, j.craft, j.practice) == ('', '', {}) and j.finished == 2
bad = Journal.load(dict(xp=5, vocation='x', craft=['medico'], practice=dict(medico=-4, criador='9', coletor=10**9)))
assert (bad.vocation, bad.craft) == ('', '') and bad.practice == {'coletor': career.STEPS[-1]}

# Efeitos.
assert [career.tier(n) for n in (1, 9, 10, 24, 25, 45, 70, 100)] == [0, 0, 1, 1, 2, 3, 4, 5]
top = Journal(xp=xp_for_level(100), vocation='mare', craft='medico', practice={'medico': 1000})
assert abs(career.power(top, 'water') - 1.15) < 1e-9 and career.power(top, 'fire') == 1 and abs(career.guard(top, 'ice') - .925) < 1e-9
assert career.skill(top, 'medico') == 1.5 and career.skill(top, 'criador') == 1
assert career.vigor(Journal()) == 100 and career.vigor(Journal(xp=10**6)) <= career.VIGOR_MAX and career.pace(Journal(xp=10**6)) <= 1.15
types = {t for q in career.VOCATIONS for t in q.types}
assert len(types) == 18 == sum(len(q.types) for q in career.VOCATIONS)      # todo tipo tem uma vocação
a = rules.body_chance('pokeball', 'pidgey')
assert a < rules.body_chance('pokeball', 'pidgey', skill=1.1) <= .95

with tempfile.TemporaryDirectory() as tmp:
    pr = Growth.begin(Path(tmp) / 'a.json', 'squirtle')
    pr.lesson = None
    g = Game(pr, tactical=True)
    g.audio = lambda *_: None
    vale.start(g)
    pr.save()
    fresh = json.loads(pr.path.read_text())
    assert not ledger.sound(fresh) and not ledger.excess(None, fresh, 0)

    # Subir de nível paga moedas e enche a vida do treinador.
    coins = pr.pack[4]
    g.vigor = 40
    g.earn(xp_for_level(3))
    assert pr.journal.level == 3 and pr.pack[4] == coins + career.PURSE * 5 and g.vigor == career.vigor(pr.journal) == 103
    peril.step(g, 1)
    assert g.vigor <= career.vigor(pr.journal)

    # Escolhas: nível mínimo, primeira de graça, troca paga.
    fire, water = career.BY_KEY['brasa'], career.BY_KEY['mare']
    assert career.refusal(pr.journal, 0, water) and not career.choose(pr, water)
    pr.journal.xp = xp_for_level(15)
    pr.pack[4] = 100
    assert career.choose(pr, water) and pr.pack[4] == 100 and not career.choose(pr, fire) and pr.journal.vocation == 'mare'
    pr.pack[4] = 5000
    assert career.choose(pr, fire) and pr.pack[4] == 0
    assert career.choose(pr, career.BY_KEY['medico'])
    pr.pack[3], pr.pack[4], potions = 3, 20, pr.pack[1]
    assert career.prepare(pr) and pr.pack[1] == potions + 2 and pr.pack[3] == pr.pack[4] == 0 and career.lack(pr)
    assert not career.practice(pr, 'coletor') and career.practice(pr, 'medico', 40) and career.rank(pr.journal) == 2

    # Dano do parceiro sobe só no tipo da vocação.
    def total(vocation):
        pr.journal.vocation = vocation
        g.roll = Random(3)
        move = next(q.move for q in g.book if q and q.move.element == 'water' and q.move.power > 0)
        return sum(g.roll_damage(move).amount for _ in range(60))
    # No nível 15 os 3% podem sumir no arredondamento de um golpe fraco: a comparação usa os 12% do nível 72.
    xp, pr.journal.xp = pr.journal.xp, xp_for_level(72)
    assert total('mare') > total('brasa')
    pr.journal.xp = xp

    # Salvo e lido de novo.
    pr.journal.vocation = 'mare'
    pr.save()
    again = Growth(pr.path).journal
    assert (again.vocation, again.craft, again.practice) == ('mare', 'medico', {'medico': 40})

    # Janela: abre com F9, segura o jogo, escolhe pelo teclado e pelo clique.
    g.keydown(p.K_F9)
    t = g.t
    g.step(1 / 30, V(1, 0))
    assert g.career is not None and g.window() and g.t == t
    g.draw()
    for _ in range(14):
        g.keydown(p.K_DOWN)
    assert g.career >= 9
    for i in range(len(ui.ALL)):
        g.click(V(ui.tile(i).center), 1)
        assert g.career == i
        g.draw()
    boxes = [ui.tile(i) for i in range(len(ui.ALL))] + [ui.CHOOSE, ui.PREPARE, ui.CLOSE]
    assert all(not a.colliderect(b) for i, a in enumerate(boxes) for b in boxes[:i]) and all(ui.SHEET.contains(q) for q in boxes)
    g.keydown(p.K_ESCAPE)
    assert g.career is None

    # Servidor: lê a ficha guardada, aceita a corrida do nível e recusa nível de presente.
    pr.save()
    new = json.loads(pr.path.read_text())
    me = NS(seat=NS(data=new), state=dict(k='squirtle', a=1, h=100))
    hands = Hands(me)
    assert hands.journal.vocation == 'mare' and hands.journal is hands.journal
    cheat = json.loads(json.dumps(fresh))
    cheat['journal'] = dict(cheat['journal'], xp=xp_for_level(100))
    assert ledger.excess(fresh, cheat, 60) and ledger.excess(None, cheat, 0)
    state = dict(p=[0., 0.], q=[0., 0.], r='', k='squirtle', l=5, m='', h=100, n=30)

    def far(pace):
        s, x, t = Steps(), 0., 0.
        s.allow(dict(state, p=[0., 0.]), 0)
        while s.allow(dict(state, p=[x, 0.]), t, pace) and t < 60:
            t += .1
            x += 1e4 / 60 * .1 * 2.4
        return x
    assert far(1.15) >= far(1)
print('ok career')
