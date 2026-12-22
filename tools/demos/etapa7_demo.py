"""Preview the desktop interface with temporary trainer data and real input handlers."""

from pathlib import Path
import sys, tempfile, subprocess
import numpy as np
from scipy.io.wavfile import read, write
from random import Random

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tests")]
from test_clinic import *
from vale.game import get_stage
from vale.ui.title import TitleScreen
from vale.settings import Settings
from vale.paths import AUDIO_DIR, PREVIEWS_DIR
from vale.ui import interface as ux


def main(tmp):
    ui = get_ui()
    out = PREVIEWS_DIR / "etapa7-vale.mp4"
    out.parent.mkdir(exist_ok=True)
    raw = tmp / "clip.mp4"
    snd = tmp / "audio.wav"
    pipe = subprocess.Popen(
        "ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s 1100x660 -r 30 -i - -c:v libx264 -threads 5 -preset veryfast -crf 17 -maxrate 3800k -bufsize 6M -pix_fmt yuv420p".split()
        + [str(raw)],
        stdin=subprocess.PIPE,
    )
    total = 44100 * 75
    audio = np.zeros((total, 2), dtype=float)
    theme = np.resize(read(AUDIO_DIR / "cedros.wav")[1], (total, 2)).astype(float)
    ambience = np.resize(read(AUDIO_DIR / "morning.wav")[1], total).astype(float)
    bed = 0.51 * theme + 0.26 * ambience[:, None]
    level = np.ones(total)
    frame = 0

    def cue(key):
        wave = read(AUDIO_DIR / (key + ".wav"))[1]
        a = frame * 1470
        audio[a : a + len(wave)] += wave[:, None] * cfg.sfx
        print(frame, key, flush=True)

    def write_frame():
        nonlocal frame
        pipe.stdin.write(p.image.tobytes(get_stage().still(), "RGB"))
        level[frame * 1470 : (frame + 1) * 1470] = cfg.music
        frame += 1

    cfg = Settings(None)
    path = tmp / "demo.json"
    save = Growth(path)
    rng = Random(42)
    for k, lv in [("stantler", 16), ("wartortle", 21)]:
        save.add_captured(k, lv, rng=rng)
    save.save()
    title = TitleScreen(path, cfg, audio=cue)
    for i in range(267):
        if i in (91, 165):
            title.key(p.K_DOWN)
        if i in (100, 173, 261):
            title.key(p.K_RETURN)
        if i in (156, 231):
            title.key(p.K_ESCAPE)
        if 186 <= i < 211:
            menu = title.options
            if i == 186:
                menu.click((670, 201))
            menu.drag(670 - (i - 186) * 1.3)
        if i == 215:
            title.key(p.K_DOWN)
        if i in (238, 247):
            title.key(p.K_UP)
        title.step(1 / 30)
        title.draw(ui)
        write_frame()
    assert title.result == "continue"
    g = Game(Growth(path), tactical=True, settings=cfg)
    g.wait = g.herd.depart = 100
    g.audio = cue
    g.hour = 14
    g.weather = Weather(10)
    g.pos = V(700, 440)
    g.pet = V(780, 460)
    g._cam_pos = g._cam_target()

    def shot(n, key=None, cursor=(0, 0), move=(0, 0)):
        g.cursor = V(cursor)
        if key is not None:
            g.keydown(key)
        for _ in range(n):
            g.step(1 / 30, V(move))
            g.draw()
            write_frame()

    shot(54)
    shot(42, move=(0, 1))
    shot(43, cursor=(109, 99))
    shot(38, cursor=(0, 0))
    shot(41, cursor=(300, 609))
    shot(30)
    shot(33, p.K_b)
    shot(21, p.K_b)
    shot(65, p.K_TAB, cursor=(752, 378))
    shot(21, p.K_UP)
    shot(44, p.K_RIGHT)
    shot(39, p.K_RIGHT)
    shot(43, p.K_RIGHT)
    shot(19, p.K_ESCAPE)
    shot(54, p.K_i)
    shot(9, p.K_ESCAPE)
    shot(53, p.K_ESCAPE)
    shot(10, p.K_ESCAPE)
    shot(29, p.K_b)
    r = next(r for r, e in ux.battle_rows(g) if e["kind"] == "primary")
    g.click(V(r.center), 1)
    shot(32)
    shot(44, cursor=(606, 610))
    shot(93, p.K_8)
    assert g.hit > 0
    # Separate clinic shot. No live player data is read or altered.
    g = Game(Growth(path), tactical=True, settings=cfg)
    g.life = 39
    g.reserve = {"squirtle": (0, 0)}
    g.audio = cue
    village.change(g, "hall", 550, 598, 6)
    shot(41, move=(0, -1))
    shot(26)
    shot(74, p.K_RETURN)
    shot(171, p.K_RETURN)
    assert g.menu == "done"
    shot(3, p.K_RETURN)
    shot(51, move=(1, 0))
    shot(43, p.K_RETURN)
    assert g.menu == "depot"
    shot(20, p.K_DOWN)
    shot(31, p.K_e)
    shot(45, p.K_RIGHT)
    assert "squirtle" in g.progress.stored
    shot(38, p.K_TAB)
    shot(45, p.K_RIGHT)
    shot(8, p.K_ESCAPE)
    shot(102, move=(-1, 0))
    shot(68, p.K_RETURN)
    assert g.menu == "guide"
    shot(8, p.K_ESCAPE)
    shot(50, move=(1, 0))
    shot(22)
    pipe.stdin.close()
    assert pipe.wait() == 0
    n = frame * 1470
    mix = audio[:n] + bed[:n] * level[:n, None]
    mix[-44100:] *= np.linspace(1, 0, 44100)[:, None]
    write(snd, 44100, np.int16(30000 * np.tanh(mix / 20500)))
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(raw),
            "-i",
            str(snd),
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-af",
            "acompressor=threshold=0.1:ratio=2.8:attack=8:release=190:makeup=1.5,loudnorm=I=-16:TP=-1.8:LRA=7,aresample=44100",
            "-movflags",
            "+faststart",
            str(out),
        ],
        check=True,
    )
    print(out, frame / 30)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        main(Path(folder))
