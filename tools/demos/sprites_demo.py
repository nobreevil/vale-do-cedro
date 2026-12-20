"""In-game field shots, followed by a directed eight-direction sprite review."""

from pathlib import Path
import sys, tempfile, subprocess
import numpy as np
from scipy.io.wavfile import read, write

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tests")]
from test_clinic import *

from vale.settings import Settings
from vale.paths import AUDIO_DIR, PREVIEWS_DIR
from vale.ui import interface as ux


def main(tmp):
    ui = get_ui()
    out = PREVIEWS_DIR / "sprites-originais.mp4"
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
        pipe.stdin.write(p.image.tobytes(ui, "RGB"))
        level[frame * 1470 : (frame + 1) * 1470] = cfg.music
        frame += 1

    cfg = Settings(None)
    path = tmp / "demo.json"
    stream = np.resize(read(AUDIO_DIR / "cascata.wav")[1], total).astype(float)
    for cave in (False, True):
        g = Game(Growth(path), tactical=True, settings=cfg)
        g.cursor = V(0, 0)
        g.hour = 13
        g.weather = Weather(7)
        g.wait = g.herd.depart = 100
        g.pos = V(635, 409)
        g.pet = V(753, 450)
        g._cam_pos = g._cam_target()
        if cave:
            g.pos = east.CAVE + V(524,500)
            g.pet = east.CAVE + V(444,423)
            g._cam_pos=g._cam_target()
            g.clock = 3
        g.audio = cue
        if not cave:
            from vale.gameplay.spawns import WildSpawn
            g.spawns.spawns.append(WildSpawn(dict(id="preview",species="bulbasaur",route=[(418,392)]),23,g.roll))
        wild = g.spawns.spawns[-1]
        # Same rigs, scenery, sprite player and scene renderer used during play.
        # Direct a square patrol to show every supplied view.
        mark = east.CAVE + V(687, 347) if cave else V(418, 392)
        origin = mark - V(42, 42)
        allowed = walkable
        for i in range(372):
            d = (V(0, -1) if cave else V(-1, 0)) if i < 16 else V()
            g.step(1 / 30, d)
            if i == 105:
                wild.wait = 100
            if 105 <= i < 128:
                wild.actor.move(
                    wild.pos,
                    origin - wild.pos,
                    1 / 30,
                    allowed,
                    (origin - wild.pos).length(),
                )
            if i >= 128:
                j = i - 128
                if j < 208 and j % 52 < 42:
                    heading = V(0, 1).rotate(-90 * (j // 52))
                    wild.actor.move(wild.pos, heading, 1 / 30, allowed, 84 / 42)
                elif j >= 208:
                    wild.actor.look(V(0, 1))
            g.draw(show_hud=False)
            zoom = fade(i, 65, 135) * (1 - fade(i, 328, 370))
            if zoom > 0:
                center = mark - g.cam + V(0, -28)
                center = V(550, 330).lerp(center, zoom)
                scale = 1 + 2.0 * zoom
                area = p.Rect(0, 0, round(1100 / scale), round(660 / scale))
                area.center = center
                area.clamp_ip(ui.get_rect())
                ui.blit(
                    p.transform.scale(ui.subsurface(area).copy(), ui.get_size()), (0, 0)
                )
            if 8 < i < 92:
                ux.chip(
                    ui,
                    550,
                    45,
                    (
                        "Geodude    •    Gruta de Cristal"
                        if cave
                        else "Bulbasaur    •    Trilha do Cedro"
                    ),
                    ux.GOLD if cave else ux.JADE,
                )
            if cave:
                sl = slice(frame * 1470, (frame + 1) * 1470)
                bed[sl] = 0.51 * theme[sl] + 0.055 * stream[sl, None]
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
