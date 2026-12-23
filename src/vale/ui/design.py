"""Peças da interface do Vale. Medidas no espaço lógico de 1100 × 660.

Duas famílias. No campo e nas janelas rápidas, fundo escuro translúcido, cantos
retos e uma linha fina. Nas telas cheias, a cor do tipo, um corte diagonal e o
Pokémon em destaque (`stage`, `slant`, `tilted`).
"""

from functools import lru_cache
from io import BytesIO
from math import ceil
import re
import pygame as p
from vale.paths import ASSETS_DIR
from vale.engine.forest import blank, C, dot, line
from vale.engine.stage import give
from vale.ui import focus
from vale.ui.icons import ART, art

DIR = ASSETS_DIR / "ui"
FONTS = DIR / "fontes"
INK = "141518"
BASE = "1c1e22"
SLATE = "34373e"
EDGE = "565b64"
PAPER = "f4f4f0"
SOFT = "c8ccd2"
MUTED = "a4a9b1"
GOLD = "f2c14e"
JADE = "8fdc98"
GREEN = "5fd068"
BLUE = "5aa9e6"
RED = "e8564a"
ICE = "9ccbf0"
HAIR = (255, 255, 255, 38)


# ----- texto ---------------------------------------------------------------
@lru_cache(160)
def face(size, title=False, tall=False):
    p.font.init()
    name = ("BarlowCondensed-" if tall else "Barlow-") + ("Bold" if title else "SemiBold")
    return p.font.Font(FONTS / f"{name}.ttf", size)


@lru_cache(900)
def words(txt, size, c, title, tall=False, cast=True, k=1):
    """Texto com a sombra curta que o mantém legível sobre o cenário."""
    f = face(round(size * k), title, tall)
    top = f.render(txt, True, C(c))
    im = blank(top.get_width() + round(2 * k), top.get_height() + round(2 * k))
    if cast:
        under = f.render(txt, True, (0, 0, 0))
        under.set_alpha(150)
        for at in ((1, 2), (0, 1), (2, 1)):
            im.blit(under, (round(at[0] * k), round(at[1] * k)))
    im.blit(top, (round(k), 0))
    return give(im, lambda n: words(txt, size, c, title, tall, cast, n)) if k == 1 else im


def plain(txt):
    from vale.controls import localize

    return localize(str(txt).replace("←", "<").replace("→", ">"))


@lru_cache(4000)
def reach(txt, size, title=False, tall=False):
    """Largura do texto na tela. A versão nítida, 1,5 vez maior, costuma sair um pouco mais larga."""
    return max(face(size, title, tall).size(txt)[0], ceil(face(round(size * 1.5), title, tall).size(txt)[0] / 1.5))


def width(txt, size, title=False, tall=False):
    return reach(plain(txt), size, title, tall)


def fit(txt, room, size, title=True, least=11, tall=False):
    """Maior corpo de letra em que o texto cabe na largura."""
    while size > least and reach(txt, size, title, tall) > room:
        size -= 1
    return size


def clip(txt, room, size, title=False):
    """Corta com reticências o que não cabe."""
    if width(txt, size, title) <= room:
        return txt
    while txt and width(txt + "…", size, title) > room:
        txt = txt[:-1]
    return txt.rstrip(" •,") + "…"


def label(s, x, y, txt, size=16, c=PAPER, anchor="center", title=False, tall=False):
    dark = sum(C(c)[:3]) < 240
    im = words(plain(txt), size, c, title, tall, not dark)
    r = im.get_rect(**{anchor: (round(x), round(y))})
    s.blit(im, r)
    return r


def wrap(txt, room, size, title=False, tall=False):
    rows, now = [], ""
    for word in str(txt).split():
        if now and width(f"{now} {word}", size, title, tall) > room:
            rows.append(now)
            now = word
        else:
            now = f"{now} {word}".strip()
    return rows + [now] if now else rows


def paragraph(s, x, y, txt, room, size=15, c=SOFT, pitch=0, anchor="midleft", tall=False):
    for row in wrap(txt, room, size, tall=tall):
        label(s, x, y, row, size, c, anchor, tall=tall)
        y += pitch or round(size * 1.35)
    return y


KEYS = re.compile(r"^((?:Enter|Clique|Número|Esc|Tab|Backspace|Espaço|Shift|WASD|Setas|F\d+(?: – F\d+)?|[A-Z0-9?]|\d – \d|[A-Z] / [A-Z]|< >|[<>]))\s{2,}(.+)$")


