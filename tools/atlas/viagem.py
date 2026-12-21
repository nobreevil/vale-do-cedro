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


def chart():
    a = ART.copy()
    d = ImageDraw.Draw(a, "RGBA")
    text(d, (90, 97), "KANTO", 94, PAPER, "serif", "lm", 4)
    text(
        d,
        (94, 181),
        "VALE DO CEDRO   /   ATLAS   01.1",
        27,
        SAND,
        anchor="lm",
        stroke=2,
    )
    compass(d, 2980, 108, 54)
    for k, p in P.items():
        x, y = p["xy"]
        badge(
            d,
            2 * x,
            2 * y + 33,
            p["name"],
            22,
            SAND if p["kind"] == "cidade" else PAPER,
        )
    for s, x, y in [
        ("MAR DE AREIA", 282, 380),
        ("ESPINHA DE PEDRA", 410, 458),
        ("SERRA DA GEADA", 756, 100),
        ("TERRAS ALTAS", 557, 192),
        ("SERRA DO CRISTAL", 645, 315),
        ("RIO CEDRO", 579, 590),
        ("VÁRZEA", 567, 698),
        ("COSTA DA LUA", 817, 814),
        ("MATA DAS CHUVAS", 1087, 527),
        ("SERRA DO TROVÃO", 1084, 244),
        ("AGULHAS", 92, 398),
        ("BRASA", 1420, 476),
        ("CORAIS", 1314, 862),
        ("LAGO DO ESPELHO", 790, 296),
        ("LAGO DA LUA", 953, 545),
        ("CAMPOS DO POENTE", 359, 679),
    ]:
        text(
            d,
            (x * 2, y * 2),
            s,
            22 if "LAGO" in s or "RIO" in s else 26,
            PAPER,
            "serif",
            stroke=3,
        )
    for s, (x, y), _ in D["expansion"]:
        text(d, (max(195, x * 2), y * 2 - 67), "↗  " + s.upper(), 24, ICE, stroke=3)
    d.rounded_rectangle(
        (62, 1699, 1120, 1941), 22, fill=(11, 36, 47, 224), outline=SAND, width=2
    )
    text(
        d,
        (100, 1751),
        "PLANO GEOGRÁFICO    /    204.800 × 128.000 px",
        30,
        SAND,
        anchor="lm",
    )
    for i, (s, c) in enumerate(
        [("Trilha", SAND), ("Galeria", PINK), ("Rota marítima", ICE)]
    ):
        x = 105 + i * 295
        if i:
            for j in range(6):
                d.ellipse((x + 14 * j, 1816, x + 14 * j + 7, 1823), fill=c)
        else:
            d.line((x, 1820, x + 78, 1820), fill=c, width=6)
        text(d, (x + 98, 1819), s, 28, anchor="lm")
    d.line((106, 1873, 106, 1890, 306, 1890, 306, 1873), fill=PAPER, width=4)
    text(
        d, (340, 1886), "12.800 px   •   1 min 20 s a pé em linha reta", 26, anchor="lm"
    )
    a.save(DATA / "kanto.png")


# Center, horizontal span, title, caption, labels and highlighted itinerary.
pages = [
    (
        800,
        500,
        1600,
        "Kanto • Vale do Cedro",
        "Um continente, três arquipélagos e 21 ilhas. O ponto dourado marca a vila inicial.",
        "cedro neve ocre porto brasa sul",
        "",
    ),
    (
        800,
        500,
        1600,
        "O caminho que já existe",
        "Da praça, a ponte sul leva à trilha. A leste ficam o Salto e a entrada da Gruta de Cristal.",
        "",
        "",
    ),
    (
        608,
        465,
        401,
        "Do pomar às nascentes",
        "O canal leva água ao pomar. A trilha sobe até a nascente e a pedreira dá acesso à gruta por cima.",
        "cedro alto pomar cristal",
        "pomar cedro alto cristal cedro",
    ),
    (
        680,
        662,
        610,
        "O rio chega ao mar",
        "Ao sul do Cedro, o terreno alaga. Depois das passarelas de Junco vêm o estuário, a vila de pesca e a costa.",
        "cedro pomar junco foz porto prado ponte",
        "cedro pomar junco foz porto",
    ),
    (
        351,
        452,
        692,
        "A oeste da serra",
        "Os ventos úmidos vêm do leste. Atrás da serra, os pastos dão lugar a um oásis e aos cânions de Barro Alto.",
        "prado lago ocre pomar oeste pinho",
        "pomar prado lago ocre",
    ),
    (
        702,
        220,
        612,
        "Nas alturas de Kanto",
        "Pinhal é o último abrigo antes da neve. O degelo alimenta o Lago do Espelho e o rio Prata.",
        "pinho neve prata alto",
        "pinho neve prata",
    ),
    (
        945,
        431,
        590,
        "Dois caminhos para o sul",
        "De Cidade Prata, siga pelos lagos até Três Pontes ou cruze a serra até Ferrária. As duas rotas chegam a Copa Alta.",
        "prata ferro ponte mata cristal",
        "prata ponte mata ferro prata",
    ),
    (
        1280,
        312,
        640,
        "As ilhas de Brasa",
        "A Vila da Vela protege o embarque para Caldeira. Sete ilhas vulcânicas acompanham a falha da serra.",
        "brasa vela ferro",
        "vela brasa brasa",
    ),
    (
        1200,
        750,
        800,
        "Por dentro dos recifes",
        "Oito ilhas cercam uma lagoa rasa. Uma rota passa por Coralina. A outra contorna os recifes pelo sul.",
        "coral sul porto mata",
        "porto coral sul coral",
    ),
    (
        335,
        317,
        670,
        "O farol das Agulhas",
        "Uma estrada liga Lago Fundo ao Porto do Poente. Dali, o farol de Ponta Fria orienta a travessia entre seis ilhas.",
        "agulha oeste lago ocre",
        "lago oeste agulha agulha",
    ),
    (
        800,
        500,
        1600,
        "Espaço para crescer",
        "O passo ao norte e os mares a oeste e ao sul ficam reservados para futuras regiões.",
        "cedro neve porto brasa",
        "",
    ),
    (
        800,
        500,
        1600,
        "Atlas de Kanto • proposta 1.1",
        "11 cidades e 11 vilas. Em dourado, as trilhas. Em lilás, as galerias. Em azul, as rotas marítimas.",
        "",
        "",
    ),
]


