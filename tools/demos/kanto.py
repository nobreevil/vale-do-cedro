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


def showcase(ui, cfg, cue, write_frame):
    from vale.ui.title import TitleScreen
    from vale.gameplay.pokemon import xp_for_level
    from vale.gameplay.progress import STARTERS, START_LEVEL
    from vale.engine.kanto import icon

    title = TitleScreen(settings=cfg, audio=cue)
    title.key(p.K_RETURN)
    for frame in range(180):
        if frame and frame % 45 == 0:
            title.key(p.K_RIGHT)
        title.step(1 / 30)
        title.draw(ui)
        write_frame()

    # Use isolated training matches so the same opponent can take every hit.
    lineup = [(sid, i) for sid in STARTERS for i in range(4)]
    lineup.extend(
        [
            ("raichu", 5),
            ("charizard", 7),
            ("blastoise", 6),
            ("venusaur", 7),
            ("articuno", 4),
            ("mewtwo", 8),
        ]
    )
    for n, (sid, slot) in enumerate(lineup):
        skill = ux.BOOKS[sid][slot]
        if sid in STARTERS:
            profile = Growth.begin(None, sid)
            profile.gain(
                xp_for_level(max(START_LEVEL, skill.level)) - xp_for_level(START_LEVEL)
            )
        else:
            profile = Growth()
            profile.key, _ = profile.add_captured(
                sid, max(36, skill.level), rng=Random(1)
            )
            profile.refresh()
        assert profile.form == sid
        g = arena(profile, tactical=True, settings=cfg)
        g.audio = cue
        g.pos = V(635, 433)
        g.pet = V(767, 457)
        g.foe = V(949, 479)
        g._cam_pos = g._cam_target()
        g.auto_attack = False
        g.hidden = True
        g.wait = g.herd.depart = 100
        g.roll.seed(23)
        g.hour = 14
        g.primary_level = 7
        g.primary_traits["shiny"] = False
        g.companion.look(g.foe - g.pet)
        art = icon(skill.move.vfx, 68)
        frames = 76 if sid in STARTERS else 88
        for j in range(frames):
            if j == 14:
                g.keydown(p.K_1 + slot)
                assert g.active and g.move == skill.move, (sid, slot, g.note)
            # Slow down the actual simulation around the four impact frames.
            age = g.t - g.hit - skill.move.impact
            g.step((0.46 if -0.11 < age < 0.46 else 1) / 30, V())
            g.draw(False)
            box = p.Rect(0, 0, 490, 294)
            box.center = V(831, 423) - g.cam
            crop = ui.subsurface(box).copy()
            ui.blit(p.transform.scale(crop, ui.get_size()), (0, 0))
            ux.card(ui, 24, 22, 350, 64, ux.INK, 20, 238)
            ux.badge(ui, 58, 54, 16)
            ux.label(ui, 90, 54, sid.capitalize(), 31, ux.PAPER, "midleft", True)
            ux.label(ui, 350, 54, f"Nv. {profile.level}", 20, ux.JADE, "midright", True)
            ux.card(ui, 816, 24, 258, 50, ux.INK, 16, 235)
            ux.label(
                ui,
                945,
                49,
                "INICIAIS" if n < 16 else "BÔNUS DE KANTO",
                19,
                ux.GOLD,
                title=True,
            )
            ux.card(ui, 116, 534, 868, 108, ux.INK, 24, 245)
            ui.blit(art, (140, 553))
            ux.label(ui, 230, 570, skill.name, 34, ux.PAPER, "midleft", True)
            ux.label(
                ui,
                231,
                610,
                ux.TYPES[skill.move.element][0]
                + "   •   "
                + skill.summary.replace("Dano ", "Dano base "),
                21,
                ux.JADE,
                "midleft",
            )
            if n < 16:
                for m, a in enumerate(g.book):
                    x = 691 + m * 69
                    ux.card(ui, x, 556, 62, 62, ux.GOLD if m == slot else ux.SLATE, 12)
                    ui.blit(icon(a.move.vfx, 52), (x + 5, 561))
            else:
                ux.label(ui, 948, 587, f"{n-15}  /  6", 30, ux.GOLD, "midright", True)
            p.draw.rect(
                ui,
                ux.C(ux.GOLD),
                (0, 654, round(1100 * (n + (j + 1) / frames) / len(lineup)), 6),
            )
            write_frame()


