"""Golpes: todos desenham algo, dentro do limite, com aviso claro e textos sem se cobrir."""
import _bootstrap
import pygame as p
from vale.game import Game, V, ensure_display
from vale.engine import strikes
from vale.engine.stage import Canvas
from vale.gameplay.combat import MOVES_BY_ID, WAVE, WAVE_X, WAVE_Y
from vale.gameplay.tactics import CombatPopup, Telegraph, draw_telegraph, float_text

ensure_display()
size = (420, 300)
real = p.Surface((840, 600)).convert()
s = Canvas(real, 2, size)
a, z = V(90, 190), V(320, 180)


def painted(paint):
    real.fill((60, 96, 48))
    clean = p.image.tobytes(real, 'RGB')
    paint()
    done = p.image.tobytes(real, 'RGB')
    return done != clean


tick, worst = 0, 0
for move in {m.name: m for m in MOVES_BY_ID.values()}.values():
    seen = 0
    total = max(move.duration, move.impact + strikes.LAST)
    for i in range(24):
        age = total * i / 24
        tick += 1
        if move == WAVE:
            seen += painted(lambda: (strikes.sea(s, tick, z, age, WAVE_X, WAVE_Y), strikes.surge(s, tick, [a], z, age, WAVE_X, WAVE_Y)))
        else:
            seen += painted(lambda: strikes.draw(s, tick, move, [a + V(12, -20)], a - V(0, 18), z - V(0, 20), z, age))
        worst = max(worst, strikes.spent[1])
        assert strikes.spent[1] < strikes.LIMIT, (move.name, age, strikes.spent)
    assert seen >= 10, (move.name, seen)
    assert move == WAVE or strikes.form_of(move), move.name
    tick += 1       # fora do tempo do golpe não sobra nada
    assert not painted(lambda: strikes.draw(s, tick, move, [a], a, z, z, 9.)), move.name
    assert not painted(lambda: strikes.draw(s, tick, move, [a], a, z, z, -.1)), move.name
assert set(strikes.INK) >= {m.element for m in MOVES_BY_ID.values()}
# Muitos golpes no mesmo quadro respeitam o limite de peças.
strikes.spent[:] = [None, 0]
for _ in range(20):
    for m in ('flamethrower', 'hurricane', 'rock_slide'):
        strikes.draw(s, -1, MOVES_BY_ID[m], [a], a, z, z, MOVES_BY_ID[m].impact + .1)
real.fill((60, 96, 48))

# O aviso do inimigo aparece desde o começo e se enche até o impacto.
g = Game()
tg = Telegraph(center=V(210, 150), radius=70, start=0., impact=1., move_name='Gust', color='ff5a4a')
def red(now):
    real.fill((60, 96, 48))
    draw_telegraph(s, tg, V(), now)
    return sum(real.get_at((x * 2, 300))[0] for x in range(142, 278, 4))
start, half, full = red(.02), red(.5), red(.98)
assert start > 34 * 60 * 1.3 and start < half < full, (start, half, full)

# Números: somam os básicos seguidos e nunca se cobrem.
ups = []
for i in range(3):
    float_text(ups, CombatPopup(V(100, 100 + i), '7', 'ffe6a0', i * .3, .65, 15))
assert [q.text for q in ups] == ['21']
float_text(ups, CombatPopup(V(100, 100), '7', 'ffe6a0', 5., .65, 15))
assert ups[-1].text == '7'
ups = []
for i, (txt, n) in enumerate((('40', 22), ('35', 22), ('80', 30), ('12', 18))):
    float_text(ups, CombatPopup(V(100, 100), txt, '78eeff', i * .12, 1., n))
for now in (.6, .7, .8, .9):
    rows = sorted((q.pos.y - q.lift(now), q.size) for q in ups if now - q.born < q.duration)
    assert all(y1 + n1 * .8 <= y2 for (y1, n1), (y2, _) in zip(rows, rows[1:])), (now, rows)
print('Golpes OK', worst, 'peças no pior quadro')
