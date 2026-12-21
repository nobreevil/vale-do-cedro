"""Annotated chart and narrated-by-captions phone preview of the proposed geography."""

from mapa import D, DATA, ROOT, P, route, Image, ImageDraw, ImageFont, math
from functools import lru_cache
import subprocess, sys

ART = Image.open(DATA / "relevo.png").convert("RGB")
SAND = "#ffe3a1"
PAPER = "#fff9e8"
INK = "#102c38"
ICE = "#7ef0d4"
PINK = "#ffc0ee"


@lru_cache(None)
def font(n, style="sans"):
    face = {"sans": "Sans-Bold", "serif": "Serif-Bold", "it": "Serif-Italic"}[style]
    return ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVu" + face + ".ttf", n
    )


def text(d, pt, s, n, c=PAPER, style="sans", anchor="mm", stroke=0):
    d.text(
        pt,
        s,
        font=font(n, style),
        anchor=anchor,
        fill=c,
        stroke_width=stroke,
        stroke_fill=INK,
    )


def badge(d, x, y, name, n, c=PAPER):
    w = d.textlength(name, font(n)) / 2 + n * 0.45
    d.rounded_rectangle(
        (x - w, y - n * 0.79, x + w, y + n * 0.79),
        n * 0.4,
        fill=(11, 36, 47, 230),
        outline=c,
        width=max(1, n // 16),
    )
    text(d, (x, y - 1), name, n, c)


def compass(d, x, y, r):
    d.ellipse(
        (x - r, y - r, x + r, y + r), fill=(10, 39, 52, 174), outline=SAND, width=2
    )
    for i in range(8):
        a = i * math.pi / 4

        def pt(l, b):
            return x + r * l * math.cos(b), y + r * l * math.sin(b)

        for sign, c in [(1, SAND), (-1, "#bf8952")]:
            d.polygon(
                [
                    (x, y),
                    pt(1.12 if i % 2 == 0 else 0.68, a),
                    pt(0.23, a + 0.72 * sign),
                ],
                fill=c,
            )
    d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=INK)
    text(d, (x, y - r - 23), "N", round(r * 0.58), PAPER, "serif", stroke=2)


# Coordinates are offsets in chart units. The complete chart shows the
# numbered routes, while each close-up labels just the places on its path.
NUMBERS = [
    (367, 548),
    (365, 414),
    (481, 269),
    (739, 264),
    (901, 321),
    (924, 461),
    (798, 395),
    (1090, 422),
    (1110, 256),
    (1297, 356),
    (1123, 498),
    (1288, 556),
    (1188, 620),
    (1108, 664),
    (973, 690),
    (603, 406),
    (568, 551),
    (661, 689),
    (821, 793),
    (499, 878),
    (385, 748),
    (278, 485),
    (199, 396),
    (915, 209),
    (999, 154),
]
TOWNS = "pallet viridian pewter cerulean lavender vermilion celadon saffron fuchsia cinnabar indigo"


def border(d, w, h):
    for n, c in [(6, "#704725"), (10, "#efca86"), (15, "#bf9764")]:
        d.rectangle((n, n, w - n, h - n), outline=c, width=2)
    for x in (20, w - 20):
        for y in (20, h - 20):
            d.polygon(
                [(x, y - 10), (x + 10, y), (x, y + 10), (x - 10, y)],
                fill=SAND,
                outline=INK,
            )


def shield(d, x, y, n, r=18):
    d.polygon(
        [
            (x - r, y - r),
            (x + r, y - r),
            (x + r, y + r * 0.45),
            (x, y + r * 1.35),
            (x - r, y + r * 0.45),
        ],
        fill="#6f2824",
        outline=SAND,
        width=2,
    )
    text(d, (x, y), str(n), round(r * 1.23), PAPER)


def chart():
    a = ART.copy()
    d = ImageDraw.Draw(a, "RGBA")
    border(d, *a.size)
    text(d, (65, 101), "KANTO", 97, SAND, "serif", "lm", 5)
    text(
        d,
        (71, 195),
        "CARTA DE VIAGEM   •   ROTAS 1 A 25",
        29,
        PAPER,
        anchor="lm",
        stroke=3,
    )
    compass(d, 3000, 172, 81)
    for n, (x, y) in enumerate(NUMBERS):
        shield(d, 2 * x, 2 * y, n + 1)
    for k in TOWNS.split():
        x, y = P[k]["xy"]
        badge(d, 2 * x, 2 * y + 36, P[k]["name"], 27, SAND)
    for k in "victory forest moon rock seafoam cave power bill safari dig".split():
        x, y = P[k]["xy"]
        dx, dy = {
            "cave": (-25, -20),
            "moon": (0, -30),
            "forest": (0, -4),
            "power": (-32, 12),
            "dig": (10, -20),
            "safari": (0, -2),
            "bill": (42, 17),
        }.get(k, (0, 20))
        text(d, ((x + dx) * 2, (y + dy) * 2), P[k]["name"], 25, PAPER, "it", stroke=4)
    text(d, (2362, 1706), "S.S. Anne", 38, PAPER, "it", stroke=4)
    d.rounded_rectangle(
        (2090, 1750, 3100, 1935), 22, fill=(11, 36, 47, 226), outline=SAND, width=2
    )
    for i, (s, c) in enumerate(
        [("Estrada", SAND), ("Túnel", PINK), ("Navegação", ICE)]
    ):
        x = 2140 + i * 309
        if i:
            for j in range(6):
                d.ellipse((x + 14 * j, 1804, x + 14 * j + 7, 1811), fill=c)
        else:
            d.line((x, 1808, x + 78, 1808), fill=c, width=6)
        text(d, (x + 98, 1808), s, 28, anchor="lm")
    text(
        d,
        (2140, 1883),
        "Escala proposta     •     204.800 × 128.000 px",
        30,
        SAND,
        anchor="lm",
    )
    a.save(DATA / "kanto.png")


