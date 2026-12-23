"""Shiny Pokémon palette recoloring (cached, numpy-vectorized) and golden sparkle aura."""
from math import cos, sin
import numpy as np
import pygame as p
from pygame import Vector2 as V
from vale.engine.stage import along, sharp
from vale.gameplay.combat import star, dot

# Cor Shiny de cada espécie, parte por parte: `de-até:para,saturação,brilho`, em graus de matiz.
# Um quarto número é a saturação mínima, para a chama mudar sem levar o corpo claro junto. `g` pinta o que é cinza. O que não aparece aqui, os brancos e o contorno ficam como são.
COLORS = {}
for _line in """
bulbasaur 80-215:92,.9,1.1
ivysaur 60-215:92,.9,1.1 300-20:44,1.2,1
venusaur 60-215:92,.9,1.08 300-20:46,1.25,1.05
charmander 0-50:45,1.05,1.1
charmeleon 320-50:43,1.1,1.1
charizard 0-36:230,.2,.5 160-220:352,1.1,1.1
squirtle 160-240:192,.8,1.12 10-40:95,1,1
wartortle 190-260:266,.8,1.1
blastoise 190-260:268,.75,1.08 0-40:85,.8,1
caterpie 60-130:42,1.1,1.15
metapod 60-130:26,1.1,1.15
butterfree 190-280:292,1,1
weedle 0-60:54,1.2,1.1
kakuna 0-60:92,.95,1
beedrill 10-60:82,1,1
pidgey 330-60:47,1.05,1.12
pidgeotto 330-60:46,1.1,1.12
pidgeot 330-60:44,1.15,1.12
rattata 240-320:50,.9,1.08
raticate 340-60:8,1.05,1
spearow 330-60:66,.95,1.08
fearow 330-60:64,.95,1.08
ekans 240-320:95,.95,1.1
arbok 230-320:46,1,1.12
pikachu 36-65:32,1.05,1
raichu 10-65:15,1.05,.88
sandshrew 10-65:84,.7,1.05
sandslash 5-38:356,1,.95
nidoran-f 180-250:302,.8,1.08
nidorina 160-240:300,.8,1.08
nidoqueen 160-240:112,.7,1.02
nidoran-m 270-340:212,.9,1.05
nidorino 260-340:212,.9,1.05
nidoking 240-330:212,.9,1.05
clefairy 320-20:26,.8,1.04
clefable 320-20:26,.8,1.04
vulpix 340-40:45,1,1.12
ninetales 0-65:215,.3,1.08
jigglypuff 320-20:318,1.2,.98 150-230:115,1,1
wigglytuff 320-20:312,1.2,.98
zubat 190-265:112,.75,1.1
golbat 190-265:112,.75,1.1
oddish 190-260:96,.85,1.1
gloom 190-260:80,.7,1.1 330-30:32,1.1,1.1
vileplume 190-260:96,.8,1.1 330-30:34,1.15,1.1
paras 330-40:40,1.1,1.1
parasect 330-40:38,1.1,1.1
venonat 240-300:222,1,1.08
venomoth 230-310:198,1.2,1.05
diglett 0-40:44,1,1.12
dugtrio 0-40:44,1,1.12
meowth 10-65:26,.75,1.08
persian 10-65:48,1.6,1.05
psyduck 30-65:203,.7,1.08
golduck 190-250:226,1.15,1.1
mankey 0-55:82,.75,1.05
primeape 0-55:74,.75,1.05
growlithe 0-55:54,1.05,1.08
arcanine 0-55:58,1.05,1.06
poliwag 190-250:186,.95,1.18
poliwhirl 190-250:168,.85,1.1
poliwrath 190-250:145,.8,1.08
abra 0-34:325,.7,1.08
kadabra 0-34:325,.7,1.08
alakazam 0-34:325,.7,1.08
machop 170-250:78,.75,1.05
machoke 170-255:100,.65,1.05
machamp 170-250:112,.65,1.05
bellsprout 70-140:172,.8,1.05
weepinbell 28-65:80,.95,1.08 320-20:300,.9,1
victreebel 28-65:80,.95,1.08 320-20:300,.9,1
tentacool 160-250:268,.75,1.1 320-20:112,1,1
tentacruel 160-260:290,.7,1.1 320-20:112,1,1
geodude 0-65:45,2.2,1.12 g:44,.4,1.1
graveler 0-65:45,2.4,1.12 g:44,.42,1.1
golem 0-65:45,2.4,1.12 g:43,.5,1.15
ponyta 340-60:212,1.05,1.1,.52
rapidash 340-60:225,.3,1.05,.52
slowpoke 310-20:290,.9,1.05
slowbro 310-10:286,.9,1.05
magnemite 180-250:44,2.2,1.15 g:44,.42,1.1
magneton 180-250:44,2.2,1.15 g:44,.42,1.1
farfetchd 0-46:52,.75,1.15
doduo 0-46:78,.85,1.05
dodrio 0-46:86,.85,1.05
seel g:42,.24,1
dewgong g:46,.28,1
grimer 230-320:112,.75,1.08
muk 230-320:126,.75,1.08
shellder 230-300:24,1.2,1.15
cloyster 230-300:206,1,1.12
gastly 260-320:214,1,1.12
haunter 240-300:212,.8,1.08
gengar 230-300:255,.22,.8
onix g:62,.55,1.12 0-360:62,2.5,1.12
drowzee 28-65:322,.7,1.05
hypno 28-65:325,.75,1.05
krabby 330-45:43,1.1,1.12
kingler 330-45:82,.9,1.02
voltorb 330-20:216,1,1
electrode 330-20:216,1,1
exeggcute 300-20:45,1.15,1.05
exeggutor 60-150:46,1.05,1.1
cubone 0-50:78,.7,1.05
marowak 0-50:84,.7,1.05
hitmonlee 0-50:98,.7,1.05
hitmonchan 8-50:92,.7,1.08
lickitung 300-20:48,1,1.05
koffing 240-300:182,.75,1.1
weezing 240-310:168,.75,1.1
rhyhorn 190-260:16,1.6,1.05 g:16,.32,1.02
rhydon 190-260:16,1.6,1.05 g:16,.32,1.02
chansey 320-20:98,.45,1.02
tangela 190-260:112,.85,1.1
kangaskhan 0-65:215,.3,1.05
horsea 160-240:158,.85,1.1
seadra 180-250:252,.85,1.08
goldeen 340-30:42,1.1,1.05
seaking 340-30:44,1.15,1.05
staryu 10-50:46,.55,1.2 340-9:215,1,1
starmie 230-300:200,1,1.12
mr-mime 190-240:128,.9,1.05
scyther 60-160:54,.9,1.12
jynx 325-20:292,.85,1
electabuzz 20-65:18,1.1,1
magmar 340-35:330,.85,1.05
pinsir 330-45:214,.8,1.1
tauros 0-50:50,.95,1.15
magikarp 330-50:47,1.2,1.12
gyarados 160-250:356,1.05,1.02
lapras 160-260:276,.8,1.05
ditto 260-330:198,.9,1.08
eevee 330-60:36,.18,1.32
vaporeon 160-250:300,.7,1.1
jolteon 18-65:98,.75,1.05
flareon 340-34:44,1,1.12
porygon 300-20:212,1,1 160-230:288,.9,1.05
omanyte 160-230:290,.7,1.05 10-60:354,.6,1.05
omastar 160-230:290,.7,1.05 10-60:354,.6,1.05
kabuto 0-50:94,.85,1.08
kabutops 0-50:100,.8,1.08
aerodactyl 220-320:300,1.6,1.05 g:300,.3,1
snorlax 160-240:228,1.05,.95
articuno 160-250:196,.5,1.2
zapdos 20-65:30,1.1,1
moltres 340-20:334,.95,1.08 20-60:46,1,1.08
dratini 190-250:318,.85,1.1
dragonair 190-250:318,.85,1.1
dragonite 0-50:116,.6,.95
mewtwo 230-330:112,1.3,1.05
mew 300-20:204,1,1.04
stantler 320-60:74,.8,1.05
""".split('\n'):
    if _line:
        _name, *_parts = _line.split()
        _rules = []
        for _q in _parts:
            _span, _to = _q.split(':')
            _rules.append((None if _span == 'g' else tuple(map(float, _span.split('-'))), *map(float, _to.split(','))))
        COLORS[_name] = tuple(_rules)