def section(i):
    x, y, w, title, desc, labels, trip = pages[i]
    h = w * 0.625
    l = x - w / 2
    t = y - h / 2

    def at(q):
        return (round((q[0] - l) * 1440 / w), round((q[1] - t) * 1440 / w))

    a = Image.new("RGB", (1440, 1080), INK)
    a.paste(
        ART.resize(
            (1440, 900),
            Image.Resampling.LANCZOS,
            box=(l * 2, t * 2, (l + w) * 2, (t + h) * 2),
        )
    )
    d = ImageDraw.Draw(a, "RGBA")
    if i == 11:
        a.paste(
            Image.open(DATA / "kanto.png").resize((1440, 900), Image.Resampling.LANCZOS)
        )
    elif i == 1:
        for j, (file, label) in enumerate(
            [
                ("praca_norte", "01   Praça do Cedro"),
                ("cedro", "02   Ponte e trilha"),
                ("queda", "03   Salto do Cedro"),
                ("gruta", "04   Gruta de Cristal"),
            ]
        ):
            im = (
                Image.open(ROOT / "assets/maps" / (file + ".png"))
                .convert("RGB")
                .resize((716, 477), Image.Resampling.LANCZOS)
            )
            x = j % 2 * 724
            y = j // 2 * 453
            a.paste(im.crop((0, 0, 716, 447)), (x, y))
            badge(d, x + 358, y + 396, label, 29)
    else:
        compass(d, 1360, 95, 37)
        if i == 0:
            for name, x, y in [
                ("Agulhas", 139, 386),
                ("Brasa", 1300, 459),
                ("Corais", 1195, 849),
            ]:
                text(d, (x, y), name, 35, PAPER, "it", stroke=3)
        if i == 10:
            for s, q, _ in D["expansion"]:
                x, y = at(q)
                badge(d, max(182, x), y - 23, "↗   " + s, 26, ICE)
        if i in (2, 3, 4, 5, 6):
            tag, x, y = {
                2: ("Gruta de Cristal", 576, 484),
                3: ("Várzea", 556, 681),
                4: ("Espinha de Pedra", 424, 413),
                5: ("Lago do Espelho", 792, 298),
                6: ("Lago da Lua", 951, 561),
            }[i]
            xx, yy = at((x, y))
            text(
                d,
                (xx + 96 if i == 2 else xx, yy + 54 if i == 2 else yy),
                tag,
                27,
                PAPER,
                "it",
                stroke=3,
            )
    d.rectangle((0, 900, 1440, 1080), INK)
    d.line((0, 900, 1440, 900), fill=SAND, width=3)
    text(d, (48, 946), title, 43, SAND, "serif", "lm")
    text(d, (1390, 947), f"{i+1:02}  /  {len(pages)}", 26, ICE, anchor="rm")
    words = desc.split()
    lines = [""]
    for word in words:
        if d.textlength(lines[-1] + " " + word, font(31)) > 1330:
            lines.append("")
        lines[-1] = (lines[-1] + " " + word).strip()
    assert len(lines) <= 2
    for j, s in enumerate(lines):
        text(d, (49, 1001 + j * 42), s, 31, anchor="lm")
    layer = Image.new("RGBA", a.size)
    d = ImageDraw.Draw(layer)
    if i not in (1, 11):
        badge(d, 190, 45, "01.1    /    GEOGRAFIA", 23, SAND)
    for k in labels.split():
        x, y = at(P[k]["xy"])
        if k == "cedro":
            d.ellipse(
                (x - 14, y - 14, x + 14, y + 14), fill="#ffbd36", outline=PAPER, width=4
            )
        ny = y + (37 if w > 750 else 45)
        if k == "cedro" and i == 2:
            ny = y - 84
        if ny > 862:
            ny = y - 87
        if k == "cedro" and i == 3:
            ny = y + 55
        n = 28 if w < 1000 else 26
        rad = d.textlength(P[k]["name"], font(n)) * 0.5 + 25
        badge(
            d,
            min(1440 - rad, max(rad, x)),
            ny,
            P[k]["name"],
            n,
            SAND if k == "cedro" else PAPER,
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
        out = ROOT / "previews" / "atlas-kanto.mp4"
        fps = 20
        duration = 7
        cmd = (
            f"ffmpeg -y -v error -f rawvideo -pix_fmt rgb24 -s 1440x1080 -r {fps} -i - -stream_loop -1 -i".split()
            + [str(ROOT / "assets/audio/cedros.wav")]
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
