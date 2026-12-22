"""Prévia do passeio individual dos selvagens em quatro lugares. Usa um arquivo temporário."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
from gravador import Recorder
from treinadores_demo import team
from vale.game import V
from vale.paths import PREVIEWS_DIR
from vale.world import vale

# Grupo observado, legenda e duração.
STOPS = (
    ('lua_galeria', 'Monte Lua: cada Pokémon escolhe o próprio caminho.', 15),
    ('lua_cogumelos', 'Lago do Monte Lua: ritmo e pausas diferentes.', 10),
    ('r3_fenda', 'Rota 3: ninguém parte no mesmo instante.', 10),
    ('r1_campo', 'Rota 1: vale para todos os selvagens do mapa.', 10),
)


def viewpoint(g, key):
    """Lugar livre de onde se vê o grupo todo sem provocar ninguém."""
    group = [s for s in g.spawns.spawns if s.id.split('#')[0] == key]
    middle = sum((s.home for s in group), V()) / len(group)
    spots = [middle + V(r, 0).rotate(a) for r in range(150, 460, 20) for a in range(0, 360, 15)]
    return next(q for q in spots if all(vale.world().free(q + V(d, e)) for d in (-40, 0, 40) for e in (-30, 0, 30))
                and all(q.distance_to(s.home) > (290 if s.aggro else 130) for s in g.spawns.spawns))


def main():
    with Recorder(PREVIEWS_DIR / 'passeio-individual.mp4') as rec:
        g = rec.game(team(rec.tmp / 'save.json', 'squirtle', 16, 'pikachu'))
        for key, caption, seconds in STOPS:
            vale.arrive(g, viewpoint(g, key))
            g.region_until = g.expire = 0
            rec.run(g, caption, seconds)
            assert not g.active, key


if __name__ == '__main__':
    main()