_SHINY_CACHE: dict[tuple, tuple] = {}
_CACHE_MAX = 256


def recolor_shiny(surf: p.Surface, species_id: str, framed: bool = False) -> p.Surface:
    """Cópia Shiny guardada, com a versão nítida junto. `framed` é um retrato com fundo, que não muda."""
    out = _recolor(surf, species_id, framed)
    return out if sharp(out) else along(out, surf, lambda im, k: _recolor(im, species_id, framed))


def _backdrop(h, s, v):
    """Fundo escuro e moldura de um retrato: o que liga à borda sem passar pelo Pokémon."""
    w = v.shape[0]
    edge = np.zeros(v.shape, bool)
    b = int(w * 0.07) + 1       # margem e moldura
    edge[:b], edge[-b:], edge[:, :b], edge[:, -b:] = True, True, True, True
    # Só a cor do canto: assim ele não entra na asa ou na sombra do corpo.
    near = np.abs((h - h[b, b] + 0.5) % 1 - 0.5) < 0.07 if s[b, b] > 0.2 else s < 0.3
    open_ = near & (v < 0.52) & (v > 0.13)
    now = edge
    for _ in range(w):
        grown = now.copy()
        grown[1:] |= now[:-1]
        grown[:-1] |= now[1:]
        grown[:, 1:] |= now[:, :-1]
        grown[:, :-1] |= now[:, 1:]
        grown = now | grown & open_
        if (grown == now).all():
            break
        now = grown
    return now


