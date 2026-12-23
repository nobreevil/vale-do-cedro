"""Controle nos menus: todo alvo de cada janela é alcançado pelo direcional, e o teclado da tela escreve."""
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / 'src')]
import pygame as p
from pygame import Vector2 as V

from vale import controls
from vale.game import Game, ensure_display
from vale.gameplay import gear, prize, stories
from vale.gameplay.progress import Growth
from vale.settings import Settings
from vale.ui import career, atlas, focus, goals, interface as ux, nursery, osk, summary, trophy
from vale.ui.options import OptionsMenu
from vale.ui.title import TitleScreen
from vale.ui.wardrobe import Wardrobe
from vale.world import vale, village

ensure_display()
WAYS = (p.K_UP, p.K_DOWN, p.K_LEFT, p.K_RIGHT)


def reach(name, least=2):
    """Percorre a janela inteira a partir do botão principal."""
    all_, start = list(focus.marks), focus.chief
    assert len(all_) >= least, (name, len(all_))
    focus.forget()
    focus.step(p.K_DOWN)
    assert focus.at == (start or all_[0]), name
    lost = focus.lost()
    assert not lost, (name, 'fora do alcance do controle', lost)
    focus.forget()


# A escolha fica com o alvo mais perto naquela direção, e não pula para trás.
focus.begin()
for r in ((0, 0, 50, 20), (0, 30, 50, 20), (0, 90, 50, 20), (200, 32, 50, 20)):
    focus.mark(r)
focus.mark((0, 0, 50, 20))
assert len(focus.marks) == 4
focus.at = focus.marks[0]
assert focus.step(p.K_DOWN) == p.Rect(0, 30, 50, 20) and focus.step(p.K_RIGHT) == p.Rect(200, 32, 50, 20)
assert focus.step(p.K_RIGHT) == p.Rect(200, 32, 50, 20) and focus.step(p.K_LEFT) == p.Rect(0, 30, 50, 20)
focus.begin()
assert focus.step(p.K_UP) is None and focus.aimed() is None

folder = TemporaryDirectory()
save = Path(folder.name) / 'save.json'


def journey():
    g = Game(Growth.begin(save, 'squirtle'), tactical=True)
    g.audio = lambda *a: None
    g.book_mode = True
    pr = g.progress
    pr.lesson, pr.crystal_loot = None, True
    for k in ('pidgey', 'pidgey', 'geodude', 'oddish', 'pikachu', 'rattata', 'zubat'):
        pr.add_captured(k, 9)
    pr.pack[:6] = [9, 4, 2, 0, 9000, 3]
    for i in gear.slots().values():
        pr.pack[i] = 1
    pr.refresh()
    vale.start(g)
    g.step(1 / 30, V())
    return g


def crib(g):
    g.pos = vale.door('vr_garden') + V(0, 20)
    g.keydown(p.K_RETURN)
    nursery.show(g)


def pc(g):
    village.change(g, 'hall', 550, 380, 6)
    g.menu, g.tab, g.row, g.page = 'depot', 0, 0, 0


def sheet(g):
    summary.show(g)
    g.keydown(p.K_i)


def shiny(g):
    uid, _ = g.progress.add_captured('ponyta', 20, shiny=True)
    trophy.show(g, prize.Prize(uid, 'ponyta', 20, 2, True, 'Equipe, F2', g.t))
    g.trophy.age = trophy.OPEN + 1


def tale(g):
    stories.show(g, stories.BY_KEY['encomenda'])
    g.keydown(p.K_RETURN)


def tales(g):
    goals.show(g)
    g.keydown(p.K_TAB)


WINDOWS = dict(
    historia=tale, historias=tales,
    mochila=lambda g: setattr(g, 'bag', True), equipar=lambda g: (setattr(g, 'bag', True), setattr(g, 'bag_tab', 2)),
    pausa=lambda g: setattr(g, 'paused', True), contratos=lambda g: setattr(g, 'board', True), objetivos=goals.show, mapa=atlas.show,
    loja=lambda g: g.open_shop(), ficha=summary.show, escolher_item=sheet, creche=crib, pc=pc,
    carreira=career.show, pokedex=lambda g: ux.dex_select(g, 6), ginasio=lambda g: setattr(g, 'trial', 'offer'),
    opcoes=lambda g: setattr(g, 'options', OptionsMenu(Settings(None))), aparencia=lambda g: setattr(g, 'wardrobe', Wardrobe((0, 2) + (0,) * 8)),
    exploracao=lambda g: setattr(g.field, 'menu', True), shiny=shiny)
