"""Fotografa todas as telas da interface para revisão visual.

    PYTHONPATH=src python tools/checks/telas.py PASTA [nome ...]
"""
import os
import sys
from pathlib import Path

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path[:0] = [str(Path(__file__).resolve().parents[2] / 'src')]

import pygame as p
from pygame import Vector2 as V
from vale.game import Game, Growth, ensure_display, get_ui, get_stage
from vale.gameplay.pokemon import xp_for_level
from vale.settings import Settings
from vale.ui import interface as ux
from vale.ui import atlas, goals, summary
from vale.ui.options import OptionsMenu
from vale.ui.title import TitleScreen
from vale.world import vale, village

OUT = Path(sys.argv[1])
ONLY = sys.argv[2:]
OUT.mkdir(parents=True, exist_ok=True)
ensure_display()
SCREENS = {}


def screen(fn):
    SCREENS[fn.__name__] = fn
    return fn


def journey(level=14, at=(43, -8), hour=11):
    g = Game(Growth.begin(None, 'charmander'), tactical=True)
    g.audio = lambda *a: None
    pr = g.progress
    pr.lesson, pr.delivered = None, True
    k = pr.key
    for line in ('pikachu', 'pidgey', 'geodude', 'oddish'):
        pr.add_captured(line, 9)
    pr.instances[k].xp_total = pr.total[k] = xp_for_level(level) + 90
    pr.refresh()
    pr.seen.update(('pikachu', 'pidgey', 'geodude', 'oddish', 'caterpie', 'rattata', 'charmander', 'spearow'))
    pr.pack[1], pr.pack[2] = 4, 2
    vale.start(g)
    vale.arrive(g, vale.point(*at))
    g.hour = hour
    g.life = pr.max_hp
    run(g, 40)
    return g


def run(g, n=12):
    for _ in range(n):
        g.step(1 / 30, V())
        g.draw()


def shot(g):
    g.draw()
    g.veil = 0      # sem o escurecimento da troca de cena
    g.draw()
    return get_stage().still().copy()


@screen
def campo():
    return shot(journey())


@screen
def luta():
    g = journey(at=(45, 14))
    sp = min(g.spawns.spawns, key=lambda q: q.pos.distance_to(g.pos))
    g.pos = sp.pos + V(-130, 30)
    g.pet = sp.pos + V(-80, 10)
    run(g, 4)
    g.spawns.focus(g, sp)
    g.target_locked = True
    g.cast(0)
    run(g, 22)
    g.cursor = V(ux.move_rect(1, ux.places(g)).center)
    return shot(g)


@screen
def mochila():
    g = journey()
    g.bag = True
    return shot(g)


@screen
def mochila_pedras():
    g = journey()
    g.bag, g.bag_tab = True, 1
    g.progress.stones['fire_stone'] = 1
    return shot(g)


@screen
def equipar():
    from vale.gameplay import gear
    g = journey()
    for k in ('charcoal', 'leftovers', 'quick_claw', 'everstone'):
        g.progress.pack[gear.slots()[k]] = 1
    g.bag, g.bag_tab = True, 2
    return shot(g)


@screen
def creche():
    from vale.ui import nursery
    g = journey()
    g.progress.add_captured('pidgey', 8)
    g.pos = vale.door('vr_garden') + V(0, 20)
    g.keydown(p.K_RETURN)
    nursery.show(g)
    nursery.pick(g, next(u for u in nursery.listed(g) if g.progress.instances[u].line == 'pidgey'))
    return shot(g)


@screen
def teclado_da_tela():
    from vale.ui import focus
    g = journey()
    summary.show(g)
    g.keydown(p.K_n)
    focus.pad = True
    im = shot(g)
    focus.pad = False
    return im


@screen
def pausa():
    g = journey()
    g.paused = True
    return shot(g)


@screen
def pokedex():
    g = journey()
    ux.dex_select(g, tuple(ux.DEX).index('charmander'))
    g.dex_time = 1
    return shot(g)


@screen
def ficha():
    g = journey()
    summary.show(g)
    return shot(g)


@screen
def mapa():
    g = journey()
    atlas.show(g)
    return shot(g)


@screen
def objetivos():
    g = journey()
    goals.show(g)
    return shot(g)


@screen
def contratos():
    g = journey()
    g.board = True
    return shot(g)


@screen
def exploracao():
    g = journey()
    g.field.menu = True
    return shot(g)


@screen
def loja():
    g = journey()
    g.open_shop()
    return shot(g)


@screen
def ginasio():
    g = journey()
    g.trial = 'offer'
    return shot(g)


@screen
def insignia():
    g = journey()
    g.trial = 'badge'
    return shot(g)


@screen
def aulas():
    g = Game(Growth.begin(None, 'squirtle'), tactical=True)
    g.audio = lambda *a: None
    vale.start(g)
    run(g, 40)
    return shot(g)


def indoor(menu, tab=0):
    g = journey()
    village.change(g, 'hall', 550, 380, 6)
    g.menu, g.tab = menu, tab
    g.row = g.page = 0
    return shot(g)


@screen
def pc():
    return indoor('depot')


@screen
def pc_itens():
    return indoor('depot', 1)


@screen
def enfermeira():
    return indoor('talk')


@screen
def guia():
    return indoor('guide')


def front(change):
    path = OUT / '.save.json'
    pr = Growth.begin(path, 'charmander')
    pr.save()
    t = TitleScreen(path, Settings(None))
    change(t)
    t.step(1.2)
    s = p.Surface((1100, 660))
    t.draw(s, V())
    path.unlink()
    return s


@screen
def abertura():
    return front(lambda t: None)


@screen
def escolha():
    return front(lambda t: setattr(t, 'picking', True))


@screen
def novo_jogo():
    return front(lambda t: setattr(t, 'confirm', True))


@screen
def opcoes():
    return front(lambda t: setattr(t, 'options', OptionsMenu(t.settings)))


@screen
def teclas():
    def change(t):
        t.options = OptionsMenu(t.settings)
        t.options.page, t.options.cell = 0, 0
    return front(change)


for name, fn in SCREENS.items():
    if not ONLY or name in ONLY:
        try:
            p.image.save(fn(), OUT / f'{name}.png')
        except Exception as e:
            print(name, type(e).__name__, e)
            if ONLY:
                raise
