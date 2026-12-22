"""Prévia da caça: hunts cheias, corpo no chão, Pokébola sem parar a luta, ordens ao parceiro e golpes de área.

Uso: python tools/demos/caca_demo.py [cena ...]     (sem argumento grava todas em previews/caca.mp4)
Com cenas indicadas, grava só elas em previews/caca-<cena>.mp4. O progresso é temporário.
"""
from pathlib import Path
from random import Random
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
from gravador import FPS, Recorder
from vale.game import Growth, V, p, walkable
from vale.gameplay import bodies, mob, rules
from vale.gameplay.pokemon import xp_for_level
from vale.gameplay.skills import KEYS
from vale.paths import PREVIEWS_DIR
from vale.world import vale
from shiny_demo import put
from visual_demo import moves


def hunt(rec, tmp, starter, level, place, seed=5, hour=10, off=(-170, 60)):
    pr = Growth.begin(Path(tmp) / f'{starter}{place}{seed}.json', starter)
    pr.lesson = None
    pr.cleared.update(('tip_life', 'tip_type', 'tip_group', 'tip_swap'))
    pr.instances[starter].xp_total = pr.total[starter] = xp_for_level(level) + 40
    pr.refresh()
    pr.pack[0] = 30
    g = rec.game(pr)
    g.roll, g.auto_attack, g.hour = Random(seed), True, hour
    home = vale.point(*vale.HUNTS[place])
    g.pos = next(q for r in range(0, 200, 20) for a in range(0, 360, 30) for q in [home + V(off) + V(r, 0).rotate(a)] if walkable(q))
    g.pet = next(q for a in range(0, 360, 30) for q in [g.pos + V(60, 0).rotate(a)] if walkable(q))
    g.life, g.expire, g.calm_until = pr.max_hp, 0, g.t + 3
    g._cam_pos = g._cam_target()
    return g


def attack(g, i, burst):
    """Manda o parceiro no selvagem mais perto e usa o que estiver pronto."""
    if not g.active and g.charge is None and i % 8 == 0:
        near = [q for q in g.spawns.targets(g, 470, 99) if vale.region(q['pos']) == vale.region(g.pos)]
        if near:
            g.spawns.command(g, min(near, key=lambda q: q['pos'].distance_to(g.pet))['pos'] - V(0, 8))
    if g.active:
        moves(g, i, burst)


def fight(rec, g, text, seconds, balls=True, luck=None):
    """Joga como uma pessoa: escolhe alvo, solta golpes, esquiva e lança Pokébolas nos corpos."""
    for i in range(round(seconds * FPS)):
        attack(g, i, 7)
        body = bodies.nearest(g)
        if balls and body and g.t - body.fall.born > .9 and i % 6 == 0:
            old = len([b for b in g.bodies if b.throw])
            g.keydown(p.K_e)
            if luck and len([b for b in g.bodies if b.throw]) > old:
                body.throw.won = luck.pop(0)
        if g.life < .35 * g.progress.max_hp:
            g.keydown(p.K_z)
        way = g.foe - g.pos
        rec.run(g, text, 1 / FPS, way.normalize() if g.hp and way.length() > 250 and (g.active or g.charge) else None)


def full(rec, tmp):
    g = hunt(rec, tmp, 'charmander', 14, 'r1_campo', off=(150, 60))
    rec.run(g, 'Hunts cheias: de 5 a 8 selvagens no mesmo lugar', 3.6)
    fight(rec, g, 'Quem cai fica no chão, e a Pokébola vai no corpo sem parar a luta', 24, luck=[True, False, True, False, True, True, False])
    fight(rec, g, 'O próximo selvagem volta em cerca de 10 segundos', 9, luck=[True, False, True])


