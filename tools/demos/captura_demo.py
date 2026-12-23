"""Prévia da captura: suspense nos balanços, fuga, espécie nova, raro no meio da luta e Shiny.

Os resultados são forçados só aqui, com progressos temporários. Uso: python tools/demos/captura_demo.py
"""
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
from gravador import Recorder
from vale.game import V, p, walkable
from vale.gameplay import bodies, mob
from vale.paths import PREVIEWS_DIR
from shiny_demo import clearing, put
from visual_demo import FPS, moves, scene


def field(rec, tmp, starter, level, seed, *foes):
    """Clareira só com os selvagens pedidos: (espécie, nível, Shiny)."""
    g = scene(rec, tmp, starter, level, 9, 1, seed)
    g.spawns.spawns.clear()
    g.spawns.selected = None
    g.active = g.target_locked = False
    g.pos = clearing(g)
    g.pet = g.pos + V(70, 6)
    g._cam_pos = g._cam_target()
    out = []
    for i, (species, lv, shiny) in enumerate(foes):
        at = next(q for r in (150, 180, 120) for a in (0, 20, -20, 35) for q in [g.pet + V(r + 25 * i, 45 * (i % 3 - 1) if i else 10).rotate(a)] if walkable(q))
        out.append(put(g, species, at, shiny, lv))
        out[-1].wait = 0
    g.spawns.focus(g, out[0])
    g.hp = out[0].hp = min(g.hp, 30)
    g.active = True
    g.progress.pack[0] = 20
    for sp in out[1:]:
        mob.enter(g, sp)
    return g, out


def down(rec, g, text, sp, most=16):
    """Luta até `sp` cair e devolve o corpo."""
    for i in range(round(most * FPS)):
        moves(g, i)
        g.life = max(g.life, .4 * g.progress.max_hp)
        rec.run(g, text, 1 / FPS)
        found = [b for b in g.bodies if b.species == sp.species and b.level == sp.level]
        if found:
            return found[0]
    raise RuntimeError(text)


def throw(rec, g, text, body, won, busy=False, after=1.6):
    rec.run(g, text, .8)
    g.roll.random, dice = (lambda: 0.) if won else (lambda: .9999), g.roll.random
    assert bodies.toss(g, body), g.note
    g.roll.random = dice
    cast, i = body.throw, 0
    while g.t < cast.born + cast.result + after:
        if busy and g.active:
            moves(g, i)
            g.life = max(g.life, .4 * g.progress.max_hp)
        rec.run(g, text, 1 / FPS)
        i += 1


def main():
    with tempfile.TemporaryDirectory() as tmp, Recorder(PREVIEWS_DIR / 'captura.mp4') as rec:
        g, (sp,) = field(rec, tmp, 'squirtle', 18, 7, ('pidgey', 12, False))
        body = down(rec, g, 'Comum: a captura continua rápida', sp)
        throw(rec, g, 'Três luzes contam os balanços da Pokébola', body, True, after=3.2)

        g, (sp,) = field(rec, tmp, 'squirtle', 26, 9, ('snorlax', 20, False))
        body = down(rec, g, 'Raro: cada balanço demora mais, e o coração bate', sp)
        throw(rec, g, 'Raro: ele ainda pode escapar', body, False, after=1.4)

        g, pack = field(rec, tmp, 'charmander', 26, 11, ('scyther', 20, False), ('pidgeotto', 20, False), ('pidgeotto', 21, False))
        body = down(rec, g, 'E a luta não para', pack[0])
        throw(rec, g, 'Raro no meio da luta: suspense e festa sem parar nada', body, True, True, 4)

        g, (sp,) = field(rec, tmp, 'charmander', 28, 13, ('ponyta', 20, True))
        body = down(rec, g, 'Shiny: o maior suspense de todos', sp)
        throw(rec, g, 'Shiny: o maior suspense de todos', body, True, after=2.2)
        while not g.trophy:
            rec.run(g, 'Depois da luta, uma cena só dele', 1 / FPS)
        rec.run(g, 'Depois da luta, uma cena só dele', 7)
        g.keydown(p.K_RETURN)
        rec.run(g, 'De volta ao campo', 1.6)


if __name__ == '__main__':
    main()
