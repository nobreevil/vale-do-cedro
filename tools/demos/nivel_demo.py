"""Prévia: nível novo no meio da luta, golpe aprendido, evolução em cena e evolução por pedra.

Usa progressos temporários. Uso: python tools/demos/nivel_demo.py
"""
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
from gravador import Recorder
from vale.engine.motion import Motion
from vale.actors.actors import RIGS
from vale.game import V, p
from vale.gameplay import mob
from vale.gameplay.pokemon import xp_for_level
from vale.paths import PREVIEWS_DIR
from visual_demo import FPS, moves, scene


def near(g, level, left=6):
    """Falta pouco para o nível seguinte."""
    q = g.progress.instance()
    q.xp_total = g.progress.total[q.uid] = xp_for_level(level + 1) - left
    g.progress.refresh()
    g.life = g.progress.max_hp


def fight(rec, g, text, until, most):
    """Luta até `until()`, com os golpes de sempre."""
    for i in range(round(most * FPS)):
        moves(g, i)
        rec.run(g, text, 1 / FPS)
        if until():
            return
    raise RuntimeError(text)


def wait(rec, g, text):
    while not g.evolution:
        rec.run(g, text, 1 / FPS)


def weak(g, *hp):
    pack = [g.spawns.selected] + [s for s in g.spawns.spawns if s.fight]
    for sp, n in zip(pack, hp):
        sp.hp = n
    g.hp = hp[0]


def main():
    with tempfile.TemporaryDirectory() as tmp, Recorder(PREVIEWS_DIR / 'nivel-e-evolucao.mp4') as rec:
        # Nível novo contra três: a luta continua.
        g = scene(rec, tmp, 'squirtle', 9, 9, 3, 7)
        g.progress.journal.xp = 260
        near(g, 9)
        weak(g, 34, 90, 90)
        fight(rec, g, 'Falta pouco para o próximo nível', lambda: g.cheer, 14)
        fight(rec, g, 'Subiu de nível e a luta não para', lambda: g.t - g.cheer.born > 5, 7)

        # Evolução depois da luta.
        g = scene(rec, tmp, 'charmander', 15, 11, 1, 9)
        g.progress.journal.xp = 260
        near(g, 15)
        weak(g, 45)
        fight(rec, g, 'No nível 16, o Charmander evolui', lambda: g.cheer, 14)
        wait(rec, g, 'A evolução espera a luta acabar')
        rec.run(g, 'Uma cena só dele', 3.6)
        rec.run(g, 'O que ele ganhou e os golpes novos', 4.4)
        g.keydown(p.K_RETURN)
        rec.run(g, 'De volta ao campo, com as casas novas acesas', 3.2)

        # Pedra evolutiva.
        g = scene(rec, tmp, 'bulbasaur', 14, 9, 1, 11)
        g.active = g.target_locked = False
        g.spawns.selected = None
        g.spawns.spawns.clear()
        uid, _ = g.progress.add_captured('eevee', 18, shiny=False)
        g.progress.key = uid
        g.progress.refresh()
        g.life = g.progress.max_hp
        g.companion = Motion(RIGS['eevee'], 1, seed=23)
        g.progress.add_stone('water_stone', 1)
        rec.run(g, 'Com pedra é a mesma cena, na cor do novo tipo', 1)
        assert g.use_stone('water_stone')
        wait(rec, g, 'Com pedra é a mesma cena, na cor do novo tipo')
        rec.run(g, 'Eevee com a Pedra da Água', 8)
        g.keydown(p.K_RETURN)
        rec.run(g, 'Eevee com a Pedra da Água', 2)


if __name__ == '__main__':
    main()