def split(txt):
    """Separa a tecla da frase em 'Esc    Voltar'."""
    m = KEYS.match(plain(txt))
    return (m[1], m[2]) if m else (None, plain(txt))


def span(txt, size=15, title=False, tall=False):
    """Largura que `caption` ocupa com o mesmo texto."""
    parts = [split(q.strip()) for q in re.split(r"\s{2,}•\s{2,}", str(txt))]
    return round(size * 1.5) * (len(parts) - 1) + sum((width(k, size, True, tall) + round(size * .6) if k else 0) + width(t, size, title, tall) for k, t in parts)


def caption(s, x, y, txt, size=15, c=PAPER, anchor="center", accent=GOLD, title=False, tall=False):
    """Frase curta com as teclas em destaque. Aceita vários trechos com •."""
    parts = [split(q.strip()) for q in re.split(r"\s{2,}•\s{2,}", str(txt))]
    gap, total, sizes = round(size * 1.5), 0, []
    for k, t in parts:
        a = width(k, size, True, tall) + round(size * .6) if k else 0
        b = width(t, size, title, tall)
        sizes.append((a, b))
        total += a + b
    total += gap * (len(parts) - 1)
    x -= total / 2 if anchor == "center" else total if anchor == "midright" else 0
    for (k, t), (a, b) in zip(parts, sizes):
        if k:
            label(s, x, y, k, size, accent, "midleft", True, tall)
        label(s, x + a, y, t, size, c, "midleft", title, tall)
        x += a + b + gap
    return total


# ----- ícones --------------------------------------------------------------
@lru_cache(140)
def glyph(name, n, c, k=1):
    xml = (DIR / "icons" / (name + ".svg")).read_text(encoding="utf8").replace("currentColor", "#" + c)
    im = p.transform.smoothscale(p.image.load_sized_svg(BytesIO(xml.encode()), (n * 3, n * 3)), (round(n * k),) * 2)
    return give(im, lambda z: glyph(name, n, c, z)) if k == 1 else im


def symbol(s, name, x, y, n=20, c=PAPER):
    im = art(name, n) if name in ART else glyph(name, n, c)
    s.blit(im, im.get_rect(center=(round(x), round(y))))


def gem(s, x, y, r, c):
    p.draw.polygon(s, C(c), [(x - r, y), (x, y - r), (x + r, y), (x, y + r)])


