"""Prévia do repouso vivo: respiração, peso, patas, asas e olhadas, no mapa e ampliado."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
from gravador import FPS, Recorder
from passeio_demo import viewpoint
from treinadores_demo import team
from vale.actors.actors import RIGS
from vale.engine.motion import Motion
from vale.game import V, p
from vale.paths import PREVIEWS_DIR
from vale.ui import design
from vale.world import vale

CAST = ('zubat', 'geodude', 'paras', 'clefairy', 'pikachu', 'ekans', 'rattata', 'jigglypuff')


def close_up(rec, g, caption, seconds):
    """Oito espécies paradas, ampliadas três vezes, com o cenário ao fundo."""
    actors = [Motion(RIGS[n], 2 if i % 2 else 0, seed=40 + i) for i, n in enumerate(CAST)]
    g.hidden, real = True, g.draw

    def draw():
        real()
        shade = p.Surface(g.ui.get_size(), p.SRCALPHA)
        shade.fill((14, 16, 20, 150))
        g.ui.blit(shade, (0, 0))
        for i, a in enumerate(actors):
            a.react(1 / FPS)
            im = a.pose(g.t)[0]
            x, y = 137 + i % 4 * 275, 275 + i // 4 * 300
            p.draw.ellipse(g.ui, (10, 12, 14), (x - 62, y - 13, 124, 28))
            big = p.transform.scale_by(im, 3)
            g.ui.blit(big, (x - big.get_width() // 2, y - a.rig.anchor * 3))
            design.label(g.ui, x, y + 32, CAST[i].capitalize(), 17, design.PAPER)
    g.draw = draw
    rec.run(g, caption, seconds)
    del g.draw
    g.hidden = False


def main():
    with Recorder(PREVIEWS_DIR / 'repouso-vivo.mp4', (1100, 720)) as rec:
        g = rec.game(team(rec.tmp / 'save.json', 'squirtle', 16, 'pikachu'))
        for key, caption, seconds in (
            ('lua_cogumelos', 'Parados, eles respiram, mudam o peso e olham em volta.', 13),
            ('lua_galeria', 'O Zubat continua batendo as asas no ar.', 9),
        ):
            vale.arrive(g, viewpoint(g, key))
            g.region_until = g.expire = 0
            rec.run(g, caption, seconds)
        close_up(rec, g, 'De perto: todos parados, ninguém congelado.', 13)
        for key, caption, seconds in (
            ('r3_fenda', 'Vale para todas as espécies, inclusive o seu parceiro.', 9),
            ('r1_campo', 'Vale para todas as espécies, inclusive o seu parceiro.', 8),
        ):
            vale.arrive(g, viewpoint(g, key))
            g.region_until = g.expire = 0
            rec.run(g, caption, seconds)


if __name__ == '__main__':
    main()
