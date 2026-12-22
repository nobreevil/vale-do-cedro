"""Grave com record e uma opção entre --moradores, --bairros, --detalhes, --pallet-viva, --cidades e --gruta."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from vale.game import Game, Growth, V, ensure_display, get_ui, get_stage, p, pallet, vale
import subprocess

ensure_display()
g = Game(Growth.begin(None, "pikachu"), tactical=True)
g.audio = lambda *a: None
vale.start(g)
fps = 30
g.hidden = True
g.expire = 0
show = "record" in sys.argv
grotto = "--gruta" in sys.argv
filename = "Visita-ao-Vale.mp4" if grotto else "Vale-do-Cedro.mp4"
details = "--detalhes" in sys.argv
residents = "--moradores" in sys.argv
life = "--pallet-viva" in sys.argv
cities = "--cidades" in sys.argv
districts = "--bairros" in sys.argv
closeup = None
if cities:
    filename = "Viridian-e-Pewter.mp4"
elif life:
    filename = "Pallet-viva.mp4"
elif districts:
    filename = "Bairros-do-Vale.mp4"
elif residents:
    filename = "Moradores-do-Vale.mp4"
elif details:
    filename = "Caminho-da-Gruta.mp4"
if show:
    out = subprocess.Popen(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            "1100x660",
            "-r",
            str(fps),
            "-i",
            "-",
            "-c:v",
            "libx264",
            "-threads",
            "3",
            "-crf",
            "19",
            "-preset",
            "veryfast",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(Path(__file__).resolve().parents[2] / "previews" / filename),
        ],
        stdin=subprocess.PIPE,
    )


def tick(d):
    g.step(1 / fps, d)
    if grotto and vale.cell(g.pos)[0] > 68:
        assert g.field.free(g.pet)
    if show:
        g.draw()
        if (residents or details) and g.note in vale.DIALOG.values() and g.expire > g.t:
            from vale.ui import interface as ux

            ux.toast(get_ui(), g.note, 560)
        frame = get_stage().still()
        if closeup is not None:
            rect = p.Rect(0, 0, 530, 318) if cities else p.Rect(0, 0, 440, 264)
            rect.center = closeup - g.cam
            rect.clamp_ip(frame.get_rect())
            frame = p.transform.scale(frame.subsurface(rect), frame.get_size())
        out.stdin.write(p.image.tobytes(frame, "RGB"))


def pause(n):
    for _ in range(n):
        tick(V())


def walk(*pts):
    for x, y in pts:
        to = vale.point(x, y)
        for _ in range(480):
            if g.pos.distance_to(to) < g.hero.rig.speed / fps * 0.77:
                break
            tick(to - g.pos)
        else:
            raise ValueError((x, y), g.pos, vale.cell(g.pos))
        print(round(g.t, 1), x, y, (g.pet - g.pos).length(), flush=True)


def enter(k):
    print("entrando", pallet.near(g))
    assert pallet.near(g) == k
    g.keydown(p.K_RETURN)
    assert g.room
    for _ in range(25):
        tick(V(0, -1))
    pause(28 if grotto else 12)
    if k == "care":
        g.keydown(p.K_RETURN)
    pause(72 if grotto else 45)
    for _ in range(48):
        tick(V(0, 1))
        if not g.room:
            break
    assert not g.room
    pause(11)


if cities:
    for city, x, y, work_y, places, shop in [
        ("Viridian", 43, -15.6, -13.32, ("vr_bees", "vr_forge"), "vr_shop"),
        ("Pewter", 12, -60.5, -58, ("pw_mason",), "pw_shop"),
    ]:
        vale.arrive(g, vale.point(x, y))
        assert g.field.free(g.pos)
        pause(52)
        closeup = vale.point(x, work_y - 0.95)
        pause(76)
        assert g.chat_city == city and g.chat_left > 0
        pause(205)
        assert all(vale.life.working(g, k) is not None for k in vale.life.PAIRS[city])
        pause(84)
        closeup = None
        pause(34)
        for place in places:
            a, b, *_ = vale.BUILDINGS[place]
            vale.arrive(g, vale.point(a, b + 1.22))
            assert g.field.free(g.pos)
            closeup = vale.point(a, b - 1.60) if place != "pw_mason" else None
            pause(84)
            closeup = None
        vale.arrive(g, vale.door(shop))
        g.keydown(p.K_RETURN)
        assert g.room == shop
        pause(30)
        for _ in range(23):
            tick(V(0, -1))
        pause(59)
        g.keydown(p.K_ESCAPE)
elif life:
    vale.arrive(g, vale.point(15.9, 12.55))
    pause(106)
    closeup = vale.point(9.67, 14.1)
    pause(176)
    closeup = None
    pause(38)
    vale.arrive(g, vale.point(8, 31))
    pause(52)
    closeup = vale.point(10.15, 33.45)
    pause(236)
    closeup = None
    pause(48)
    vale.arrive(g, vale.point(22, 13.65))
    pause(28)
    g.keydown(p.K_RETURN)
    assert g.room == "vr_shop"
    pause(55)
    for _ in range(22):
        tick(V(0, -1))
    pause(134)
    g.keydown(p.K_RETURN)
    assert g.shop
    pause(54)
elif districts:
    for place in (
        "mill",
        "beacon",
        "herbs",
        "vr_forge",
        "vr_guard",
        "vr_dojo",
        "vr_bees",
        "vr_inn",
        "vr_garden",
        "pw_mason",
        "pw_museum",
    ):
        x, y = vale.BUILDINGS[place][:2]
        vale.arrive(g, vale.point(x, y + 1.85))
        g.hero.look(V(0, -1))
        pause(82 if place == "mill" else 44)
        walk((x, y + 0.75))
        assert pallet.near(g) == place
        pause(11)
elif residents:
    vale.arrive(g, vale.point(3.5, -61))
    closeup = vale.point(6, -61) - V(0, 70)
    pause(95)
    closeup = None
    vale.arrive(g, vale.point(-14, 30.5))
    walk((-14, 32.37))
    assert pallet.near(g) == "wreck"
    pause(52)
    for key, start in [
        ("angler", (8.58, 31.2)),
        ("guide", (11.35, 17.45)),
        ("scout", (43.65, -15.5)),
        ("miner", (12, -55.15)),
        ("leader", (81.5, -22.9)),
    ]:
        vale.arrive(g, vale.point(*start))
        g.expire = 0
        origin = vale.point(*vale.SPECIAL[key][:2])
        destination = vale.point(*vale.ROUNDS[key][0])
        closeup = origin.lerp(destination, 0.5) - V(0, 35)
        if key == "leader":
            closeup = origin - V(0, 48)
        pause({"guide": 167, "leader": 164, "angler": 162}.get(key, 142))
        closeup = None
        for _ in range(150):
            delta = g.residents[key][1] - g.pos
            if delta.length() < 83:
                break
            tick(delta)
        g.hero.look(g.residents[key][1] - g.pos)
        closeup = g.residents[key][1] - V(0, 30)
        pause(47)
        closeup = None
        assert pallet.near(g) == key, (key, pallet.near(g))
        g.keydown(p.K_RETURN)
        assert g.note == vale.DIALOG[key]
        pause(57)
        if key == "angler":
            walk((8.95, 35.5))
            pause(42)
elif details:
    vale.arrive(g, vale.point(9, 16))
    pause(42)
    walk((9, 13.55))
    assert pallet.near(g) == "home"
    pause(45)
    g.keydown(p.K_RETURN)
    assert g.room == "home"
    pause(40)
    g.keydown(p.K_ESCAPE)
    walk((9, 16))
    pause(20)
    vale.arrive(g, vale.point(48.4, 16.25))
    pause(20)
    for _ in range(180):
        if g.pos.distance_to(g.guide_pos) < 81:
            break
        tick(V(1, 0))
    assert pallet.near(g) == "ranger"
    g.hero.look(g.guide_pos - g.pos)
    g.keydown(p.K_RETURN)
    pause(63)
    walk((57.58, 16.25), (57.58, 13.1), (57, 10))
    pause(92)
    assert pallet.near(g) == "cave_in"
    g.keydown(p.K_RETURN)
    pause(40)
    walk((81, 17.6))
    pause(25)
elif grotto:
    pause(66)
    walk((16, 11.64))
    enter("care")
    walk((16, 14.1), (17.92, 14.1), (17.98, 16), (17.8, 16.7), (16, 16.7))
    pause(40)
    vale.arrive(g, vale.point(57, 13))
    g.hero.look(V(0, -1))
    pause(14)
    walk((57, 10))
    pause(64)
    assert pallet.near(g) == "cave_in"
    g.keydown(p.K_RETURN)
    pause(58)
    walk(
        (81, 17.6),
        (80.6, 16.3),
        (81, 15.5),
        (83.6, 14.45),
        (84.6, 13.15),
        (84.3, 12.5),
        (81.2, 11.3),
        (80.32, 10.55),
        (80, 9.8),
        (81.1, 8.15),
        (81.1, 6.12),
    )
    pause(58)
    assert pallet.near(g) == "chest"
    g.keydown(p.K_RETURN)
    assert g.progress.crystal_loot
    pause(30)
else:
    pause(40)
    walk((16, 11.64))
    enter("care")
    walk((16, 14.1), (17.92, 14.1), (17.98, 16), (21.94, 16), (22, 13.85))
    enter("shop")
    walk((22, 16), (26, 16))
    pause(17)
    walk((31.5, 16))
    pause(24)
    walk((39, 16), (43, 16), (43, 12), (43, 7.5))
    pause(30)
if show:
    out.stdin.close()
    assert not out.wait()
