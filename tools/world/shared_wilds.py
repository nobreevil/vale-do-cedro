"""Gera data/wilds.json e data/places.json, o que o servidor online sabe do mapa:
os selvagens e os lugares aonde o jogo leva o treinador de uma vez (portas, passagens e arenas).

O servidor não abre o terreno, então recebe pronto o lugar de cada indivíduo.
Rode depois de mudar encontros em data/maps.json ou o terreno do Vale:

    python tools/world/shared_wilds.py
"""
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))


def rows():
    from vale.game import Game, Growth
    from vale.net.hunt import primary
    from vale.world import vale
    g = Game(Growth.begin(None, 'squirtle'), tactical=True)
    vale.start(g)
    out = []
    for sp in [primary(g), *g.spawns.spawns]:
        q = dict(id=sp.id, species=sp.species, levels=list(sp.level_range), respawn=round(sp.respawn_delay),
                 home=[round(sp.home.x, 1), round(sp.home.y, 1)])
        if sp.dance is not None:
            q['night'] = True
        area = vale.area(sp.home)
        if area and area.cave:
            q['cave'] = True
        out.append(q)
    return out + events(vale)


def events(vale):
    """Vagas dos chefes e das invasões de data/events.json, no chão livre fora da trilha."""
    world, out = vale.world(), []
    for q in json.loads((ROOT / 'data' / 'events.json').read_text(encoding='utf-8')):
        x, y = q['cell']
        spots = [vale.point(x + dx, y + dy) for dx, dy in ((0, 0), (2, 1), (-2, 1), (1, -2), (-1, -2), (3, -1), (-3, -1), (0, 2), (2, 3), (-2, 3), (4, 0), (-4, 0), (0, -3), (4, 2), (-4, 2))]
        good = [p for p in spots if world.free(p) and world.material(p) not in (1, 2) and not vale.area(p)][:q.get('size', 1)]
        assert len(good) == q.get('size', 1), q['id']
        for i, p in enumerate(good):
            row = dict(id=q['id'] + (f'#{i}' if i else ''), species=q['species'], levels=q['levels'], respawn=9999, home=[round(p.x, 1), round(p.y, 1)], event=q['event'])
            if 'stone' in q:
                row['stone'] = q['stone']
            out.append(row)
    return out


def text():
    return '[\n' + ',\n'.join(json.dumps(q, ensure_ascii=False) for q in rows()) + '\n]\n'


def places():
    from vale.gameplay.duel import TRAINERS
    from vale.gameplay.gym import GYMS
    from vale.world import areas, depths, moon, vale
    spots = [vale.door(k) for k in vale.BUILDINGS]
    spots += [vale.point(*q) for q in [(16, 12.8), (81, 21), (57, 10), (81, -10), moon.ENTRY, areas.LUA.entry, *depths.arrivals(), *(at for at, inside in vale.leste.GATES.values() if inside)]]
    spots += [vale.point(*q['kaio']) for q in [*TRAINERS.values(), *GYMS.values()]]
    return json.dumps(sorted({(round(q.x), round(q.y)) for q in spots})) + '\n'


if __name__ == '__main__':
    os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
    os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
    path = ROOT / 'data' / 'wilds.json'
    path.write_text(text(), encoding='utf-8')
    (ROOT / 'data' / 'places.json').write_text(places(), encoding='utf-8')
    print(path, len(rows()), 'selvagens')
