"""Skins: todas as poses inteiras, cores por parte, tamanho, tela Aparência, salvamento e rede."""
import _bootstrap
import json
from math import tau
from pathlib import Path
import tempfile

import numpy as np

from vale.game import Game, Growth, V, ensure_display, get_ui, p
from vale.actors import looks as L
from vale.actors.actors import RIGS
from vale.engine.motion import Motion
from vale.net.protocol import PLAIN, SIZES, SKINS, TINTS, clean_look
from vale.net.world import World
from vale.settings import OLD, Settings
from vale.ui import hub, wardrobe
from vale.ui.wardrobe import MOVES, Wardrobe
from vale.world import vale

ensure_display()
assert len(L.SKINS) == SKINS and len(L.SIZES) == SIZES
assert TINTS == tuple(len(L.palette(k)) for k in range(1, 9)), 'o protocolo aceita exatamente as cores que existem'
assert L.rig(PLAIN) is RIGS['trainer'], 'Kaio original continua o mesmo desenho'
alpha = p.surfarray.array_alpha


def bare(i, **tint):
    look = [i, 2] + [0] * 8
    for name, pick in tint.items():
        look[int(name[1:]) + 1] = pick
    return tuple(look)


def pieces(im):
    """Tamanho dos pedaços soltos, do maior para o menor."""
    return sorted((m.count() for m in p.mask.from_surface(im, 60).connected_components()), reverse=True)


# ----- folhas: figura inteira, no chão e sem sobra de fundo
for i in range(1, SKINS):
    skin = L.SKINS[i]
    for view in 'snwe':
        for name in L.COLUMNS:
            im = L.cell(bare(i), view, name)
            a = alpha(im)
            box = im.get_bounding_rect(60)
            who = skin.id, view, name
            assert box.left > 0 and box.top > 0 and box.right < 128 and box.bottom < 128, (who, 'cortado')
            assert sum(pieces(im)[1:]) <= 40, (who, 'pedaço solto', pieces(im))
            if name in ('idle', 'a', 'a_mid', 'b', 'b_mid', 'blink', 'throw'):
                assert abs(box.bottom - 124) <= 3, (who, 'fora do chão', box.bottom)
            assert ((a > 0) & (a < 20)).mean() < .02, (who, 'sujeira')
    parts = L.raw(i)[1]
    for part, title in L.options(bare(i)):
        assert (parts == part).sum() > 150, (skin.id, title)

# ----- no mapa: oito direções, parado, andando, reagindo e lançando, em todos os tamanhos
for i in range(SKINS):
    for size in range(SIZES):
        rig = L.rig((i, size) + (0,) * 8)
        for face in range(8):
            m = Motion(rig, face, seed=2)
            frames = [m.pose(0), m.pose(0, order=1), m.pose(0, hurt=1)]
            m.walking = True
            steps = []
            for n in range(8):
                m.phase = n * tau / 8 + .01
                steps.append(m.pose(0))
            for im, _ in frames + steps:
                box = im.get_bounding_rect(60)
                assert box.left > 0 and box.top > 0 and box.right < im.get_width() and box.bottom < im.get_height(), (i, size, face)
                assert abs(box.bottom - rig.anchor) <= 7, (i, size, face, box.bottom, rig.anchor)
            shapes = {alpha(im).tobytes() for im, _ in steps}
            assert len(shapes) >= 3, (i, face, 'a passada precisa mexer')
            tops = [im.get_bounding_rect(60).top for im, _ in steps]
            assert max(tops) - min(tops) <= 5, (i, face, 'a cabeça pula', tops)
    tall = [L.rig((i, s) + (0,) * 8).tag for s in range(SIZES)]
    assert tall == sorted(tall) and 6 <= tall[-1] - tall[0] <= 12, tall

