"""Shared desktop UI primitives. All sizes in logical pixels."""

from functools import lru_cache
from io import BytesIO
import pygame as p
from vale.paths import ASSETS_DIR
from vale.engine.forest import blank, C, dot, line

DIR = ASSETS_DIR / "ui"
INK = "102036"
BASE = "13263c"
SLATE = "243c54"
EDGE = "37516a"
GOLD = "ffdf63"
PAPER = "fcfdff"
JADE = "58efd0"
MUTED = "b3c9dc"
RED = "ff7d77"
ICE = "eaf4f8"


@lru_cache(64)
def face(size, title=False):
    return p.font.Font(DIR / ("Outfit800.ttf" if title else "Outfit550.ttf"), size)


@lru_cache(640)
def words(txt, size, c, title):
    return face(size, title).render(txt, True, C(c))


def fit(txt, width, size, title=True, least=11):
    """Maior corpo de letra em que o texto cabe na largura."""
    while size > least and face(size, title).size(txt)[0] > width:
        size -= 1
    return size


def label(s, x, y, txt, size=16, c=PAPER, anchor="center", title=False):
    # Arrow glyphs are provided by the bundled icon set on controls.
    txt = (
        str(txt).replace("←", "<").replace("→", ">").replace("↑", "▲").replace("↓", "▼")
    )
    from vale.controls import localize
    txt = localize(txt)
    im = words(txt, size, c, title)
    s.blit(im, im.get_rect(**{anchor: (round(x), round(y))}))


@lru_cache(140)
def glyph(name, n, c):
    xml = (
        (DIR / "icons" / (name + ".svg"))
        .read_text(encoding="utf8")
        .replace("currentColor", "#" + c)
    )
    return p.transform.smoothscale(
        p.image.load_sized_svg(BytesIO(xml.encode()), (n * 3, n * 3)), (n, n)
    )


def symbol(s, name, x, y, n=20, c=PAPER):
    im = glyph(name, n, c)
    s.blit(im, im.get_rect(center=(x, y)))


def gem(s, x, y, r, c):
    p.draw.polygon(s, C(c), [(x - r, y), (x, y - r), (x + r, y), (x, y + r)])


@lru_cache(32)
def ball(r):
    d = r * 8
    im = blank(d, d)
    for radius, c in [(4 * r, INK), (4 * r - 4, PAPER)]:
        dot(im, c, d // 2, d // 2, radius)
    p.draw.circle(
        im,
        C("ff4252"),
        (4 * r, 4 * r),
        4 * r - 4,
        draw_top_left=True,
        draw_top_right=True,
    )
    line(im, INK, 0, 4 * r, d, 4 * r, r)
    dot(im, INK, 4 * r, 4 * r, round(r * 1.75))
    dot(im, PAPER, 4 * r, 4 * r, round(r * 1.05))
    return p.transform.smoothscale(im, (2 * r, 2 * r))


def badge(s, x, y, r=11):
    s.blit(ball(r), (x - r, y - r))


@lru_cache(192)
def tile(w, h, c, r, alpha, stroke):
    # Pre-render corner antialiasing once, including translucent overlays.
    im = blank(w * 2, h * 2)
    p.draw.rect(im, (*C(c)[:3], alpha), im.get_rect(), border_radius=r * 2)
    if stroke:
        p.draw.rect(im, C(stroke), im.get_rect(), 2, border_radius=r * 2)
    return p.transform.smoothscale(im, (w, h))


def card(s, x, y, w, h, c=BASE, r=14, alpha=255, stroke=None):
    s.blit(tile(int(w), int(h), c, r, alpha, stroke), (x, y))


def panel(s, x, y, w, h, style="base"):
    bg = {"green": "145353", "on": "2d5066", "red": "532f42"}.get(style, BASE)
    edge = {"on": GOLD, "green": JADE, "red": RED}.get(style)
    card(s, x, y + 3, w, h, "030f21", 14, 87)
    card(s, x, y, w, h, bg, 14, 239, edge)


def shade(s, amount=155):
    s.blit(
        p.transform.smoothscale(p.transform.smoothscale(s, (138, 83)), s.get_size()),
        (0, 0),
    )
    veil = blank(*s.get_size())
    veil.fill((6, 16, 31, amount))
    s.blit(veil, (0, 0))


def sheet(s, x, y, w, h):
    card(s, x, y + 7, w, h, "030e1e", 24, 103)
    card(s, x, y, w, h, INK, 24, 255, EDGE)


def heading(s, x, y, title, icon, sub=""):
    card(s, x, y, 42, 42, SLATE, 13)
    symbol(s, icon, x + 21, y + 21, 23, JADE)
    label(s, x + 55, y + 20, title, 27, PAPER, "midleft", True)
    if sub:
        label(s, x + 55, y + 49, sub, 14, MUTED, "midleft")


def button(s, g, x, y, w, h, txt, on=False):
    hover = p.Rect(x, y, w, h).collidepoint(g.cursor)
    fg = INK if on else PAPER
    card(
        s,
        x,
        y,
        w,
        h,
        ("fff09e" if hover else GOLD) if on else ("35516b" if hover else SLATE),
        min(h // 2, 12),
        255,
        JADE if hover and not on else None,
    )
    if txt == "×":
        symbol(s, "x", x + w // 2, y + h // 2, 19, fg)
    elif txt in ["<", ">"]:
        symbol(
            s,
            "chevron-left" if txt == "<" else "chevron-right",
            x + w // 2,
            y + h // 2,
            16,
            fg,
        )
    else:
        label(s, x + w / 2, y + h / 2, txt, 13 if h < 30 else 16, fg, title=on)


def meter(s, x, y, w, h, k, col):
    n = round(w * max(0, min(1, k)))
    p.draw.rect(s, C("405068"), (x, y, w, h), border_radius=h // 2)
    if n:
        p.draw.rect(s, C(col), (x, y, n, h), border_radius=h // 2)


def chip(s, x, y, txt, c=PAPER):
    w = face(13).size(str(txt))[0] + 14
    card(s, x - w // 2, y - 10, w, 20, "0c192b", 7, 237)
    label(s, x, y, txt, 13, c)


def toast(s, txt, y=547):
    from vale.controls import localize
    txt = localize(txt)
    w = face(16).size(txt)[0] + 62
    panel(s, 550 - w // 2, y - 19, w, 38)
    badge(s, 574 - w // 2, y, 10)
    label(s, 562, y, txt, 16)


def tag(s, q, ht, name, pct):
    x, y = map(round, q)
    y -= ht + 12
    chip(s, x, y - 13, name, GOLD if name == "Kaio" else PAPER)
    if name != "Kaio":
        card(s, x - 28, y - 2, 56, 7, INK, 3)
        meter(
            s, x - 26, y, 52, 3, pct, JADE if pct > 0.5 else GOLD if pct > 0.3 else RED
        )
