"""Prévia das skins: a tela Aparência e cada personagem andando, montando, voando, surfando e se teleportando."""
from math import tau
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
from gravador import FPS, Recorder
from treinadores_demo import team
from vale.actors import looks
from vale.game import V, p
from vale.gameplay.field import BANKS
from vale.paths import PREVIEWS_DIR
from vale.ui import hub, wardrobe
from vale.world import vale

ZERO = (0,) * 8


def aim(rec, g, caption, rect, hold=.22):
    """Leva o cursor até o alvo e clica."""
    start, end = V(g.cursor), V(rect.center)
    for n in range(7):
        g.cursor = start.lerp(end, (n + 1) / 7)
        rec.run(g, caption, 1 / FPS)
    g.click(end, 1)
    rec.run(g, caption, hold)


def partner(rec, form):
    """Jogo com este parceiro em campo, num arquivo temporário."""
    pr = team(rec.tmp / f'{form}.json', 'charmander', 45, form)
    pr.key = next(u for u, q in pr.instances.items() if u != pr.starter)
    pr.refresh()
    g = rec.game(pr)
    assert g.progress.form == form, g.progress.form
    pr.lesson = None
    return g


def ride(rec, form, key, verb, who, at, way):
    """Sobe na montaria e troca de skin em movimento."""
    g = partner(rec, form)
    vale.arrive(g, at)
    g.region_until = g.expire = 0
    for n, i in enumerate(who):
        g.wear((i, 2) + ZERO)
        text = f'{verb}: {looks.SKINS[i].name}'
        if not n:
            g.field.begin(key)
            assert g.field.casting == key, g.note
            while g.field.casting:
                rec.run(g, text, 1 / FPS)
        for d, seconds in way:
            rec.run(g, text, seconds, V(d))
        g.region_until = g.expire = 0


def lineup(rec, g, caption, seconds, walking, colors=None):
    """As treze skins novas juntas na praça, girando: serve para comparar altura, passada e repouso."""
    from vale.engine import render
    from vale.engine.motion import Motion
    cast = [Motion(looks.rig(colors[i] if colors else (i + 10, 2) + ZERO), 2, seed=i + 3) for i in range(13)]
    vale.arrive(g, vale.point(15.5, 17.4))
    g.region_until = g.expire = 0
    g.hidden = True
    for n in range(round(seconds * FPS)):
        g.step(1 / FPS, V())
        g.draw()
        for i, m in enumerate(cast):
            m.facing = (2 + int(n / FPS / .62)) % 8 if walking or colors else 2
            m.walking = walking
            m.phase = (m.phase + tau * 160 / FPS / m.rig.stride) % tau if walking else 0
            m.react(1 / FPS)
            at = V(94 + 152 * (i % 7) + 76 * (i // 7), 265 + 200 * (i // 7))
            im = p.transform.scale_by(m.pose(g.t)[0], 2)
            glow = p.Surface((96, 26), p.SRCALPHA)
            p.draw.ellipse(glow, (20, 18, 10, 90), glow.get_rect())
            g.ui.blit(glow, glow.get_rect(center=at))
            g.ui.blit(im, (at.x - im.get_width() / 2, at.y - 2 * m.rig.anchor))
        still, g.draw = g.draw, lambda: None     # o quadro já está pronto
        rec.shot(g, caption)
        g.draw = still
    g.hidden = False


def main():
    with Recorder(PREVIEWS_DIR / 'skins.mp4', (1100, 720)) as rec:
        g = rec.game(team(rec.tmp / 'a.json', 'squirtle', 16, 'pikachu'))
        g.progress.lesson = None
        g.keydown(p.K_ESCAPE)
        rec.run(g, 'Menu de pausa: nova opção Aparência', .9)
        aim(rec, g, 'Menu de pausa: nova opção Aparência', hub.row([q[0] for q in hub.items(g)].index('look')))
        w = g.wardrobe
        for i in range(10, 23):
            aim(rec, g, 'As 13 skins novas: agora são 22, mais o Kaio', wardrobe.skin_rect(i), .5)
        text = 'Chapéu, cabelo, olhos, pele, roupas e sapatos: cor por cor'
        aim(rec, g, text, wardrobe.skin_rect(10))
        w.turn(0)
        w.face = 2
        for i, j in enumerate((7, 9, 4, 5, 9, 16, 3, 2)):
            aim(rec, g, text, wardrobe.swatch(i + 1, j), .3)
        rec.run(g, text, .8)
        for j in (0, 4, 2):
            aim(rec, g, 'Cinco tamanhos', wardrobe.size_rect(j), .8)
        w.spin = True
        for i in (1, 2, 3, 4, 5):
            aim(rec, g, 'Prévia de cada animação antes de escolher', wardrobe.move_rect(i), 1.7)
        aim(rec, g, 'Usar', wardrobe.WEAR, .4)
        lineup(rec, g, 'Parados: respiram e piscam', 3.4, False)
        lineup(rec, g, 'Andando, nas oito direções', 5.2, True)
        from random import Random
        dice = Random(12)
        wild = [(i + 10, i % 5) + tuple(dice.randint(0, len(looks.palette(k))) for k in range(1, 9)) for i in range(13)]
        lineup(rec, g, 'As novas com cores e tamanhos sorteados', 4.2, True, wild)

        text = 'No mapa: {}'
        for i, a, b in ((10, (13, 16.4), (17, 16.4)), (13, (17, 16.4), (14, 16.8)), (15, (14, 16.8), (17.4, 16.3)), (19, (17.4, 16.3), (14, 16.5))):
            g.wear((i, 2) + ZERO)
            vale.arrive(g, vale.point(*a))
            g.region_until = g.expire = 0
            rec.walk(g, text.format(looks.SKINS[i].name + ''), b, sprint=i == 13)
        # Montarias com os parceiros que o jogo já tem.
        square = [((1, 0), .7), ((0, 1), .5), ((-1, 0), .7), ((0, -1), .5)]
        ride(rec, 'rapidash', 'Ride', 'Montando', (11, 16, 21), vale.point(13, 16), square)
        ride(rec, 'charizard', 'Fly', 'Voando', (17, 12, 18), vale.point(14, 16), square)
        bank, _ = min(BANKS, key=lambda q: q[0].distance_to(vale.point(33, 22)))
        ride(rec, 'lapras', 'Surf', 'Surfando', (10, 14, 20), bank, [((-1, 0), .55), ((0, 1), .55), ((1, 0), .55), ((0, -1), .55)])
        g = partner(rec, 'alakazam')
        for i, at in ((15, (17.5, 17)), (22, (12, 17))):
            g.wear((i, 2) + ZERO)
            vale.arrive(g, vale.point(*at))
            g.region_until = g.expire = 0
            g.field.ready.clear()
            text = 'Teleporte: ' + looks.SKINS[i].name
            rec.run(g, text, .5)
            g.field.begin('Teleport')
            assert g.field.casting, g.note
            rec.run(g, text, 2.3)


if __name__ == '__main__':
    main()
