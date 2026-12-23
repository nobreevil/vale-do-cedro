"""Painéis fixos do campo: mochila rápida, registro, recolher e conversa."""
import _bootstrap  # noqa: F401
from pathlib import Path
from tempfile import TemporaryDirectory
import pygame as p
from pygame import Vector2 as V
from vale.game import Game, Growth
from vale.settings import Settings
from vale.ui import dock
from vale.ui import interface as ux
from vale.world import vale

with TemporaryDirectory() as tmp:
    cfg = Settings(Path(tmp) / 'c.json')
    g = Game(Growth.begin(None, 'charmander'), tactical=True, settings=cfg)
    g.audio = lambda *_: None
    vale.start(g)
    g.progress.lesson = None
    g.step(1 / 30, V())
    g.draw()
    click = lambda r, b=1: g.click(V(r.center), b)
    at = lambda key: dock.cell(next(i for i, q in enumerate(dock.slots(g)) if q and q[1] == key))

    # Escolher bola, usar poção e recusar o que falta, sem abrir a mochila.
    g.progress.pack[g.progress.ball_indices()['greatball']] = 2
    click(at('greatball'))
    assert g.progress.selected_ball == 'greatball' and not g.bag
    g.life, n = 10, g.progress.pack[1]
    click(at(1))
    assert g.life > 10 and g.progress.pack[1] == n - 1
    bait = next(q for q in dock.slots(g) if q and q[0] == 'bait' and q[2] == 0)
    click(at(bait[1]))
    assert g.progress.selected_bait == 'simple'
    from vale.gameplay import gear
    g.progress.pack[gear.slots()['charcoal']] = 1
    click(at('charcoal'))
    assert g.bag and g.bag_tab == 2
    g.keydown(p.K_ESCAPE)

    # O painel segura o clique: nada acontece no campo atrás dele.
    g.goal = None
    click(dock.cell(15), 3)
    click(dock.log_rect(g), 3)
    assert g.goal is None

    # Recolher cada painel fica nas configurações.
    click(dock.head(dock.BAG))
    click(dock.tabs(g)[0][2])
    g.keydown(p.K_b)
    g.draw()
    saved = Settings(cfg.path)
    assert not (saved.panel_bag or saved.panel_log or saved.panel_battle)
    assert dock.log_rect(g).h == dock.HEAD and not ux.battle_rows(g)
    assert not dock.click(g, V(dock.cell(5).center), 1)
    click(dock.tabs(g)[0][2])
    click(dock.head(dock.BAG))
    g.keydown(p.K_b)
    assert cfg.panel_bag and cfg.panel_log and cfg.panel_battle

    # O registro conta o que aconteceu, soma repetidos e ignora dicas.
    g.msg('Siga a rua de pedra')
    g.msg('L    Contratos   •   J    Objetivos')
    before = len(g.journal.lines)
    for _ in range(2):
        g.msg('Loot: +23 moedas')
    assert len(g.journal.lines) == before + 1 and g.journal.lines[-1][1:] == ['loot', 2]
    g.earn(20)
    assert any('+20 XP' in q[0] for q in g.journal.lines)
    for i in range(200):
        g.journal.add(f'linha {i}')
    assert len(g.journal.lines) == dock.KEEP
    g.growing = None
    g.draw()
    # O painel tem a altura do que há para ler.
    full, g.journal.lines = g.journal.lines, g.journal.lines[-2:]
    assert dock.log_rect(g).h == dock.LOG.h - 3 * dock.ROW and dock.log_rect(g).bottom == dock.LOG.bottom
    g.draw()
    g.journal.lines = full

    # Sem novidade o registro vira só o título. Volta com uma novidade, com o mouse e com um clique.
    def wait(t):
        for _ in range(round(t * 30)):
            dock.tick(g, 1 / 30)
    g.cursor = V(550, 300)
    wait(dock.PEEK + 1)
    small = dock.log_rect(g)
    assert small.h == dock.HEAD and small.w < 90 and small.bottom == dock.LOG.bottom and cfg.panel_log
    assert not dock.click(g, V(dock.LOG.center), 1)         # o campo volta a receber o clique
    g.draw()
    g.msg('Siga a rua de pedra')
    wait(1)
    assert dock.log_rect(g) == small                        # dica não abre
    g.msg('Loot: +50 moedas')
    wait(1)
    assert dock.log_rect(g) == dock.LOG
    g.draw()
    g.cursor = V(dock.LOG.center)
    wait(dock.NEWS + 5)
    assert dock.log_rect(g) == dock.LOG
    g.cursor = V(550, 300)
    wait(3)
    assert dock.log_rect(g) == small
    click(dock.tabs(g)[0][2])
    wait(dock.PEEK - 1)
    assert dock.log_rect(g) == dock.LOG
    click(dock.tabs(g)[0][2])                               # recolhido de vez: nem novidade abre
    g.msg('Loot: +60 moedas')
    wait(1)
    assert dock.log_rect(g) == small and not cfg.panel_log
print('Painéis OK')
