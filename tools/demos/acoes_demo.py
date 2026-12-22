"""Prévia das poses de ação das skins: montar, voar, surfar, teleporte e altura."""
from math import tau
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
from gravador import FPS, Recorder
from skins_demo import ZERO, aim, partner, ride
from treinadores_demo import team
from vale.actors import looks
from vale.game import V, p
from vale.gameplay.field import BANKS
from vale.paths import PREVIEWS_DIR
from vale.ui import hub, wardrobe
from vale.world import vale


def sizes(rec, g, caption, seconds, skin):
    """Os cinco tamanhos andando juntos no mapa, na escala real do jogo."""
    from vale.engine.motion import Motion
    cast = [Motion(looks.rig((skin, i) + ZERO), 2, seed=i + 3) for i in range(5)]
    for m in cast:
        m.walking = True
    for n in range(round(seconds * FPS)):
        g.step(1 / FPS, V())
        g.draw()
        for i, m in enumerate(cast):
            m.facing = 2 if n < seconds * FPS / 2 else 0
            m.phase = (m.phase + tau * 160 / FPS / m.rig.stride) % tau
            im = m.pose(g.t)[0]
            q = g.pos - g.cam + V(-150 + 75 * i, 70)
            glow = p.Surface((44, 12), p.SRCALPHA)
            p.draw.ellipse(glow, (20, 18, 10, 90), glow.get_rect())
            g.ui.blit(glow, glow.get_rect(center=q))
            g.ui.blit(im, (q.x - im.get_width() / 2, q.y - m.rig.anchor))
        still, g.draw = g.draw, lambda: None
        rec.shot(g, caption)
        g.draw = still


def main():
    square = [((1, 0), .8), ((0, 1), .7), ((-1, 0), .8), ((0, -1), .7)]
    lake = [((-1, 0), .6), ((0, 1), .7), ((1, 0), .6), ((0, -1), .7)]
    with Recorder(PREVIEWS_DIR / 'acoes.mp4') as rec:
        g = rec.game(team(rec.tmp / 'a.json', 'squirtle', 16, 'pikachu'))
        g.progress.lesson = None
        g.keydown(p.K_ESCAPE)
        rec.run(g, 'Aparência: cada ação com a sua postura', .4)
        aim(rec, g, 'Aparência: cada ação com a sua postura', hub.row([q[0] for q in hub.items(g)].index('look')))
        g.wardrobe.turn(0)
        g.wardrobe.face = 0
        for skin in (1, 6, 9):
            aim(rec, g, 'Aparência: cada ação com a sua postura', wardrobe.skin_rect(skin), .2)
            for i in (2, 3, 4, 5):
                aim(rec, g, 'Aparência: cada ação com a sua postura', wardrobe.move_rect(i), 1.6 if i == 5 else .8)
        aim(rec, g, 'Cinco alturas', wardrobe.move_rect(0), .2)
        for j in (0, 4, 2):
            aim(rec, g, 'Cinco alturas', wardrobe.size_rect(j), .6)
        aim(rec, g, 'Usar', wardrobe.WEAR, .3)
        vale.arrive(g, vale.point(15.5, 17.4))
        g.region_until = g.expire = 0
        sizes(rec, g, 'De muito baixo a muito alto, na escala do mapa', 4, 3)
        ride(rec, 'rapidash', 'Ride', 'Montando', (5, 6, 8), vale.point(13, 16), square)
        ride(rec, 'arcanine', 'Ride', 'Montando', (1, 4), vale.point(13, 16), square)
        ride(rec, 'charizard', 'Fly', 'Voando', (7, 2, 9), vale.point(14, 16), square)
        bank, _ = min(BANKS, key=lambda q: q[0].distance_to(vale.point(33, 22)))
        ride(rec, 'lapras', 'Surf', 'Surfando', (5, 0), bank, lake)
        ride(rec, 'blastoise', 'Surf', 'Surfando', (3, 9), bank, lake)
        ride(rec, 'vaporeon', 'Surf', 'Surfando na prancha', (1, 6), bank, lake)
        g = partner(rec, 'alakazam')
        for i, at in ((4, (17.5, 17)), (7, (12, 17)), (0, (17.5, 17))):
            g.wear((i, 2) + ZERO)
            vale.arrive(g, vale.point(*at))
            g.region_until = g.expire = 0
            g.field.ready.clear()
            text = 'Teleporte: ' + looks.SKINS[i].name
            rec.run(g, text, .4)
            g.field.begin('Teleport')
            assert g.field.casting, g.note
            rec.run(g, text, 2.2)


if __name__ == '__main__':
    main()
