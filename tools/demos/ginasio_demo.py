"""Prévia do desafio de Brock no ginásio de Pewter. Usa progresso temporário."""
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
from vale.gameplay import gym
from vale.gameplay.pokemon import xp_for_level
from vale.gameplay.progress import Growth
from vale.paths import AUDIO_DIR, PREVIEWS_DIR
from vale.world import vale

FPS = 30
OUT = PREVIEWS_DIR / 'ginasio-brock.mp4'


def main():
    frame = p.Surface((1100, 720))
    cues, count = [], 0
    with tempfile.TemporaryDirectory() as tmp:
        raw, sound = Path(tmp) / 'raw.mp4', Path(tmp) / 'audio.wav'
        pipe = subprocess.Popen(
            ['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1100x720',
             '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'fast', '-crf', '20',
             '-pix_fmt', 'yuv420p', str(raw)], stdin=subprocess.PIPE)
        pr = Growth.begin(None, 'charmander')
        pr.instances['charmander'].xp_total = pr.total['charmander'] = xp_for_level(13)
        pr.refresh()
        g = Game(pr, tactical=True)
        vale.start(g)
        g.audio = lambda k: cues.append((count, k))
        g.roll = Random(4)
        g.hour = 11
        g.expire = 0
        vale.arrive(g, vale.point(81.5, -22.6))
        g._cam_pos = g._cam_target()
        caption = ''

        def shoot(n=1, d=V(), hold=1):
            nonlocal count
            for _ in range(n):
                g.step(1 / FPS, d)
                g.draw()
                frame.fill(C('11213c'))
                frame.blit(g.ui, (0, 60))
                im = font(23).render(caption, True, C('ffe08a'))
                frame.blit(im, im.get_rect(center=(550, 30)))
                pipe.stdin.write(p.image.tobytes(frame, 'RGB') * hold)
                count += hold

        caption = 'O ginásio de Pewter agora aceita desafios. Fale com Brock com Enter.'
        while vale.near(g) != 'leader' or g.residents['leader'][1].distance_to(g.pos) > 80:
            shoot(1, g.residents['leader'][1] - g.pos)
        shoot(20)
        g.keydown(p.K_RETURN)
        caption = 'O convite mostra a equipe, a tática e uma dica para o seu grupo.'
        shoot(165)
        g.keydown(p.K_1)
        seen, stalled, froze, order = None, 0, 0, 0
        while g.duel:
            d = g.duel
            if d.index == 0:
                caption = 'Primeiro, Geodude. As Pokébolas ao lado da barra mostram quem falta.'
            elif d.lane:
                caption = 'Onix prepara a investida em linha reta: esquive para o lado com Espaço.'
            elif g.t < d.exposed:
                caption = 'Errou! Enquanto ele se recupera, seus golpes causam 50% a mais.'
            elif d.phase == 'fight':
                caption = 'Rocha resiste a Fogo. Com Charmander, a esquiva decide a luta.'
            tg = g.telegraphs[-1] if g.telegraphs else None
            hold = 1
            if d.lane and d.lane is not seen and g.t > d.lane.impact - .55 and froze < 2:
                froze += 1
                hold = 40
            if tg and tg is not seen and g.t > tg.impact - (.5 if d.lane else .3):
                seen = tg
                g.dodge()
            if g.active and g.t < d.exposed - 2 and froze and stalled < froze and not d.lane:
                stalled = froze
                hold = 30
            if g.active and d.phase == 'fight':
                ready = [i for i, s in enumerate(g.book)
                         if s.move.power > 0 and s.level <= g.progress.level and g.ready_in(s) <= 0]
                if ready and count % 6 == 0:
                    order += 1
                    g.cast(ready[order % len(ready)])
            shoot(1, V(), hold)
            assert g.whiteout_age is None and count < FPS * 110, (d.index, g.hp, g.life)
        caption = 'A Insígnia Pedra e o prêmio valem uma vez. A revanche fica aberta.'
        shoot(170)
        g.keydown(p.K_RETURN)
        caption = 'A insígnia fica salva no progresso e aparece no quadro de contratos (L).'
        shoot(75)
        while g.growing is not None:
            shoot()
        g.keydown(p.K_l)
        assert g.board
        shoot(90)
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
            mix[i:i + len(s)] += s[:max(0, len(mix) - i)]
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
