"""Mega Evolução: folhas, pedra, luta, espera, servidor e duelo."""
import sys
from pathlib import Path
from random import Random
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import pygame as p
from pygame import Vector2 as V

from vale.game import Game, ensure_display
ensure_display()
from vale.actors.actors import RIGS
from vale.catalog import get_catalog, validate_catalog
from vale.engine.motion import Motion
from vale.engine.spritesheet import load_spritesheet
from vale.gameplay import boss, economy, gear, mega, party, rules
from vale.gameplay.pokemon import PokemonInstance, default_ivs
from vale.net import arena
from vale.net.protocol import clean_state
from vale.net.referee import Hands
from vale.ui.design import portrait

validate_catalog()
cat = get_catalog()
assert len(cat.megas) == 13 and not set(cat.megas) & set(cat.species)

# ----- folhas: quatro vistas diferentes, inteiras e com os pés no chão
for form, q in cat.megas.items():
    rig, views = RIGS[form], []
    for face in range(8):
        im, ports = Motion(rig, face).pose(0)
        box = im.get_bounding_rect(min_alpha=100)
        assert box.x > 0 and box.y > 0 and box.right < im.get_width() and box.bottom <= im.get_height(), (form, face)
        assert abs(box.bottom - rig.anchor) <= 14, (form, face, box.bottom, rig.anchor)
        views.append(p.image.tobytes(im, 'RGBA'))
    assert len(set(views)) >= 4 and portrait(form, 50).get_size() == (50, 50)
    base = Motion(RIGS[q['base']]).pose(0)[0].get_bounding_rect()
    assert 1 <= Motion(rig).pose(0)[0].get_bounding_rect().h / base.h <= 1.45, form
    # Passada: três quadros por direção, com o tronco do mesmo tamanho e no mesmo lugar.
    meta, frames = load_spritesheet(form)
    assert meta['columns'] == ['idle', 'step_a', 'step_b'] and rig.tag <= rig.anchor - 6
    for view, cells in frames.items():
        assert len({p.image.tobytes(im, 'RGBA') for im in cells.values()}) == 3, (form, view)
        rest = p.mask.from_surface(cells['idle'], 125)
        for name in ('step_a', 'step_b'):
            step = p.mask.from_surface(cells[name], 125)
            common = rest.overlap_area(step, (0, 0)) / min(rest.count(), step.count())
            assert common > (.6 if meta['hovering'] else .84), (form, view, name, common)
            low = cells[name].get_bounding_rect(125).bottom - cells['idle'].get_bounding_rect(125).bottom
            assert meta['hovering'] or -12 <= low <= 5, (form, view, name, low)
    walker = Motion(rig, 2)
    walker.walking, seen = True, set()
    for k in range(4):
        walker.phase = k * 3.14159 / 2 + .1
        seen.add(p.image.tobytes(walker.pose(k)[0], 'RGBA'))
    assert len(seen) >= 3, form
    assert sum(q['base_stats'].values()) > sum(cat.species[q['base']]['base_stats'].values())

# ----- pedra: só na espécie certa, fora da loja
stones = [k for k in gear.slots() if gear.of(k, 'mega', None)]
assert len(stones) == 13 and not {gear.slots()[k] for k in stones} & {i for i, *_ in economy.SHOP_GEAR}
assert rules.mega_for('charizard_x_stone_m', 'charizard') == 'mega_charizard_x' and not rules.mega_for('charizard_x_stone_m', 'blastoise')
for form, q in cat.megas.items():
    assert rules.mega_of(rules.mega_mark(form), q['base']) == form and rules.mega_of(rules.mega_mark(form), 'onix') is None
assert boss.mega_stones('charizard') == ['charizard_x_stone_m', 'charizard_y_stone_m'] and len(boss.mega_stones('onix')) == 13
dice = Random(4)
assert .015 < sum(bool(boss.mega_drop('onix', dice)) for _ in range(4000)) / 4000 < .045


def fight():
    g = Game(tactical=True)
    g.audio = lambda *_: None
    inst = g.progress.instance()
    g.progress.pack[gear.slots()['blastoise_stone_m']] = 1
    g.progress.pack[gear.slots()['gengar_stone_m']] = 1
    assert not gear.equip(g.progress, inst.uid, 'gengar_stone_m')[0]
    assert gear.equip(g.progress, inst.uid, 'blastoise_stone_m')[0]
    g.spawns.spawns.clear()
    g.pet = g.foe - V(120, 0)
    g.pos = g.pet - V(40, 0)
    return g


