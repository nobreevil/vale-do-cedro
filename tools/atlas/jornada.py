"""Travel journal preview. All specimens use the game's supplied artwork."""

from viagem import (
    ART,
    INK,
    SAND,
    ICE,
    PAPER,
    text,
    font,
    badge,
    Image,
    ImageDraw,
    ROOT,
    P,
)
from progressao import C, EDGES, pairwise
import math, subprocess, sys
from functools import lru_cache
from PIL import ImageFilter

# Itinerary, focal map tags, a single geographic decision per scene.
scenes = [
    (
        "pallet",
        "pallet",
        "pallet viridian",
        "Quatro parceiros, uma partida",
        "Depois de ajudar Lia, siga pela Rota 1. Em Viridian, a estrada da Liga já aparece a oeste.",
    ),
    (
        "pewter",
        "pewter",
        "pallet viridian forest pewter",
        "A primeira insígnia",
        "Na floresta, forme uma dupla. Contra Onix, saia da linha da investida e ataque na recuperação.",
    ),
    (
        "cerulean",
        "cerulean",
        "pewter moon cerulean",
        "Do museu às piscinas",
        "Leve a carta de Brock ao Monte Lua. Em Cerulean, desvie a corrente para reativar o moinho de Misty.",
    ),
    (
        "bill",
        "bill",
        "cerulean bridge bill",
        "O convite de Bill",
        "Cruze a Ponte Nugget e ajude Bill a recuperar as cartas do depósito. Ele oferece uma passagem no S.S. Anne.",
    ),
    (
        "vermilion",
        "vermilion",
        "cerulean saffron vermilion",
        "Um selo falso no cais",
        "A passagem subterrânea leva ao porto. No S.S. Anne, encontre a carga adulterada e ganhe uma lanterna para o Túnel Rochoso.",
    ),
    (
        "celadon",
        "celadon",
        "vermilion cerulean rock lavender celadon",
        "Siga o rastro da Equipe Rocket",
        "As pistas de Lavender levam ao mercado de Celadon. Depois de Erika, recupere o Silph Scope no esconderijo Rocket.",
    ),
    (
        "flute",
        "flute",
        "celadon saffron lavender",
        "A escolha depois de Erika",
        "Volte à Torre Pokémon com o Silph Scope. O Sr. Fuji entrega a Poké Flauta. Agora você escolhe entre Koga e Sabrina.",
    ),
    (
        "fuchsia",
        "east",
        "lavender east fuchsia",
        "O caminho de Koga",
        "Acorde Snorlax e siga a costa até a Zona Safari. A carta de Koga garante a travessia de barco mesmo sem Surf.",
    ),
    (
        "saffron",
        "south_first",
        "fuchsia lavender saffron",
        "O caminho de Sabrina",
        "Liberte os artesãos da Silph Co. e receba a lente. Se vier primeiro, Sabrina será nível 39 e Koga, nível 44.",
    ),
    (
        "cinnabar",
        "sail",
        "saffron fuchsia seafoam cinnabar",
        "A chave da mansão",
        "Volte a Fuchsia e cruze as Ilhas Seafoam com a carta de Koga. Na Mansão Pokémon, a lente revela a Chave Secreta.",
    ),
    (
        "viridian",
        "viridian",
        "cinnabar pallet viridian",
        "A volta a Pallet",
        "A Rota 21 termina em casa. O símbolo na chave denuncia Giovanni, o líder da cidade que você visitou no começo.",
    ),
    (
        "league",
        "league",
        "viridian victory indigo",
        "A Estrada da Vitória",
        "Mostre as oito insígnias na Rota 23. No Planalto Índigo, enfrente Lorelei, Bruno, Agatha e Lance em sequência.",
    ),
    (
        "rival",
        "indigo",
        "indigo victory",
        "O último duelo",
        "O rival preparou a equipe desde Pallet. Se você começou com Squirtle, o parceiro decisivo dele será Venusaur.",
    ),
    (
        "post",
        "post",
        "cerulean cave",
        "Depois do título",
        "Investigue Mewtwo na Caverna de Cerulean, dispute as revanches dos oito ginásios e defenda seu título na Liga.",
    ),
]
special = {
    "pallet": (
        "Pallet",
        "Nível 5",
        "Escolha inicial",
        "pikachu charmander squirtle bulbasaur",
    ),
    "bill": ("Casa do Bill", "Níveis 18–22", "Rotas 24 e 25", "eevee"),
    "flute": ("Lavender", "Nível 32", "Torre Pokémon", "snorlax"),
    "league": (
        "Planalto Índigo",
        "Níveis 56–64",
        "Elite dos Quatro",
        "lapras machamp gengar dragonite",
    ),
    "rival": ("Liga Pokémon", "Nível 65", "Rival de Pallet", "venusaur"),
    "post": ("Cerulean", "Níveis 65–80", "Pós-Liga", "mewtwo"),
}
colors = [
    "#5ec58c",
    "#cd9e71",
    "#58c1ef",
    "#e7b94e",
    "#ffc749",
    "#79cd65",
    "#bca4e5",
    "#ca83c3",
    "#ef7aaa",
    "#ff7749",
    "#c69864",
    "#90adff",
    "#ffcf72",
    "#b288e8",
]


