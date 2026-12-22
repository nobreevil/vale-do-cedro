"""Prévia do Monte Lua: três salões, duelos, Clefairy à noite e Pedra da Lua. Usa um arquivo temporário."""
from pathlib import Path
from random import Random
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
from gravador import Recorder
from treinadores_demo import fight, prize, team, visit
from vale.game import p
from vale.paths import PREVIEWS_DIR
from vale.ui import atlas
from vale.world import vale


def main():
    with Recorder(PREVIEWS_DIR / 'monte-lua.mp4') as rec:
        g = rec.game(team(rec.tmp / 'save.json', 'squirtle', 16, 'pikachu', 'oddish'))
        g.roll = Random(4)
        g.hour = 16.6
        vale.arrive(g, vale.point(49.5, -65.4))
        g.expire = 0
        rec.walk(g, 'Ligue o som. A turma de Pewter abriu o Monte Lua.', (54, -65.4))
        rec.run(g, 'Ligue o som. A turma de Pewter abriu o Monte Lua.', .8)
        g.keydown(p.K_RETURN)
        rec.walk(g, 'Galeria da mina: os braseiros marcam a trilha segura.', (75, -40), (77, -41.3))
        visit(rec, g, 'ivo', (77.4, -41.2), 'Ivo e Dália também duelam por convite.', 'Ivo, o espeleólogo, guarda um Onix.')
        fight(rec, g, 'Todo duelo agora tem a música dos treinadores.')
        prize(rec, g, 'Depois da luta, a música do Monte Lua volta.')
        rec.walk(g, 'Siga os braseiros até o lago.', (88.5, -41.6), (90, -47.5), (87.6, -50.5), (86.7, -53))
        vale.arrive(g, vale.point(77, -52.2))
        g.region_until = 0
        rec.walk(g, 'Lago subterrâneo: um desvio leva ao baú.', (74, -52.4), (73.6, -53.7))
        rec.run(g, 'Lago subterrâneo: um desvio leva ao baú.', .8)
        g.keydown(p.K_RETURN)
        rec.run(g, 'Lago subterrâneo: um desvio leva ao baú.', 2.4)
        visit(rec, g, 'dalia', (87.2, -54.6), 'Dália estuda quem vive no lago.', 'Outra dupla: Paras e Sandshrew.')
        fight(rec, g, 'Golpes em área acertam os dois.')
        prize(rec, g, 'Dália dá a dica: à noite, vá devagar.')
        g.hour = 21
        rec.walk(g, 'O último salão tem uma abertura no teto.', (86.2, -57), (85, -61), (82.3, -64), (82.6, -65.8))
        rec.run(g, 'À noite, as Clefairy dançam em roda sob o luar.', 6)
        rec.walk(g, 'Quem chega andando pode ver de perto.', (81.6, -67.4))
        rec.run(g, 'Quem chega andando pode ver de perto.', 3.4)
        rec.walk(g, 'A Pedra da Lua faz evoluir Clefairy e Jigglypuff.', (80.4, -68.3))
        g.expire = 0
        rec.run(g, 'A Pedra da Lua faz evoluir Clefairy e Jigglypuff.', .5)
        g.keydown(p.K_RETURN)
        rec.run(g, 'A Pedra da Lua faz evoluir Clefairy e Jigglypuff.', 3)
        rec.walk(g, 'Correr assusta: elas somem e voltam mais tarde.', (82.6, -65.8), sprint=True)
        rec.run(g, 'Correr assusta: elas somem e voltam mais tarde.', 2.4)
        atlas.show(g)
        rec.run(g, 'O mapa (M) mostra quem vive no Monte Lua.', 3.4)


if __name__ == '__main__':
    main()
