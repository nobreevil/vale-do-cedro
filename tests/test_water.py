"""Água do Vale: campo, movimento, pausa, limites, reflexos, chuva e quem passa atrás do cenário."""
import _bootstrap
import numpy as np
from vale.engine import render
from vale.game import Game, V, ensure_display, get_ui, p
from vale.gameplay.progress import Growth
from vale.world import vale, water

ensure_display()
W = vale.world()
g = Game(Growth.begin(None, 'squirtle'), tactical=True)
g.audio = lambda *a: None
g.progress.lesson = None
vale.start(g)
g.hidden = True


def visit(x, y, rain=False):
    vale.arrive(g, vale.point(x, y))
    g.hour = 11
    g.weather.transition('Chuva' if rain else 'Limpo', .1)
    for _ in range(20):
        g.step(1 / 30, V())
    g.hour, g.veil, g.region_until, g.expire = 11, 0, 0, 0


def surface(lake=False):
    s = p.Surface((1100, 660))
    s.fill('#ff00ff')
    water.draw(s, g, g.cam, lake)
    return p.surfarray.array3d(s)


# O campo cobre exatamente a água da colisão. A onda só avança sobre areia e chão.
mat = p.surfarray.pixels2d(W.mask).T
field = water.field()
assert field.shape == mat.shape
low = field & 127
lava = np.zeros(mat.shape, bool)
lava[2560 + 16 * 32:2560 + 47 * 32, 1024 + 97 * 32:] = True      # Fornalha
assert (low[(mat == 3) & ~lava] > water.LAND).all() and (mat[lava] == 3).any() and not (low[lava & (mat == 3)] > water.LAND).any()
assert set(np.unique(mat[(field > 0) & (low <= water.LAND)])) == {0}

for place in ((31.5, 16), (20, 31), (84, -54)):
    visit(*place)
    lake = place[1] < -40
    a = surface(lake)
    dry = (a == (255, 0, 255)).all(2)
    # Terra firme fica intacta, e nenhum ponto de água escapa da superfície nova.
    for i in range(0, 1100, 37):
        for j in range(0, 660, 23):
            d = water.depth(g.cam + V(i, j))
            if d is None:
                assert dry[i, j], (place, i, j)
            elif d > 3:
                assert not dry[i, j], (place, i, j)
    assert (a == surface(lake)).all(), 'O desenho não pode avançar o tempo'
    g.t += 1.1
    b = surface(lake)
    assert (a != b).any(2).mean() > .04, place
    # Fundo mais escuro que o raso.
    if not lake:
        shade = {k: [] for k in ('raso', 'fundo')}
        for i in range(0, 1100, 9):
            for j in range(0, 660, 9):
                d = water.depth(g.cam + V(i, j))
                if d and 34 < d < 44 or d and d > 90:
                    shade['fundo' if d > 90 else 'raso'].append(int(b[i, j].sum()))
        if shade['fundo']:
            assert np.mean(shade['raso']) > np.mean(shade['fundo']) + 30

# Efeitos desligados: a água aparece parada.
visit(31.5, 16)
g.effects = False
a = surface()
g.t += 2
assert (a == surface()).all()
g.effects = True

# Pausa congela a cena inteira.
g.draw()
g.paused = True
before = g.t
g.step(1 / 30, V())
assert g.t == before
g.paused = False

# Reflexo: só na água, nunca na margem.
visit(36, 22)
s = p.Surface((1100, 660))
water.draw(s, g, g.cam)
view, left, top = g.water_view
before = p.surfarray.array3d(s)
block = p.Surface((80, 160), p.SRCALPHA)
block.fill('#ff2010')
wet = next(V(i, j) for j in range(200, 560, 8) for i in range(200, 900, 8)
           if (water.depth(g.cam + V(i, j)) or 0) > 60 and (water.depth(g.cam + V(i, j + 60)) or 0) > 60)
assert water.reflect(s, g, [], [(block, wet - V(40, 160), wet.y - 5)]) == 1
after = p.surfarray.array3d(s)
moved = (before != after).any(2)
assert moved.any()
for i, j in np.argwhere(moved)[::97]:
    assert (water.depth(g.cam + V(int(i), int(j))) or 0) > 0
assert water.reflect(s, g, [], [(block, V(-500, -500), -300)]) == 0

# Chuva marca a água.
visit(33, 17, True)
g.weather.rain = 1
wet = surface()
g.weather.rain = 0
assert (wet != surface()).any()

# Transparência: nada do cenário é apagado e só quem está coberto aparece.
actor = p.Surface((40, 60), p.SRCALPHA)
actor.fill('#3060ff')
wall = p.Surface((200, 160), p.SRCALPHA)
wall.fill('#c03020')
rig = g.hero.rig


class Body:
    walking = False
    phase = 0


Body.rig = rig


def scene(dx, front=True, shown=True):
    s = p.Surface((500, 400))
    s.fill('#208040')
    foot = V(250, 200)
    top = foot - V(20, 0) + V(dx, -110)
    render.draw_group(s, [(foot, actor, Body, 60)], None, [(wall, top, 260 if front else 100)],
                      (actor,) if shown else ())
    return s


clean, covered = scene(0, shown=False), scene(0)
a, b = p.surfarray.array3d(clean), p.surfarray.array3d(covered)
diff = np.argwhere((a != b).any(2))
assert len(diff)
assert diff[:, 0].min() >= 230 and diff[:, 0].max() < 270 and diff[:, 1].min() >= 140 and diff[:, 1].max() < 200
assert covered.get_at((250, 170))[2] > clean.get_at((250, 170))[2] + 60
assert (208 not in b[200:230, 100:140]) and (b[300, 150] == (0xc0, 0x30, 0x20)).all()
# Ao lado do objeto, ou na frente dele, nada muda.
for kw in ({'dx': 60}, {'dx': 0, 'front': False}):
    x, y = scene(**kw), scene(**kw, shown=False)
    assert p.image.tobytes(x, 'RGB') == p.image.tobytes(y, 'RGB'), kw
# A força cresce aos poucos ao entrar atrás do objeto.
power = [int((p.surfarray.array3d(scene(dx)).astype(int) - p.surfarray.array3d(scene(dx, shown=False))).clip(0).max())
         for dx in range(40, -2, -4)]
assert power == sorted(power) and power[0] == 0 and power[-1] > 60 and len(set(power)) > 4, power
print('OK água e transparência')
