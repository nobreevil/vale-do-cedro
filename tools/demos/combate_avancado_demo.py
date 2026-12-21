"""Showcase video for Etapa 3: PXG-style Fishing, Freeze/Stun lock, Catch Chain, and Alpha Boss encounter."""
from math import pi
from pathlib import Path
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

from arena import arena
from vale.game import *
from vale.gameplay import boss, field
from vale.paths import AUDIO_DIR, PREVIEWS_DIR

OUT_MP4 = PREVIEWS_DIR / 'combate-pesca-alfa.mp4'
OUT_MP4.parent.mkdir(parents=True, exist_ok=True)


def make_label(frame, txt, x, y, sz=20, col='ffffff'):
    im = font(sz).render(txt, True, C(col))
    frame.blit(im, im.get_rect(center=(x, y)))


def main():
    FPS = 30
    frame = p.Surface((1100, 720))

    s_fish = 165   # 5.5s: Salto/Cachoeira bank -> cast line -> bite timing bar -> hook aquatic Pokémon!
    s_boss = 165   # 5.5s: Alpha Gyarados (crown + crimson-gold aura) + Freeze/Stun + Catch Chain chip!
    total = s_fish + s_boss

    audio = np.resize(read(str(AUDIO_DIR / 'morning.wav'))[1], 1470 * total).astype(float) * 0.28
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

        with tempfile.TemporaryDirectory() as sd:
            # Scene 1: Fishing at Salto / Cachoeira
            pr1 = Growth(Path(sd) / 'f1.json')
            g1 = arena(pr1, tactical=True)
            g1.hour = 14.3
            g1.weather = Weather(10)
            g1.audio = cue
            g1.wait = 100
            g1.herd.depart = 100
            g1.auto_attack = False
            g1.catch_chain = 2
            bank = field.BANKS[0][0]
            g1.pos = V(bank)
            g1.pet = V(bank) + V(-72, 16)
            g1._cam_pos = g1._cam_target()
            for i in range(s_fish):
                if i == 16:
                    g1.fishing.toggle(g1)
                    g1.fishing.bite_at = g1.t + 1.15
                elif i == 112:
                    # Guarantee sweet-spot reel for showcase
                    g1.fishing.bite_started = g1.t - (pi / (2 * 4.8))
                    g1.fishing.reel(g1)
                g1.step(1 / FPS, V())
                g1.draw()
                frame.fill(C('11213c'))
                frame.blit(g1.ui, (0, 60))
                if g1.fishing.phase == 'idle' and i < 16:
                    cap = 'Pesca na Cachoeira   •   Aperte K perto da água para lançar a bóia'
                elif g1.fishing.phase == 'waiting':
                    cap = 'Pesca na Cachoeira   •   Aguardando fisgada… (Chain ×2 aumenta chance Shiny!)'
                elif g1.fishing.phase == 'bite':
                    cap = 'FISGOU!   •   Acerte a barra verde com K, Espaço ou Clique!'
                else:
                    cap = 'Pokémon Fisgado!   •   Alvo travado para lutar e capturar (+12 XP)'
                make_label(frame, cap, 550, 29, 20, '7ee6ff')
                pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
                cur += 1

            # Scene 2: Alpha Gyarados Boss + Freeze status + Catch Chain & Berry buff
            pr2 = Growth(Path(sd) / 'f2.json')
            g2 = arena(pr2, tactical=True)
            g2.hour = 14.8
            g2.weather = Weather(10)
            g2.audio = cue
            g2.wait = 100
            g2.herd.depart = 100
            g2.auto_attack = False
            g2.berry_buff = True
            g2.catch_chain = 3
            g2.folded = False
            g2.pos = V(540, 470)
            g2.pet = V(640, 482)
            g2._cam_pos = g2._cam_target()
            sp = boss.spawn_alpha(g2, species='gyarados', pos=V(790, 478))
            g2.active = True
            g2.next = 999.0
            for i in range(s_boss):
                if i == 35:
                    g2.statuses.apply('foe', 'freeze', g2.t, 3.6)
                    g2.popup(g2.foe + V(0, -110), 'CONGELADO! +15% cap.', '78ecff', 19, 1.5)
                    cue('lock')
                elif i == 115:
                    g2.statuses.clear('foe')
                    g2.statuses.apply('foe', 'stun', g2.t, 2.8)
                    g2.popup(g2.foe + V(0, -110), 'ATORDOADO!', 'ffd95e', 19, 1.4)
                    cue('tick')
                g2.step(1 / FPS, V())
                g2.draw()
                frame.fill(C('11213c'))
                frame.blit(g2.ui, (0, 60))
                if i < 35:
                    cap = 'Encontro Alfa (Tecla N)   •   Coroa dourada, +65% HP, 2× XP, 3× moedas e drop de pedra!'
                elif i < 115:
                    cap = 'Freeze em Combate   •   Trava ataques inimigos e dá +15% na captura!'
                else:
                    cap = 'Stun em Combate   •   Interrompe contra-ataques e dá +8% na captura!'
                make_label(frame, cap, 550, 29, 19, 'ff9aa4')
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
    print(f'Saved showcase: {OUT_MP4} ({total} frames, {total/FPS:.1f}s)')


if __name__ == '__main__':
    main()
