"""Run with blender -b -t 4 -P tools/world/harbor.py. Orthographic stage plates."""

import bpy as b
import bmesh
from math import sin, cos, radians, pi
from mathutils import Vector, Euler
from random import Random
from pathlib import Path
from functools import lru_cache

out = Path(__file__).resolve().parents[2] / "assets/maps/studies"
out.mkdir(exist_ok=True)
sc = b.context.scene
b.ops.wm.read_factory_settings(use_empty=True)
sc = b.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = 14
sc.cycles.max_bounces = 3
sc.cycles.use_denoising = False
sc.render.resolution_x = sc.render.resolution_y = 2400
sc.render.resolution_percentage = 100
sc.world = b.data.worlds.new("Sky")
sc.world.color = (0.48, 0.65, 0.91)
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
b.ops.object.camera_add()
cam = sc.camera = b.context.object
cam.data.type = "ORTHO"
cam.data.ortho_scale = 40
b.ops.object.light_add(type="SUN")
sun = b.context.object
sun.data.angle = 0.12
wood = "733c25"
oak = "bc713a"
cream = "ffedc1"
navy = "20384e"
gold = "ffbf38"
red = "ed4936"
green = ["2a773e", "5da529", "9dc739", "438e36"]
verts = []
faces = []
ids = []
palette = {}


def mesh(pos, size, col, vs, fs, rot=(0, 0, 0)):
    mat = Euler(rot).to_matrix()
    offset = len(verts)
    verts.extend(
        Vector(pos) + mat @ Vector([a * s for a, s in zip(v, size)]) for v in vs
    )
    faces.extend([[offset + i for i in f] for f in fs])
    ids.extend([palette.setdefault(col, len(palette))] * len(fs))


def box(x, y, z, w, d, h, c, a=0, t=0):
    mesh(
        (x, y, z),
        (w, d, h),
        c,
        [
            (i - 0.5, j - 0.5, k - 0.5)
            for k in range(2)
            for j in range(2)
            for i in range(2)
        ],
        [
            (0, 2, 3, 1),
            (4, 5, 7, 6),
            (0, 1, 5, 4),
            (3, 2, 6, 7),
            (2, 0, 4, 6),
            (1, 3, 7, 5),
        ],
        (a, 0, t),
    )


def tube(x, y, z, r, h, c, top=1, n=12, a=0):
    vs = [
        (cos(i * 2 * pi / n) * s, sin(i * 2 * pi / n) * s, k - 0.5)
        for k, s in enumerate((1, top))
        for i in range(n)
    ]
    fs = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)] + [
        list(reversed(range(n))),
        list(range(n, 2 * n)),
    ]
    mesh((x, y, z), (r, r, h), c, vs, fs, (a, 0, 0))


@lru_cache(None)
def ico(n):
    m = bmesh.new()
    bmesh.ops.create_icosphere(m, subdivisions=n, radius=1)
    m.verts.index_update()
    return [v.co.copy() for v in m.verts], [[v.index for v in f.verts] for f in m.faces]


def ball(x, y, z, w, d, h, c, n=1):
    mesh((x, y, z), (w, d, h), c, *ico(n), (0, 0, R.random() * 6))


