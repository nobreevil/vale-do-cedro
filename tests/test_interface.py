"""Interface: medidas, teclas em destaque, telas cheias e textos dentro das caixas."""
import _bootstrap  # noqa: F401
import pygame as p
from pygame import Vector2 as V
from vale.game import Game, Growth, get_ui
from vale.ui import atlas, box, design, dex, goals, hub, jobs, options, shop, summary, dock, tutorial
from vale.ui import interface as ux
from vale.world import vale

SCREEN = p.Rect(0, 0, 1100, 660)


def apart(rects, name):
    rects = list(rects)
    for i, r in enumerate(rects):
        assert SCREEN.contains(r), (name, r)
        assert not any(r.colliderect(q) for q in rects[i + 1:]), (name, r)


g = Game(Growth.begin(None, 'charmander'), tactical=True)
g.audio = lambda *_: None
vale.start(g)
g.progress.lesson = None

# Alvos de clique visíveis e separados em cada tela.
def bar(n):
    """Todos os alvos da barra de um Pokémon com n golpes."""
    return [ux.move_rect(i, n) for i in range(-1, n)] + [ux.action_rect(i, n) for i in range(3)] + [ux.dodge_rect(n), ux.auto_rect(n)]


for n in range(ux.FEWEST, 11):
    apart(bar(n) + [ux.mega_rect(n)], 'golpes')
    ends = bar(n)
    assert abs(ends[0].x + ends[-3].right - ux.move_rect(-1).x - ux.action_rect(2).right) <= 1, n     # sempre centrada
# A barra mostra só os golpes do Pokémon em campo, e um clique onde não há casa não faz nada.
assert ux.places(g) == len(g.book) == 4
free = ux.move_rect(-1).center
assert not any(r.collidepoint(free) for r in bar(4)) and not ux.bar_rect(g).collidepoint(free)
apart([ux.tray_rect(q[0]) for q in ux.TRAY], 'atalhos')
apart([dock.BAG, dock.LOG, ux.TRAY_BOX, ux.COMPASS, p.Rect(ux.BL_X, ux.BL_Y, ux.BL_W, 24 + 5 * ux.BL_PITCH), tutorial.RECT] + bar(10), 'painéis do campo')
apart([dock.cell(i) for i in range(16)] + [dock.head(dock.BAG)], 'mochila rápida')
assert all(dock.BAG.contains(dock.cell(i)) for i in range(16)) and all(ux.TRAY_BOX.contains(ux.tray_rect(q[0])) for q in ux.TRAY)
apart([r for _, r in ux.bag_ball_rects() + ux.bag_item_rects() + ux.bag_bait_rects() + ux.bag_tab_rects()] + [ux.bag_shop_rect(), ux.BAG_CLOSE], 'mochila')
apart([r for _, r in ux.bag_stone_rects()], 'pedras')
apart([hub.row(i) for i in range(len(hub.ROWS))], 'pausa')
apart([dex.dex_cell(i) for i in range(dex.DEX_PAGE)] + [dex.PREV, dex.NEXT, dex.CLOSE] + [dex.dex_skill(i) for i in range(5)], 'pokedex')
apart([box.cell(i) for i in range(box.PER)] + [box.mate(i) for i in range(6)] + box.TABS + box.BOXES
      + [box.SORT, box.FILTER, box.PREV, box.NEXT, box.TAKE, box.STORE, box.OPEN, box.FREE, box.CLOSE], 'pc')
apart([options.key_rect(i) for i in range(len(options.controls.ACTIONS))] + [options.RESET, options.BACK_KEYS], 'teclas')
apart([options.OptionsMenu.row_rect(i) for i in range(len(options.ROWS))] + [options.BACK], 'opcoes')
apart([jobs.row(i) for i in range(3)] + [jobs.tab(i) for i in range(3)] + [jobs.CLOSE], 'contratos')
apart([shop.PokeMart.row_rect(i) for i in range(shop.ROWS_PER_PAGE)] + [shop.TAB_BUY, shop.TAB_SELL, shop.PAGE_PREV, shop.PAGE_NEXT, shop.CLOSE], 'loja')
assert max(atlas.row(i).bottom for i in range(len(atlas.PLACES))) < atlas.MARK.y and goals.MARK.bottom < goals.SHEET.bottom

# Teclas separadas do texto e nenhum símbolo sem desenho na fonte.
assert design.split('Esc    Voltar') == ('Esc', 'Voltar') and design.split('< >    Trocar') == ('< >', 'Trocar')
assert design.split('Baú vazio') == (None, 'Baú vazio')
for tall in (False, True):
    assert None not in design.face(16, True, tall).metrics('ÁÃÇÉÊÍÓÕÚáãçéêíóõú•×–…’∞%+|<>'), tall
assert design.width(design.clip('Wwwwwwwwwwww', 74, 11), 11) <= 74

# Pausa abre cada tela pelo menu e a volta ao jogo continua inteira.
opened = dict(sheet=lambda: g.summary, bag=lambda: g.bag, map=lambda: g.atlas is not None, dex=lambda: g.dex is not None,
              goals=lambda: g.goals is not None, jobs=lambda: g.board, field=lambda: g.field.menu)
for name, check in opened.items():
    g.keydown(p.K_ESCAPE)
    assert g.paused
    i = [q[0] for q in hub.items(g)].index(name)
    g.click(V(hub.row(i).center), 1)
    assert check() and not g.paused, name
    g.draw()
    g.keydown(p.K_ESCAPE)
    assert not check() and not g.paused, name

# Telas cheias cobrem o campo e usam a cor do tipo.
seen = set()
for form in ('charmander', 'squirtle', 'bulbasaur'):
    ux.dex_select(g, tuple(ux.DEX).index(form))
    g.progress.seen.add(form)
    g.draw()
    seen.add(tuple(get_ui().get_at((420, 20)))[:3])
g.dex = None
assert len(seen) == 3
summary.show(g)
g.draw()
print('Interface: alvos separados, teclas, menu de pausa e telas cheias OK')
