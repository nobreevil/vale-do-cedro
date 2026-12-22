"""Prévia da investida: antes e agora, câmera lenta, espécies diferentes e uma luta contínua.

Uso: python tools/demos/investida_demo.py [pasta com os quadros de antes]
`--antes PASTA` roda na versão antiga do código e só guarda os quadros da comparação.
"""
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
from gravador import FPS, Recorder
from visual_demo import play, scene
from vale.game import V, get_stage, p
from vale.gameplay.skills import CONTACT, KEYS
from vale.paths import PREVIEWS_DIR
from vale.ui import design

SLOW = 5
LENGTH = 165


def strike(tmp, rec, who, level=17, seed=3, foe=None):
    """Luta em que o parceiro só usa golpes corpo a corpo."""
    g = scene(rec, tmp, who, level, level + 4, 1, seed)
    if foe:
        from vale.actors.actors import RIGS
        from vale.engine.motion import Motion
        g.spawns.selected.species = foe
        g.wild = g.spawns.selected.actor = Motion(RIGS[foe], 4, seed=2)
    g.auto_attack = False
    g.next = g.foe_jab = 99
    g.pos = g.pet + V(-60, 60)
    return g


def ram(g, i, at=12, every=135):
    if i % every == at:
        k = next(k for k, s in enumerate(g.book) if s.move in CONTACT and s.level <= g.progress.level)
        g.keydown(KEYS[k])


def near(g):
    """Recorte ampliado em volta da luta, em 825 × 990."""
    q = V(g.spot((g.pet + g.foe) / 2)) * 1.5 - V(0, 50)
    view = p.Rect(0, 0, 440, 528)
    view.center = q
    full = get_stage().frame
    return p.transform.smoothscale(full.subsurface(view.clamp(full.get_rect())), (825, 990))


def shots(tmp, rec):
    g = strike(tmp, rec, 'squirtle', 14)
    for sp in g.spawns.spawns:
        sp.shiny = False
    for i in range(LENGTH):
        ram(g, i, every=999)
        g.step(1 / FPS / SLOW, V())
        g.draw()
        yield g, near(g)


def old(folder):
    with tempfile.TemporaryDirectory() as tmp:
        for i, (_, im) in enumerate(shots(tmp, Recorder(Path(tmp) / 'x.mp4'))):
            p.image.save(im, str(Path(folder) / f'{i:03d}.jpg'))


def main(folder=None):
    with tempfile.TemporaryDirectory() as tmp, Recorder(PREVIEWS_DIR / 'investida.mp4') as rec:
        before = sorted(Path(folder).glob('*.jpg')) if folder else []
        for _ in range(1 if before else 0):
            for i, (g, now) in enumerate(shots(tmp, rec)):
                rec.frame.fill('#141518')
                rec.frame.blit(p.image.load(before[i]), (0, 90))
                rec.frame.blit(now, (825, 90))
                rec.frame.fill((255, 255, 255), (823, 90, 4, 990))
                design.label(rec.frame, 412, 43, 'Antes', 36, design.PAPER, title=True)
                design.label(rec.frame, 1237, 43, 'Agora, em câmera lenta', 36, design.GOLD, title=True)
                rec.push(g)
        g = scene(rec, tmp, 'squirtle', 15, 18, 1, 3)
        play(rec, g, 'Na luta: agacha, corre, bate e volta em um salto', 18)
        for who, foe, text in (('charmander', 'rattata', 'Charmander'), ('bulbasaur', 'geodude', 'Bulbasaur'), ('pikachu', 'zubat', 'Pikachu')):
            g = strike(tmp, rec, who, 15, 5, foe)
            g.next = g.t + 1.6
            for i in range(6 * FPS):
                ram(g, i)
                rec.run(g, f'{text} contra {foe.capitalize()}: cada corpo se mexe do seu jeito', 1 / FPS)
        g = scene(rec, tmp, 'squirtle', 26, 26, 3, 8)
        play(rec, g, 'Contra um grupo, todos atacam assim', 14)


if __name__ == '__main__':
    if '--antes' in sys.argv:
        old(sys.argv[sys.argv.index('--antes') + 1])
    else:
        main(*sys.argv[1:2])