pages = [
    (
        800,
        500,
        1600,
        "Kanto medieval",
        "De Pallet à Liga Pokémon. As cidades mantêm seus nomes e suas rotas ganham muralhas, moinhos e navios a vela.",
        TOWNS,
        "",
    ),
    (
        360,
        532,
        492,
        "Pallet  •  Rota 1",
        "No laboratório do Professor Carvalho, pergaminhos registram os Pokémon da região. A estrada ao norte leva a Viridian.",
        "pallet viridian",
        "pallet viridian",
    ),
    (
        379,
        352,
        568,
        "Viridian  •  Rota 2",
        "A floresta separa os portões de Viridian das pedreiras de Pewter. A luz das lanternas marca o caminho entre os troncos.",
        "viridian forest pewter",
        "viridian forest tunnel pewter",
    ),
    (
        634,
        237,
        812,
        "Pewter  •  Rotas 3 e 4",
        "Os fósseis do museu dão pistas sobre o Monte Lua. A trilha passa pelas minas e desce até os canais de Cerulean.",
        "pewter moon cerulean",
        "pewter moon cerulean",
    ),
    (
        963,
        217,
        562,
        "Cerulean  •  Rotas 24 e 25",
        "A Ponte Nugget cruza o rio. Na casa de Bill, um sistema de cartas e mensageiros liga os depósitos das cidades.",
        "cerulean bridge bill cave",
        "cerulean bridge bill",
    ),
    (
        881,
        404,
        675,
        "Saffron e Vermilion  •  Rotas 5 e 6",
        "A passagem subterrânea contorna Saffron. No porto de Vermilion, o S.S. Anne é um grande veleiro de três conveses.",
        "cerulean saffron vermilion dig",
        "cerulean vermilion",
    ),
    (
        1113,
        302,
        626,
        "Lavender  •  Rotas 9 e 10",
        "A trilha segue para o Túnel Rochoso. Ao sair, os viajantes avistam a Torre Pokémon e ouvem os sinos de Lavender.",
        "cerulean rock lavender power",
        "cerulean powergate rock lavender",
    ),
    (
        966,
        393,
        815,
        "Celadon e Saffron  •  Rotas 7 e 8",
        "Os artesãos da Silph Co. fabricam Poké Bolas em Saffron. A oeste, o mercado de Celadon fica entre jardins murados.",
        "lavender saffron celadon",
        "lavender saffron celadon",
    ),
    (
        949,
        569,
        936,
        "Dois caminhos para Fuchsia",
        "As Rotas 12 a 15 contornam a costa leste. Do outro lado, as Rotas 16 a 18 cruzam uma ponte de madeira até Fuchsia.",
        "celadon lavender fuchsia safari vermilion",
        "lavender east bend coast south fuchsia cross bike celadon",
    ),
    (
        628,
        771,
        721,
        "Ilha Cinnabar  •  Rotas 19 a 21",
        "Entre as grutas geladas das Ilhas Seafoam e a Mansão Pokémon, a rota marítima fecha o circuito de volta a Pallet.",
        "fuchsia seafoam cinnabar pallet",
        "fuchsia surf seafoam cinnabar pallet",
    ),
    (
        311,
        365,
        658,
        "Planalto Índigo  •  Rotas 22 e 23",
        "A oeste de Viridian, os portões das insígnias guardam a Estrada da Vitória. A Liga Pokémon ocupa a cidadela do alto.",
        "viridian gate victory indigo",
        "viridian gate victory indigo",
    ),
    (
        800,
        500,
        1600,
        "Kanto  •  Carta de viagem",
        "O dourado indica estradas, o lilás marca túneis e o azul acompanha a navegação. Esta é a proposta para o mundo aberto.",
        "",
        "",
    ),
]