def orders(rec, tmp):
    g = hunt(rec, tmp, 'squirtle', 24, 'r2_moita', off=(-150, 30))
    rec.run(g, 'Botão direito no chão: o parceiro vai até lá e luta desse ponto', .8)
    spot = next(q for a in range(0, 360, 15) for r in (190, 160) for q in [g.pos + V(r, 0).rotate(a)]
                if walkable(q) and all(walkable(g.pet.lerp(q, k / 9)) for k in range(10)))
    g.send(spot)
    rec.run(g, 'Botão direito no chão: o parceiro vai até lá e luta desse ponto', 2.6)
    for i in range(5 * FPS):
        if not g.active and i % 8 == 0:
            near = min(g.spawns.targets(g), key=lambda q: q['pos'].distance_to(g.pet), default=None)
            if near and near['pos'].distance_to(g.pet) < 300:
                g.spawns.lock(g, near, announce=False)
                g.keydown(p.K_2)
        moves(g, i, 8, False)
        rec.run(g, 'Botão direito no chão: o parceiro vai até lá e luta desse ponto', 1 / FPS)
    foe = next((q for q in g.spawns.targets(g) if not q['selected']), None)
    if foe:
        g.spawns.command(g, foe['pos'] - V(0, 10))
    fight(rec, g, 'Botão direito em um selvagem: ele troca de alvo e ataca. F manda ficar ou voltar', 6, balls=False)


def areas(rec, tmp):
    for starter, level, place in (('squirtle', 30, 'r1_campo'), ('charmander', 34, 'r1_campo'), ('bulbasaur', 34, 'r1_campo')):
        g = hunt(rec, tmp, starter, level, place, 8, off=(120, 60))
        pack = sorted((s for s in g.spawns.spawns if s.id.split('#')[0] == place), key=lambda s: s.pos.distance_to(g.pet))[:5]
        g.calm_until = 0
        for i, sp in enumerate(pack):
            at = g.pet + V(-190, 0) + V(80, 0).rotate(i * 72)
            if walkable(at):
                sp.pos = at
            sp.level, sp.max_hp = level, 2 * rules.wild_top(level)
            sp.hp = sp.max_hp
        g.spawns.focus(g, pack[0])
        g.target_locked = g.active = True
        for sp in pack[1:]:
            mob.enter(g, sp)
        wide = [k for k, s in enumerate(g.book) if s.level <= level and (mob.reach_of(s.move) or ' ')[0] in ('burst', 'wave') and s.move.power > 0]
        for i in range(6 * FPS):
            ready = [k for k in wide if g.ready_in(g.book[k]) <= 0]
            if i % 26 == 8 and ready and g.active:
                g.keydown(KEYS[max(ready, key=lambda k: g.book[k].move.power)])
            rec.run(g, 'Os golpes cobrem uma área maior e acertam o grupo inteiro', 1 / FPS)


def rare(rec, tmp):
    g = hunt(rec, tmp, 'charmander', 26, 'r1_campo', 9, off=(150, 40))
    for sp in list(g.spawns.spawns):
        if sp.pos.distance_to(g.pos) < 900:
            g.spawns.spawns.remove(sp)
    foe = put(g, 'pidgey', g.pet + V(-190, 10), True, 14)
    foe.heralded = True
    g.spawns.focus(g, foe)
    g.target_locked = g.active = True
    g.hp = 30
    text = 'O corpo de um Shiny aguenta cinco Pokébolas, com menos de um décimo da chance'
    for i in range(12 * FPS):
        if g.bodies:
            break
        moves(g, i, 8)
        rec.run(g, text, 1 / FPS)
    for sp in g.spawns.spawns:
        sp.alive = False
    fight(rec, g, text, 15, luck=[False, False, False, True])


SCENES = dict(full=full, orders=orders, areas=areas, rare=rare)

if __name__ == '__main__':
    if sys.argv[1:]:
        for name in sys.argv[1:]:
            with tempfile.TemporaryDirectory() as tmp, Recorder(PREVIEWS_DIR / f'caca-{name}.mp4') as rec:
                SCENES[name](rec, tmp)
    else:
        with tempfile.TemporaryDirectory() as tmp, Recorder(PREVIEWS_DIR / 'caca.mp4') as rec:
            for scene in SCENES.values():
                scene(rec, tmp)
