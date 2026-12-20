"""Preview the desktop interface with temporary trainer data and real input handlers."""

from pathlib import Path
import sys, tempfile, subprocess
import numpy as np
from scipy.io.wavfile import read, write
from random import Random

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tests")]
from test_clinic import *
from arena import arena
from vale.settings import Settings
from vale.paths import AUDIO_DIR, PREVIEWS_DIR
from vale.ui import interface as ux


def main(tmp):
    ui = get_ui()
    out = PREVIEWS_DIR / "kanto.mp4"
    out.parent.mkdir(exist_ok=True)
    raw = tmp / "clip.mp4"
    snd = tmp / "audio.wav"
    pipe = subprocess.Popen(
        "ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s 1100x660 -r 30 -i - -c:v libx264 -threads 5 -preset veryfast -crf 17 -maxrate 3800k -bufsize 6M -pix_fmt yuv420p".split()
        + [str(raw)],
        stdin=subprocess.PIPE,
    )
    total = 44100 * 25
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
        pipe.stdin.write(p.image.tobytes(ui, "RGB"))
        level[frame * 1470 : (frame + 1) * 1470] = cfg.music
        frame += 1

    cfg = Settings(None)
    path = tmp / "demo.json"
    profile = Growth(path)
    uid, _ = profile.add_captured("pikachu", 20)
    profile.key = uid
    profile.refresh()
    g = arena(profile, tactical=True, settings=cfg)
    g.audio = cue
    g.cursor = V()
    g.wait = g.herd.depart = 100
    g.foe = V(949, 479)
    g.auto_attack = False
    g.roll.seed(23)
    g.keydown(p.K_TAB)
    for number, slot in [(25, 3), (6, 7), (9, 7), (94, 2), (150, 8), (151, 8)]:
        if number != 25:
            ux.dex_select(g, number - 1)
        for i in range(79):
            if i in (15, 24, 33, 42):
                g.keydown(p.K_DOWN)
            if i == 45:
                g.cursor = V(530 + 235 * (slot // 5), 306 + 37 * (slot % 5))
                g.click(g.cursor, 1)
                assert g.dex_preview
            if i == 75:
                g.cursor = V()
            g.step(1 / 30, V())
            g.draw()
            write_frame()
    g.keydown(p.K_TAB)
    for i in range(145):
        if i in (18, 74):
            g.keydown(p.K_2 if i == 18 else p.K_4)
            assert g.active
        g.step(1 / 30, V())
        g.draw()
        write_frame()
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
