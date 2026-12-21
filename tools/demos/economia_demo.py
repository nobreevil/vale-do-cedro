"""Showcase video: Economy, ground loot pouch pickup, usable items (Poção/Éter/Fruta) and Poké Mart."""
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
from vale.gameplay import economy
from vale.ui import interface as ux, shop as shop_ui
from vale.paths import AUDIO_DIR, PREVIEWS_DIR

OUT_MP4 = PREVIEWS_DIR / 'economia-mart-loot.mp4'
OUT_MP4.parent.mkdir(parents=True, exist_ok=True)


def make_label(frame, txt, x, y, sz=21, col='ffffff'):
    im = font(sz).render(txt, True, C(col))
    frame.blit(im, im.get_rect(center=(x, y)))


def main():
    FPS = 30
    frame = p.Surface((1100, 720))

    s_loot = 135   # 4.5s: Wild defeat drops golden loot pouch; Kaio walks over to collect
    s_bag = 165    # 5.5s: Mochila -> use Poção, Éter, Fruta + active Berry chip
    s_mart = 180   # 6.0s: Centro Pokémon hall ('Loja (M)') -> buy Ultra Ball -> sell Pedra da Água
    total = s_loot + s_bag + s_mart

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
            # Scene 1: Ground loot pouch spawn & walk-over pickup
            pr1 = Growth(Path(sd) / 's1.json')
            pr1.pack[economy.COIN_IDX] = 120
            g1 = arena(pr1, tactical=True)
            g1.hour = 14.2
            g1.weather = Weather(10)
            g1.audio = cue
            g1.wait = 100
            g1.herd.depart = 100
            g1.auto_attack = False
            g1.pos = V(560, 480)
            g1.pet = V(620, 495)
            g1.foe = V(930, 462)
            g1.caught = True
            g1._cam_pos = g1._cam_target()
            drop = economy.LootDrop(
                pos=V(795, 495),
                born=g1.t,
                coins=84,
                items=[(economy.BERRY_IDX, 1), (economy.POTION_IDX, 1)],
            )
            g1.loot.append(drop)
            for i in range(s_loot):
                mv = V(1, 0) if 48 <= i < 105 else V()
                g1.step(1 / FPS, mv)
                g1.draw()
                frame.fill(C('11213c'))
                frame.blit(g1.ui, (0, 60))
                cap = (
                    'Loot no Chão   •   Derrote selvagens para dropar moedas, Frutas e Poções'
                    if not drop.collected
                    else f'Coleta Automática!   •   Saldo: {economy.coins(g1.progress)} moedas'
                )
                make_label(frame, cap, 550, 29, 20, 'ffd85a')
                pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
                cur += 1

            # Scene 2: Mochila usable items (Poção, Éter, Fruta + Berry buff chip)
            pr2 = Growth(Path(sd) / 's2.json')
            pr2.pack[economy.COIN_IDX] = 850
            g2 = arena(pr2, tactical=True)
            g2.hour = 14.5
            g2.weather = Weather(10)
            g2.audio = cue
            g2.wait = 100
            g2.herd.depart = 100
            g2.auto_attack = False
            g2.pos = V(620, 455)
            g2.pet = V(745, 470)
            g2.foe = V(940, 465)
            g2._cam_pos = g2._cam_target()
            g2.life = max(1, g2.progress.max_hp - 85)
            g2.cooldowns[(g2.progress.key, 0)] = g2.t + 14.0
            g2.support_ready = g2.t + 30.0
            item_r = dict(ux.bag_item_rects())
            for i in range(s_bag):
                if i == 8:
                    g2.keydown(p.K_i)
                elif i == 24:
                    g2.cursor = V(item_r[economy.POTION_IDX].center)
                elif i == 38:
                    g2.click(V(item_r[economy.POTION_IDX].center), 1)
                elif i == 60:
                    g2.cursor = V(item_r[economy.ETHER_IDX].center)
                elif i == 74:
                    g2.click(V(item_r[economy.ETHER_IDX].center), 1)
                elif i == 96:
                    g2.cursor = V(item_r[economy.BERRY_IDX].center)
                elif i == 110:
                    g2.click(V(item_r[economy.BERRY_IDX].center), 1)
                elif i == 132:
                    g2.keydown(p.K_i)
                g2.step(1 / FPS, V())
                g2.draw()
                frame.fill(C('11213c'))
                frame.blit(g2.ui, (0, 60))
                if i < 38:
                    cap = 'Mochila Interativa   •   Clique em Poção (+HP), Éter (zera CD) ou Fruta (+20% cap.)'
                elif i < 74:
                    cap = 'Poção usada!   •   Vida recuperada com efeito visual'
                elif i < 110:
                    cap = 'Éter usado!   •   Todas as recargas zeradas'
                else:
                    cap = 'Fruta ativa!   •   +20% de chance na próxima captura'
                make_label(frame, cap, 550, 29, 20, '76f59e')
                pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
                cur += 1

            # Scene 3: Centro Pokémon hall ('Loja (M)') -> Poké Mart -> Buy Ultra Ball -> Sell Pedra da Água
            pr3 = Growth(Path(sd) / 's3.json')
            pr3.pack[economy.COIN_IDX] = 900
            pr3.add_stone('water_stone', 1)
            g3 = arena(pr3, tactical=True)
            g3.audio = cue
            g3.area = 'hall'
            g3.menu = None
            g3.local = V(380, 392)
            g3._cam_pos = g3._cam_target()
            for i in range(s_mart):
                if i == 30:
                    g3.keydown(p.K_RETURN)
                elif i == 56:
                    # Hover Ultra Ball row (index 2 in SHOP_BUY)
                    g3.cursor = V(g3.shop.action_rect(2).center)
                elif i == 72:
                    g3.click(V(g3.shop.action_rect(2).center), 1)
                elif i == 96:
                    g3.cursor = V(shop_ui.TAB_SELL.center)
                elif i == 108:
                    g3.click(V(shop_ui.TAB_SELL.center), 1)
                elif i == 124:
                    g3.click(V(shop_ui.PAGE_NEXT.center), 1)
                elif i == 138:
                    entries = g3.shop._entries()[g3.shop.page * shop_ui.ROWS_PER_PAGE:]
                    sv = next(idx for idx, e in enumerate(entries) if e[0] == 'stone' and e[1] == 'water_stone')
                    g3.cursor = V(g3.shop.action_rect(sv).center)
                elif i == 150:
                    entries = g3.shop._entries()[g3.shop.page * shop_ui.ROWS_PER_PAGE:]
                    sv = next(idx for idx, e in enumerate(entries) if e[0] == 'stone' and e[1] == 'water_stone')
                    g3.click(V(g3.shop.action_rect(sv).center), 1)
                g3.step(1 / FPS, V())
                g3.draw()
                frame.fill(C('11213c'))
                frame.blit(g3.ui, (0, 60))
                if i < 30:
                    cap = 'Centro Pokémon   •   Balcão Poké Mart (Enter ou tecla M em qualquer lugar)'
                elif i < 108:
                    cap = 'Poké Mart → Comprar   •   Bolas especiais, Poções, Éter e Frutas'
                else:
                    cap = 'Poké Mart → Vender   •   Venda itens extras ou Pedras Elementais (+1500 m)'
                make_label(frame, cap, 550, 29, 20, 'ffd85a')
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
