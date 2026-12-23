"""Prévia dos ataques desenhados: antes e agora em câmera lenta, e uma luta de cada inicial.

Uso: python tools/demos/ataques_demo.py
"""
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
from gravador import FPS, Recorder
from investida_demo import strike
from visual_demo import moves, scene
from vale.actors.actors import RIGS
from vale.engine.render import lunge
from vale.game import V, get_stage, p
from vale.gameplay.skills import CONTACT, KEYS
from vale.paths import PREVIEWS_DIR
from vale.ui import design

SLOW = 4
OPEN = 'r1_capim'          # campo da Rota 1
SHIFT = V(300, -330)       # longe da água e das copas
POWER = dict(charmander='Ember', squirtle='Water Gun', bulbasaur='Razor Leaf', pikachu='Thunderbolt')


def near(g):
    """Recorte bem de perto, seguindo o parceiro e um pouco do lado do alvo."""
    at = g.pet + lunge(g, g.t - g.hit)
    q = V(g.spot(at)) * 1.5 + V(35, -45)
    view = p.Rect(0, 0, 300, 360)
    view.center = q
    full = get_stage().frame
    return p.transform.smoothscale(full.subsurface(view.clamp(full.get_rect())), (825, 990))


def shots(tmp, rec, who, foe, drawn):
    """Golpe de corpo e depois o poder, de perto e em câmera lenta."""
    RIGS[who].draw.acts = drawn
    g = strike(tmp, rec, who, 15, 5, foe)
    g.pos = g.pet + V(-150, 90)
    for sp in g.spawns.spawns:
        sp.shiny = False
        sp.max_hp = sp.hp = 900
    ram = next(k for k, s in enumerate(g.book) if s.move in CONTACT and s.level <= 15)
    power = next(k for k, s in enumerate(g.book) if s.move.name == POWER[who])
    for i in range(285):
        if i in (14, 165):
            g.keydown(KEYS[ram if i == 14 else power])
        g.step(1 / FPS / SLOW, V())
        g.draw()
        yield g, near(g)
    RIGS[who].draw.acts = True


def main():
    with tempfile.TemporaryDirectory() as tmp, Recorder(PREVIEWS_DIR / 'ataques-iniciais.mp4') as rec:
        for who, foe in (('charmander', 'rattata'), ('squirtle', 'pidgey')):
            before = [p.image.tobytes(im, 'RGB') for _, im in shots(tmp, rec, who, foe, False)]
            for old, (g, now) in zip(before, shots(tmp, rec, who, foe, True)):
                rec.frame.fill('#141518')
                rec.frame.blit(p.image.frombytes(old, (825, 990), 'RGB'), (0, 90))
                rec.frame.blit(now, (825, 90))
                rec.frame.fill((255, 255, 255), (823, 90, 4, 990))
                design.label(rec.frame, 412, 43, 'Antes', 36, design.PAPER, title=True)
                design.label(rec.frame, 1237, 43, 'Agora, em câmera lenta', 36, design.GOLD, title=True)
                rec.push(g)
        for who in ('pikachu', 'charmander', 'squirtle', 'bulbasaur'):
            g = scene(rec, tmp, who, 15, 17, 2, 3, place=OPEN)
            for sp in g.spawns.spawns:
                if sp.engaged or sp is g.spawns.selected:
                    sp.pos += SHIFT
                    sp.home += SHIFT
                    sp.ai.home = sp.home.copy()
                    sp.ai.trail = [sp.home.copy()]
            g.pet += SHIFT
            g.pos = g.pet + V(-20, 80)
            g._cam_pos = g._cam_target()
            g.pos = g.pet + V(105, 45)
            eye = V(g.spot(g.pet)) * 1.5
            left = 9 * FPS
            for i in range(9 * FPS):
                left = left - 1 if g.active else min(left - 1, FPS)
                if left < 0:
                    break
                moves(g, i)
                g.step(1 / FPS, V())
                g.draw()
                eye += (V(g.spot((g.pet + g.foe) / 2)) * 1.5 - V(0, 40) - eye) * .08
                view = p.Rect(0, 0, 900, 540)
                view.center = eye
                full = get_stage().frame
                near_by = full.subsurface(view.clamp(p.Rect(0, 95, 1400, 775)))
                rec.frame.fill('#141518')
                rec.frame.blit(p.transform.smoothscale(near_by, (1650, 990)), (0, 90))
                design.label(rec.frame, 825, 43, f'{who.capitalize()} em luta, na velocidade do jogo', 36, design.PAPER, title=True)
                rec.push(g)


if __name__ == '__main__':
    main()
