"""Creche do Viveiro: pares, ovo, herança, caminhada, nascimento e regras do servidor."""
import os
import sys
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / 'src')]
import pygame as p
from pygame import Vector2 as V

from vale.catalog import get_catalog
from vale.engine.spritesheet import gallery
from vale.game import Game, ensure_display
from vale.gameplay import breeding
from vale.gameplay.progress import Growth
from vale.net import ledger
from vale.ui import nursery, trade
from vale.world import vale

ensure_display()
species = get_catalog().species
LEGENDS = {'articuno', 'zapdos', 'moltres', 'mewtwo', 'mew'}

# Toda espécie comum pode ter ovo, e os lendários não.
for form in species:
    first = breeding.base(form)
    assert breeding.base(first) == first
    assert bool(breeding.groups(form)) == (form not in LEGENDS | {'ditto'}), form
    if breeding.groups(form):
        child, wait = breeding.match(form, form)
        assert child == first and wait == breeding.SAME
        assert gallery(child, 1, 60, 60).get_width()        # o filhote tem desenho
        assert nursery.egg(child, 40).get_bounding_rect().h > 30
        assert breeding.match('ditto', form)[0] == first == breeding.match(form, 'ditto')[0]
    else:
        assert breeding.match(form, form) is None and breeding.match('ditto', form) is None
assert breeding.match('pidgey', 'geodude') is None and breeding.match('pidgey', 'zubat')[0] == 'pidgey'
assert breeding.match('venusaur', 'oddish')[0] == 'bulbasaur'