g = fight()
assert g.progress.form == 'blastoise'
g.action(p.K_LCTRL)
assert g.mega is None           # fora de luta não vale
g.active = True
before, life, top = g._tactical_stats()[2], g.life, g.progress.max_hp
g.action(p.K_LCTRL)
assert g.mega and g.body_form == 'mega_blastoise' and g.progress.form == 'blastoise' and g.companion.rig is RIGS['mega_blastoise']
form, _, after = g._tactical_stats()
assert form == 'mega_blastoise' and after['sp_atk'] > before['sp_atk'] and (g.life, g.progress.max_hp) == (life, top)
assert 'mega' not in str(g.progress.payload()['instances']).replace('blastoise_stone_m', '').lower()
for k in (0, .3, 1, 27.6):
    g.t = g.mega.start + k
    g.draw()
g.cast(0)
g.t = g.mega.until + .01
mega.tick(g)
assert g.mega is None and g.companion.rig is RIGS['blastoise'] and g._tactical_stats()[2] == before
g.action(p.K_LCTRL)
assert g.mega is None and 88 < g.mega_ready - g.t <= 90
g.t = g.mega_ready
g.action(p.K_LCTRL)
assert g.mega
other = next(u for u in party.roster(g) if u != g.progress.key)
party.deploy(g, other)          # sair de campo encerra
assert g.mega is None and g.mega_ready > g.t and g.companion.rig is RIGS[g.progress.form]
g = fight()
g.active = True
g.action(p.K_LCTRL)
g.life = 0
mega.tick(g)
assert g.mega is None


# ----- servidor: pedra, prazo e espera saem da ficha guardada
def person(i, held):
    inst = PokemonInstance('b', 'blastoise', 40000, default_ivs(15), start_level=36, evolved_form='blastoise', held=held)
    raw = inst.to_dict()
    state = clean_state(dict(p=[0, 0], q=[0, 0], f=0, g=0, r='', k='blastoise', l=50, a=1, h=100, m='', b=9))
    me = SimpleNamespace(id=i, name=f'P{i}', state=state, seat=SimpleNamespace(data=dict(instances=[raw], partner='b', party=['b'])), out=[])
    me.send = me.out.append
    me.hands = Hands(me)
    return me


me = person(1, None)
me.hands.surge('b', 10)
assert me.hands.rise(10) is None
me = person(1, 'blastoise_stone_m')
plain = me.hands.fighter('b').stats
me.hands.surge('b', 10)
assert me.hands.rise(10) == 'mega_blastoise'
key = 'water_gun' if 'water_gun' in rules.book('blastoise') else next(iter(rules.book('blastoise')))
cast = me.hands.begin(key, 'b', (0, 0), 11)
assert cast.who.body == 'mega_blastoise' and cast.who.stats['sp_atk'] > plain['sp_atk']
assert me.hands.rise(10 + rules.MEGA_TIME + 3) is None
me.hands.surge('b', 60)
assert me.hands.rise(60) is None
me.hands.surge('b', 10 + rules.MEGA_TIME + rules.MEGA_REST)
assert me.hands.rise(131) == 'mega_blastoise'
assert clean_state(me.state | dict(b='x')) is None and clean_state({k: v for k, v in me.state.items() if k != 'b'})['b'] == 0

# ----- duelo: uma vez por lado, e o rival fica sabendo
a, b = person(1, 'blastoise_stone_m'), person(2, None)
world = SimpleNamespace(t=0., rng=Random(1), players={1: a, 2: b}, sky='Limpo', near=lambda *_: False)
ring = arena.Arena(world)
ring.start(a, b)
m = ring.matches[0]
world.t = 5.
ring.surge(b, 'b')
ring.surge(a, 'b')
assert m.b.mega is None and m.a.mega == 'mega_blastoise' == m.a.cur.body
assert any(q.get('k') == 'mega' and q['to'] == 1 for q in b.out)
world.t += rules.MEGA_TIME + 1
ring.tick(.05)
assert m.a.mega is None and m.a.cur.body == 'blastoise'
ring.surge(a, 'b')
assert m.a.mega is None
print('Mega Evolução OK')
