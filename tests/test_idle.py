"""Pokémon parado continua vivo: respira, muda o peso, mexe as patas e quem voa bate asas."""
import _bootstrap  # noqa: F401
from vale.actors.actors import RIGS
from vale.catalog import get_catalog
from vale.engine.motion import Motion
from vale.engine.spritesheet import breathing, idle_key, load_spritesheet, winged
from vale.game import Game, V, ensure_display, p
from vale.gameplay.progress import Growth
from vale.world import vale

ensure_display()
FPS = 15
names = [n for n in get_catalog().species if n in RIGS and RIGS[n].cardinal]
assert len(names) > 140
for n in names:
    for facing in (0, 2, 6):
        a = Motion(RIGS[n], facing, seed=5)
        first = a.pose(0)[0]
        still = longest = 0
        last, poses = None, {}
        for _ in range(FPS * 12):
            a.react(1 / FPS)
            im = a.pose(0)[0]
            still = still + 1 if im is last else 0
            longest, last = max(longest, still), im
            poses[id(im)] = im
        # Nunca fica mais de um segundo e meio na mesma imagem.
        assert longest < FPS * 1.5, (n, facing, longest / FPS)
        assert len({p.image.tobytes(q, 'RGBA') for q in poses.values()}) >= 4, (n, facing)
        base = first.get_bounding_rect(min_alpha=80)
        for q in poses.values():
            box = q.get_bounding_rect(min_alpha=80)
            assert q.get_size() == first.get_size() and q.get_rect().contains(box), n
            if not a.rig.hovering:
                assert abs(box.bottom - base.bottom) <= 6, (n, facing, box, base)
# Respirar e mudar o peso não soltam pedaços do corpo.
for n in names:
    if RIGS[n].hovering:
        continue
    for view, poses in load_spritesheet(n)[1].items():
        rest = poses['idle']
        whole = len(p.mask.from_surface(rest, 80).connected_components(10))
        for lean in (-2, 0, 2):
            parts = p.mask.from_surface(breathing(rest, 3, lean), 80).connected_components(10)
            assert len(parts) <= whole, (n, view, lean, len(parts), whole)

assert winged('zubat') and winged('butterfree') and not winged('geodude') and not winged('abra')

# Desenhar não avança o relógio, e dois iguais não respiram juntos.
a, b = (Motion(RIGS['paras'], 2, seed=k) for k in (90, 91))
before = a.behavior.face.breath, a.behavior.face.wing
for _ in range(5):
    a.pose(1)
assert before == (a.behavior.face.breath, a.behavior.face.wing)
same = 0
for _ in range(FPS * 20):
    a.react(1 / FPS)
    b.react(1 / FPS)
    same += idle_key(a.behavior.face, False, False) == idle_key(b.behavior.face, False, False)
assert same < FPS * 20 * .6, same

# No jogo, a pausa congela o desenho dos selvagens e o descanso inclui olhadas em volta.
pr = Growth.begin(None, 'squirtle')
pr.lesson = None
g = Game(pr, tactical=True)
g.audio = lambda *k: None
vale.start(g)
sp = next(s for s in g.spawns.spawns if s.id == 'lua_cogumelos')
g.pos = sp.home + V(0, 420)
turns = 0
for _ in range(FPS * 60):
    old, stood = sp.actor.facing, sp.pos.copy()
    g.t += 1 / FPS
    g.spawns.patrol(g, 1 / FPS, vale.world().free, g.t)
    turns += sp.pos == stood and sp.actor.facing != old
assert turns >= 3, turns
vale.arrive(g, sp.home + V(0, 300))
g.paused = True
image = sp.actor.pose(g.t)[0]
for _ in range(40):
    g.step(1 / 30, V())
assert sp.actor.pose(g.t)[0] is image
print('Repouso vivo OK:', len(names), 'espécies')