def main(tmp):
    fauna = "--habitats" in sys.argv
    sectors = "--sectors" in sys.argv
    library = "--library" in sys.argv
    pallet = "--pallet" in sys.argv
    harbor = "--harbor" in sys.argv
    review = "--review" in sys.argv
    services = "--services" in sys.argv
    mountains = "--pewter" in sys.argv
    routes = mountains or "--routes" in sys.argv
    city = routes or services or "--viridian" in sys.argv
    coastal = city or review or "--coastal" in sys.argv
    studies = coastal or harbor or "--directions" in sys.argv
    fps = 60 if coastal or harbor else 30
    samples = 44100 // fps
    jobs = studies or pallet or "--contratos" in sys.argv or fauna or sectors or library
    starters = "--starters" in sys.argv
    sizes = "--sizes" in sys.argv
    rapidash = "--rapidash" in sys.argv
    mounts = rapidash or "--mounts" in sys.argv
    field = mounts or "--field" in sys.argv
    ui = get_ui()
    out = PREVIEWS_DIR / (
        "escala.mp4" if sizes else "iniciais.mp4" if starters else "kanto.mp4"
    )
    if field:
        out = PREVIEWS_DIR / ("montarias.mp4" if mounts else "exploracao.mp4")
    out.parent.mkdir(exist_ok=True)
    if rapidash:
        out = PREVIEWS_DIR / "rapidash.mp4"
    if jobs:
        out = PREVIEWS_DIR / "contratos-pallet.mp4"
    if fauna:
        out = PREVIEWS_DIR / "habitats-pallet.mp4"
    if sectors:
        out = PREVIEWS_DIR / "setores-pallet.mp4"
    if library:
        out = PREVIEWS_DIR / "biblioteca-visual.mp4"
    if pallet:
        out = PREVIEWS_DIR / "pallet-16.mp4"
    if studies:
        out = PREVIEWS_DIR / "pallet-abc.mp4"
    if harbor:
        out = PREVIEWS_DIR / "pallet-cde.mp4"
    if coastal:
        out = PREVIEWS_DIR / "pallet-costeira.mp4"
    if review:
        out = PREVIEWS_DIR / "pallet-revisao.mp4"
    if city:out=PREVIEWS_DIR / "viridian.mp4"
    if services:out=PREVIEWS_DIR / "servicos.mp4"
    if routes:out=PREVIEWS_DIR / "rotas.mp4"
    if mountains:out=PREVIEWS_DIR / "pewter.mp4"
    raw = tmp / "clip.mp4"
    snd = tmp / "audio.wav"
    rate, buffer = ("5400k", "9M") if studies or library or pallet else ("1800k", "3M")
    pipe = subprocess.Popen(
        f"ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s 1100x660 -r {fps} -i - -c:v libx264 -threads 5 -preset veryfast -crf 20 -maxrate {rate} -bufsize {buffer} -pix_fmt yuv420p".split()
        + [str(raw)],
        stdin=subprocess.PIPE,
    )
    total = 44100 * (135 if routes else 95 if coastal else 80 if jobs else 65 if field else 50 if sizes else 70 if starters else 25)
    audio = np.zeros((total, 2), dtype=float)
    theme = np.resize(read(AUDIO_DIR / "cedros.wav")[1], (total, 2)).astype(float)
    ambience = np.resize(read(AUDIO_DIR / "morning.wav")[1], total).astype(float)
    bed = 0.51 * theme + 0.26 * ambience[:, None]
    level = np.ones(total)
    frame = 0

    def cue(key):
        wave = read(AUDIO_DIR / (key + ".wav"))[1]
        a = frame * samples
        audio[a : a + len(wave)] += wave[:, None] * cfg.sfx
        print(frame, key, flush=True)

    def write_frame():
        nonlocal frame
        pipe.stdin.write(p.image.tobytes(ui, "RGB"))
        level[frame * samples : (frame + 1) * samples] = cfg.music
        frame += 1

    cfg = Settings(None)
    if coastal:
        from coastal_demo import demo
        demo(ui,cue,write_frame,review,city,services,routes,mountains)
    elif studies:
        from directions import demo, compare_ports
        (compare_ports if harbor else demo)(ui, write_frame)
    elif pallet:
        from pallet_demo import demo
        demo(ui, cue, write_frame)
    elif library:
        from library_demo import demo
        demo(ui, cue, write_frame, bed)
    elif sectors:
        from sectors_demo import demo
        demo(ui, cue, write_frame)
    elif fauna:
        from habitats_demo import demo
        demo(ui, cue, write_frame)
    elif jobs:
        from contratos import demo
        demo(ui, cue, write_frame)
    elif field:
        from exploration import tour

        tour(ui, cue, write_frame, mounts, rapidash)
    elif sizes:
        from field_sizes import lineup

        lineup(ui, cue, write_frame)
    elif starters:
        showcase(ui, cfg, cue, write_frame)
    else:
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
    n = frame * samples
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
    print(out, frame / fps)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        main(Path(folder))
