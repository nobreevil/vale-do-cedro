"""Palco em alta definição: câmera, clique, versões nítidas e imagem leve."""
import _bootstrap
import pygame as p
from test_mob import group
from vale.actors.actors import RIGS
from vale.engine import stage as st
from vale.engine.motion import Motion
from vale.game import V, W, H, get_stage
from vale.world import vale

stage = get_stage()
assert stage.frame.get_size() == st.FRAME == (1650, 990) and stage.still().get_size() == (W, H)

# Kaio, parceiro e alvo ficam na tela, e o clique acerta o Pokémon sob o cursor, no centro e nas bordas.
g, pack = group('squirtle', 24, 4, 24)
assert g.near and g.view == st.WORLD and abs(g.zoom - 4 / 3) < 1e-6
for _ in range(45):
    g.step(1 / 30, V())
    g.draw()
screen = p.Rect(0, 0, *g.view)
for who in (g.pos, g.pet, g.foe):
    assert screen.collidepoint(who - g.cam), who - g.cam
for sp in g.spawns.spawns:
    at = g.spot(sp.pos - V(0, 14))
    if sp.hp and p.Rect(0, 0, W, H).collidepoint(at):
        assert (g.cam + V(at) / g.zoom).distance_to(sp.pos - V(0, 14)) < 1
g.cursor = V(g.spot(g.foe - V(0, g.wild.rig.tag * .5)))
from vale.ui.interface import hover_actor
assert hover_actor(g, g.foe - g.cam, g.wild)
for corner in ((-23, 19), (62, 31), (26, -70)):
    cam = vale.camera(vale.point(*corner), *g.view)
    low, high = (cam - vale.ORIGIN) / 64, (cam + V(g.view) - vale.ORIGIN) / 64
    assert -32 <= low.x and high.x <= 64.01 and -80 <= low.y and high.y <= 48.01, corner

# A versão nítida tem a mesma silhueta e os mesmos pontos de emissão.
for name in ('bulbasaur', 'charmander', 'pidgey', 'onix', 'snorlax', 'pikachu', 'trainer', 'attendant'):
    m = Motion(RIGS[name])
    im, ports = m.pose(1.)
    big = st.at(im, 2)
    assert big.get_size() == (im.get_width() * 2, im.get_height() * 2), name
    a, b = im.get_bounding_rect(120), big.get_bounding_rect(120)
    assert all(abs(u - v / 2) <= 2 for u, v in zip((*a.topleft, *a.bottomright), (*b.topleft, *b.bottomright))), (name, a, b)
    assert m.pose(1.)[1] == ports

# O mesmo instante desenha sempre a mesma imagem.
g.paused = True
g.draw()
one = p.image.tobytes(stage.frame, 'RGB')
g.draw()
assert one == p.image.tobytes(stage.frame, 'RGB')
g.paused = False

# Um computador lento passa sozinho para a imagem leve; a escolha do jogador é respeitada.
stage.late, stage.kept = 0., False
assert not any(stage.watch(8, .05) for _ in range(400)) and stage.frame.get_size() == st.FRAME
assert not any(stage.watch(ms, .05) for ms in (30, 8, 8, 8) * 100)
assert sum(stage.watch(34, .05) for _ in range(400)) == 1 and stage.frame.get_size() == (W, H)
g.draw()
stage.sharpen(True)
assert not any(stage.watch(34, .05) for _ in range(400)) and stage.frame.get_size() == st.FRAME
print('Palco OK')

# No Centro do mapa antigo, a janela aberta aparece por cima da sala.
from vale.world import village
village.change(g, 'hall', 550, 380, 6)
g.paused, g.veil = False, 0
g.draw()
g.veil = 0
g.draw()
bare = p.image.tobytes(stage.still(), 'RGB')
g.menu, g.tab, g.row, g.page = 'depot', 0, 0, 0
g.draw()
full = p.image.tobytes(stage.still(), 'RGB')
assert sum(a != b for a, b in zip(bare[::97], full[::97])) > .3 * len(bare[::97])
print('Janelas do Centro OK')