def _recolor(surf: p.Surface, species_id: str, framed: bool = False) -> p.Surface:
    """Return a cached Shiny-recolored copy of `surf`, keeping outlines & highlights clean."""
    key = (id(surf), species_id, framed)
    cached = _SHINY_CACHE.get(key)
    if cached is not None and cached[0] is surf:
        return cached[1]

    out = surf.copy()
    rgb = p.surfarray.pixels3d(out).astype(np.float32) / 255.0
    alpha = p.surfarray.pixels_alpha(out)

    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    cmax = np.maximum(np.maximum(r, g), b)
    cmin = np.minimum(np.minimum(r, g), b)
    delta = cmax - cmin

    # Vectorized RGB -> HSV
    h = np.zeros_like(cmax)
    nz = delta > 1e-5
    mr = nz & (cmax == r)
    mg = nz & (cmax == g) & ~mr
    mb = nz & ~mr & ~mg
    h[mr] = ((g[mr] - b[mr]) / delta[mr]) % 6.0
    h[mg] = ((b[mg] - r[mg]) / delta[mg]) + 2.0
    h[mb] = ((r[mb] - g[mb]) / delta[mb]) + 4.0
    h = h / 6.0
    s = np.where(cmax > 1e-5, delta / np.maximum(cmax, 1e-5), 0.0)
    v = cmax

    # Contorno escuro e brancos ficam; cada parte vai para a cor Shiny dela.
    seen = (alpha > 40) & (v >= 0.22)
    if framed:
        seen &= ~_backdrop(h, s, v)
    h2, s2, v2, deg = h.copy(), s.copy(), v.copy(), h * 360.0
    for span, hue, sat, light, *least in COLORS.get(species_id, ()):
        if span is None:
            part = seen & (s < 0.15)
            h2[part], s2[part] = hue / 360.0, sat
        else:
            lo, hi = span
            wide = (hi - lo) % 360 or 360
            off = (deg - lo) % 360
            part = seen & (s >= (least[0] if least else 0.15 if wide < 360 else 0.02)) & (off <= wide)
            h2[part] = ((hue + (off[part] - wide / 2) * 0.25) % 360) / 360.0
            s2[part] = np.clip(s[part] * sat, 0.0, 1.0)
        v2[part] = np.clip(v[part] * light, 0.0, 1.0)

    # Vectorized HSV -> RGB
    h6 = h2 * 6.0
    hi = np.floor(h6).astype(np.int32) % 6
    f = h6 - np.floor(h6)
    p1 = v2 * (1.0 - s2)
    q1 = v2 * (1.0 - f * s2)
    t1 = v2 * (1.0 - (1.0 - f) * s2)

    nr = np.select([hi == 0, hi == 1, hi == 2, hi == 3, hi == 4, hi == 5], [v2, q1, p1, p1, t1, v2])
    ng = np.select([hi == 0, hi == 1, hi == 2, hi == 3, hi == 4, hi == 5], [t1, v2, v2, q1, p1, p1])
    nb = np.select([hi == 0, hi == 1, hi == 2, hi == 3, hi == 4, hi == 5], [p1, p1, t1, v2, v2, q1])

    out_arr = p.surfarray.pixels3d(out)
    new = (h2 != h) | (s2 != s) | (v2 != v)
    for i, band in enumerate((nr, ng, nb)):
        out_arr[..., i][new] = np.clip(band[new] * 255.0 + 0.5, 0, 255).astype(np.uint8)
    del out_arr, alpha

    if len(_SHINY_CACHE) >= _CACHE_MAX:
        _SHINY_CACHE.clear()
    _SHINY_CACHE[key] = surf, out
    return out


def draw_shiny_aura(surface, pos_sc: V, ht: float, t: float):
    """Draw shimmering golden stars rising and orbiting around a Shiny Pokémon."""
    rx = max(18.0, min(36.0, ht * 0.36))
    for j in range(4):
        u = (t * 0.9 + j * 0.25) % 1.0
        ang = t * 2.4 + j * 1.57
        px = pos_sc.x + rx * cos(ang)
        py = pos_sc.y - 10 - ht * 0.85 * u + 4 * sin(ang)
        sz = max(2, round(6.5 * sin(u * 3.14159)))
        if sz >= 3:
            star(surface, V(px, py), sz, 'fff4a8' if j % 2 == 0 else 'ffd659')
        elif sz >= 2:
            dot(surface, 'fff9d6', px, py, 2)
