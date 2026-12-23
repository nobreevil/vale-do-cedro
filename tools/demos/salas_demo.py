"""Prévia dos interiores vivos: Centro novo, visitantes, Pokémon da casa, telas, tanques e janelas."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
from gravador import FPS, Recorder, p
from treinadores_demo import team
from vale.game import V
from vale.paths import PREVIEWS_DIR
from vale.world import indoors, pallet, vale


def visit(rec, g, door, room, hour, want=1, rain=0.):
    """Entra na sala num horário em que há gente dentro."""
    vale.arrive(g, vale.door(door))
    g.room_note, g.indoors, g.weather.rain = '', None, rain
    for k in range(200):
        g.hour = hour + k * .02
        pallet.enter(g, room)
        g.indoors = None
        c = indoors.scene(g)
        if sum(q.pos is not None and q.still for q in c.guests) >= want and any(q.pos and q.still and not q.desk for q in c.guests):
            break
    g.cursor = V(20, 640)
    return c


def go(rec, g, caption, *points):
    for q in map(V, points):
        for _ in range(FPS * 12):
            if g.indoor.distance_to(q) < 5:
                break
            rec.run(g, caption, 1 / FPS, (q - g.indoor).normalize())


def greet(rec, g, caption, q, gap, seconds):
    """Chega perto de alguém e fala com ele."""
    go(rec, g, caption, q.pos * 2 + V(gap))
    assert indoors.near(g) is q, (q.pos, g.indoor / 2)
    pallet.room_key(g, p.K_RETURN)
    rec.run(g, caption, seconds)


def main():
    with Recorder(PREVIEWS_DIR / 'interiores-vivos.mp4') as rec:
        g = rec.game(team(rec.tmp / 'save.json', 'squirtle', 18, 'pikachu', 'pidgeotto'))
        c = visit(rec, g, 'care', 'vr_care', 10, 2)
        a = 'Centro Pokémon novo, com gente, Chansey e a máquina no balcão'
        rec.run(g, a, 4)
        go(rec, g, a, (550, 412))
        g.life = 20
        pallet.room_key(g, p.K_RETURN)
        rec.run(g, 'A equipe vai para a máquina enquanto a enfermeira cuida dela', 4)
        go(rec, g, 'A Chansey gosta de carinho', (600, 510))
        greet(rec, g, 'A Chansey gosta de carinho', c.pets[0], (-84, 0), 3.5)

        c = visit(rec, g, 'school', 'school', 15, 2)
        rec.run(g, 'Os visitantes entram, olham as coisas, falam no balcão e vão embora', 5)
        q = next(q for q in c.guests if q.pos and q.still and not q.desk)
        gap = (0, 66) if q.pos.y < 240 else (76, 0)
        greet(rec, g, 'Dá para conversar com qualquer um', q, gap, 4)

        c = visit(rec, g, 'shop', 'vr_shop', 17.2, 2)
        g.indoor = V(550, 520)
        n = FPS * 9
        for k in range(n):
            g.hour = 17.2 + 4.3 * k / n
            g.weather.rain = max(0, min(1, k / n * 2.2 - 1))
            rec.run(g, 'As janelas acompanham o entardecer, a noite e a chuva', 1 / FPS)
        g.weather.rain = 0

        visit(rec, g, 'ce_aqua', 'ce_aqua', 11, 1)
        g.indoor = V(550, 540)
        rec.run(g, 'Aquário de Cerulean: peixes, bolhas e monitores em movimento', 6)
        visit(rec, g, 'baker', 'baker', 8.5, 1)
        g.indoor = V(550, 540)
        rec.run(g, 'Padaria de Pallet: quem atende arruma as prateleiras', 6)
        visit(rec, g, 've_fans', 've_fans', 14, 1)
        g.indoor = V(550, 540)
        rec.run(g, 'Clube dos Fãs, em Vermilion', 5)
        visit(rec, g, 've_hotel', 've_hotel', 21, 2)
        g.indoor = V(550, 540)
        rec.run(g, 'Hotel de Vermilion à noite', 5)


if __name__ == '__main__':
    main()
