"""Prévia das Megas andando: as 13 formas em volta nas oito direções e uma luta com a Mega.

Usa um progresso temporário. Uso: python tools/demos/mega_demo.py
"""
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
from gravador import Recorder
from vale.actors.actors import RIGS
from vale.catalog import get_catalog
from vale.engine.motion import Motion
from vale.game import V, p
from vale.gameplay import gear
from vale.paths import PREVIEWS_DIR
from shiny_demo import clearing, put
from visual_demo import FPS, moves, scene

SHOW = (('mega_venusaur', 'mega_charizard_x', 'mega_blastoise'), ('mega_charizard_y', 'mega_kangaskhan', 'mega_gengar'),
        ('mega_pidgeot', 'mega_aerodactyl', 'mega_beedrill'), ('mega_pinsir', 'mega_alakazam', 'mega_slowbro', 'mega_gyarados'))
LAP = 6.4       # segundos para passar pelas oito direções


def parade(rec, g, row, text):
    g.spawns.spawns.clear()
    g.active = g.target_locked = False
    g.pos, g.pet = MEADOW + V(0, 130), MEADOW + V(-900, 0)
    megas = get_catalog().megas
    walkers = []
    for i, form in enumerate(row):
        at = MEADOW + V((i - (len(row) - 1) / 2) * (185 if len(row) > 3 else 250) - 30, 20)
        sp = put(g, megas[form]['base'], at, False)
        sp.actor = Motion(RIGS[form], 0, seed=i)
        walkers.append(sp)
    g._cam_pos = g._cam_target()
    for n in range(round(LAP * FPS)):
        g.step(1 / FPS, V())
        way = V(1, 0).rotate(45 * int(n / FPS / LAP * 8))
        for sp in walkers:
            sp.actor.move(sp.pos, way, 1 / FPS, lambda q: True, 62 / FPS)
        rec.shot(g, text)


def main():
    global MEADOW
    with tempfile.TemporaryDirectory() as tmp, Recorder(PREVIEWS_DIR / 'mega.mp4') as rec:
        g = scene(rec, tmp, 'charmander', 40, 38, 3, 5)
        inst = g.progress.instance()
        inst.evolved_form, inst.held = 'charizard', 'charizard_x_stone_m'
        g.progress.refresh()
        g.life = g.progress.max_hp
        g.companion = Motion(RIGS['charizard'], 0, seed=23)
        assert gear.of(inst.held, 'mega', None) == 'mega_charizard_x' and g.progress.form == 'charizard'
        rec.run(g, 'Em luta, Ctrl ativa a Mega Evolução', 1.4)
        g.action(p.K_LCTRL)
        assert g.mega
        for i in range(9 * FPS):
            if not g.active:
                break
            moves(g, i)
            rec.run(g, 'Mega Charizard X em luta, com os passos do seu pacote', 1 / FPS)
        g.auto_attack, g.hidden = False, True
        MEADOW = clearing(g)
        for row, text in zip(SHOW, ('Agora as pernas trocam ao andar, nas oito direções', 'Charizard Y, Kangaskhan com o filhote e Gengar',
                                    'Quem voa bate as asas, com o corpo sempre do mesmo tamanho', 'Pinsir, Alakazam, Slowbro e Gyarados')):
            parade(rec, g, row, text)


if __name__ == '__main__':
    main()
