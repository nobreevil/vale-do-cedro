"""Investida viva: o corpo muda de pose no preparo, na corrida, no choque e na volta, sem mexer nas regras."""
import _bootstrap  # noqa: F401
import sys
from vale.actors.actors import RIGS
from vale.catalog import get_catalog
from vale.engine import body
from vale.engine.motion import Motion
from vale.game import V, ensure_display, p
from vale.gameplay.combat import MOVES_BY_ID as M
from vale.gameplay.skills import CONTACT

ensure_display()
names = [n for n in get_catalog().species if n in RIGS]
part, parts = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (0, 1)

# O caminho chega ao alvo no instante do impacto e termina de volta no lugar.
for move in CONTACT:
    way = V(180, 0)
    at = lambda t: body.route(move, t, way, 40).x
    assert abs(at(move.impact) - 140) < 8, move.name
    assert at(0) == 0 and abs(at(move.duration - .001)) < 1, move.name
    path = [at(k / 120) for k in range(int(move.duration * 120))]
    assert max(abs(a - b) for a, b in zip(path, path[1:])) < 24, move.name       # sem salto de lugar
    assert min(path) < -3, move.name                                          # toma impulso

# Quem vem de cima da tela para antes, para o alvo não cobrir.
rig = RIGS['pidgey']
assert body.gap(rig, RIGS['squirtle'], V(0, 100)) > body.gap(rig, RIGS['squirtle'], V(100, 0))

# Toda espécie muda de desenho durante a investida, cabe no quadro e não perde a base.
for n in names[part::parts]:
    for facing in (0, 2, 6):
        a = Motion(RIGS[n], facing, seed=4)
        move = M['tackle']
        rest = a.pose(0)[0]
        seen, last, still, longest = set(), None, 0, 0
        for i in range(int((move.impact + body.HOLD + body.BACK) * 60)):
            st = body.of(move, True, i / 60, 150, a.rig.hovering)
            im, ports = body.pose(a, 0, st)
            key = id(im), round(st.lift)
            still = still + 1 if key == last else 0
            longest, last = max(longest, still), key
            seen.add(id(im))
            box = im.get_bounding_rect(min_alpha=80)
            assert im.get_rect().contains(box) and box.top >= 1, (n, facing, i, box)
            assert box.x > 0 and box.right < im.get_width(), (n, facing, i, box)
            assert im.get_height() == rest.get_height(), n
            # Mesmo passo, sem inclinar: o pé toca o mesmo chão.
            plain = a.pose(0, **({'gait': st.gait} if st.gait else {}))[0]
            feet = plain.get_bounding_rect(min_alpha=80).bottom
            if not st.turn:
                assert abs(box.bottom - feet) <= 2, (n, facing, i, box.bottom, feet)
            mask = p.mask.from_surface(im, 60)
            for q in ports:
                x, y = q + V(im.get_width() / 2, a.rig.anchor)
                hit = any(mask.get_at((round(x) + u, round(y) + v)) for u in range(-4, 5) for v in range(-4, 5)
                          if 0 <= round(x) + u < im.get_width() and 0 <= round(y) + v < im.get_height())
                assert hit, (n, facing, i, q)
        assert len(seen) >= 6, (n, facing, len(seen))
        assert longest <= 6, (n, facing, longest)       # nunca um décimo de segundo como imagem parada

# Golpe a distância, ataque básico e pancada também mexem o corpo, e o repouso não muda.
a = Motion(RIGS['pikachu'], 0, seed=4)
rest = a.pose(0)[0]
assert body.pose(a, 0, body.Stance())[0] is rest
shot = next(m for m in M.values() if m.power > 0 and m not in CONTACT)
for st in (body.shoot(shot, shot.release * .9), body.shoot(shot, shot.release + .03), body.jab(.15), body.struck(.04), body.hop(.15)):
    assert body.pose(a, 0, st)[0] is not rest
assert body.of(shot, False, shot.duration, 100) == body.Stance()
assert body.entry(V(), rest, a, body.Stance()) == (V(), rest, a)
print('Corpo em ação OK:', len(names[part::parts]), 'espécies')
