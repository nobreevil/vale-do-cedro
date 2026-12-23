"""Limpeza visual: salas próprias, praça, paredão, minimapa, plantas e nomes dos golpes."""
import _bootstrap
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from vale.game import Game, V, ensure_display, p
from vale.gameplay.progress import Growth, STARTERS
from vale.gameplay.skills import BOOKS
from vale.gameplay.tactics import MOVE_STATUS_CHANCE
from vale.paths import ASSETS_DIR, MAPS_DIR
from vale.ui import interface
from vale.world import vale

ensure_display()
W = vale.world()

# Cada sala tem desenho próprio. As planas antigas usavam poucas cores e o mesmo cômodo.
seen = {}
for key in ('tailor mill baker school archive beacon net wharf guild inn herbs '
            'vr_inn vr_garden vr_shop vr_forge vr_guard vr_dojo vr_bees').split():
    im = p.image.load(MAPS_DIR / 'pallet' / f'{key}.png').convert()
    assert im.get_size() == (1100, 660), key
    a = p.surfarray.array3d(p.transform.scale(im, (550, 330))).astype(int)
    tones = len(np.unique((a // 8).reshape(-1, 3), axis=0))
    assert tones > 450, (key, tones)
    for other, b in seen.items():
        assert abs(a - b).mean() > 7, (key, other)
    seen[key] = a

# Praça: as faixas da borda são feitas de pedras, sem anel de cor única.
tile = p.transform.scale(p.image.load(vale.ROOT / 'ground' / '3-5.png').convert(), (1024, 1024))
cx, cy = (16 + 32 - 48) * 64, (15 + 80 - 80) * 64
ring = [tile.get_at((x, y))[:3] for x in range(0, 210, 3) for y in range(cy - 210, min(1023, cy + 60), 3)
        if 184 < V(x - cx, y - cy).length() < 196]
assert len(ring) > 60 and np.std(np.array(ring), axis=0).max() > 12

# Paredão: a rocha fechada bloqueia e só recebe pinheiros esparsos.
rock = [(x, y) for x in range(-20, 60) for y in range(-78, -45)
        if (x, y) not in W.tiles and W.material(vale.point(x, y)) == 5]
assert len(rock) > 600, len(rock)

# Plantas: nada de tronco igual lado a lado, nem pinheiro na praia.
items = [(i, V(at) / 64) for row in W.props.values() for i, w, at in row]
logs = [q for i, q in items if i == 78]
assert 8 < len(logs) < 110, len(logs)
assert min(a.distance_to(b) for n, a in enumerate(logs) for b in logs[:n]) > 3
coast = vale.point(0, 24).y / 64
assert not [q for i, q in items if i == 73 and coast < q.y < vale.point(0, 48).y / 64]

# Minimapa: mesma escala do antigo, com o desenho do cenário no lugar dos blocos.
art = p.image.load(ASSETS_DIR / 'ui' / 'radar.png')
assert art.get_size() == (87 * 12, 111 * 12), art.get_size()
c = W.chart()
assert c.get_size()[0] >= 1440 and c.get_size()[1] >= 1500        # os andares fundos ficam a leste
box = c.subsurface(((16 + 25) * 12 - 40, (15 + 75) * 12 - 40, 80, 80))
assert len({tuple(box.get_at((x, y)))[:3] for x in range(0, 80, 4) for y in range(0, 80, 4)}) > 40

# Golpes em um idioma só, com ícone e efeito achados pelo nome do livro.
names = {m.name for b in BOOKS.values() for m in b}
with TemporaryDirectory() as d:
    for n, form in enumerate(STARTERS):
        g = Game(Growth.begin(Path(d) / f'{n}.json', form), tactical=True)
        name = interface.support_skill(g)[0]
        assert name.isascii(), name
assert 'Hypnosis' in names and 'Hypnosis' in MOVE_STATUS_CHANCE and 'Water Pulse' in MOVE_STATUS_CHANCE

print('Limpeza visual: ok')