with TemporaryDirectory() as d:
    path = Path(d) / 'save.json'
    pr = Growth.begin(path, 'squirtle')
    g = Game(pr, tactical=True)
    g.book_mode = True
    g.audio = lambda *a: None
    g.roll = Random(3)
    vale.start(g)
    one, _ = pr.add_captured('pidgeotto', 20, ivs=dict.fromkeys(('hp', 'atk', 'def', 'sp_atk', 'sp_def', 'speed'), 31), nature='Tímido')
    two, _ = pr.add_captured('pidgey', 8, ivs=dict.fromkeys(('hp', 'atk', 'def', 'sp_atk', 'sp_def', 'speed'), 31), nature='Dócil')
    rock, _ = pr.add_captured('geodude', 12)
    pr.pack[4] = 1000

    # Na sala: Enter no balcão abre a creche, sem tirar a missão das mudas.
    g.pos = vale.door('vr_garden') + V(0, 20)
    g.keydown(p.K_RETURN)
    assert g.room == 'vr_garden'
    g.indoor = V(550, 420)
    pr.cleared.add('vr_task')
    g.keydown(p.K_RETURN)
    assert not g.crib and 'vr_seed' in pr.cleared
    g.keydown(p.K_RETURN)
    assert g.crib and g.window() and g.menus()
    g.draw()
    at = g.indoor.copy()
    for _ in range(10):
        g.step(1 / 30, V(0, 1))
    assert g.indoor == at                                   # a janela segura os passos
    assert pr.key not in nursery.listed(g)
    nursery.pick(g, one)
    assert rock not in nursery.listed(g) and two in nursery.listed(g)
    g.click(V(nursery.cell(nursery.listed(g).index(two)).center), 1)
    g.draw()
    g.click(V(nursery.MAIN.center), 1)
    assert breeding.pair(pr) == (one, two) and {one, two} <= pr.stored
    g.draw()

    # O par fica reservado.
    assert not pr.withdraw_from_box(one)[0] and not pr.release(two)[0]
    assert one not in trade.mons(g)
    data = pr.payload()
    assert not ledger.sound(data)
    assert 'creche' in ledger.lacking(data, dict(mon=[one], pack={}, stones={}))
    assert breeding.pair(Growth(path)) == (one, two)
    g.keydown(p.K_ESCAPE)
    assert not g.crib and g.room
    g.keydown(p.K_ESCAPE)
    assert not g.room

    # O tempo só passa com o jogo andando.
    left = pr.nursery['left']
    g.paused = True
    for _ in range(30):
        g.step(1 / 30, V())
    assert pr.nursery['left'] == left
    g.paused = False
    for _ in range(30):
        g.step(1 / 30, V())
    assert abs(left - pr.nursery['left'] - 1) < .1
    pr.nursery['left'] = .02
    g.step(1 / 30, V())
    assert breeding.ready(pr) and 'ovo' in g.note

    # Cada ovo custa moedas; a mochila leva três.
    coins = pr.pack[4]
    assert breeding.pick(pr, g.roll)[0] and pr.pack[4] == coins - breeding.PRICE
    q = pr.eggs[0]
    assert q['species'] == 'pidgey' and sum(v == 31 for v in q['ivs'].values()) >= 3
    assert not breeding.ready(pr) and not breeding.pick(pr, g.roll)[0]
    assert breeding.good_egg(q) and not breeding.good_egg(q | dict(species='pidgeotto')) and not breeding.good_egg(q | dict(species='mewtwo'))
    assert not breeding.good_egg(q | dict(left=-1)) and not breeding.good_egg(q | dict(ivs=q['ivs'] | dict(hp=32)))

    # Laço do Destino herda cinco IVs e a Pedra Eterna passa a natureza.
    pr.instances[one].held, pr.instances[two].held = 'everstone', 'destiny_knot'
    for _ in range(40):
        egg = breeding.lay(pr, g.roll)
        assert egg['nature'] == 'Tímido' and sum(v == 31 for v in egg['ivs'].values()) >= 5
    dice = Random(3)
    assert 5 <= sum(breeding.lay(pr, dice)['shiny'] for _ in range(20000)) <= 40      # 1 em 1000
    for _ in range(2):
        pr.eggs.append(breeding.lay(pr, g.roll))
    pr.nursery['left'], pr.pack[4] = 0, 5000
    assert not breeding.pick(pr, g.roll)[0]                 # mochila de ovos cheia
    pr.eggs = pr.eggs[:1]
    pr.eggs[0]['shiny'] = False

    # Só passos contam: um salto de viagem não choca o ovo.
    g.step(1 / 30, V())
    far = pr.eggs[0]['left']
    start = g.pos.copy()
    g.pos = start + V(3000, 0)
    g.step(1 / 30, V())
    g.pos = start
    g.step(1 / 30, V())
    assert pr.eggs[0]['left'] == far
    for _ in range(30):
        g.step(1 / 30, V(1, 0) if _ < 15 else V(-1, 0))
    walked = far - pr.eggs[0]['left']
    assert 60 < walked < 400

    # Nasce fora de combate, abre a cena e entra na equipe no nível 5.
    pr.eggs[0]['left'] = 0
    g.active = True
    g.next = g.t + 99
    breeding.tick(g, .1)
    assert not g.birth
    g.active = False
    had = set(pr.instances)
    g.egg_at = None
    breeding.tick(g, .1)
    assert g.birth and g.window() and not pr.eggs
    uid = (set(pr.instances) - had).pop()
    kid = pr.instance(uid)
    assert pr.name(uid) == 'Pidgey' and kid.captured_at == 'Creche de Viridian' and uid in pr.party_uids
    assert kid.compute(__import__('vale.gameplay.progress', fromlist=['LINES']).LINES)[0] == 5
    t = g.t
    for _ in range(120):
        g.step(1 / 30, V())
        if _ % 20 == 0:
            g.draw()
    assert g.t == t and g.birth.age > nursery.OPEN
    g.keydown(p.K_RETURN)
    assert not g.birth and 'egg' in pr.cleared
    assert not Growth(path).eggs

    # Encerrar a estadia libera os dois.
    assert breeding.fetch(pr)[0] and pr.withdraw_from_box(two)[0]

    # Arquivo com ovo inválido abre sem ele, e o servidor recusa.
    pr.eggs.append(dict(species='mew', ivs={}, nature='x', shiny=True, left=0))
    pr.save()
    assert not Growth(path).eggs and ledger.sound(pr.payload())

    # PC cheio: o ovo espera.
    pr.eggs = [breeding.good_egg(q) and q | dict(left=0)]
    keep = breeding.BOX_CAPACITY, breeding.MAX_PARTY
    breeding.BOX_CAPACITY = breeding.MAX_PARTY = 0
    assert breeding.due(pr) is None
    breeding.BOX_CAPACITY, breeding.MAX_PARTY = keep
    assert breeding.due(pr) == 0
print('nursery ok')
