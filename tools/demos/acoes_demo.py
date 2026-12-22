"""Prévia das poses de ação das skins: surfar, montar, voar e teleporte."""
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


def surf(rec, form, who, way):
    """O parceiro cria a prancha, o treinador surfa sozinho e o parceiro volta na margem."""
    g = partner(rec, form)
    bank, _ = min(BANKS, key=lambda q: q[0].distance_to(vale.point(33, 22)))
    for i in who:
        g.wear((i, 2) + ZERO)
        name = looks.SKINS[i].name
        vale.arrive(g, bank)
        g.region_until = g.expire = 0
        g.field.ready.clear()
        rec.run(g, f'Surf: {name}', .3)
        g.field.begin('Surf')
        assert g.field.casting == 'Surf', g.note
        while g.field.casting:
            rec.run(g, 'O poder do Pokémon vira a prancha', 1 / FPS)
        for d, seconds in way:
            rec.run(g, f'Surf: {name}', seconds, V(d))
        g.field.dismount()
        assert g.field.casting == 'Surf', g.note
        while g.field.casting:
            rec.run(g, 'Na margem, o Pokémon volta', 1 / FPS)
        rec.run(g, 'Na margem, o Pokémon volta', .4)


def main():
    square = [((1, 0), .8), ((0, 1), .7), ((-1, 0), .8), ((0, -1), .7)]
    lake = [((-1, 0), .7), ((0, 1), .7), ((1, 0), .5), ((0, -1), .7)]
    with Recorder(PREVIEWS_DIR / 'acoes.mp4') as rec:
        surf(rec, 'vaporeon', (1, 5), lake)
        surf(rec, 'lapras', (9, 0), lake)
        ride(rec, 'rapidash', 'Ride', 'Montando', (3, 6), vale.point(13, 16), square)
        ride(rec, 'arcanine', 'Ride', 'Montando', (4, 8), vale.point(13, 16), square)
        ride(rec, 'charizard', 'Fly', 'Voando', (7, 2, 9), vale.point(14, 16), square)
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
            rec.run(g, text, 1.7)
        g = rec.game(team(rec.tmp / 'a.json', 'squirtle', 16, 'pikachu'))
        g.progress.lesson = None
        g.keydown(p.K_ESCAPE)
        text = 'De perto, na tela Aparência'
        rec.run(g, text, .3)
        aim(rec, g, text, hub.row([q[0] for q in hub.items(g)].index('look')))
        g.wardrobe.turn(0)
        for skin in (1, 5, 3, 9):
            aim(rec, g, text, wardrobe.skin_rect(skin), .1)
            for i in (2, 3, 4, 5):
                g.wardrobe.face = (2, 0, 4, 2)[i - 2] if skin % 2 else (0, 4, 2, 0)[i - 2]
                aim(rec, g, text, wardrobe.move_rect(i), 1.7 if i == 5 else .8)


if __name__ == '__main__':
    main()
