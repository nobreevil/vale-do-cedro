"""Prévia dos painéis fixos do campo: equipe, batalha, mochila, registro e conversa. Progresso e servidor temporários."""
from pathlib import Path
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
from caca_demo import attack, hunt
from gravador import FPS, Recorder
from vale.game import V, p
from vale.gameplay import bodies
from vale.net.link import Link
from vale.net.online import Online
from vale.net.protocol import PLAIN
from vale.net.server import Host
from vale.paths import PREVIEWS_DIR
from vale.ui import dock
from vale.ui import interface as ux


def team(g):
    for k, lv in (('pikachu', 16), ('squirtle', 15), ('bulbasaur', 14), ('geodude', 13)):
        g.progress.add_captured(k, lv)
    for i, n in ((1, 6), (2, 3), (3, 4)):
        g.progress.pack[i] = n
    slots = g.progress.ball_indices()
    g.progress.pack[slots['greatball']], g.progress.pack[slots['ultraball']] = 8, 3


def play(rec, g, text, seconds, luck):
    for i in range(round(seconds * FPS)):
        attack(g, i, 7)
        body = bodies.nearest(g)
        if body and i % 6 == 0 and g.t - body.fall.born > .9:
            old = sum(bool(b.throw) for b in g.bodies)
            g.keydown(p.K_e)
            if luck and sum(bool(b.throw) for b in g.bodies) > old:
                body.throw.won = luck.pop(0)
        way = g.foe - g.pos
        rec.run(g, text, 1 / FPS, way.normalize() if g.hp and way.length() > 250 and (g.active or g.charge) else None)


def tap(rec, g, r, text, hold=1.5):
    """Leva o cursor até a casa, mostra a dica e clica."""
    old, new = V(g.cursor), V(r.center)
    for i in range(10):
        g.cursor = old.lerp(new, (i + 1) / 10)
        rec.run(g, text, 1 / FPS)
    rec.run(g, text, hold * .6)
    g.click(new, 1)
    rec.run(g, text, hold)


def at(g, key):
    return dock.cell(next(i for i, q in enumerate(dock.slots(g)) if q and q[1] == key))


def both(rec, text, g, other, stop, seconds=0.):
    """Anda os dois jogos no tempo real que o servidor espera."""
    for i in range(max(1, round(seconds * FPS))):
        began = time.monotonic()
        other.step(1 / FPS, V())
        rec.run(g, text, 1 / FPS)
        time.sleep(max(0, 1 / FPS - time.monotonic() + began))
        if stop():
            break


def main():
    with Recorder(PREVIEWS_DIR / 'paineis.mp4') as rec, tempfile.TemporaryDirectory() as tmp:
        g = hunt(rec, tmp, 'charmander', 14, 'r1_campo', off=(150, 60))
        team(g)
        rec.run(g, 'Tudo à vista: equipe, minimapa, batalha, mochila, golpes e registro', 5)
        play(rec, g, 'Os painéis continuam no lugar durante a luta', 14, [True, False, True, True])
        for sp in g.spawns.spawns:
            sp.alive = False
        g.active = g.target_locked = False
        rec.run(g, 'Mochila rápida: um clique usa o item ou escolhe a Pokébola', 1)
        tap(rec, g, at(g, 'greatball'), 'Mochila rápida: um clique usa o item ou escolhe a Pokébola')
        g.life = 30
        tap(rec, g, at(g, 1), 'Mochila rápida: um clique usa o item ou escolhe a Pokébola')
        for r in (dock.head(dock.BAG), ux.BATTLE_TOGGLE, dock.tabs(g)[0][2]):
            tap(rec, g, r, 'Clique no título para recolher o que não quiser ver', .7)
        rec.run(g, 'Clique no título para recolher o que não quiser ver', 1.2)
        for name in ('bag', 'log'):
            dock.toggle(g, name)
        g.folded = False
        host = Host('127.0.0.1', 0)
        try:
            beto = hunt(rec, tmp, 'squirtle', 12, 'r1_campo', seed=9, off=(60, 90))
            beto.audio = lambda *_: None
            for q, name in ((g, 'Nina'), (beto, 'Beto')):
                q.effects = True
                Online(Link('127.0.0.1', host.port, name, PLAIN, 'pinheiro', True), name, PLAIN).start(q)
            text = 'No mundo online a conversa fica no mesmo painel'
            both(rec, text, g, beto, lambda: g.net.peers and beto.net.peers, 9)
            beto.net.say('Oi! Bora caçar na Rota 1?')
            both(rec, text, g, beto, lambda: False, 2)
            g.keydown(p.K_o)
            for c in 'Bora! Já estou aqui':
                both(rec, text, g, beto, lambda: True)
                g.type(c)
            g.press(p.K_RETURN)
            both(rec, text, g, beto, lambda: False, 3.5)
        finally:
            for q in (g, beto):
                if q.net:
                    q.net.link.close()
            host.stop()


if __name__ == '__main__':
    main()