def tree(x, y):
    h = R.uniform(3.3, 5.8)
    tube(x, y, h * 0.24, 0.22, h * 0.48, wood, 0.65, 8)
    if not E:
        for j in range(3):
            tube(
                x,
                y,
                h * (0.55 + 0.2 * j),
                h * (0.29 - 0.047 * j),
                h * 0.55,
                green[j],
                0.05,
                9,
            )
    else:
        for j in range(8):
            ball(
                x + 0.95 * cos(j * 2.4),
                y + 0.9 * sin(j * 2.4),
                h * 0.55 + j * 0.235,
                1.45,
                1.3,
                1.45,
                green[j // 3],
                2,
            )
        for j in range(12):
            a = R.random() * 6.28
            ball(
                x + 2 * cos(a),
                y + 1.96 * sin(a),
                h * 0.6 + R.random(),
                0.15,
                0.15,
                0.17,
                "ff6829",
                2,
            )


def fence(x, y, m):
    for i in range(m + 1):
        box(x + i, y, 0.42, 0.15, 0.15, 0.85, cream)
        tube(x + i, y, 0.89, 0.135, 0.13, oak, 0.22, 4)
    for z in (0.25, 0.65):
        box(x + m / 2, y, z, m, 0.09, 0.11, oak)


def blooms(x, y):
    for _ in range(10):
        u = x + R.uniform(-0.49, 0.49)
        v = y + R.uniform(-0.25, 0.25)
        ball(u, v, 0.2, 0.23, 0.18, 0.28, R.choice(green))
        ball(
            u, v, 0.46, 0.135, 0.13, 0.14, R.choice([gold, "fff7d4", red, "eb76a9"]), 2
        )


def emblem(x, y, z):
    tube(x, y, z, 0.57, 0.15, navy, 1, 32, pi / 2)
    for i, c in enumerate([red, cream]):
        pts = [(0, 0, 0)] + [
            (cos(j * pi / 16), 0, (-1) ** i * sin(j * pi / 16)) for j in range(17)
        ]
        mesh(
            (x, y - 0.09, z + 0.035 * (-1) ** i),
            (0.49, 1, 0.46),
            c,
            pts,
            [list(range(18))[:: (-1) ** i]],
        )
    for j, c in enumerate([navy, cream]):
        tube(x, y - 0.12 - j * 0.05, z, 0.165 - j * 0.06, 0.05, c, 1, 20, pi / 2)


def house(x, y, shop=False):
    w = 6 if not shop else 5
    h = 3.15 if not E else 3.85
    roofs = (
        ["15608a", "2675a0", "3182ae", "206e95"]
        if not shop
        else ["af3226", "d6422e", "e55a35"]
    )
    box(x, y + 2, h / 2, w, 4, h, cream)
    for z in (0.17, h - 0.15):
        box(x, y + 2, z, w + 0.14, 4.14, 0.32, wood)
    for u in (-w / 2 + 0.08, -0.83, 0.83, w / 2 - 0.08):
        box(x + u, y - 0.05, h / 2, 0.16, 0.18, h, oak)
    for u in [-1, 1]:
        a = x + u * (w / 4 + 0.34)
        box(a, y - 0.11, 1.59, 1.15, 0.15, 1.48, wood)
        for i in (-1, 1):
            for j in (-1, 1):
                box(
                    a + i * 0.245,
                    y - 0.2,
                    1.6 + j * 0.29,
                    0.42,
                    0.08,
                    0.5,
                    "ffb142" if E else "69cbe0",
                )
            box(a + i * 0.68, y - 0.19, 1.59, 0.22, 0.11, 1.34, roofs[0])
        box(a, y - 0.25, 0.77, 1.42, 0.43, 0.32, oak)
        for i in range(7):
            ball(
                a - 0.53 + i * 0.176,
                y - 0.4,
                0.99,
                0.16,
                0.19,
                0.18,
                R.choice([red, gold, green[0]]),
            )
    box(x, y - 0.12, 1.1, 1.46, 0.22, 2.2, navy)
    for j in range(6):
        box(x - 0.55 + j * 0.22, y - 0.26, 1.1, 0.206, 0.12, 2.1, oak)
    for z in (0.33, 1.9):
        box(x, y - 0.35, z, 1.36, 0.095, 0.12, wood)
    ball(x + 0.44, y - 0.39, 0.92, 0.11, 0.12, 0.11, gold, 2)
    for j in range(2):
        box(
            x,
            y - 0.38 - j * 0.34,
            0.14 - 0.06 * j,
            1.99 + j * 0.28,
            0.45,
            0.22,
            "ddbc94",
        )
    for side in [-1, 1]:
        for i in range(8):
            for j in range(14):
                wid = (w + 1) / 14
                box(
                    x + (j - 6.5) * wid,
                    y + 2 + side * (2.4 - i * 0.33),
                    h + i * 0.29,
                    wid - 0.01,
                    0.55,
                    0.138,
                    R.choice(roofs),
                    -side * 0.72,
                )
        box(x, y + 2 + side * 2.47, h - 0.14, w + 1, 0.21, 0.26, navy)
    box(x, y + 2, h + 2.23, w + 1.1, 0.35, 0.28, roofs[0])
    box(x - 1.95, y + 2.8, h + 2, 0.71, 0.73, 2, "bd643b")
    box(x - 1.95, y + 2.8, h + 3, 0.86, 0.88, 0.24, cream)
    if shop:
        for j in range(14):
            box(
                x + (j - 6.5) * 0.39,
                y - 0.72,
                2.52,
                0.39,
                1.59,
                0.14,
                red if j % 2 else cream,
                0.31,
            )
    else:
        box(x, y - 0.55, 2.47, 2.34, 1.14, 0.15, navy, 0.21)
        emblem(x, y - 0.79, 3.07)
    for i in [-1, 1]:
        blooms(x + i * 1.49, y - 0.76)


def build():
    box(4, 11, -0.42, 90, 34, 0.78, "7eb641")
    box(4, -7, -0.74, 90, 4, 1, "f8c475")
    box(4, -21, -0.58, 90, 28, 0.25, "189baf")
    for i in range(140):
        x = R.uniform(-20, 27)
        y = R.uniform(-21, -7.4)
        box(x, y, -0.442, R.uniform(0.15, 1.33), 0.045, 0.012, "8cdbd6")
    for i in range(-36, 38):
        x = i * 0.58
        if abs(x - 7) < 1.65:
            continue
        ball(
            x,
            -6.3 + R.random() * 0.4,
            -0.26,
            0.53,
            0.55,
            0.52,
            R.choice(["8f7669", "b7a181", "ad8c71"]),
            2,
        )
        ball(x, -7.98 + R.random() * 0.23, -0.506, 0.49, 0.42, 0.1, "ccf1e4")
    for j in range(-12, 38):
        for i in range(-24, 36):
            if abs(j) > 3 and abs(i - 10) > 2:
                continue
            box(
                i * 0.7,
                j * 0.49,
                -0.025,
                0.68,
                0.47,
                0.05,
                R.choice(["e5c799", "efd4ab", "dcb887"]),
            )
    for j in range(15):
        box(7, -5.7 - j * 0.41, -0.035, 3, 0.4, 0.1, R.choice([wood, oak, "aa5d32"]))
    for x in (5.58, 8.42):
        for j in range(5):
            tube(x, -5.7 - j * 1.46, -0.1, 0.14, 1.18, wood)
            tube(x, -5.7 - j * 1.46, 0.31, 0.155, 0.12, cream)
    for x in range(-18, 27, 3):
        tree(x, 11 + R.random() * 2)
        if x < -7 or x > 18 or x == 9:
            tree(x, 7 + R.random() * 2)
        if x < -4 or x > 16:
            tree(x, -4)
    for x in (-4, 1, 10):
        fence(x, -3.87, 3)
        for i in range(3):
            blooms(x + i, -3.49)
    for x in ((-6.4, 17) if E else (-4.5, 4.8, 9.4, 16.8)):
        tree(x, 4.1)
    if not E:
        house(0, 3.1)
    else:
        # Lighthouse keeper's cottage and lantern gallery.
        house(0, 3.1)
        for i in range(6):
            tube(
                -3.25,
                5,
                0.73 + i * 1.4,
                1.6 - i * 0.11,
                1.41,
                red if i % 2 else cream,
                0.93,
            )
        tube(-3.25, 5, 8.41, 1.49, 0.3, navy)
        tube(-3.25, 5, 9.2, 0.89, 1.35, "ffd65c")
        for j in range(8):
            tube(
                -3.25 + 0.91 * cos(j * pi / 4),
                5 + 0.91 * sin(j * pi / 4),
                9.19,
                0.066,
                1.4,
                navy,
            )
        tube(-3.25, 5, 10.38, 1.4, 1, red, 0.04)
    house(13, 3.55, True)
    for x in (3.7, 10.2):
        tube(x, 1.96, 1.12, 0.082, 2.23, navy)
        tube(x, 1.96, 2.34, 0.19, 0.51, "ffcc56", 1.27, 6)
        tube(x, 1.96, 2.75, 0.36, 0.34, navy, 0.08, 6)
    for i in range(220):
        x = R.uniform(-12, 24)
        y = R.uniform(-5.8, -2)
        if abs(x - 7) > 2:
            ball(x, y, 0.013, 0.09, 0.08, 0.16, R.choice(green))


for E in (False, True):
    R = Random(16)
    build()
    m = b.data.meshes.new("Pallet")
    m.from_pydata(verts, [], faces)
    for col in palette:
        mat = b.data.materials.new(col)
        mat.diffuse_color = tuple(
            (int(col[i : i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)
        ) + (1,)
        m.materials.append(mat)
    m.polygons.foreach_set("material_index", ids)
    obj = b.data.objects.new("Village", m)
    sc.collection.objects.link(obj)
    angle, elev = (-12, 32) if E else (36, 47)
    cam.rotation_euler = (radians(90 - elev), 0, radians(angle))
    cam.location = Vector((4, -2, 0)) + cam.rotation_euler.to_matrix() @ Vector(
        (0, 0, 49)
    )
    sun.rotation_euler = (0.48, -1.05 if E else -0.59, -0.5)
    sun.data.energy = 8 if E else 5
    sun.data.color = (1, 0.62, 0.3) if E else (1, 0.93, 0.76)
    sc.render.filepath = str(out / ("farol.png" if E else "porto.png"))
    b.ops.render.render(write_still=True)
    b.data.objects.remove(obj, do_unlink=True)
    verts.clear()
    faces.clear()
    ids.clear()
    palette.clear()
