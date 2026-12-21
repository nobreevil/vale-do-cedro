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
    m.polygon(polyline(D["coast"], 0.105, True), 255)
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

    sea[:] = [31, 62, 77]
    tint(sea, [36, 111, 128], (z + 135) / 116)
    tint(sea, [69, 165, 161], (z + 31) / 29)
    tint(sea, [164, 246, 222], (z + 8) / 6)
    sea += (
        (np.sin(z * 0.28 + low * 0.6) + 1) ** 10 * 0.012 + low * 3 + b + grain * 1.6
    )[:, :, None]
    land = np.zeros_like(sea)
    land[:] = [178, 182, 100]

    def zone(cx, cy, rx, ry):
        return np.clip(
            (1 - ((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2 + low * 0.13 + a * 0.06)
            * 2.4,
            0,
            1,
        )

    trees = (
        zone(375, 360, 127, 93)
        + zone(718, 384, 147, 71)
        + zone(780, 635, 178, 78)
        + zone(1115, 453, 120, 94)
        + zone(342, 573, 146, 90) * 0.7
        + zone(1050, 196, 148, 75)
    )
    tint(land, [49, 119, 68], trees * 0.77)
    tint(land, [120, 91, 71], zone(185, 248, 105, 172) * 0.63)
    tint(land, [225, 166, 107], zone(596, 224, 241, 115) * 0.85)
    tint(land, [132, 106, 118], zone(1297, 334, 140, 134) * 0.65)
    tint(land, [178, 229, 234], zone(641, 855, 149, 91))
    tint(land, [120, 79, 69], zone(343, 838, 131, 91))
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
    peaks.extend(
        [
            (335, 846, 32, False, True),
            (603, 863, 23, True, False),
            (690, 856, 22, True, False),
        ]
    )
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
            if name == "Cerulean":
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

    # Timber causeway joins the two headlands of the Cycling Road.
    bridge = [(590, 618), (566, 706), (673, 686)]
    line(bridge, "#492d2b", 10)
    line(bridge, "#cf9450", 7)
    for a, b in zip(bridge, bridge[1:]):
        steps = math.ceil(math.dist(a, b) / 4)
        dx = (b[0] - a[0]) / steps
        dy = (b[1] - a[1]) / steps
        for j in range(steps):
            x = a[0] + j * dx
            y = a[1] + j * dy
            line([(x - dy, y + dx), (x + dy, y - dx)], "#81503a", 1)
            if j % 4 == 0:
                for side in (1, -1):
                    ell(x + side * dy, y - side * dx, 2, 2, "#492d2b")
                    ell(x + side * dy, y - side * dx - 1, 1, 1, "#fbe095")

    def tower(x, y, w, h, c, flag=False):
        dark = "#432935"

        def block(a, b, r, t, col):
            draw.rectangle(
                (round(2 * a), round(2 * b), round(2 * r), round(2 * t)), fill=col
            )

        block(x - w, y - h, x + w, y, dark)
        block(x - w + 1, y - h, x + w - 1, y - 1, "#f7dda4")
        block(x + 1, y - h, x + w - 1, y - 1, "#aa795c")
        for i in range(3, h - 2, 6):
            line([(x - w + 1, y - i), (x + w - 1, y - i)], (109, 66, 45, 68), 0.6)
        block(x - 2, y - h + 4, x, y - h + 9, dark)
        block(x - 2, y - h + 5, x - 1, y - h + 7, "#ffbe48")
        poly(
            [(x - w - 2, y - h + 1), (x, y - h - w * 1.85), (x + w + 2, y - h + 1)],
            dark,
        )
        poly([(x - w - 1, y - h), (x, y - h - w * 1.55), (x + w, y - h)], c)
        poly(
            [(x - w, y - h), (x, y - h - w * 1.6), (x - w * 0.28, y - h)],
            (255, 222, 160, 110),
        )
        if flag:
            top = y - h - w * 1.85
            line([(x, top), (x, top - 11)], dark, 1.3)
            poly(
                [
                    (x + 1, top - 11),
                    (x + 15, top - 9),
                    (x + 9, top - 6),
                    (x + 12, top - 4),
                    (x + 1, top - 5),
                ],
                c,
            )
            line([(x + 1, top - 11), (x + 15, top - 9)], "#ffe0a3", 0.9)

    def ship(x, y):
        line([(x - 30, y + 4), (x - 6, y + 6), (x + 26, y + 3)], "#cde3ce", 1.2)
        poly(
            [(x - 23, y - 8), (x + 23, y - 8), (x + 11, y + 2), (x - 15, y + 2)],
            "#482a32",
        )
        line([(x - 19, y - 5), (x + 16, y - 5)], "#d49046", 2)
        for dx, h in [(-10, 26), (4, 40)]:
            line([(x + dx, y - 5), (x + dx, y - h - 5)], "#4b2b22", 2)
            poly(
                [(x + dx + 1, y - h), (x + dx + 15, y - 12), (x + dx + 2, y - 12)],
                "#fff2c3",
            )
            poly(
                [(x + dx, y - h - 6), (x + dx + 12, y - h - 5), (x + dx, y - h - 1)],
                "#dc4337",
            )

    for x, y in [(460, 774), (1181, 830)]:
        ship(x, y)
    # Three masts, cream sails and a red pennant in Vermilion's harbour.
    ship(986, 578)
    ship(960, 578)
    line([(934, 570), (1010, 570)], "#55302d", 3)
    for x in range(942, 1004, 6):
        ell(x, 574, 1, 1, "#ffeab0")
    for k, place in P.items():
        x, y = place["xy"]
        c = {
            "saffron": "#d58a18",
            "vermilion": "#cc402a",
            "pewter": "#515f72",
            "cerulean": "#187fb1",
            "lavender": "#94529c",
            "celadon": "#348253",
            "viridian": "#256459",
            "fuchsia": "#c84678",
            "indigo": "#433485",
        }.get(k, "#b22f29")
        if place["kind"] in ("ponto", "gelo", "mata"):
            continue
        if place["kind"] == "ponte":
            for j in range(9):
                line([(x - 6, 187 + j * 2), (x + 6, 187 + j * 2)], "#5d3b27", 2)
                line([(x - 5, 187 + j * 2), (x + 5, 187 + j * 2)], "#e7bc76", 1)
            continue
        if place["kind"] == "caverna":
            for w, col in [(12, "#614040"), (10, "#bf905e"), (7, "#32232c")]:
                draw.pieslice(
                    ((x - w) * 2, (y - w * 1.3) * 2, (x + w) * 2, (y + w * 1.3) * 2),
                    180,
                    360,
                    fill=col,
                )
            ell(x - 4, y - 3, 1.5, 1.5, "#ffb22d")
            continue
        grand = k in ("indigo", "saffron")
        if k in ("bill", "power"):
            tower(x, y, 7, 15, c)
            continue
        ell(x + 3, y + 1, 34, 8, (36, 32, 30, 104))
        if k == "pallet":
            for dx, dy in [(-15, -5), (16, -7), (0, 2)]:
                tower(x + dx, y + dy, 7, 13, c, dx == 0)
            continue
        tower(x, y - 4, 11, 44 if grand or k == "lavender" else 27, c, True)
        if grand:
            for i in (-1, 1):
                tower(x + i * 14, y - 4, 6, 30, c)
        for i in (-1, 1):
            tower(x + i * 21, y, 7, 19 if grand else 13, c)
        poly([(x - 19, y), (x - 19, y - 12), (x + 19, y - 12), (x + 19, y)], "#9b6445")
        for j in range(-18, 19, 5):
            line([(x + j, y - 10), (x + j, y - 14)], "#f1d6a2", 3)
        line([(x - 18, y - 10), (x + 18, y - 10)], "#f9dfab", 2)
        ell(x, y - 5, 5, 5, "#372634")
        line([(x, y), (x, y - 5)], "#372634", 10)
        if k == "celadon":
            for j in (-27, -13, 15, 27):
                ell(x + j, y, 4, 4, "#327046")
    return art


if __name__ == "__main__":
    terrain().save(DATA / "relevo.png")
