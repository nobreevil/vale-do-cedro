"""Prévia dos Shiny: aviso, luta, fuga da Pokébola, captura, ficha e cores de cada espécie.

O sorteio é forçado só aqui, com um progresso temporário.
Uso: python tools/demos/shiny_demo.py
"""
from pathlib import Path
from random import Random
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
from gravador import Recorder
from vale.game import V, p
from vale.gameplay.spawns import WildSpawn
from vale.paths import PREVIEWS_DIR
from vale.ui import summary
from visual_demo import FPS, moves, scene

SHOW = (('charizard', 'gyarados', 'dragonite'), ('venusaur', 'blastoise', 'gengar'), ('magikarp', 'eevee', 'ponyta'), ('pikachu', 'snorlax', 'scyther'))


def put(g, species, at, shiny, level=20):
    sp = WildSpawn(dict(id=f'v_{species}_{shiny}', species=species, level_range=[level, level], route=[tuple(at), tuple(at + V(12, 0))], temper='arisco'), 60, Random(2))
    sp.spawn(Random(4), g.t, int(shiny))
    sp.wait = g.t + 99
    g.spawns.spawns.append(sp)
    return sp


def clearing(g):
    """O lugar perto da Rota 1 com menos árvores e prédios na frente da cena."""
    from vale.game import walkable
    from vale.world import vale

    def cover(c):
        g.pos = c
        g.pet = c + V(-900, 0)
        g._cam_pos = g._cam_target()
        g.draw()
        band = p.Rect(0, 0, 720, 210)
        band.midbottom = c - g.cam + V(0, 70)
        return sum(q[0].get_height() > 50 and p.Rect(q[1], q[0].get_size()).colliderect(band) for q in g.vale_props)
    spots = [q for x in range(20, 66, 3) for y in range(-34, 12, 3) if walkable(q := vale.point(x, y)) and all(walkable(q + V(d, 30)) for d in (-330, -200, 200, 330))]
    return V(min(spots, key=cover))


def main():
    with tempfile.TemporaryDirectory() as tmp, Recorder(PREVIEWS_DIR / 'shiny.mp4') as rec:
        g = scene(rec, tmp, 'charmander', 16, 14, 1, 5)
        g.target_locked = g.active = False
        g.spawns.release(g)
        for sp in list(g.spawns.spawns):
            if sp.pos.distance_to(g.pos) < 900:
                g.spawns.spawns.remove(sp)
        rec.run(g, 'Um Shiny agora é 1 em 1500, e só entre os selvagens que voltam ao mapa', 2.4)
        foe = put(g, 'pidgey', g.pos + V(330, 20), True, 15)
        text = 'Quando um entra na sua vista, o jogo avisa'
        rec.run(g, text, 3)
        g.progress.pack[5] = 30
        g.progress.select_ball('greatball')
        g.spawns.focus(g, foe)
        g.target_locked = g.active = True
        text = 'Vida 2,5 vezes maior e golpes 20% mais fortes'
        for i in range(70 * FPS):
            if g.hp <= .27 * foe.max_hp:
                break
            if g.life < .3 * g.progress.max_hp:
                g.keydown(p.K_z)
            moves(g, i)
            rec.run(g, text, 1 / FPS)
        g.auto_attack = False
        for k, text in ((False, 'A captura vale só 8% da chance normal, e ele se recupera ao escapar'), (True, 'Desta vez deu certo')):
            for _ in range(FPS * 4):
                if g.attempt is None and not g.flow and g.t - g.hit > 1.2:
                    break
                rec.run(g, text, 1 / FPS)
            g.throw('greatball', k)
            while g.attempt:
                rec.run(g, text, 1 / FPS)
            rec.run(g, text, 2.4 if k else 2)
        g.active = g.target_locked = False
        g.progress.key = next(u for u, q in g.progress.instances.items() if q.shiny)
        g.progress.refresh()
        from vale.actors.actors import RIGS
        from vale.engine.motion import Motion
        g.companion = Motion(RIGS[g.progress.form], 1, seed=23)
        g.life = g.progress.max_hp
        summary.show(g)
        rec.run(g, 'O seu Shiny também tem 20% a mais de vida e de atributos', 4)
        g.keydown(p.K_ESCAPE)
        g.hidden = True
        meadow = clearing(g)
        for row in SHOW:
            g.spawns.spawns.clear()
            g.pos, g.pet = meadow + V(0, 95), meadow + V(-900, 0)
            for i, name in enumerate(row):
                for shiny in (False, True):
                    sp = put(g, name, meadow + V((-255, 0, 255)[i] + (62 if shiny else -62), -20 if i == 1 else 40), shiny)
                    sp.heralded = True
            g._cam_pos = g._cam_target()
            for i in range(round(3.4 * FPS)):
                for sp in g.spawns.spawns:
                    sp.actor.look(V(-1, 0) if i > 1.7 * FPS else V(0, 1))
                rec.run(g, 'Cores refeitas nas 151 espécies. À esquerda o comum, à direita o Shiny', 1 / FPS)


if __name__ == '__main__':
    main()
