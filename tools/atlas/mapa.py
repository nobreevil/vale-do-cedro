"""Render the planning atlas from shared coordinates. No game maps are modified."""

from pathlib import Path
import json, random, math
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter, zoom

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "planejamento"
D = json.loads((DATA / "kanto.json").read_text())
W, H = D["size"]
P = D["places"]


def route(r):
    return [P[r["start"]]["xy"], *r["via"], P[r["end"]]["xy"]]


def polyline(points, amount, closed=False):
    pts = list(points)
    if closed:
        pts.append(pts[0])

    def split(a, b):
        x, y = a
        u, v = b
        l = math.dist(a, b)
        if l < 5:
            return [a]
        q = rng.uniform(-amount, amount)
        mid = ((x + u) / 2 + (v - y) * q, (y + v) / 2 + (x - u) * q)
        return split(a, mid) + split(mid, b)

    return [q for a, b in zip(pts, pts[1:]) for q in split(a, b)] + [pts[-1]]


def oval(x, y, w, h):
    return [
        (x + w * math.cos(a), y + h * math.sin(a)) for a in np.arange(0, 6.28, 0.45)
    ]


def coords(pts):
    return [(round(x * 2), round(y * 2)) for x, y in pts]


def line(q, c, t=1):
    draw.line(coords(q), c, max(1, round(t * 2)), joint="curve")


def poly(q, c):
    draw.polygon(coords(q), c)


def ell(x, y, w, h, c):
    draw.ellipse(
        (
            round((x - w) * 2),
            round((y - h) * 2),
            round((x + w) * 2),
            round((y + h) * 2),
        ),
        c,
    )


def noise(n):
    return zoom(
        rand.normal(size=(n, round(n * W / H))), (H / n, W / round(n * W / H)), order=3
    )