@lru_cache(None)
def sprite(sid, h):
    im = Image.open(ROOT / "assets/detail/sprites" / sid / "sheet.png").convert("RGBA")
    w = im.width // 3
    tile = im.crop((0, 0, w, w))
    tile = tile.crop(
        tile.getchannel("A").point(lambda a: 255 if a > 50 else 0).getbbox()
    )
    scale = h / max(tile.size)
    return tile.resize(
        tuple(round(v * scale) for v in tile.size), Image.Resampling.LANCZOS
    )


def scene(i):
    k, path, names, heading, copy = scenes[i]
    if k in special:
        city, level, sub, group = special[k]
        ids = group.split()
    else:
        gym = C["gyms"][k]
        city = P[k]["name"]
        idx = list(C["gyms"]).index(k)
        level = "Nível " + str(C["bands"][idx + 1])
        sub = gym["leader"] + "  •  " + gym["type"]
        ids = [gym["team"][-1]]
    tint = colors[i]
    a = Image.new("RGB", (1440, 960), "#0a2029")
    d = ImageDraw.Draw(a, "RGBA")
    text(d, (48, 49), "KANTO    /    PLANO DA JORNADA", 25, SAND, anchor="lm")
    text(
        d, (1392, 49), f"1.2     •     {i+1:02} / {len(scenes)}", 24, PAPER, anchor="rm"
    )
    seq = C["paths"].get(path, [path])
    if path == "sail":
        seq = C["paths"]["return_south"] + C["paths"]["cinnabar"][1:]
    pts = []
    for u, v in pairwise(seq):
        e = EDGES[frozenset([u, v])]
        pts += [P[u]["xy"], *(e["via"] if u == e["start"] else e["via"][::-1])]
    pts += [P[seq[-1]]["xy"]]
    bounds = pts + [P[n]["xy"] for n in names.split()]
    xx, yy = zip(*bounds)
    span = max(365, (max(xx) - min(xx)) * 1.42, (max(yy) - min(yy)) * 1.92)
    left = max(0, min(1600 - span, (max(xx) + min(xx) - span) / 2))
    top = max(0, min(1000 - span * 0.75, (max(yy) + min(yy) - span * 0.75) / 2 - 10))

    def at(p):
        return (
            round(32 + (p[0] - left) * 848 / span),
            round(94 + (p[1] - top) * 848 / span),
        )

    a.paste(
        ART.resize(
            (848, 636),
            Image.Resampling.LANCZOS,
            box=(2 * left, 2 * top, 2 * (left + span), 2 * (top + span * 0.75)),
        ),
        (32, 94),
    )
    d.rectangle((32, 94, 879, 729), outline=SAND, width=3)
    layer = Image.new("RGBA", a.size)
    ld = ImageDraw.Draw(layer)
    for n in names.split():
        x, y = at(P[n]["xy"])
        s = P[n]["name"]
        r = font(24).getlength(s) / 2 + 28
        badge(
            ld,
            max(32 + r, min(x, 880 - r)),
            min(y + 41, 702),
            s,
            24,
            SAND if n == seq[-1] else PAPER,
        )
    cx = 1153
    cy = 425
    for r in range(204, 0, -3):
        d.ellipse(
            (cx - r, cy - r, cx + r, cy + r), fill=tint + f"{round((1-r/205)*75):02x}"
        )
    for r in (187, 194):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=tint + "65", width=2)
    for j in range(60):
        ang = math.tau * j / 60

        def tick(r):
            return cx + r * math.cos(ang), cy + r * math.sin(ang)

        d.line([tick(187), tick(177 if j % 5 == 0 else 183)], fill=tint + "9e", width=2)
    text(d, (cx, 130), city, 41 if len(city) < 13 else 38, PAPER, "serif")
    text(d, (cx, 191), sub, 30, tint)
    if len(ids) == 4:
        for j, s in enumerate(ids):
            tile = sprite(s, 143)
            a.paste(
                tile,
                (
                    cx - 81 + 162 * (j % 2) - tile.width // 2,
                    cy - 78 + 156 * (j // 2) - tile.height // 2,
                ),
                tile,
            )
    else:
        tile = sprite(ids[0], 315)
        a.paste(tile, (cx - tile.width // 2, cy - tile.height // 2), tile)
    text(d, (cx, 654), level, 35, tint)
    lower = (
        ("Insígnia " + gym["badge"])
        if k not in special
        else {
            "pallet": "Primeiro parceiro",
            "bill": "Convite do S.S. Anne",
            "flute": "Poké Flauta",
            "league": "Quatro duelos",
            "rival": "Disputa pelo título",
            "post": "Revanche e exploração",
        }[k]
    )
    text(d, (cx, 704), lower, 25, PAPER)
    text(d, (45, 789), heading, 43, SAND, "serif", "lm")
    lines = [""]
    for word in copy.split():
        if font(31).getlength(lines[-1] + " " + word) > 1340:
            lines.append("")
        lines[-1] = (lines[-1] + " " + word).strip()
    assert len(lines) <= 2
    for j, v in enumerate(lines):
        text(d, (47, 855 + 43 * j), v, 31, PAPER, anchor="lm")
    return a, layer, list(map(at, pts))


def render(shot, f):
    a, layer, pts = shot
    a = a.copy()
    d = ImageDraw.Draw(a, "RGBA")
    rem = sum(math.dist(u, v) for u, v in pairwise(pts)) * min(1, f * 1.32)
    x, y = pts[0]
    for u, v in pairwise(pts):
        l = math.dist(u, v)
        t = min(1, rem / l)
        x, y = [round(h + t * (k - h)) for h, k in zip(u, v)]
        d.line([u, (x, y)], INK, width=10)
        d.line([u, (x, y)], SAND, width=5)
        rem -= l
        if rem <= 0:
            break
    r = 15 + round(4 * math.sin(f * math.tau * 4))
    d.ellipse((x - r, y - r, x + r, y + r), outline=PAPER, width=2)
    d.ellipse((x - 10, y - 10, x + 10, y + 10), fill="#ec5244", outline=INK, width=3)
    a.paste(layer, (0, 0), layer)
    return a


if __name__ == "__main__":
    shots = list(map(scene, range(len(scenes))))
    if "--check" in sys.argv:
        for n, shot in enumerate(shots):
            render(shot, 0.95).resize((400, 267)).save(f"/tmp/j{n:02d}.jpg")
    else:
        cmd = (
            "ffmpeg -loglevel error -y -f rawvideo -s 1440x960 -pix_fmt rgb24 -r 20 -i - -stream_loop -1 -i".split()
            + [str(ROOT / "assets/audio/atlas_kanto.wav")]
            + "-t 98 -af volume=0.46,afade=t=in:d=1,afade=t=out:st=95:d=3 -c:a aac -b:a 160k -c:v libx264 -preset veryfast -crf 16 -threads 4 -pix_fmt yuv420p -movflags +faststart".split()
            + [str(ROOT / "previews/jornada-kanto.mp4")]
        )
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        prev = None
        for shot in shots:
            for j in range(140):
                frame = render(shot, j / 139)
                if prev and j < 8:
                    frame = Image.blend(prev, frame, (j + 1) / 8)
                p.stdin.write(frame.tobytes())
            prev = frame
        p.stdin.close()
        assert p.wait() == 0
