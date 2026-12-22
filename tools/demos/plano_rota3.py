"""Esboço animado do traçado proposto para a Rota 3 e o Monte Lua, sobre o mapa real."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from vale.game import V, C, p, font, ensure_display
from vale.paths import PREVIEWS_DIR
from vale.world import vale

FPS, CELL, X0, Y0 = 30, 10.6, -4, -80
OUT = PREVIEWS_DIR / 'plano-rota-3.mp4'
TINT = {'.': '4f7a3f', ':': 'b98f56', '+': 'b9ad94', '~': '3f87b5', '=': '8c5a30', 'c': '6a5a78', '#': '3d5a34', 'H': 'a4553f'}
AREAS = {
    'rota': ((27, -73, 24, 20), '7c8f4e'),
    'lua': ((52, -79, 28, 40), '51466b'),
    'mirante': ((81, -62, 15, 17), '6f9150'),
}
ROAD = [(22, -62), (29, -62), (32, -57), (39, -57), (42, -62), (39, -68), (44, -70), (51, -70)]
CAVE = [(51, -70), (57, -74), (68, -74), (74, -67), (64, -61), (57, -54), (62, -46), (73, -46), (75, -54), (80, -54)]
EXIT = [(80, -54), (85, -54), (88, -58), (93, -58)]
PINS = {
    'rota': [((34, -67), 'Spearow'), ((46, -58), 'Ekans'), ((35, -62), 'Jigglypuff')],
    'camp': [((46, -67), 'Centro')],
    'duel': [((32, -57), '1'), ((42, -62), '2'), ((39, -68), '3'), ((68, -74), '4'), ((57, -54), '5')],
    'lua': [((60, -70.5), 'Mina'), ((69, -58), 'Lago'), ((68, -43.5), 'Salão da Lua')],
    'fim': [((88, -50), 'Vista de Cerulean')],
}
SCENES = [
    ('Hoje a estrada termina em Pewter, depois de Brock.', ['Tudo a leste está livre para construir'], (), 0),
    ('1. Rota 3: estrada de montanha para o leste', ['Spearow, Ekans e Jigglypuff', 'Níveis 11 a 14', 'Acampamento com Centro no fim'], ('rota', 'camp'), 1),
    ('2. Treinadores: cinco desafios, sempre opcionais', ['Três na rota e dois na gruta', 'Alguns enviam dois Pokémon juntos', 'Prêmio na primeira vitória'], ('rota', 'camp', 'duel'), 1),
    ('3. Monte Lua: mina, lago e Salão da Lua', ['Zubat, Geodude, Paras e Golbat', 'Clefairy dançam só à noite', 'Níveis 13 a 18'], ('rota', 'camp', 'lua'), 2),
    ('4. Fósseis e a saída pela Rota 4', ['Escolha entre Omanyte e Kabuto', 'Primeira pista da Silph', 'Primeira vista de Cerulean'], ('camp', 'lua', 'fim'), 3),
    ('Quatro entregas, cada uma jogável e com vídeo', ['1. Rota 3', '2. Treinadores', '3. Monte Lua', '4. Fósseis e Rota 4'], ('camp', 'duel', 'fim'), 3),
]


def spot(x, y):
    return V((x - X0) * CELL + 20, (y - Y0) * CELL + 84)


def partial(points, k):
    """Trecho inicial do caminho, para a linha crescer na tela."""
    total = sum(V(a).distance_to(b) for a, b in zip(points, points[1:])) * k
    out = [spot(*points[0])]
    for a, b in zip(points, points[1:]):
        size = V(a).distance_to(b)
        if total <= 0:
            break
        out.append(spot(*V(a).lerp(b, min(1, total / size))))
        total -= size
    return out


def main():
    ensure_display()
    base = p.Surface((1100, 720))
    base.fill(C('11213c'))
    for (x, y), t in vale.world().tiles.items():
        if y < -30 and x < 68:
            base.fill(C(TINT[t]), (*spot(x, y), CELL + 1, CELL + 1))
    pipe = subprocess.Popen(
        ['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1100x720', '-r', str(FPS), '-i', '-',
         '-c:v', 'libx264', '-preset', 'fast', '-crf', '20', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(OUT)],
        stdin=subprocess.PIPE)

    def text(s, words, size, color, at, anchor='center'):
        im = font(size).render(words, True, C(color))
        s.blit(im, im.get_rect(**{anchor: at}))

    seen = 0
    for title, notes, pins, stage in SCENES:
        for i in range(round(5.2 * FPS)):
            k = min(1, i / 40)
            s = base.copy()
            for n, key in enumerate(('rota', 'lua', 'mirante'), 1):
                if stage >= n:
                    (x, y, w, h), color = AREAS[key]
                    p.draw.rect(s, C(color), (*spot(x, y), w * CELL, h * CELL), border_radius=16)
            for n, road in enumerate((ROAD, CAVE, EXIT), 1):
                if stage >= n:
                    line = partial(road, k if n > seen else 1)
                    if len(line) > 1:
                        p.draw.lines(s, C('f2d7a0'), False, line, 7)
            text(s, 'Pewter', 20, 'ffffff', spot(12, -69))
            text(s, 'Floresta de Viridian', 16, 'ffffff', spot(28, -40))
            if stage >= 1:
                text(s, 'Rota 3', 20, 'ffffff', spot(32, -71.5))
            if stage >= 2:
                text(s, 'Monte Lua', 20, 'ffffff', spot(74, -77.3))
            if stage >= 3:
                text(s, 'Rota 4', 20, 'ffffff', spot(88, -60.7))
            for key in pins if k == 1 or stage == seen else ():
                for at, name in PINS[key]:
                    if at[0] > 52 and stage < 2:
                        continue
                    q = spot(*at)
                    if key == 'duel':
                        p.draw.circle(s, C('e3574f'), q, 13)
                        text(s, name, 16, 'ffffff', q)
                    else:
                        p.draw.circle(s, C('62e6cc' if key != 'camp' else 'ff7a70'), q, 6)
                        text(s, name, 16, 'ffffff', q + V(0, 18))
            s.fill(C('11213c'), (0, 0, 1100, 58))
            text(s, title, 25, 'ffe08a', (550, 30))
            for n, note in enumerate(notes):
                text(s, note, 21, 'ffffff', (660, 566 + 29 * n), 'midleft')
            text(s, 'Esboço do plano, não é a arte final', 16, '9fb3cc', (1070, 696), 'midright')
            pipe.stdin.write(p.image.tobytes(s, 'RGB'))
        seen = max(seen, stage)
    pipe.stdin.close()
    assert pipe.wait() == 0
    print(OUT)


if __name__ == '__main__':
    main()
