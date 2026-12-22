"""Viridian moderna: peças novas, ruas livres, portas, luzes e árvores que não escondem o alvo."""
import _bootstrap  # noqa: F401
import tempfile
import pygame as p
from pygame import Vector2 as V
from vale.engine import nightlife
from vale.game import Game, Growth, ensure_display
from vale.paths import ASSETS_DIR
from vale.world import vale

ensure_display()
land = vale.world()
OLD = {72, 73, 74, 75, 76, 78, 84, 87, 88, 91, 149, *range(210, 216)}

# Nenhuma peça da vila antiga ficou dentro da cidade.
props = [(i, w, pos) for q in land.props.values() for i, w, pos in q]
near = [(i, w, pos) for i, w, pos in props if vale.CITY.collidepoint((pos - vale.ORIGIN) / 64)]
assert len(near) > 90 and not [q for q in near if abs(q[0]) in OLD]
for i in vale.MODERN:
    im = vale.sprite(i, 100)
    raw = p.image.load(ASSETS_DIR / f'maps/vale/viridian/{i}.png').convert_alpha()
    assert im.get_bounding_rect().h > 40
    # Sem borda nem vão rosa do fundo da folha.
    pink = sum(1 for x in range(0, raw.width, 2) for y in range(0, raw.height, 2) for c in [raw.get_at((x, y))]
               if c.a > 60 and min(c.r, c.b) - c.g > 90 and c.g < 90)
    assert pink < 12, (i, pink)

# Mobília fora do caminho: rua, portas, moradores e entradas seguem livres.
for key in vale.BUILDINGS:
    if key.startswith('vr_'):
        assert land.free(vale.door(key)), key
        x, y = vale.BUILDINGS[key][:2]
        for k in range(1, 14):
            assert land.free(vale.point(x, y + .35 + k * .13)), (key, k)
for y in range(-24, -4):
    for dx in (-.55, 0, .55):
        assert land.free(vale.point(43 + dx, y)), (dx, y)
for row, a, b in ((-16, 31, 55), (-6, 31, 55)):
    for x in range(a * 2, b * 2 + 1):
        assert land.free(vale.point(x / 2, row)), (x / 2, row)

# O encontro da jardineira com o caçador fica na beirada: o meio da rua nunca fecha.
assert all(abs(vale.ROUNDS[k][0][0] - 43) > .9 for k in ('gardener', 'scout'))

# Calçada até a fachada, e a praça é só chão.
assert all(land.material(vale.point(x, y)) == 2 for x, y in ((39, -17.4), (31, -17.4), (54, -8.4), (43, -16)))
assert 258 not in nightlife.GLOW and land.free(vale.point(43, -15))

# Árvores da mata ao lado da cidade: poucas e de copa estreita perto das hunts.
for name in ('r2_folhas', 'r2_moita'):
    c = vale.point(*vale.HUNTS[name])
    tall = [(i, w) for i, w, pos in near if 250 <= i < 256 and pos.distance_to(c) < 330]
    area = sum(vale.sprite(i, w).get_bounding_rect().w for i, w in tall)
    assert area < 1300, (name, tall)

# De noite acendem letreiros, vidros, painéis e postes, só onde há luz.
for i in (*range(230, 238), 240, 242, 247):
    im, off = nightlife.emission(i, 120)
    assert im.width > 8 and im.width * im.height < vale.sprite(i, 120).width * vale.sprite(i, 120).height, i
with tempfile.TemporaryDirectory() as tmp:
    pr = Growth.begin(tmp + '/a.json', 'charmander')
    pr.lesson = None
    g = Game(pr, tactical=True)
    g.audio = lambda *_: None
    vale.start(g)
    for hour in (11, 22):
        g.hour = hour
        for key in ('vr_guard', 'vr_forge', 'vr_bees', 'vr_garden'):
            vale.arrive(g, vale.door(key) + V(0, 20))
            for _ in range(3):
                g.step(1 / 30, V())
            g.draw()
        assert any(q[0] in nightlife.LAMPS for q in g.vale_lights)
print('Viridian moderna OK')
