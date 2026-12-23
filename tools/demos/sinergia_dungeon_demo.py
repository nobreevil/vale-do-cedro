"""Showcase video for Item 2: Elemental Synergies + Dimensional Zones (Portal F10 + 3-Phase Boss)."""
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

import pygame as p
from pygame import Vector2 as V
from vale.game import Game, ensure_display, font, C
from vale.gameplay import dungeon, synergy
from vale.gameplay.progress import Growth
from vale.ui import portal
from vale.paths import AUDIO_DIR, PREVIEWS_DIR
from vale.world import vale

OUT_MP4 = PREVIEWS_DIR / 'sinergias-zonas-dimensionais.mp4'
OUT_MP4.parent.mkdir(parents=True, exist_ok=True)


def make_label(frame, txt, x, y, sz=19, col='ffffff'):
    im = font(sz).render(txt, True, C(col))
    frame.blit(im, im.get_rect(center=(x, y)))


def main():
    ensure_display()
    FPS = 30
    frame = p.Surface((1100, 720))

    s_portal = 90    # 3.0s: Portal Dimensional (F10) showing 3 Raids
    s_boss = 240     # 8.0s: Fenda Abissal Sala 3 -> Fase 1 Cone, Fase 2 Anel Seguro + Adds, Fase 3 Faixas + Vulnerável!
    s_syn = 120      # 4.0s: Combos Elementais (Choque em Cadeia, Estilhaçar, Explosão Tóxica) + Baú Dimensional!
    total = s_portal + s_boss + s_syn

    audio = np.resize(read(str(AUDIO_DIR / 'morning.wav'))[1], 1470 * total).astype(float) * 0.25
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
            pr = Growth.begin(Path(sd) / 'dz_demo.json', 'squirtle')
            pr.gain(45000)
            pr.instance().boost = 30
            pr.refresh()
            g = Game(pr, tactical=True)
            g.book_mode = True
            vale.start(g)
            g.audio = cue
            g.hour = 14.8
            g.life = pr.max_hp
            g.auto_attack = False

            # Scene 1: Portal Dimensional (F10)
            g.keydown(p.K_F10)
            for i in range(s_portal):
                if i == 30:
                    g.keydown(p.K_DOWN)
                elif i == 56:
                    g.keydown(p.K_UP)
                g.step(1 / FPS, V())
                g.draw()
                frame.fill(C('11213c'))
                frame.blit(g.ui, (0, 60))
                make_label(frame, 'Portal Dimensional (F10)   •   3 Raids Instanciadas com Chefes de 3 Fases e Baú!', 550, 29, 19, '5cc9ff')
                pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
                cur += 1

            # Scene 2: Fenda Abissal Sala 3 (Boss Gyarados 3 Fases: Cone -> Anel + Adds -> Faixas + Vulnerável)
            g.keydown(p.K_RETURN)
            # Avançar direto para a Sala 3 (Chefe)
            g.dz._spawn_room(g, 3)
            b = g.dz.boss_spawn
            g.active = True
            g.next = 999.0
            for i in range(s_boss):
                g.bar_time = 10.0
                if i == 12:
                    g.dz.next_hazard = g.t
                elif i == 80:
                    # Fase 2: Anel Seguro + 2 Reforços!
                    g.hp = round(b.max_hp * 0.60)
                    b.hp = g.hp
                    g.dz.step(g, g.t)
                    g.dz.next_hazard = g.t
                elif i == 156:
                    # Fase 3: Faixas Dimensionais + Janela Vulnerável!
                    g.hp = round(b.max_hp * 0.25)
                    b.hp = g.hp
                    g.dz.step(g, g.t)
                    g.dz.next_hazard = g.t
                elif i == 205:
                    g.dz.vulnerable_until = g.t + 3.5
                    g.popup(b.pos + V(0, -110), 'VULNERÁVEL! +50%', '7aff92', 21, 1.5)
                    cue('won')
                g.step(1 / FPS, V())
                g.draw()
                frame.fill(C('11213c'))
                frame.blit(g.ui, (0, 60))
                if i < 80:
                    cap = 'Chefe de 3 Fases   •   Fase 1: Cone Frontal telegrafado no chão!'
                elif i < 156:
                    cap = 'Fase 2   •   Invoca 2 guardiões + Anel de Choque (miolo verde seguro!)'
                else:
                    cap = 'Fase 3   •   Faixas Dimensionais + Janela VULNERÁVEL (+50% dano!)'
                make_label(frame, cap, 550, 29, 19, 'ff8248' if i < 156 else 'd58aff')
                pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
                cur += 1

            # Scene 3: Sinergias / Combos Elementais ao vivo + Baú Dimensional!
            for i in range(s_syn):
                g.bar_time = 10.0
                if i == 8:
                    synergy.record_primer(g, 'foe', 'water', g.t)
                    rx = synergy.evaluate(g, 'electric', 44, target_key='foe', target_pos=b.pos, target_spawn=b)
                    g.popup(b.pos + V(0, -110), f'{rx.label} +{rx.bonus_dmg}', rx.color, 21, 1.3)
                    cue('lock')
                elif i == 38:
                    g.statuses.apply('foe', 'freeze', g.t, 3.0)
                    rx = synergy.evaluate(g, 'rock', 48, target_key='foe', target_pos=b.pos, target_spawn=b)
                    g.popup(b.pos + V(0, -110), f'{rx.label} +{rx.bonus_dmg}', rx.color, 21, 1.3)
                    cue('won')
                elif i == 68:
                    g.statuses.apply('foe', 'poison', g.t, 3.0)
                    rx = synergy.evaluate(g, 'fire', 46, target_key='foe', target_pos=b.pos, target_spawn=b)
                    g.popup(b.pos + V(0, -110), f'{rx.label} +{rx.bonus_dmg}', rx.color, 21, 1.3)
                    cue('won')
                elif i == 96:
                    if g.dz:
                        for sp in list(g.dz.active_spawns):
                            sp.alive = False
                            sp.hp = 0
                g.step(1 / FPS, V())
                g.draw()
                frame.fill(C('11213c'))
                frame.blit(g.ui, (0, 60))
                if i < 38:
                    cap = 'Sinergia Elemental   •   Molhado + Elétrico = CHOQUE EM CADEIA nos inimigos!'
                elif i < 68:
                    cap = 'Sinergia Elemental   •   Congelado + Rocha = ESTILHAÇAR (+65% dano!)'
                elif i < 96:
                    cap = 'Sinergia Elemental   •   Veneno + Fogo = EXPLOSÃO TÓXICA em área!'
                else:
                    cap = 'Baú Dimensional!   •   Moedas + Pedra Elemental + TM / Held garantidos!'
                make_label(frame, cap, 550, 29, 19, 'ffe066')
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
