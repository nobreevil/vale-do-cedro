"""Prévia da tela mais limpa e das ruas: passo dos moradores, encontros com espaço, falas livres dos painéis, registro e barra.

Uso: ruas_demo.py [res_antigo.py]   com o arquivo antigo, mostra o passo antes e depois.
"""
from functools import partial
from importlib.util import module_from_spec, spec_from_file_location
from math import tau
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
import pygame as p
from gravador import FPS, Recorder
from treinadores_demo import team
from vale.actors import residents
from vale.actors.actors import RIGS
from vale.engine.behavior import Expression
from vale.engine.stage import at
from vale.game import V
from vale.paths import PREVIEWS_DIR
from vale.ui import design
from vale.world import vale

PEOPLE = ('miner', 'leader', 'gardener')


def close(rec, g, old):
    """O mesmo passo ampliado, em câmera lenta."""
    rows = ([('Antes', old)] if old else []) + [('Agora', residents)]
    for n in range(FPS * 6):
        rec.frame.fill('#6f9150')
        view = ('down', 'up')[n // (FPS * 3)]
        for j, (label, mod) in enumerate(rows):
            y = 60 + j * 510
            for i, key in enumerate(PEOPLE):
                rig = RIGS[key].draw if mod is residents else partial(mod.resident, key)
                im = p.transform.scale_by(at(rig(0, n / FPS * tau * .7, True, view, Expression())[0], 2), 2.4)
                rec.frame.blit(im, im.get_rect(midtop=(560 + 420 * i, y)))
            design.label(rec.frame, 170, y + 260, label, 44, design.PAPER, title=True)
        design.label(rec.frame, 825, 36, 'O passo dos moradores, em câmera lenta', 34, design.PAPER, title=True)
        rec.push(g)


def meeting(rec, g, city, caption, seconds, off=(-60, 150)):
    """Chega perto do encontro e fica vendo a conversa."""
    a, b = vale.life.PAIRS[city]
    vale.arrive(g, (vale.point(*vale.ROUNDS[a][0]) + vale.point(*vale.ROUNDS[b][0])) / 2 + V(off))
    g.region_until = g.expire = 0
    for _ in range(FPS * 20):
        g.step(1 / FPS, V())
        g.expire = 0
        if any(g.rounds[k][0] == 1 and g.residents[k][0].walking for k in (a, b)):
            break
    g.draw()
    rec.run(g, caption, seconds)


def main():
    old = None
    if len(sys.argv) > 1:
        spec = spec_from_file_location('vale.actors.residents_antigo', sys.argv[1])
        old = module_from_spec(spec)
        spec.loader.exec_module(old)
    with Recorder(PREVIEWS_DIR / 'ruas-e-tela-limpa.mp4') as rec:
        g = rec.game(team(rec.tmp / 'save.json', 'squirtle', 18, 'pikachu'))
        g.cursor = V(560, 330)
        close(rec, g, old)
        meeting(rec, g, 'Cerulean', 'Cerulean: cada um no seu lugar, e a fala fora dos painéis', 9)
        meeting(rec, g, 'Vermilion', 'Vermilion', 7)
        meeting(rec, g, 'Pewter', 'Pewter', 7)
        # Caça: o registro abre com a novidade e depois encolhe. A barra tem só os golpes do parceiro.
        vale.arrive(g, vale.point(43.6, 19.4))
        g.draw()
        for _ in range(FPS):
            g.step(1 / FPS, V())
        g.region_until = g.expire = g.journal.stay = 0
        rec.run(g, 'Sem novidade, o Registro é só uma etiqueta', 1.5)
        foe = next((e for e in g.spawns.targets(g) if e['dist'] > 130), None)
        if foe:
            g.spawns.lock(g, foe)
            for k in range(6):
                g.cast((k + 1) % 5)
                rec.run(g, 'Na luta, o Registro abre com o que aconteceu', 1.6)
                if not any(e['selected'] for e in g.spawns.targets(g)):
                    break
        rec.run(g, 'e encolhe sozinho depois', 11)
        g.active = False
        from vale.gameplay import party
        party.choose(g, party.roster(g)[1])
        rec.run(g, 'A barra mostra só os golpes de quem está em campo', 4)


if __name__ == '__main__':
    main()
