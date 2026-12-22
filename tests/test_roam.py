"""Selvagens não andam em sincronia: rumo, partida e pausas próprios, sem sair do território."""
import _bootstrap  # noqa: F401
from itertools import combinations

from vale.game import Game, V, ensure_display
from vale.gameplay import roam
from vale.gameplay.progress import Growth
from vale.world import moon, vale

ensure_display()
W = vale.world()
pr = Growth.begin(None, 'squirtle')
pr.lesson = None
g = Game(pr, tactical=True)
g.audio = lambda *a: None
vale.start(g)
FPS = 15
groups = {}
for sp in g.spawns.spawns:
    if sp.dance is None and vale.here(sp.home):
        groups.setdefault(sp.id.split('#')[0], []).append(sp)
assert len(groups) > 15 and all(len(q) >= 2 for q in groups.values() if q[0].id.startswith('lua_'))

checked = 0
for key, group in groups.items():
    # Kaio observa parado de longe, sem provocar ninguém.
    g.pos = group[0].home + V(0, 420)
    g.pet = g.pos.copy()
    log = {sp.id: [] for sp in group}
    for _ in range(FPS * 40):
        g.t += 1 / FPS
        g.spawns.patrol(g, 1 / FPS, W.free, g.t)
        for sp in group:
            log[sp.id].append((sp.pos.copy(), sp.actor.walking, sp.actor.facing))
            xs, ys = [q.x for q in sp.route_pts], [q.y for q in sp.route_pts]
            assert min(xs) - 30 < sp.pos.x < max(xs) + 30 and min(ys) - 30 < sp.pos.y < max(ys) + 30, sp.id
            assert W.free(sp.pos), sp.id
            assert W.material(sp.home) in (1, 2) or W.material(sp.pos) not in (1, 2), sp.id
    for sp in group:
        steps = [w for _, w, _ in log[sp.id]]
        assert .04 < sum(steps) / len(steps) < .9, (sp.id, sum(steps) / len(steps))
        assert len({f for _, w, f in log[sp.id] if w}) >= 2, sp.id
    for a, b in combinations(group, 2):
        both = [(p, q) for p, q in zip(log[a.id], log[b.id]) if p[1] and q[1]]
        either = sum(p[1] or q[1] for p, q in zip(log[a.id], log[b.id]))
        same = sum(p[2] == q[2] for p, q in both)
        assert same < .35 * either, (a.id, b.id, same, either)
        gap = [p[0] - q[0] for p, q in zip(log[a.id], log[b.id])]
        assert max(d.distance_to(gap[0]) for d in gap) > 20, (a.id, b.id)
        checked += 1
assert checked > 20

# Quem está fora de alcance fica parado e, ao voltar, o grupo não parte junto.
group = groups['lua_galeria']
g.t += 60
g.pos = group[0].home + V(0, 420)
g.spawns.patrol(g, 1 / FPS, W.free, g.t)
assert len({round(sp.wait, 2) for sp in group}) == len(group) and all(sp.wait > g.t for sp in group)

# O sorteio do jogo não é consumido pelo passeio, e a pausa congela todos.
state = g.roll.getstate()
for _ in range(FPS * 10):
    g.t += 1 / FPS
    g.spawns.patrol(g, 1 / FPS, W.free, g.t)
assert g.roll.getstate() == state
vale.arrive(g, group[0].home + V(0, 420))
where = [sp.pos.copy() for sp in group]
g.paused = True
for _ in range(30):
    g.step(1 / 30, V())
assert where == [sp.pos for sp in group]
print('Passeio individual OK:', checked, 'pares conferidos')