# ----- cores: cada parte muda a própria área e nada fora dela
for i in range(SKINS):
    if i:
        sheet, parts, _ = L.raw(i)
        plain = p.surfarray.array3d(sheet)
    else:
        sheet = RIGS['trainer'].draw(0, 0, False, 'front')[0]
        plain = p.surfarray.array3d(sheet)
        parts = L.kaio_parts(plain, alpha(sheet), 'pose')
    for part, title in L.options(bare(i)):
        picks = range(1, TINTS[part - 1] + 1) if i in (0, 1) else (1, TINTS[part - 1])
        for pick in picks:
            look = bare(i, **{f'k{part}': pick})
            assert clean_look(look) == look
            out = p.surfarray.array3d(L.painted(i, look[2:]) if i else L.dress(sheet, look))
            changed = (out != plain).any(-1)
            assert not changed[parts != part].any(), (i, title, 'pintou fora')
            assert changed[parts == part].mean() > .55, (i, title, pick, changed[parts == part].mean())
        # A luz e a sombra do desenho sobrevivem à tinta.
        a, b = L.light(plain[parts == part].astype(float)), L.light(out[parts == part].astype(float))
        if len(a) > 60 and a.std() > .04 and b.std() > .005:
            assert np.corrcoef(a, b)[0, 1] > .75, (i, title, np.corrcoef(a, b)[0, 1])
assert [n for _, n in L.options(bare(1))][0] == 'Boné' and L.EYE in dict(L.options(bare(2)))
assert L.CAP not in dict(L.options(bare(2))), 'quem não usa boné não mostra a opção'

# ----- montaria e teleporte: o ponto de apoio fica no corpo
for i in range(SKINS):
    for size in (0, 2, 4):
        look = (i, size) + (0,) * 8
        for mode in ('Ride', 'Fly', 'Surf'):
            for row in range(4):
                for col in range(3):
                    im, at = L.rider(look, mode, row, col)
                    box = im.get_bounding_rect(60)
                    assert box.top < at <= box.bottom + 4, (i, size, mode, row, col)
        for n in range(L.WARP):
            assert L.warp(look, n).get_size() == (120, 97)
        whole, gone = (int((alpha(L.warp(look, n)) > 60).sum()) for n in (0, L.WARP - 1))
        assert gone < whole * .1, 'o corpo se desfaz por inteiro'
        # Ninguém vira gigante: a altura muda pouco e a largura menos ainda.
        tall = [L.rig((i, n) + (0,) * 8).draw(0, 0, False, 'south' if i else 'front')[0].get_bounding_rect(90) for n in (2, size)]
        assert abs(tall[1].h - tall[0].h) <= 7 and abs(tall[1].w - tall[0].w) <= 5, (i, size, tall)
    a, b = L.rider(bare(i), 'Ride', 2, 0)[0], L.rider(bare(i), 'Ride', 3, 0)[0]
    assert alpha(a).tobytes() != alpha(b).tobytes(), 'olha para o lado em que vai'

# ----- cada ação tem a própria postura, com braços e pernas do seu jeito
for i in range(1, SKINS):
    for view in 'snwe':
        shapes = {name: alpha(L.cell(bare(i), view, name)) > 60 for name in ('idle', 'ride', 'fly', 'surf')}
        names = list(shapes)
        for n, a in enumerate(names):
            for b in names[n + 1:]:
                differ = (shapes[a] ^ shapes[b]).sum() / shapes[a].sum()
                assert differ > .2, (i, view, a, b, 'mesma postura', differ)
        assert (alpha(L.cell(bare(i), view, 'surf_b')) > 60).tobytes() != shapes['surf'].tobytes(), 'o surfista se equilibra'
    # No surf fica em pé: o corpo ocupa quase a altura de quem está parado.
    a, b = (L.cell(bare(i), 'e', name).get_bounding_rect(60).h for name in ('idle', 'surf'))
    assert b > a * .85, (i, a, b)

# ----- o que vem de fora
for bad in (None, 5, [], [0] * 9, [0] * 11, [SKINS] + [0] * 9, [0, SIZES] + [0] * 8, [0, 2, 17] + [0] * 7, [0, 2.0] + [0] * 8,
            [True, 2] + [0] * 8, [-1, 2] + [0] * 8, 'abc'):
    assert clean_look(bad) is None and L.fixed(bad) == PLAIN, bad
w, box = World(seed=1), {}
a, b = (w.join(n, PLAIN, box.setdefault(n, []).append) for n in ('Ana', 'Beto'))
for pick in (1, 2, 3):
    assert w.receive(a, dict(t='look', look=[pick, 2] + [0] * 8))
