"""Prévia dos golpes e temperamentos dos selvagens. Usa progresso temporário."""
from pathlib import Path
from random import Random
import subprocess
import sys
import tempfile
import wave
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from vale.game import Game, V, C, p, font
from vale.gameplay import instinct
from vale.gameplay.progress import Growth
from vale.paths import AUDIO_DIR, PREVIEWS_DIR
from vale.world import vale

FPS = 30
OUT = PREVIEWS_DIR / 'instintos-selvagens.mp4'


def main():
    frame = p.Surface((1100, 720))
    cues, count = [], 0
    with tempfile.TemporaryDirectory() as tmp:
        raw, sound = Path(tmp) / 'raw.mp4', Path(tmp) / 'audio.wav'
        pipe = subprocess.Popen(
            ['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1100x720',
             '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'fast', '-crf', '20',
             '-pix_fmt', 'yuv420p', str(raw)], stdin=subprocess.PIPE)

        def scene(key, starter, title, seconds, gap=V(-100, 0), begin=True, moves=(), walk=None, dodge=(), seed=2):
            """`moves` fixa a ordem dos golpes; o dano, o tempo e o desenho são os do jogo."""
            nonlocal count
            g = Game(Growth.begin(None, starter), tactical=True)
            vale.start(g)
            g.audio = lambda k: cues.append((count, k))
            g.roll = Random(seed)
            g.hour, g.expire = 11, 0
            sp = next(s for s in g.spawns.spawns if s.id == key)
            sp.wait = 99
            g.pet = sp.pos + gap
            g.pos = g.pet + V(-62, 14)
            if key == 'vf_colmeia':
                # Kaio começa na trilha, a cerca de 120 px da colmeia.
                spots = [sp.pos + V(120, 0).rotate(a) for a in range(120, 300, 5)]
                g.pos = next(q for q in spots if g.field.free(q) and vale.world().material(q) in (1, 2))
                g.pet = g.pos + V(-52, 4)
            assert g.field.free(g.pos) and g.field.free(g.pet), key
            g.calm_until = 0
            g._cam_pos = g._cam_target()
            g.auto_attack = begin
            if begin:
                g.spawns.lock(g, {'kind': 'spawn', 'obj': sp, 'species': sp.species, 'level': sp.level, 'shiny': 0}, False)
                g.active, g.next = True, .9
            order, used, last, zoom = list(moves), 0, None, 0.
            original = instinct.options

            def scripted(game, dist):
                found = original(game, dist)
                pick = [s for s in found if order and s.name == order[0]]
                if pick:
                    order.append(order.pop(0))
                return pick or found
            instinct.options = scripted
            for i in range(int(seconds * FPS)):
                t = i / FPS
                g.step(1 / FPS, walk(t, g) if walk else V())
                if g.telegraphs and g.telegraphs[-1] is not last and g.t > g.telegraphs[-1].start + .5:
                    last = g.telegraphs[-1]
                    used += 1
                    if used in dodge:
                        g.dodge_ready = 0
                        g.dodge()
                g.draw()
                frame.fill(C('11213c'))
                # Aproxima durante a luta, para leitura no celular.
                zoom = min(1., zoom + .06) if g.active else max(0., zoom - .06)
                scale = 1 + .7 * zoom * zoom * (3 - 2 * zoom)
                size = round(1100 / scale), round(660 / scale)
                view = p.Rect((0, 0), size)
                view.center = (g.pet + g.foe) / 2 - g.cam - V(0, 25)
                view.clamp_ip(g.ui.get_rect())
                frame.blit(p.transform.smoothscale(g.ui.subsurface(view), (1100, 660)), (0, 60))
                im = font(23).render(title(t, g) if callable(title) else title, True, C('ffe08a'))
                frame.blit(im, im.get_rect(center=(550, 30)))
                data = p.image.tobytes(frame, 'RGB')
                # Pausa curta no aviso e no impacto para ver os detalhes no celular.
                hold = 1
                if g.foe_aim is not None and g.active:
                    age = g.t - g.pulse
                    if abs(age - g.foe_impact - .06) < .5 / FPS:
                        hold = 14
                pipe.stdin.write(data * hold)
                count += hold
            instinct.options = original
            return g

        scene('capim', 'squirtle', 'Rattata morde e investe. Esquive com Espaço quando a marca aparecer no chão.',
              9, moves=('Quick Attack', 'Bite'), dodge=(2,))
        scene('margem', 'charmander', 'Oddish lança ácido e pó venenoso.', 8.5, moves=('Acid', 'Poison Powder'))
        scene('cristais', 'pikachu', 'Geodude é territorial: atira rochas, endurece e não foge.',
              9, moves=('Rock Throw', 'Harden'))
        scene('galeria', 'squirtle',
              lambda t, g: 'Zubat é agressivo: percebe Kaio, dá o alerta e ataca primeiro.',
              8, gap=V(-190, 0), begin=False, moves=('Bite', 'Gust'), walk=lambda t, g: V(1, 0) if t < .8 else V())

        def leave(t, g):
            return V(-.1, 1) if 3 < t < 3.55 else V()
        scene('vf_colmeia', 'squirtle',
              lambda t, g: 'Na trilha, Beedrill não ataca, mesmo de perto.' if instinct.on_trail(g) and not g.active
              else 'Fora dela, a colmeia reage com ferrões.',
              11, gap=V(-62, 20), begin=False, moves=('Pin Missile', 'Fury Swipes'), walk=leave)
        pipe.stdin.close()
        assert pipe.wait() == 0

        def clip(name):
            with wave.open(str(AUDIO_DIR / f'{name}.wav')) as w:
                rate, ch = w.getframerate(), w.getnchannels()
                data = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, ch).mean(1)
            return np.interp(np.arange(int(len(data) * 44100 / rate)) * rate / 44100, np.arange(len(data)), data)
        mix = np.resize(clip('cedros') * .4, int(count * 44100 / FPS)).astype(float)
        for at, name in cues:
            s, i = clip(name) * .8, int(at * 44100 / FPS)
            mix[i:i + len(s)] += s[:len(mix) - i]
        with wave.open(str(sound), 'wb') as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(44100)
            w.writeframes(np.clip(mix, -31000, 31000).astype('<i2').tobytes())
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', str(raw), '-i', str(sound), '-c:v', 'copy',
                        '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', str(OUT)], check=True)
    print(OUT, round(count / FPS, 1), 's')


if __name__ == '__main__':
    main()
