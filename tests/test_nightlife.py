"""Luzes noturnas, plantas que reagem, transição de cena e textos sem sobreposição."""
import _bootstrap  # noqa: F401
from vale.game import Game, V, p, ensure_display
from vale.engine import nightlife
from vale.gameplay.progress import Growth
from vale.ui.design import face, fit
from vale.world import pallet, vale

progress = Growth.begin(None, 'charmander')
progress.lesson = None
g = Game(progress, tactical=True)
g.audio = lambda _: None
vale.start(g)

# Toda fachada tem partes acesas, e elas são só uma fração do prédio.
for key, (_, _, i, w) in vale.BUILDINGS.items():
    im, _ = nightlife.emission(i, w)
    art = vale.sprite(i, w)
    share = p.mask.from_surface(im, 50).count() / p.mask.from_surface(art, 100).count()
    # As fachadas modernas são envidraçadas; a estufa e a frente do museu, quase inteiras.
    assert .001 < share < (.5 if key in ('vr_garden', 'pw_museum', 'ce_aqua') else .35 if i in vale.MODERN else .15), (key, share)


def scene(hour, effects=True):
    g.hour, g.effects = hour, effects
    g.expire = 0
    g.draw()
    return g.ui.copy()


def tone(im, q):
    return sum(p.transform.average_color(im, p.Rect(0, 0, 40, 24).move(q - V(20, 12)))[:3])


# De dia nada acende. À noite o chão junto ao poste e o vidro ficam mais claros do que sem as luzes.
vale.arrive(g, vale.point(16, 12.4))
for _ in range(60):
    g.step(1 / 30, V())
scene(12)
lamps = [foot for i, w, top, foot in g.vale_lights if i in nightlife.LAMPS]
assert len(lamps) >= 2
night = scene(23)
at = next(q for q in lamps if 120 < q.x < 850 and 100 < q.y < 520)
kept = nightlife.GLOW
nightlife.GLOW = {}
dark = scene(23)
nightlife.GLOW = kept
assert tone(night, at + V(26, 4)) > 1.2 * tone(dark, at + V(26, 4))
assert not nightlife.lit('amber', p.Color('#d9c7a2')) and nightlife.lit('amber', p.Color('#ffc040'))

# Um ator na frente da janela não recebe a luz por cima.
s = p.Surface((400, 400))
g.vale_lights = [(92, 340, V(20, 20), V(190, 314))]
cover = p.Surface((400, 400), p.SRCALPHA)
cover.fill('#102030')
fake = type('S', (), dict(night=1, moon=False))()
nightlife.windows(s, fake, g, [(500, cover, (0, 0))])
assert p.transform.average_color(s)[:3] == (0, 0, 0)
nightlife.windows(s, fake, g, [(0, cover, (0, 0))])
assert sum(p.transform.average_color(s)[:3]) > 10

# Vaga-lumes só sobre grama; a planta mantém a base e volta ao desenho original longe.
for i in range(-63, -54):
    for q, _ in nightlife.swarm(i, 25):
        assert vale.world().material(q) == 0
grass = vale.sprite(79, 40)
bent, reach = nightlife.rustle(g, grass, g.pos - g.cam + V(12, 4))
assert reach and p.mask.from_surface(bent).count() and bent.height == grass.height
wind, far = nightlife.alive.wind, g.pos - g.cam + V(200, 0)
nightlife.alive.wind = lambda *_: 0
assert nightlife.rustle(g, grass, far) == (grass, 0)
nightlife.alive.wind = lambda *_: 1             # a rajada inclina também a planta longe de Kaio
assert nightlife.rustle(g, grass, far)[1]
nightlife.alive.wind = wind
assert nightlife.footing(vale.point(16, 15)) == 'stone' and nightlife.footing(V()) is None

# A transição escurece a troca de cena, termina sozinha e respeita F8.
vale.arrive(g, vale.door('home'))
g.veil = 0
g.draw()
pallet.interact(g)
assert g.room == 'home'
g.draw()
assert g.veil > 0
for _ in range(20):
    g.step(1 / 30, V())
assert g.veil == 0
g.effects = False
pallet.leave(g)
g.draw()
assert g.veil == 0

# Nome e nível cabem no cartão mesmo com nomes longos.
for name in ('Charmander', 'Kangaskhan', 'Weepinbell', 'Farfetch’d'):
    width = 119 - face(12).size('Nv.100')[0]
    assert face(fit(name, width, 16), True).size(name)[0] <= width + 1, name
ensure_display()
print('Noite e cenário OK')
