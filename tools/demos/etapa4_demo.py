"""Generate Stage 4 showcase video: previews/etapa4-combate-tatico.mp4."""
from pathlib import Path
from random import Random
import subprocess
import sys
import tempfile
import numpy as np
from scipy.io.wavfile import read, write

_ROOT = Path(__file__).resolve().parents[2]
for _rel in ('src', 'tests'):
    _p = str(_ROOT / _rel)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from test_clinic import *
from vale.paths import AUDIO_DIR, PREVIEWS_DIR

OUT_MP4 = PREVIEWS_DIR / 'etapa4-combate-tatico.mp4'
OUT_MP4.parent.mkdir(parents=True, exist_ok=True)


def make_label(frame, txt, x, y, sz=22, col='ffffff'):
    im = font(sz).render(txt, True, C(col))
    frame.blit(im, im.get_rect(center=(x, y)))


def main():
    FPS = 30
    frame = p.Surface((1100, 720))

    s_types = 180    # 6.0s: Blastoise vs Wartortle — 18-type chart, POUCO EFETIVO, auto-attack bolts
    s_dodge = 210    # 7.0s: Stantler telegraph ring -> Space dodge (0 dmg!) + Confusão status stars
    s_white = 135    # 4.5s: Total defeat whiteout -> auto rescue at Centro Pokémon (Nurse Lia)
    total = s_types + s_dodge + s_white

    audio = np.resize(read(str(AUDIO_DIR / 'morning.wav'))[1], 1470 * total).astype(float) * 0.34
    cur = 0

    def cue(key):
        try:
            _, s = read(str(AUDIO_DIR / f'{key}.wav'))
            st = cur * 1470
            audio[st:st + len(s)] += s[:len(audio) - st]
        except Exception:
            pass

    with tempfile.TemporaryDirectory() as tmp:
        raw_mp4 = Path(tmp) / 'raw.mp4'
        wav_path = Path(tmp) / 'audio.wav'
        pipe = subprocess.Popen(
            [
                'ffmpeg', '-loglevel', 'error', '-y',
                '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1100x720', '-r', str(FPS), '-i', '-',
                '-c:v', 'libx264', '-threads', '5', '-preset', 'veryfast',
                '-crf', '19', '-maxrate', '3600k', '-bufsize', '4M', '-pix_fmt', 'yuv420p',
                str(raw_mp4),
            ],
            stdin=subprocess.PIPE,
        )

        # Scene 1: Blastoise vs wild Wartortle — 18-type chart, POUCO EFETIVO, Bite, auto-attack bolts
        g = Game(tactical=True)
        g.hour = 13.5
        g.weather = Weather(10)
        g.audio = cue
        g.wait = 100
        g.herd.depart = 100
        g.roll = Random(7)
        for _ in range(5):
            if g.spawns.selected and g.spawns.selected.id == 'wartortle_south':
                break
            g.keydown(p.K_t)
        wt = g.spawns.selected
        g.pos = wt.pos + V(-200, -15)
        g.pet = wt.pos + V(-135, 10)
        g._cam_pos = g._cam_target()
        for i in range(s_types):
            if i == 15:
                g.action(p.K_1)  # Water move vs Water Wartortle -> POUCO EFETIVO!
            elif i == 110:
                g.action(p.K_2)  # Neutral/physical Bite
            if i < 95:
                cap = 'Etapa 4   •   18 Tipos + STAB + Stats: Água vs Wartortle = POUCO EFETIVO'
            else:
                cap = 'Etapa 4   •   Auto-ataque (V) dispara entre habilidades com Hitstop'
            g.step(1 / FPS, V())
            g.draw()
            frame.fill(C('11213c'))
            frame.blit(g.ui, (0, 60))
            make_label(frame, cap, 550, 29, 22)
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur += 1

        # Scene 2: Stantler ground telegraph -> Space dash-dodge -> ESQUIVOU! + CONFUSO status
        g2 = Game(tactical=True)
        g2.hour = 14.5
        g2.weather = Weather(10)
        g2.audio = cue
        g2.wait = 100
        g2.herd.depart = 100
        g2.roll = Random(15)
        g2.pos = V(640, 440)
        g2.pet = V(765, 460)
        g2.foe = V(960, 470)
        g2._cam_pos = g2._cam_target()
        dodged = False
        for i in range(s_dodge):
            if i == 12:
                g2.action(p.K_1)
            if i == 75:
                eff = g2.statuses.apply('foe', 'confusion', g2.t, 6.0)
                g2.popup(g2.foe + V(0, -108), 'CONFUSO', eff.color, 17, 1.1)
            if (not dodged) and g2.telegraphs:
                tg = g2.telegraphs[-1]
                # Dodge cleanly right before impact so user sees the expanding red ring!
                if g2.t >= tg.start + 0.42:
                    g2.action(p.K_SPACE)
                    dodged = True
            if i < 65:
                cap = 'Etapa 4   •   Combate Tático + Status CONFUSO no alvo'
            elif i < 150:
                cap = 'Etapa 4   •   Ataque telegrafado no chão + Espaço: ESQUIVA (0 dano!)'
            else:
                cap = 'Etapa 4   •   Rastro ciano de esquiva e partículas de status em tempo real'
            g2.step(1 / FPS, V())
            g2.draw()
            frame.fill(C('11213c'))
            frame.blit(g2.ui, (0, 60))
            make_label(frame, cap, 550, 29, 22)
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur += 1

        # Scene 3: Total team defeat (whiteout) -> automatic rescue to Nurse Lia
        g3 = Game(tactical=True)
        g3.hour = 15.0
        g3.weather = Weather(10)
        g3.audio = cue
        g3.wait = 100
        g3.herd.depart = 100
        g3.life = 0
        for k in party.roster(g3):
            if k != g3.progress.key:
                g3.reserve[k] = (0, 0)
        g3.whiteout_age = 0.0
        for i in range(s_white):
            g3.step(1 / FPS, V())
            g3.draw()
            cap = 'Derrota Total   •   Retorno automático ao Centro Pokémon com equipe curada'
            frame.fill(C('11213c'))
            frame.blit(g3.ui, (0, 60))
            make_label(frame, cap, 550, 29, 22)
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur += 1

        pipe.stdin.close()
        assert pipe.wait() == 0
        write(str(wav_path), 44100, np.clip(audio, -31000, 31000).astype('int16'))
        subprocess.run(
            [
                'ffmpeg', '-loglevel', 'error', '-y',
                '-i', str(raw_mp4), '-i', str(wav_path),
                '-c:v', 'copy', '-c:a', 'aac', '-b:a', '144k',
                '-movflags', '+faststart', str(OUT_MP4),
            ],
            check=True,
        )
    print(f'Saved Etapa 4 showcase: {OUT_MP4} ({total} frames, {total/FPS:.1f}s)')


if __name__ == '__main__':
    main()
