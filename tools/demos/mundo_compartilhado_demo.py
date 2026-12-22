"""Prévia do mundo compartilhado: dois jogos no mesmo servidor, com os mesmos selvagens."""
from pathlib import Path
from random import Random
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
from gravador import FPS
from online_demo import NAMES, Pair
from treinadores_demo import team
from vale.game import V, p
from vale.net.link import Link
from vale.net.online import Online
from vale.net.server import Host
from vale.net.world import World
from vale.paths import PREVIEWS_DIR
from vale.world import vale

LOOKS = ((1, 2) + (0,) * 8, (6, 2) + (0,) * 8)


def main():
    host = Host('127.0.0.1', 0, World(seed=11, hour=13.5))
    world = host.server.world
    world.turn = 1e9
    with Pair(PREVIEWS_DIR / 'mundo-compartilhado.mp4', (1100, 1396)) as rec:
        games = []
        for i, (first, second) in enumerate((('squirtle', 'pikachu'), ('charmander', 'bulbasaur'))):
            save = team(rec.tmp / f'{i}.json', first, 12, second)
            save.lesson = None
            save.pack[save.ball_indices()['pokeball']] = 10
            g = rec.game(save)
            g.roll = Random(4 + i)
            g.effects, g.auto_attack = True, False
            link = Link('127.0.0.1', host.port, NAMES[i], LOOKS[i], 'ab'[i] * 32, True)
            while link.status != 'on':
                time.sleep(.02)
            Online(link, NAMES[i], LOOKS[i]).start(g)
            games.append(g)
        nina, beto = games
        rec_on = lambda test, seconds, caption: next((True for _ in range(round(seconds * FPS)) if (rec.both(caption, games, 1 / FPS), test())[1]), False)

        def mate(g, sp):
            return g.net.hunt.all[sp.net]

        def meet(sid, *offsets):
            sp = next(q for q in nina.net.hunt.all if q.id == sid)
            for g, off in zip(games, offsets):
                at = min((sp.pos + V(off).rotate(a) for a in range(0, 360, 15) if g.field.free(sp.pos + V(off).rotate(a))),
                         key=lambda q: q.distance_to(sp.pos + V(off)))
                vale.arrive(g, at)
                g.calm_until = g.t + 5
                g.veil = 0
            return sp

        def lock(g, sp):
            entry = next(e for e in g.spawns.targets(g, limit=99) if e['obj'] is mate(g, sp))
            g.spawns.lock(g, entry)

        while not (nina.net.hunt.ready and beto.net.hunt.ready):
            for g in games:
                g.step(1 / FPS, V())
        sp = meet('r3_mirante', (-140, 40), (130, 60))
        text = 'Os mesmos Pokémon, no mesmo lugar, para os dois'
        rec.both(text, games, 5.5)
        text = 'Beto ataca: a vida cai nas duas telas'
        lock(beto, sp)
        beto.cast(0)
        rec.both(text, games, 3.6)
        text = 'Os dois lutam juntos contra o mesmo Pokémon'
        lock(nina, sp)
        slots = {id(nina): 0, id(beto): 1}
        for _ in range(9):
            for g in games:
                if g.spawns.selected is mate(g, sp) and sp.alive:
                    g.cast(slots[id(g)] % 2)
                    slots[id(g)] += 1
            if rec_on(lambda: not sp.alive, 1.9, text):
                break
        rec.both('Caiu. Quem ajudou ganha experiência', games, 4.2)

        text = 'Captura: a Pokébola de um aparece para o outro'
        sp = meet('campina', (-140, 60), (160, 60))
        rec.both(text, games, 1.2)
        w = world.wilds.all[sp.net]
        w.hp = round(w.top * .2)
        w.touch()
        lock(nina, sp)
        nina.active = True
        rec.both(text, games, 1.)
        roll, nina.roll = nina.roll, Random()
        nina.roll.random = lambda: 0.
        nina.keydown(p.K_e)
        rec_on(lambda: not sp.alive and not nina.attempt, 9, text)
        nina.roll = roll
        rec.both('O Pokémon fica só com quem capturou', games, 3)

        text = 'Moradores e conversas também são os mesmos'
        vale.arrive(nina, vale.door('care') + V(-40, 90))
        vale.arrive(beto, vale.door('care') + V(90, 100))
        for g in games:
            g.veil = 0
        rec.both(text, games, 6.5)
        for g in games:
            g.net.close()
    host.stop()


if __name__ == '__main__':
    main()
