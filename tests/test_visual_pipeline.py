"""Verify Stage 2 spritesheet pipeline, 2.5D Y-sorted props, and FPS target."""
import _bootstrap  # noqa: F401
import time
from vale.game import *
from vale.engine.spritesheet import has_spritesheet
from vale.world.depth import load_map_props

EXPECTED_SHEETS = ('trainer', 'attendant', 'squirtle', 'wartortle', 'blastoise', 'stantler')
for actor_id in EXPECTED_SHEETS:
    assert has_spritesheet(actor_id), f'Missing spritesheet for {actor_id}'
    rig = RIGS[actor_id]
    assert rig.pre_finished, f'{actor_id} should be pre_finished=True'
    m = Motion(rig, seed=7)
    for facing in range(8):
        m.facing = facing
        m.walking = bool(facing % 2)
        m.phase = facing * 0.7
        img, sockets = m.pose(0.2)
        r = img.get_bounding_rect()
        assert r.width > 10 and r.height > 10, (actor_id, facing, r)
        assert img.get_rect().inflate(-2, -2).contains(r), (actor_id, facing, r)

# 2.5D map props check
for map_id, min_count in (('trilha_cedro', 3), ('praca_cedro', 2), ('centro_pokemon', 1)):
    props = load_map_props(map_id)
    assert len(props) >= min_count, (map_id, len(props))

counter = load_map_props('centro_pokemon')[0]
assert 240 < counter.sort_y < 332, f'Counter sort_y={counter.sort_y} must sit between Lia (240) and Kaio (>332)'

fountain = load_map_props('praca_cedro')[0]
assert -400 < fountain.sort_y < -150, f'Fountain sort_y={fountain.sort_y} unexpected'

# Performance gate: Rain + Night 60 frames < 14 ms/frame (> 70 FPS)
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
ms = (time.perf_counter() - t0) / N * 1000
assert ms < 14.0, f'Rain+Night too slow: {ms:.2f} ms/frame (target < 14.0 ms)'

print(f'Pipeline visual, 2.5D e FPS OK ({ms:.2f} ms/frame, {1000/ms:.1f} FPS em chuva+noite)')
