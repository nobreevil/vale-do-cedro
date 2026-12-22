"""Verify Stage 2c native 1x sel-out PXG spritesheets, 2.5D Y-sorted props, and FPS target."""
import _bootstrap  # noqa: F401
import time
import pygame as pg
from vale.game import *
from vale.engine.spritesheet import has_spritesheet
from vale.world.depth import load_map_props

# Guia e moradores derivam de outras folhas e têm testes próprios.
EXPECTED_SHEETS = (*get_catalog().species, 'trainer', 'attendant')
for actor_id in EXPECTED_SHEETS:
    assert has_spritesheet(actor_id), f'Missing spritesheet for {actor_id}'
    rig = RIGS[actor_id]
    assert rig.pre_finished, f'{actor_id} should be pre_finished=True'
    assert rig.pixel_step == 1, f'{actor_id} should be native 1x pixel_step=1'
    m = Motion(rig, seed=7)
    for facing in range(8):
        m.facing = facing
        m.walking = bool(facing % 2)
        m.phase = facing * 0.7
        img, sockets = m.pose(0.2)
        r = img.get_bounding_rect()
        assert r.width > 10 and r.height > 10, (actor_id, facing, r)
        assert img.get_rect().inflate(-2, -2).contains(r), (actor_id, facing, r)
    # Distinct multi-frame animation check
    m.facing = 1
    m.walking = True
    walk_bytes = {pg.image.tobytes(m.pose(0.2)[0], 'RGBA') for step in range(4) if not setattr(m, 'phase', step * 1.57079632679)}
    assert len(walk_bytes) >= 2, f'{actor_id} walk cycle must produce distinct frames'
    m.walking = False
    idle_b = pg.image.tobytes(m.pose(0.2, order=0.0, brace=0.0, ram=0.0)[0], 'RGBA')
    act_b = pg.image.tobytes(m.pose(0.2, order=1.0, brace=1.0, ram=1.0)[0], 'RGBA')
    assert idle_b != act_b, f'{actor_id} attack/order pose must differ from idle'

# 2.5D map props check
for map_id, min_count in (('trilha_cedro', 3), ('praca_cedro', 2), ('centro_pokemon', 1)):
    props = load_map_props(map_id)
    assert len(props) >= min_count, (map_id, len(props))

counter = load_map_props('centro_pokemon')[0]
assert 248 < counter.sort_y < 332, f'Counter sort_y={counter.sort_y} must sit between Lia (248) and Kaio (>332)'

fountain = load_map_props('praca_cedro')[0]
assert -400 < fountain.sort_y < -150, f'Fountain sort_y={fountain.sort_y} unexpected'

# Desempenho com chuva e noite: a imagem leve tem de caber em 14 ms (70 FPS). A alta definição tem quatro vezes
# mais pontos e um teto próprio; o jogo troca sozinho para a leve se o computador não der conta (Stage.watch).
from vale.game import get_stage
stage = get_stage()
spent = {}
for crisp, limit in ((False, 14.0), (True, 30.0)):
    stage.sharpen(crisp)
    g = Game()
    g.weather.transition('Chuva', 0.1)
    g.hour = 21.0
    for _ in range(10):
        g.step(1 / 30, V())
        g.draw()
    t0 = time.perf_counter()
    N = 60
    for _ in range(N):
        g.step(1 / 30, V())
        g.draw()
    ms = spent[crisp] = (time.perf_counter() - t0) / N * 1000
    assert ms < limit, f'Rain+Night too slow: {ms:.2f} ms/frame (target < {limit} ms, crisp={crisp})'
ms = spent[False]

print(f'Pipeline visual, 2.5D e FPS OK ({ms:.2f} ms/frame, {1000/ms:.1f} FPS em chuva+noite)')
