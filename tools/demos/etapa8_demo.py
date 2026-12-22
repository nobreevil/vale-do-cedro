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


def main(tmp, battle=False, tour=False):
    ui = get_ui()
    out = PREVIEWS_DIR / ("mundo-aberto.mp4" if battle else "etapa8-mundo.mp4")
    if tour:
        out = PREVIEWS_DIR / "clareiras.mp4"
    first = "--first" in sys.argv
    if first:
        out = PREVIEWS_DIR / "primeira-jornada.mp4"
    out.parent.mkdir(exist_ok=True)
    raw = tmp / "clip.mp4"
    snd = tmp / "audio.wav"
    pipe = subprocess.Popen(
        "ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s 1100x660 -r 30 -i - -c:v libx264 -threads 5 -preset veryfast -crf 17 -maxrate 3800k -bufsize 6M -pix_fmt yuv420p".split()
        + [str(raw)],
        stdin=subprocess.PIPE,
    )
    total = 44100 * 90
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
    from test_world import journey
    from vale.world import east

    stream = np.resize(read(AUDIO_DIR / "cascata.wav")[1], total).astype(float)
    if first:
        title = TitleScreen(path, cfg, audio=cue)
        for i in range(201):
            if i in (30, 200):
                title.key(p.K_RETURN)
            if i == 105:
                title.key(p.K_RIGHT)
            title.step(1 / 30)
            title.draw(ui)
            write_frame()
        assert title.result == "new"
        profile = Growth.begin(path, title.starter)
    else:
        profile = Growth(path)
    g = Game(profile, tactical=True, settings=cfg)
    g.audio = cue
    g.cursor = V(0, 0)

    def render_step():
        g.draw()
        sl = slice(frame * 1470, (frame + 1) * 1470)
        if east.inside(g.pos):
            bed[sl] = 0.51 * theme[sl] + 0.055 * stream[sl, None]
        else:
            bed[sl] += east.water_volume(g.pos) * stream[sl, None]
        write_frame()

    journey(g, render_step, battle=battle, tour=tour or first)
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
        main(Path(folder), battle="--battle" in sys.argv, tour="--tour" in sys.argv)
