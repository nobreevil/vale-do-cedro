"""Vento, bandos que levantam voo, borboletas e neblina da manhã, pelo relógio da simulação."""
import _bootstrap  # noqa: F401
from vale.game import Game, V, p, ensure_display, get_stage
from vale.engine import alive, weather
from vale.gameplay.progress import Growth
from vale.world import vale

ensure_display()
progress = Growth.begin(None, 'charmander')
progress.lesson = None
g = Game(progress, tactical=True)
sounds = []
g.audio = sounds.append
vale.start(g)
world = vale.world()


def run(seconds, hour=None):
    for _ in range(round(seconds * 30)):
        g.step(1 / 30, V())
        g.weather.next = g.t + 99
        if hour is not None:
            g.hour = hour


# Bandos em toda parte aberta: chão livre, fora de prédio, pedra e água.
flocks = [(k, alive.home(*k)) for k in {(int(q.x // alive.GRID), int(q.y // alive.GRID)) for q in (vale.point(*c) for c in world.tiles)}]
flocks = [(k, f) for k, f in flocks if f]
assert len(flocks) > 40
for _, (_, coat, spots) in flocks:
    assert coat in alive.COATS and 2 <= len(spots) <= 6
    assert all(world.free(q) and not vale.area(q) and world.material(q) in (0, 1, 2) for q, _ in spots)

# Longe, o bando cisca no chão. Kaio chega perto, ele levanta voo, faz som e se afasta de quem espantou.
(key, (center, _, spots)) = min(flocks, key=lambda f: f[1][0].distance_to(vale.point(43, 8)))
stand = next(center + V(230, 0).rotate(a) for a in range(0, 360, 10) if world.free(center + V(230, 0).rotate(a)) and not vale.area(center + V(230, 0).rotate(a)))
vale.arrive(g, stand)
run(2, 11)
assert g.flocks.now[key]['gone'] is None
seen = [b for b in g.flocks.birds(g) if b[0].distance_to(center) < 90]
assert len(seen) == len(spots) and not any(b[5] for b in seen) and all(b[1] < 8 for b in seen)
sounds.clear()
g.pos = center + V(40, 10)
run(.1, 11)
assert g.flocks.now[key]['gone'] is not None and sounds.count('flap') == 1
before = g.flocks.now[key]['gone']
run(1.5, 11)
flying = [b for b in g.flocks.birds(g) if b[5]]
assert len(flying) >= len(spots) and all(b[1] > 30 for b in flying[:1])
assert sum(b[0].distance_to(center) for b in flying) / len(flying) > 100
# A pausa congela o voo, e desenhar não muda nada.
g.paused = True
frozen = [(tuple(b[0]), b[1]) for b in g.flocks.birds(g)]
g.draw()
run(1)
assert frozen == [(tuple(b[0]), b[1]) for b in g.flocks.birds(g)]
g.paused = False
# Enquanto alguém está ali o bando não volta. Com o lugar livre, pousa de novo.
run(alive.AWAY + 2, 11)
assert g.flocks.now[key]['gone'] == before
vale.arrive(g, stand)
run(5, 11)
assert g.flocks.now[key]['gone'] is None and g.flocks.now[key]['back'] is None
# À noite e na chuva não há pássaros.
run(7, 22)
assert not [b for b in g.flocks.birds(g) if not b[5]]

# Neblina só na manhã, some com o sol, e nunca dentro de gruta ou sala.
run(8, 6.6)
assert g.flocks.mist > .6
run(9, 11)
assert g.flocks.mist < .01
vale.arrive(g, V(vale.areas.CAVE.entry) * 1. if not isinstance(vale.areas.CAVE.entry, tuple) else vale.point(*vale.areas.CAVE.entry))
run(.2, 6.6)
if vale.area(g.pos):
    assert g.flocks.mist == 0 and not g.flocks.now
# O véu se repete sem emenda: a borda continua na borda oposta.
for gold in (False, True):
    veil = p.surfarray.array_alpha(weather.mist(0, gold)).astype(int)
    assert abs(veil[0] - veil[-1]).max() < 16 and abs(veil[:, 0] - veil[:, -1]).max() < 16

# A rajada vai e volta, é a mesma para tudo que está na mesma coluna e atravessa o mundo.
force = [alive.gust(t / 10, 0) for t in range(600)]
assert min(force) == 0 and max(force) > .7 and all(0 <= v <= 1 for v in force)
assert max(range(300), key=lambda t: alive.gust(t / 10, 0)) != max(range(300), key=lambda t: alive.gust(t / 10, 700))
# A planta inclina com a base presa, e a copa nunca passa da folga do desenho.
art = vale.sprite(77, 50)
bent = alive.lean(art, 8, 9)
h = art.get_height()
assert p.image.tobytes(bent.subsurface((9, h - 1, 50, 1)), 'RGBA') == p.image.tobytes(art.subsurface((0, h - 1, 50, 1)), 'RGBA')
tree = vale.sprite(72, 160)
for n in range(12):
    out = alive.swing(g, tree, n / 2 - 3, vale.life.bent)
    assert out.get_height() == tree.get_height()
assert alive._spent[1] <= alive.NEW and len(alive._bent) <= alive.KEEP

# F8 desligado: nada voa, nada balança. Ligado, dois desenhos do mesmo instante são iguais.
vale.arrive(g, stand)
run(2, 11)
g.effects = False
g.draw()
assert not any(im in [alive.bird(c, q, w) for c in alive.COATS for q in alive.POSES for w in (True, False)] for im, *_ in g.vale_props)
g.effects = True
for _ in range(4):      # as versões nítidas ficam prontas depois de algumas aparições
    g.draw()
one = p.image.tobytes(get_stage().still(), 'RGB')
g.draw()
assert one == p.image.tobytes(get_stage().still(), 'RGB')
print('ok')
