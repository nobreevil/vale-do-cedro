"""Record the walk from Pallet to Route 1 with the game controls. Pass record to encode MP4."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from vale.game import Game, Growth, V, ensure_display, get_ui, p, pallet, vale
import subprocess

ensure_display()
g = Game(Growth.begin(None, "pikachu"), tactical=True)
g.audio = lambda *a: None
vale.start(g)
fps = 30
g.hidden = True
g.expire = 0
show = "record" in sys.argv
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
            str(Path(__file__).resolve().parents[2] / "previews" / "Vale-do-Cedro.mp4"),
        ],
        stdin=subprocess.PIPE,
    )


def tick(d):
    g.step(1 / fps, d)
    if show:
        g.draw()
        out.stdin.write(p.image.tobytes(get_ui(), "RGB"))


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
    pause(12)
    if k == "care":
        g.keydown(p.K_RETURN)
    pause(45)
    for _ in range(48):
        tick(V(0, 1))
        if not g.room:
            break
    assert not g.room
    pause(11)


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
