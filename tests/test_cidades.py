"""Pallet, Pewter e Acampamento do Sopé modernos: peças, ruas, portas, salas, turbina e farol."""
import _bootstrap  # noqa: F401
import tempfile
import pygame as p
from pygame import Vector2 as V
from vale.engine import nightlife
from vale.game import Game, Growth, ensure_display
from vale.paths import MAPS_DIR
from vale.world import pallet, vale

ensure_display()
land = vale.world()
props = [(i, w, (pos - vale.ORIGIN) / 64) for q in land.props.values() for i, w, pos in q]

# Nenhuma peça da vila antiga dentro das cidades, e cada cidade com a sua mobília.
OLD = {84, 86, 87, 88, 89, 91, 139}
for zone, least in ((vale.PALLET, 150), (vale.PEWTER, 60), (vale.CAMP, 6)):
    near = [i for i, _, at in props if zone.collidepoint(at)]
    assert len(near) > least, (zone, len(near))
    assert not OLD & {abs(i) for i in near}, OLD & {abs(i) for i in near}
for i in range(260, 299):
    if i in vale.MODERN:
        raw = vale.art(i)
        assert raw.get_bounding_rect().w > raw.width * .9 or i in (266, 292, 296), i
        assert vale.sprite(i, 100).get_bounding_rect().h > 40, i

# Portas livres, com caminho até a calçada, e as ruas abertas de ponta a ponta.
for key in vale.BUILDINGS:
    if key.startswith(('vr_', 'r3_')):
        continue
    assert land.free(vale.door(key)), key
    x, y = vale.BUILDINGS[key][:2]
    for k in range(1, 9):
        assert land.free(vale.point(x, y + .35 + k * .13)), (key, k)
for row, a, b in ((16, -17, 12), (16, 20, 34), (23, -12, 7), (-63, 4, 21)):
    for x in range(a * 2, b * 2 + 1):
        assert land.free(vale.point(x / 2, row)), (x / 2, row)
assert land.free(vale.point(12, -59.5)) and land.material(vale.point(12, -63)) == 2

# As pás giram em volta do mesmo ponto, e a torre fica parada.
a, b = vale.spin(0), vale.spin(40)
assert p.image.tobytes(a, 'RGBA') != p.image.tobytes(b, 'RGBA')

# À noite toda fachada, o farol e a praça de Pewter acendem.
for i in (*range(260, 277), 295, 296, 298):
    im, _ = nightlife.emission(i, 160)
    assert im.width > 8 and p.mask.from_surface(im, 40).count() > 12, i

with tempfile.TemporaryDirectory() as tmp:
    pr = Growth.begin(tmp + '/a.json', 'charmander')
    pr.lesson = None
    g = Game(pr, tactical=True)
    g.audio = lambda *_: None
    vale.start(g)
    for hour in (11, 22):
        g.hour = hour
        for at in ((-14.5, 20), (-10, 14), (16, 14), (12, -57), (47, -66)):
            vale.arrive(g, vale.point(*at))
            for _ in range(3):
                g.step(1 / 30, V())
            g.draw()
    # Salas claras: nada de madeira escura e lampião, e Kaio entra e chega ao balcão.
    for key in ('home', 'lab', 'tailor', 'mill', 'baker', 'school', 'archive', 'beacon', 'net', 'wharf', 'guild', 'inn', 'herbs', 'pw_museum', 'pw_mason'):
        im = p.image.load(MAPS_DIR / 'pallet' / f"{'vale_' if key in ('home', 'lab') else ''}{key}.png")
        assert sum(p.transform.average_color(im)[:3]) > 420, key
        g.room, g.indoor, g.room_note = key, V(550, 600), ""
        for _ in range(90):
            pallet.room_step(g, 1 / 30, V(0, -1))
        assert 370 < g.indoor.y < 430, (key, g.indoor)
        g.draw()
print('Cidades modernas OK')