def section(i):
    x, y, w, title, desc, labels, trip = pages[i]
    h = w * 0.625
    l = max(0, min(1600 - w, x - w / 2))
    t = max(0, min(1000 - h, y - h / 2))

    def at(q):
        return (round((q[0] - l) * 1440 / w), round((q[1] - t) * 1440 / w))

    a = Image.new("RGB", (1440, 1080), INK)
    source = Image.open(DATA / "kanto.png") if i == 11 else ART
    a.paste(
        source.resize(
            (1440, 900),
            Image.Resampling.LANCZOS,
            box=(l * 2, t * 2, (l + w) * 2, (t + h) * 2),
        )
    )
    d = ImageDraw.Draw(a, "RGBA")
    if i != 11:
        border(d, 1440, 900)
    if i == 5:
        text(d, at((998, 590)), "S.S. Anne", 26, PAPER, "it", stroke=3)
    d.line((0, 900, 1440, 900), fill=SAND, width=3)
    text(d, (48, 946), title, 42, SAND, "serif", "lm")
    text(d, (1390, 947), f"{i+1:02}  /  {len(pages)}", 26, ICE, anchor="rm")
    lines = [""]
    for word in desc.split():
        if d.textlength(lines[-1] + " " + word, font(30)) > 1340:
            lines.append("")
        lines[-1] = (lines[-1] + " " + word).strip()
    assert len(lines) <= 2
    for j, s in enumerate(lines):
        text(d, (49, 1001 + j * 42), s, 30, anchor="lm")
    layer = Image.new("RGBA", a.size)
    d = ImageDraw.Draw(layer)
    if i != 11:
        compass(d, 1350, 105, 35)
        text(d, (54, 62), "KANTO", 47, SAND, "serif", "lm", 4)
        text(d, (56, 110), "ATLAS   •   1.1", 21, PAPER, anchor="lm", stroke=3)
    for k in labels.split():
        x, y = at(P[k]["xy"])
        ny = y + (33 if i == 0 else 43)
        if i == 0 and k == "indigo":
            ny += 47
        if k == "forest":
            ny = y - 43
        if k == "seafoam":
            ny = y + 66
        if k == "safari":
            ny = y - 46
        if k == "power":
            x -= 105
        if k == "bridge":
            ny = y - 59
        if k == "cave":
            x -= 86
        if k == "dig":
            x += 60
        if k == "vermilion" and i == 5:
            x -= 45
        if ny > 852:
            ny = y - 150
        n = 25 if i == 0 else 30
        rad = d.textlength(P[k]["name"], font(n)) * 0.5 + 40
        badge(
            d,
            min(1440 - rad, max(rad, x)),
            ny,
            P[k]["name"],
            n,
            SAND if k in TOWNS.split() else PAPER,
        )
    seq = trip.split()
    segments = []
    for u, v in zip(seq, seq[1:]):
        r = next(
            r for r in D["routes"] if sorted([u, v]) == sorted([r["start"], r["end"]])
        )
        path = list(map(at, route(r)))
        if r["start"] != u:
            path.reverse()
        for p, q in zip(path, path[1:]):
            segments.append(
                (
                    p,
                    q,
                    math.dist(p, q),
                    dict(trilha="#ffd153", galeria=PINK, mar=ICE)[r["mode"]],
                )
            )
    return a, layer, segments


def frame(base, layer, segments, f):
    a = base.copy()
    d = ImageDraw.Draw(a, "RGBA")
    rem = sum(s[2] for s in segments) * min(1, max(0, (f - 0.09) / 0.73))
    for p, q, length, c in segments:
        u = min(1, rem / length)
        tip = tuple(round(b + (e - b) * u) for b, e in zip(p, q))
        d.line([p, tip], INK, 11)
        d.line([p, tip], c, 6)
        rem -= length
        if rem <= 0:
            break
    if segments:
        x, y = tip
        d.ellipse(
            (x - 12, y - 12, x + 12, y + 12), fill="#fb783f", outline=PAPER, width=4
        )
    a.paste(layer, (0, 0), layer)
    d.rectangle((0, 1074, round((a.width - 1) * f), 1079), ICE)
    return a


if __name__ == "__main__":
    chart()
    shots = [section(i) for i in range(len(pages))]
    if "--check" in sys.argv:
        for i, shot in enumerate(shots):
            frame(*shot, 1).resize((480, 360)).save("/tmp/a%02d.jpg" % i)
    else:
        out = ROOT / "previews" / "kanto-medieval.mp4"
        fps = 20
        duration = 7
        cmd = (
            f"ffmpeg -y -v error -f rawvideo -pix_fmt rgb24 -s 1440x1080 -r {fps} -i - -stream_loop -1 -i".split()
            + [str(ROOT / "assets/audio/atlas_kanto.wav")]
            + f"-t {len(pages)*duration} -af volume=0.47,afade=t=in:d=1,afade=t=out:st=81:d=3 -c:v libx264 -crf 16 -threads 4 -preset veryfast -pix_fmt yuv420p -c:a aac -b:a 160k -movflags +faststart".split()
            + [str(out)]
        )
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        previous = None
        for i, shot in enumerate(shots):
            first = frame(*shot, 0)
            for k in range(fps * duration):
                f = k / (fps * duration - 1)
                im = frame(*shot, f) if shot[2] else first
                if previous and k < 8:
                    im = Image.blend(previous, im, (k + 1) / 8)
                proc.stdin.write(im.tobytes())
            previous = im
        proc.stdin.close()
        assert not proc.wait()