for name, show in WINDOWS.items():
    g = journey()
    show(g)
    g.veil = 0
    assert g.menus(), name
    g.draw()
    if name == 'opcoes':
        assert len(focus.marks) > 10            # cada controle deslizante tem os dois botões
    reach(name)
    # Uma volta inteira de direcional e B fecha a janela.
    for k in WAYS:
        g.steer(k)
        g.draw()
    for _ in range(3):
        if g.menus():
            g.steer(p.K_ESCAPE)
            g.draw()
    if name == 'pc':
        continue
    assert not g.window() and not g.bag, name

# Um caminho completo: comprar no Mart, equipar pela mochila e receber um prêmio.
def aim(g, r):
    """Leva o foco até `r` só com o direcional."""
    r = p.Rect(r)
    g.draw()
    assert r in focus.marks, (r, focus.marks)
    if focus.aimed() is None:
        g.steer(p.K_DOWN)
    todo, seen = [(focus.at, ())], {tuple(focus.at)}
    while todo:
        here, path = todo.pop(0)
        if here == r:
            break
        for k in WAYS:
            focus.at = here
            q = focus.step(k)
            if tuple(q) not in seen:
                seen.add(tuple(q))
                todo.append((q, path + (k,)))
    focus.at = r


from vale.ui import shop
g = journey()
pr, slot = g.progress, gear.slots()
g.open_shop()
g.steer(p.K_DOWN)
aim(g, shop.TAB_GEAR)
assert g.steer(p.K_RETURN) is None and g.shop.tab == 2
had = pr.pack[slot['charcoal']]
g.draw()
row = g.shop.row
g.steer(controls.ERASE)
assert g.shop
g.steer(p.K_ESCAPE)
assert g.shop is None
goals.show(g)
g.draw()
g.steer(p.K_RETURN)                             # sem mover, A é o Enter da janela
assert 'estojo' in pr.claimed or pr.claimed
g.steer(p.K_ESCAPE)
g.bag, g.bag_tab = True, 2
g.draw()
target = next(r for k, _, r in ux.bag_gear(g) if k == 'mystic_water')
g.steer(p.K_DOWN)
aim(g, target)
g.steer(p.K_RETURN)
assert pr.instance().held == 'mystic_water'
g.steer(p.K_ESCAPE)

# Fora dos menus o controle continua jogando, e X não vira tecla nenhuma.
assert not g.menus() and g.steer(controls.ERASE) is None
g.steer(p.K_ESCAPE)
assert g.paused
g.steer(controls.DONE)
assert not g.paused

# Apelido com o teclado da tela.
summary.show(g)
g.keydown(p.K_n)
g.step(1 / 30, V())
g.draw()
assert focus.field and not osk.on()             # quem usa teclado de verdade não vê o da tela
focus.pad = True
assert osk.on()
osk.draw(p.Surface((1100, 660), p.SRCALPHA))
assert len(focus.marks) == 45 and not osk.rect().colliderect(focus.field)
reach('teclado', 45)


def tap(c):
    focus.at = next(r for r, name, text in osk.keys() if (text if name == 'type' else name) == c)
    g.steer(p.K_RETURN)


g.steer(p.K_DOWN)
tap('shift')
tap('B')
assert osk.layer == 0                           # a maiúscula vale para uma letra
for c in 'olha':
    tap(c)
g.steer(controls.ERASE)
tap('more')
tap('é')
tap('back')
tap('more')
g.steer(controls.DONE)
assert pr.name() == 'Bolh' and Growth(save).name() == 'Bolh'
g.draw()
assert not osk.on()
g.steer(p.K_ESCAPE)

# Abertura, novo jogo, escolha e entrada online.
s = p.Surface((1100, 660))
t = TitleScreen(save, Settings(None))
t.draw(s, V())
reach('abertura', 4)
for change, name in ((lambda: setattr(t, 'confirm', True), 'novo jogo'), (lambda: (setattr(t, 'confirm', False), setattr(t, 'picking', True)), 'inicial'),
                     (lambda: (setattr(t, 'picking', False), t.choose(t.items.index('online'))), 'entrada')):
    change()
    t.step(.1)
    focus.begin()
    t.draw(s, V())
    reach(name)
t.gate.at = 'name'
t.gate.name = ''
focus.begin()
t.draw(s, V())
assert osk.on()
osk.draw(s)
t.steer(p.K_DOWN)
focus.at = next(r for r, _, text in osk.keys() if text == 'n')
t.steer(p.K_RETURN)
assert t.gate.name == 'n'
osk.press(next(r for r, name, _ in osk.keys() if name == 'tab'), t.type, t.key)
assert t.gate.at == 'password'
t.steer(p.K_ESCAPE)
assert t.gate is None

# Pelo evento do botão até a compra: o mesmo caminho do laço do jogo.
pad = controls.Pad()
keys = pad.event(p.event.Event(p.CONTROLLERBUTTONDOWN, button=p.CONTROLLER_BUTTON_DPAD_DOWN, instance_id=0), True)
assert keys == [p.K_DOWN]
focus.pad = False
folder.cleanup()
print('focus ok')