@lru_cache(32)
def ball(r, k=1):
    d = r * 8
    im = blank(d, d)
    for radius, c in [(4 * r, INK), (4 * r - 4, PAPER)]:
        dot(im, c, d // 2, d // 2, radius)
    p.draw.circle(im, C("e8463c"), (4 * r, 4 * r), 4 * r - 4, draw_top_left=True, draw_top_right=True)
    line(im, INK, 0, 4 * r, d, 4 * r, r)
    dot(im, INK, 4 * r, 4 * r, round(r * 1.75))
    dot(im, PAPER, 4 * r, 4 * r, round(r * 1.05))
    im = p.transform.smoothscale(im, (round(2 * r * k),) * 2)
    return give(im, lambda z: ball(r, z)) if k == 1 else im


def badge(s, x, y, r=11):
    s.blit(ball(r), (x - r, y - r))


# ----- superfícies ---------------------------------------------------------
@lru_cache(400)
def tile(w, h, c, alpha=255, stroke=None):
    im = blank(w, h)
    im.fill((*C(c)[:3], alpha))
    if stroke:
        p.draw.rect(im, stroke if isinstance(stroke, tuple) else C(stroke), im.get_rect(), 1)
    return im


def card(s, x, y, w, h, c=BASE, r=0, alpha=255, stroke=None):
    """Retângulo reto. `r` existe só para chamadas antigas."""
    s.blit(tile(int(w), int(h), c, alpha, stroke), (round(x), round(y)))


def box(s, x, y, w, h, alpha=205):
    """Painel do campo."""
    card(s, x, y, w, h, INK, 0, alpha, HAIR)


def hot(s, r, on=False, over=False):
    """Linha de lista: a escolhida ganha fundo claro e um fio dourado."""
    focus.mark(r)
    if on or over:
        card(s, *r, "ffffff", 0, 30 if on else 16)
    if on:
        s.fill(C(GOLD), (r[0], r[1], 3, r[3]))


def rule(s, x, y, w=0, h=0):
    s.fill(C("3a3d44"), (round(x), round(y), max(1, round(w)), max(1, round(h))))


def panel(s, x, y, w, h, style="base"):
    box(s, x, y, w, h)


@lru_cache(4)
def _veil(size, amount):
    im = p.Surface(size)
    im.fill((4, 6, 10))
    im.set_alpha(amount)
    return im


def shade(s, amount=120):
    focus.begin()
    s.blit(_veil(s.get_size(), amount), (0, 0))


def sheet(s, x, y, w, h):
    card(s, x, y, w, h, BASE, 0, 247, HAIR)


def heading(s, x, y, title, icon=None, sub=""):
    if icon in ART or icon == "egg":
        symbol(s, icon, x + 14, y + 20, 30 if icon in ART else 26, GOLD)
    label(s, x + (38 if icon in ART or icon == "egg" else 0), y + 20, title, 23, PAPER, "midleft", True)
    if sub:
        label(s, x, y + 46, sub, 14, MUTED, "midleft")


def button(s, g, x, y, w, h, txt, on=False):
    focus.mark((x, y, w, h), on)
    over = p.Rect(x, y, w, h).collidepoint(g.cursor)
    if on:
        card(s, x, y, w, h, "ffd877" if over else GOLD)
    else:
        card(s, x, y, w, h, "ffffff", 0, 52 if over else 26)
    fg = INK if on else PAPER
    if txt in ("×", "<", ">"):
        name = {"×": "x", "<": "chevron-left", ">": "chevron-right"}[txt]
        symbol(s, name, x + w // 2, y + h // 2, 18 if txt == "×" else 16, fg)
        return
    size = 13 if h < 30 else 16
    while size > 12:
        k, t = split(txt)
        if (width(k, size, True) + size if k else 0) + width(t, size, True) <= w - 14:
            break
        size -= 1
    caption(s, x + w / 2, y + h / 2, txt, size, fg, accent="7a5608" if on else GOLD, title=on)


def tab(s, rect, txt, on, over=False):
    r = p.Rect(rect)
    focus.mark(r)
    if over and not on:
        card(s, *r, "ffffff", 0, 16)
    label(s, *r.center, txt, fit(txt, r.w - 10, 16), PAPER if on or over else MUTED, title=on)
    s.fill(C(GOLD if on else "3a3d44"), (r.x, r.bottom - (3 if on else 1), r.w, 3 if on else 1))


def meter(s, x, y, w, h, k, col=GREEN):
    """Barra chapada sobre trilho preto."""
    x, y, w, h = round(x), round(y), round(w), max(3, round(h))
    card(s, x, y, w, h, "000000", 0, 190)
    n = round((w - 2) * max(0, min(1, k)))
    if k > 0:
        s.fill(C(col), (x + 1, y + 1, max(1, n), h - 2))


def tint(k):
    """Cor da vida."""
    return GREEN if k > .5 else GOLD if k > .25 else RED


@lru_cache(80)
def _kind(element, w, k=1):
    from vale.catalog import type_ui_table

    name, c = type_ui_table().get(element, ("Normal", "807c90"))
    im = blank(round(w * k), round(18 * k))
    im.fill(C(c))
    f = words(name, 12, PAPER, True, k=k)
    im.blit(f, f.get_rect(center=(im.get_width() // 2, im.get_height() // 2)))
    return give(im, lambda z: _kind(element, w, z)) if k == 1 else im


def kind(s, x, y, element, w=62, anchor="midleft"):
    im = _kind(element, w)
    s.blit(im, im.get_rect(**{anchor: (round(x), round(y))}))


def chip(s, x, y, txt, c=PAPER):
    k, t = split(txt)
    w = (width(k, 13, True) + 8 if k else 0) + width(t, 13) + 16
    card(s, x - w // 2, y - 10, w, 20, INK, 0, 190)
    caption(s, x, y - 1, txt, 13, c)


def toast_rect(txt, y=547):
    bits = re.split(r"\s{2,}•\s{2,}", str(txt))
    w = sum(width(q, 16) for q in bits) + 26 * len(bits) + 20
    return p.Rect(550 - w // 2, y - 18, w, 36)


def toast(s, txt, y=547):
    box(s, *toast_rect(txt, y), 220)
    caption(s, 550, y - 1, txt, 16)


def tag(s, q, ht, name, pct, named=True):
    """Barra fina sobre o personagem. O nome aparece no alvo e ao passar o mouse."""
    x, y = map(round, q)
    y -= ht + 9
    if named or name == "Kaio":
        label(s, x, y - 10, name.replace(" [S]", ""), 13, GOLD if name == "Kaio" or "[S]" in name else PAPER)
    if name != "Kaio":
        meter(s, x - 21, y, 42, 4, pct, tint(pct))


# ----- retratos ------------------------------------------------------------
@lru_cache(400)
def portrait(form, n, shiny=False, k=1):
    """Retrato pintado sem a moldura original."""
    from vale.gameplay.party import portrait as source

    im = source(form, "square", 160, shiny)
    d = round(im.get_width() * .13)
    im = p.transform.smoothscale(im.subsurface((d, d, im.get_width() - 2 * d, im.get_height() - 2 * d)), (round(n * k),) * 2)
    return give(im, lambda z: portrait(form, n, shiny, z)) if k == 1 else im


# ----- telas cheias --------------------------------------------------------
def mix(a, b, k):
    q = C(a).lerp(C(b), k)
    return "%02x%02x%02x" % (q.r, q.g, q.b)


def hue(element):
    from vale.catalog import type_ui_table

    c = type_ui_table().get(element, ("", "807c90"))[1]
    return mix(c, "e07028", .35) if element == "fire" else c


def poly(s, pts, c):
    """Polígono com bordas suaves."""
    xs, ys = [q[0] for q in pts], [q[1] for q in pts]
    x, y = int(min(xs)) - 1, int(min(ys)) - 1
    w, h = int(max(xs)) - x + 2, int(max(ys)) - y + 2
    c = c if isinstance(c, tuple) else tuple(C(c))
    v = blank(w * 2, h * 2)
    v.fill((*c[:3], 0))
    p.draw.polygon(v, c, [((a - x) * 2, (b - y) * 2) for a, b in pts])
    s.blit(p.transform.smoothscale(v, (w, h)), (x, y))


@lru_cache(24)
def _stage(c, top, low):
    im = p.Surface((1100, 660))
    a, b = C(mix(c, "101014", .12)), C(mix(c, "181018", .78))
    for y in range(660):
        im.fill(a.lerp(b, min(1, y / 640)), (0, y, 1100, 1))
    poly(im, [(top, -1), (1101, -1), (1101, 661), (low, 661)], (*C(mix(c, "100e14", .9))[:3], 224))
    edge = mix(c, "fff4dc", .72)
    poly(im, [(top - 8, -1), (top, -1), (low, 661), (low - 8, 661)], edge)
    return im


def stage(s, element, top=560, low=420):
    """Fundo na cor do tipo com o corte diagonal."""
    focus.begin()
    s.blit(_stage(hue(element), top, low), (0, 0))


@lru_cache(40)
def _number(txt, c):
    im = p.font.Font(FONTS / "BarlowCondensed-Bold.ttf", 300).render(txt, True, C(c))
    im.set_alpha(62)
    return im


def number(s, x, y, txt, element):
    s.blit(_number(txt, mix(hue(element), "ffe8c8", .55)), (x, y))


@lru_cache(90)
def _slant(w, h, c, alpha):
    d = max(2, h // 2)
    v = blank((w + d) * 3, h * 3)
    v.fill((*C(c)[:3], 0))
    p.draw.polygon(v, (*C(c)[:3], alpha), [(d * 3, 0), ((w + d) * 3, 0), (w * 3, h * 3), (0, h * 3)])
    return p.transform.smoothscale(v, (w + d, h))


def slant(s, x, y, w, h, k, c):
    """Barra inclinada das telas cheias."""
    s.blit(_slant(round(w), round(h), "000000", 150), (round(x), round(y)))
    n = round(w * max(0, min(1, k)))
    if n > 0:
        s.blit(_slant(n, round(h), c, 255), (round(x), round(y)))


def cast(s, im, **at):
    """Personagem com a própria sombra recortada no fundo."""
    r = im.get_rect(**at)
    dark = p.mask.from_surface(im).to_surface(setcolor=(12, 8, 14, 110), unsetcolor=(0, 0, 0, 0))
    s.blit(dark, r.move(12, 10))
    s.blit(im, r)
    return r


@lru_cache(8)
def _floor(w, h, amount):
    im = blank(w, h)
    for y in range(h):
        im.fill((8, 8, 12, round(amount * (y / h) ** 1.3)), (0, y, w, 1))
    return im


def footer(s, pairs, y=634):
    """Teclas no pé das telas cheias, sobre um escurecimento suave."""
    s.blit(_floor(1100, 72, 225), (0, 588))
    total = sum(width(k, 18, True, True) + 10 + width(t, 18, False, True) for k, t in pairs) + 44 * (len(pairs) - 1)
    x = 1060 - total
    for k, t in pairs:
        r = label(s, x, y, k, 18, GOLD, "midleft", True, True)
        r = label(s, r.right + 8, y, t, 18, PAPER, "midleft", False, True)
        x = r.right + 44
