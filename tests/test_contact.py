"""Peças apoiadas no chão, viradas para a sala, fora de paredes e trilhas, e fogo em movimento."""
import _bootstrap
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools/world'))
from vale.game import V, ensure_display, p
from vale.world import contact, pallet, vale
import rooms

ensure_display()
W = vale.world()
props = [(i, w, V(at)) for row in W.props.values() for i, w, at in row]

# A sombra encosta na base: nada escuro longe da silhueta, sempre algo logo abaixo dela.
for i, w in sorted({(i, w) for i, w, _ in props if i not in vale.CROWNS and w > 50}):
    a = vale.sprite(i, w)
    shade = p.surfarray.array_alpha(contact.footing(a))
    pad = contact.PAD
    points = contact.base(a)
    assert len(points) > 3, (i, w)
    if points[-1][0] - points[0][0] < 24:       # pé de placa ou de poste: a sombra é só um ponto
        continue
    under = [shade[x + pad, y + pad + 2] for x, y in points]
    assert np.mean(np.array(under) > 30) > .8, (i, w)
    low = max(y for _, y in points)
    assert not (shade[:, low + pad + 11:] > 30).any(), (i, w)
# Em peça diagonal a sombra sobe junto com a lateral, em vez de ficar numa faixa reta.
box = contact.base(vale.sprite(115, 168))
assert max(y for _, y in box) - min(y for _, y in box) > 20

# Nenhuma peça com a base dentro da parede de um prédio.
def feet(i, w, at):
    r = vale.sprite(i, w).get_rect(midbottom=at)
    return [(r.x + x, r.y + y) for x, y in contact.base(vale.sprite(i, w))]
for key, (x, y, i, w) in vale.BUILDINGS.items():
    zone = {u: (v - w * .3, v - 1) for u, v in feet(i, w, vale.point(x, y))}
    for j, k, at in props:
        if j in (i, 77, 79, *vale.FLOOR) or at.distance_to(vale.point(x, y)) > w + 60:
            continue
        mine = feet(j, k, at)
        inside = sum(u in zone and zone[u][0] < v < zone[u][1] for u, v in mine)
        assert inside <= len(mine) * .12, (key, j, vale.cell(at))

# Pedra e tronco fora da trilha, raiz fora da água, vagão assentado no trilho reto.
for i, w, at in props:
    if i == 78 or i == 80 and w < 76:
        assert W.material(at) not in (1, 2, 3), (i, vale.cell(at))
    if i in vale.CROWNS:
        assert W.material(at) != 3, vale.cell(at)
assert not [i for i, *_ in props if i == 135]

# Móveis: cada peça diagonal tem lado definido e nenhuma fica cortada pela borda da sala.
for key, room in rooms.ROOMS.items():
    for i, x, y, w, *_ in room['items']:
        assert w / 2 - 4 <= x <= rooms.W - w / 2 + 4 and y < rooms.H, (key, i)
    for x, foot, w, *_ in room['shelves']:
        assert foot < 130, (key, 'estante fora da parede')
assert not rooms.RIGHT & rooms.LEFT
assert {116, 117, 122, 123, 125, 126, 107, 108} <= rooms.RIGHT | rooms.LEFT

# O fogo se mexe sem mudar de lugar nem vazar da boca da lareira.
for room in pallet.FIRES:
    a, b = (p.surfarray.array3d(pallet._flames(room, n)).astype(int) for n in (0, 5))
    assert abs(a - b).mean() > 1.5, room
    assert a[..., 0].mean() > a[..., 2].mean() * 2, room
for i in vale.BRAZIERS:
    a, b = (p.surfarray.array_alpha(vale.brazier(i, 80, n)) for n in (0, 5))
    assert (a != b).any() and (a[:, a.shape[1] // 2:] == b[:, b.shape[1] // 2:]).all(), i
print('Contato, orientação e fogo: ok')
