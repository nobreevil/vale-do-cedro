"""Poses de luta desenhadas: escala, base, cor e ponto de saída iguais aos do desenho parado."""
import _bootstrap  # noqa: F401
from vale.actors.actors import RIGS
from vale.engine import body, shiny
from vale.engine.motion import Motion
from vale.engine.spritesheet import load_actions
from vale.engine.stage import at, sharp
from vale.game import V, ensure_display, p
from vale.gameplay.combat import MOVES_BY_ID as M

ensure_display()
DRAWN = ('pikachu', 'charmander', 'squirtle', 'bulbasaur')
assert all(RIGS[n].draw.acts for n in DRAWN) and not RIGS['pidgey'].draw.acts
hit, shot = M['tackle'], M['water_gun']

for name in DRAWN:
    frames = load_actions(name)
    for facing, view in ((0, 'east'), (2, 'south'), (4, 'west'), (6, 'north')):
        a = Motion(RIGS[name], facing, seed=4)
        rest = a.pose(0)[0]
        base = rest.get_bounding_rect(min_alpha=80)
        stages = {
            'ready': body.of(hit, True, hit.release * .3, 150, warn=.5),
            'hit': body.of(hit, True, hit.impact + .02, 150),
            'cast': body.of(shot, False, shot.release + .05, 150),
            'hurt': body.struck(.08),
        }
        assert len({id(body.pose(a, 0, st)[0]) for st in stages.values()}) == 4
        for act, st in stages.items():
            assert st.act == ('ready', 'hit', 'cast', 'hurt').index(act) + 1, (name, act)
            im, ports = body.pose(a, 0, st)
            box = im.get_bounding_rect(min_alpha=80)
            assert box.x > 0 and box.right < im.get_width() and box.top > 0, (name, view, act, box)
            assert abs(box.bottom - base.bottom) <= 3, (name, view, act, box, base)
            # Nem gigante nem encolhido ao trocar de pose.
            drawn = p.mask.from_surface(frames[view][act], 125).count()
            assert .72 < drawn / p.mask.from_surface(rest, 125).count() < 1.4, (name, view, act)
            assert sharp(im)
            big = at(im, 2)
            assert big.get_size() == (im.get_width() * 2, im.get_height() * 2)
            # Nenhum resto do fundo rosa ou azul do pacote.
            for x in range(0, im.get_width(), 2):
                for y in range(0, im.get_height(), 2):
                    r, g, b, al = im.get_at((x, y))
                    if al > 200:
                        assert not (r > 190 and b > 190 and g < 90) and not (b > 200 and r < 60 and g < 60), (name, view, act, x, y)
            assert shiny.recolor_shiny(im, name).get_size() == im.get_size()
        # O poder sai do lado para onde ele olha.
        port = body.pose(a, 0, stages['cast'])[1][0]
        assert port.y < -10 and port.x * V(1, 0).rotate(facing * 45).x >= 0, (name, view, port)

# Quem não tem o desenho continua com a pose por código.
a = Motion(RIGS['pidgey'], 0, seed=4)
assert body.pose(a, 0, body.of(hit, True, hit.impact + .02, 150))[0] is not a.pose(0)[0]
print('Poses de luta desenhadas OK:', len(DRAWN), 'Pokémon')