assert not w.receive(a, dict(t='look', look=[99] * 10)) and not w.receive(a, dict(t='look'))
w.tick(.1)
w.tick(.1)
told = [m for m in box['Beto'] if m['t'] == 'look']
assert len(told) == 1 and told[0]['look'][0] == 3 and not [m for m in box['Ana'] if m['t'] == 'look'], 'um aviso por passo'
assert w.join('Cris', PLAIN, box.setdefault('Cris', []).append) and box['Cris'][0]['who'][0][2][0] == 3

with tempfile.TemporaryDirectory() as d:
    path = Path(d) / 'configuracoes.json'
    # Roupa escolhida na versão anterior continua valendo.
    path.write_text(json.dumps(dict(net=dict(name='Ana', look=3))))
    assert tuple(Settings(path).net['look']) == OLD[3] and clean_look(OLD[3])
    path.write_text(json.dumps(dict(net=dict(look=[7, 9, 'x']))))
    settings = Settings(path)
    assert tuple(settings.net['look']) == PLAIN

    # ----- a tela, por tecla e por clique
    g = Game(Growth.begin(Path(d) / 'a.json', 'squirtle'), tactical=True, settings=settings)
    g.progress.lesson, g.audio = None, lambda *a: None
    vale.start(g)
    before = g.t
    g.keydown(p.K_ESCAPE)
    g.click(V(hub.row([q[0] for q in hub.items(g)].index('look')).center), 1)
    room = g.wardrobe
    assert room and g.window() and not g.paused
    g.click(V(wardrobe.skin_rect(1).center), 1)
    g.click(V(wardrobe.size_rect(4).center), 1)
    for i, (part, _) in enumerate(room.parts):
        g.click(V(wardrobe.swatch(i + 1, 3).center), 1)
    assert room.look == (1, 4) + (3,) * 8
    for i in range(len(MOVES)):
        g.click(V(wardrobe.move_rect(i).center), 1)
        for _ in range(25):
            g.step(1 / 60, V(1, 0))
        g.draw()
    assert g.t == before, 'sozinho, o jogo espera'
    g.click(V(wardrobe.skin_rect(2).center), 1)
    g.click(V(wardrobe.skin_rect(1).center), 1)
    assert room.look[2:] == (3,) * 8, 'cada skin lembra as cores durante a visita'
    g.click(V(wardrobe.WEAR.center), 1)
    assert g.wardrobe is None and g.look == (1, 4) + (3,) * 8 and g.hero.rig is L.rig(g.look)
    assert tuple(Settings(path).net['look']) == g.look, 'guardado'
    again = Game(Growth(Path(d) / 'a.json'), tactical=True, settings=Settings(path))
    assert again.look == g.look and again.hero.rig is g.hero.rig, 'volta com a mesma aparência'
    # Esc desiste sem trocar nada.
    g.wardrobe = Wardrobe(g.look)
    for k in (p.K_RIGHT, p.K_DOWN, p.K_RIGHT, p.K_DOWN, p.K_LEFT, p.K_e, p.K_TAB, p.K_r, p.K_BACKSPACE, p.K_ESCAPE):
        g.keydown(k)
    assert g.wardrobe is None and g.look == (1, 4) + (3,) * 8

    # Andar no Vale com cada skin.
    for i in range(SKINS):
        g.wear((i, i % SIZES) + (0,) * 8)
        for _ in range(12):
            g.step(1 / 60, V(1, 0))
        g.draw()

# Alvos da tela não se cobrem.
room = Wardrobe(bare(1))
rects = [wardrobe.skin_rect(i) for i in range(SKINS)] + [wardrobe.move_rect(i) for i in range(len(MOVES))] + list(wardrobe.TURN) + [
    wardrobe.RESET, wardrobe.SHUFFLE, wardrobe.WEAR] + [wardrobe.size_rect(i) for i in range(SIZES)] + [
    wardrobe.swatch(i + 1, j) for i, (k, _) in enumerate(room.parts) for j in range(len(L.palette(k)) + 1)]
screen = p.Rect(0, 0, 1100, 600)
for i, r in enumerate(rects):
    assert screen.contains(r) and r.collidelist(rects[i + 1:]) < 0, r
print('OK outfits')