def terrain():
    global rng, rand, draw, ground, alt, trees
    rng = random.Random(1108)
    rand = np.random.default_rng(816)
    mask = Image.new("L", (W, H))
    m = ImageDraw.Draw(mask)
    m.polygon(polyline(D["coast"], 0.19, True), 255)
    for group, items in D["islands"].items():
        for ring in items:
            m.polygon(polyline(oval(*ring), 0.22, True), 255)
    coast = np.asarray(mask) > 0
    for ring in D["lakes"].values():
        m.polygon(polyline(oval(*ring), 0.21, True), 0)
    ground = np.asarray(mask) > 0
    dist = distance_transform_edt(ground) - distance_transform_edt(~ground)
    y, x = np.mgrid[:H, :W]
    low = noise(21)
    a = noise(57)
    b = noise(150)
    grain = rand.normal(size=(H, W))
    alt = low * 1.7 + a * 1.5 + b * 0.9 + grain * 0.24
    z = dist + alt * 0.75
    sea = np.zeros((H, W, 3))

    def tint(col, t, alpha):
        f = np.clip(alpha, 0, 1)[:, :, None]
        col += f * (np.array(t) - col)

    sea[:] = [21, 72, 111]
    tint(sea, [19, 136, 168], (z + 135) / 116)
    tint(sea, [43, 200, 196], (z + 31) / 29)
    tint(sea, [164, 246, 222], (z + 8) / 6)
    sea += (
        (np.sin(z * 0.28 + low * 0.6) + 1) ** 10 * 0.012 + low * 3 + b + grain * 1.6
    )[:, :, None]
    land = np.zeros_like(sea)
    land[:] = [150, 186, 86]

    def zone(cx, cy, rx, ry):
        return np.clip(
            (1 - ((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2 + low * 0.13 + a * 0.06)
            * 2.4,
            0,
            1,
        )

    trees = (
        zone(559, 456, 171, 150)
        + zone(1110, 545, 192, 171)
        + zone(602, 234, 179, 89)
        + zone(887, 385, 112, 114)
    )
    tint(land, [55, 137, 79], trees * 0.81)
    tint(land, [212, 190, 103], zone(359, 621, 196, 164) * 0.56)
    tint(land, [54, 138, 117], zone(614, 685, 126, 118))
    tint(land, [231, 163, 84], zone(294, 333, 178, 170))
    tint(land, [80, 123, 111], zone(712, 150, 325, 128))
    tint(land, [205, 232, 226], zone(747, 109, 220, 131))
    tint(land, [184, 140, 85], zone(1110, 317, 214, 121))
    tint(land, [98, 86, 91], zone(1446, 250, 174, 254))
    tint(land, [240, 216, 143], (12 - z) / 7)
    tint(land, [106, 95, 66], (3 - z) * 0.7)
    dy, dx = np.gradient(gaussian_filter(alt, 1.1))
    land += (low * 6 + a * 4 + b * 4 + grain * 3 + (dy + dx) * 16)[:, :, None]
    rgb = np.where(ground[:, :, None], land, sea)
    rgb[np.abs(dist + 2) < 0.5] = [209, 249, 223]
    art = Image.fromarray(np.clip(rgb, 0, 255).astype("uint8")).resize(
        (2 * W, 2 * H), Image.Resampling.BICUBIC
    )
    draw = ImageDraw.Draw(art, "RGBA")
    for _ in range(2800):
        xx = rng.randrange(W)
        yy = rng.randrange(H)
        if dist[yy, xx] < -15:
            w = rng.randint(2, 9)
            line([(xx - w, yy), (xx, yy - 1), (xx + w, yy)], (151, 242, 246, 53), 0.6)
    for _ in range(10000):
        xx = rng.randrange(W)
        yy = rng.randrange(H)
        if dist[yy, xx] > 8:
            line([(xx, yy), (xx + 3, yy - 1)], (255, 247, 164, 80), 0.7)

    def mountain(x, y, w, ice=False, lava=False):
        h = w * rng.uniform(0.95, 1.5)
        if lava:
            h = w * 1.12
        peak = (x, y - h)
        left = (x - w, y)
        right = (x + w, y)
        ell(x + 3, y, w, 3, (50, 51, 39, 68))
        base, lit, shade = (
            ("6c8086", "fff9e3", "98bed1") if ice else ("80644a", "e9c188", "9a785c")
        )
        if lava:
            base, lit, shade = "4b3747", "a96349", "664153"
        poly(
            [
                left,
                (x - w * 0.54, y - h * 0.5),
                peak,
                (x + w * 0.45, y - h * 0.63),
                right,
                (x + w * 0.45, y - 1),
                (x, y + 2),
            ],
            "#" + base,
        )
        poly(
            [
                left,
                peak,
                (x - w * 0.22, y - h * 0.38),
                (x - w * 0.41, y - h * 0.35),
                (x - w * 0.37, y - h * 0.18),
            ],
            "#" + lit,
        )
        poly(
            [peak, (x + w * 0.45, y - h * 0.63), right, (x + w * 0.42, y - h * 0.19)],
            "#" + shade,
        )
        for t in (0.25, 0.45, 0.66):
            line(
                [
                    (x - w * t, y - h * (1 - t)),
                    (x - w * t * 0.88, y - h * (1 - t) + w * 0.13),
                ],
                (86, 62, 52, 124),
                0.7,
            )
        if ice or w > 24:
            poly(
                [
                    peak,
                    (x + w * 0.46, y - h * 0.6),
                    (x + w * 0.19, y - h * 0.69),
                    (x + 0.05 * w, y - h * 0.55),
                    (x - w * 0.1, y - h * 0.76),
                    (x - w * 0.39, y - h * 0.61),
                ],
                "#f5f6df",
            )
        if lava:
            ell(x, y - h + 3, w * 0.27, w * 0.105, "#49283b")
            ell(x, y - h + 4, w * 0.25, w * 0.05, "#ffb23f")
            line(
                [
                    (x, y - h + 4),
                    (x + w * 0.18, y - h * 0.68),
                    (x + w * 0.12, y - h * 0.57),
                    (x + w * 0.53, y - h * 0.2),
                ],
                "#ff692d",
                2,
            )

    peaks = []
    for name, pts in D["ridges"].items():
        for p, q in zip(pts, pts[1:]):
            for t in np.arange(0, 1, 11 / math.dist(p, q)):
                xx = int(p[0] + t * (q[0] - p[0]) + rng.gauss(0, 14))
                yy = int(p[1] + t * (q[1] - p[1]) + rng.gauss(0, 13))
                if dist[yy, xx] > 15:
                    peaks.append(
                        (xx, yy, rng.uniform(9, 27), yy < 210 or xx < 200, False)
                    )
    for xx, yy in [(1395, 253), (1497, 341), (1385, 148)]:
        peaks.append((xx, yy, 31 if yy == 253 else 15, False, True))
    for _ in range(21000):
        xx = rng.randrange(W)
        yy = rng.randrange(H)
        if dist[yy, xx] < 8 or trees[yy, xx] + low[yy, xx] * 0.25 + a[
            yy, xx
        ] * 0.21 < rng.uniform(0.46, 1.5):
            continue
        h = rng.uniform(4, 9)
        ell(xx + 1, yy, 4, 2, (18, 64, 57, 94))
        if yy < 300:
            poly([(xx - 4, yy), (xx, yy - h * 1.8), (xx + 4, yy)], "#215658")
            poly([(xx - 4, yy - 1), (xx, yy - h * 1.8), (xx, yy - 2)], "#78a977")
        else:
            ell(xx, yy - h * 0.5, h * 0.6, h * 0.7, "#205e50")
            ell(
                xx - 1,
                yy - h * 0.7,
                h * 0.53,
                h * 0.51,
                rng.choice(["#41834c", "#5a974a", "#387d48"]),
            )
            ell(xx - 2, yy - h * 0.89, h * 0.29, h * 0.22, "#93b856")
    for peak in sorted(peaks, key=lambda a: a[1]):
        mountain(*peak)
    for name, pts in D["rivers"].items():
        for n, (p, q) in enumerate(zip(pts, pts[1:])):
            path = polyline([p, q], 0.105)
            w = 2 + min(6, n * 0.68)
            if name == "Ramo Oeste":
                w += 3
            line(path, "#427866", w + 2)
            line(path, "#4ab1c3", w)
            line(path, "#9ee3d3", 1)
    for r in D["routes"]:
        road = route(r)
        if r["mode"] == "trilha":
            line(road, (92, 52, 29, 192), 4.5)
            line(road, "#ffe0a4", 2.6)
        else:
            for p, q in zip(road, road[1:]):
                for t in np.arange(0, 1, 9 / math.dist(p, q)):
                    xx = p[0] + t * (q[0] - p[0])
                    yy = p[1] + t * (q[1] - p[1])
                    ell(xx, yy, 2, 2, "#334258")
                    ell(
                        xx,
                        yy,
                        1.35,
                        1.35,
                        "#c8fef9" if r["mode"] == "mar" else "#fac3fd",
                    )
    for k, p in P.items():
        xx, yy = p["xy"]
        city = p["kind"] == "cidade"
        ell(xx + 2, yy + 1, 18 if city else 11, 5, (46, 53, 39, 122))
        for dx, dy, h in (
            [(-11, -4, 9), (11, -4, 8), (0, -7, 15), (-6, 1, 7), (6, 1, 8)]
            if city
            else [(-5, 0, 8), (5, 1, 6)]
        ):
            x = xx + dx
            y = yy + dy
            poly([(x - 5, y), (x - 5, y - h), (x + 5, y - h), (x + 5, y)], "#654639")
            poly(
                [(x - 4, y - 1), (x - 4, y - h), (x + 1, y - h), (x + 1, y - 1)],
                "#ffebba",
            )
            poly(
                [(x + 1, y - 1), (x + 1, y - h), (x + 4, y - h), (x + 4, y - 1)],
                "#ce9768",
            )
            poly([(x - 6, y - h + 1), (x, y - h - 5), (x + 6, y - h + 1)], "#812e33")
            poly(
                [(x - 6, y - h), (x, y - h - 5), (x + 2, y - h)],
                "#fa5b3c" if city or k == "cedro" else "#496f94",
            )
            line([(x - 2, y - 2), (x - 2, y - 4)], "#423836", 1.6)
    return art


if __name__ == "__main__":
    terrain().save(DATA / "relevo.png")
