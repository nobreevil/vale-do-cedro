"""Prévia da escala dos Pokémon: Blastoise ao lado dos outros, em caça, montaria e Mega."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
from caca_demo import hunt
from gravador import Recorder
from mundo_fundo_demo import battle
from skins_demo import partner
from vale.engine import render
from vale.engine.motion import Motion
from vale.game import RIGS, V
from vale.paths import PREVIEWS_DIR
from vale.world import vale

ROWS = (('squirtle', 'wartortle', 'blastoise', 'golduck', 'pikachu'), ('charmander', 'charizard', 'venusaur', 'mega_blastoise'),
        ('pidgey', 'snorlax', 'lapras', 'machamp'), ('arcanine', 'dragonite', 'gyarados'), ('rattata', 'rhydon', 'onix'))


def lineup(rec, g):
    """Elenco ao lado de Kaio na praça, virando para mostrar as vistas."""
    old = render.draw_group
    for row in ROWS:
        cast = [Motion(RIGS[k], 2, seed=i + 3) for i, k in enumerate(row)]
        gap = {5: 118, 4: 142, 3: 185}[len(row)]

        def draw(s, actors, *a, **k):
            extra = [(g.pos - g.cam + V((i - (len(cast) - 1) / 2) * gap - 75, -70), m.pose(g.t)[0], m) for i, m in enumerate(cast)]
            return old(s, [*actors, *extra], *a, **k)
        render.draw_group = draw
        for d in ((0, 1), (1, 0), (-1, 0)):
            for m in cast:
                m.look(V(d))
            for _ in range(8):
                for m in cast:
                    m.look(V(d))
                rec.run(g, 'Escala nova, com o Kaio de referência', .1)
    render.draw_group = old


def main():
    with Recorder(PREVIEWS_DIR / 'escala-pokemon.mp4') as rec:
        g = partner(rec, 'blastoise')
        vale.arrive(g, vale.point(13, 18))
        g.region_until = g.expire = 0
        lineup(rec, g)
        for d, t in (((0, 1), 1), ((1, 0), 1.2), ((-1, 0), 1.2)):
            rec.run(g, 'Blastoise andando com o Kaio', t, V(d))
        g = hunt(rec, rec.tmp, 'squirtle', 50, 'lg_golduck', off=(-150, 40))
        battle(rec, g, 'Blastoise contra os Golduck do Lago Cristalino', 10)


if __name__ == '__main__':
    main()
