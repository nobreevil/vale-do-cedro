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
    return out


def text():
    return '[\n' + ',\n'.join(json.dumps(q, ensure_ascii=False) for q in rows()) + '\n]\n'


def places():
    from vale.gameplay.duel import TRAINERS
    from vale.gameplay.gym import GYMS
    from vale.world import areas, moon, vale
    spots = [vale.door(k) for k in vale.BUILDINGS]
    spots += [vale.point(*q) for q in [(16, 12.8), (81, 21), (57, 10), (81, -10), moon.ENTRY, areas.LUA.entry]]
    spots += [vale.point(*q['kaio']) for q in [*TRAINERS.values(), *GYMS.values()]]
    return json.dumps(sorted({(round(q.x), round(q.y)) for q in spots})) + '\n'


if __name__ == '__main__':
    os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
    os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
    path = ROOT / 'data' / 'wilds.json'
    path.write_text(text(), encoding='utf-8')
    (ROOT / 'data' / 'places.json').write_text(places(), encoding='utf-8')
    print(path, len(rows()), 'selvagens')
