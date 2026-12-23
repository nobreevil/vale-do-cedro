"""Contratos da região nova, rondas e prêmio de cada objetivo."""
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / 'src')]
import pygame as p
from pygame import Vector2 as V

from vale.catalog import get_catalog
from vale.game import Game, ensure_display, walkable
from vale.gameplay import contracts, records
from vale.gameplay.contracts import JOBS
from vale.gameplay.progress import Growth
from vale.net import ledger
from vale.ui import goals, jobs
from vale.world import vale

ensure_display()
spawns = {q['id']: q for m in get_catalog().maps.values() for q in m.get('extra_spawns', [])}

# Toda página tem de uma a três linhas dentro da janela, e nenhum contrato ficou de fora.
assert len(jobs.TABS) == len(jobs.PAGES) and sorted(k for q in jobs.PAGES for k in q) == sorted(JOBS)
assert all(1 <= len(q) <= 3 for q in jobs.PAGES)
assert jobs.tab(len(jobs.PAGES) - 1).right <= 950
for k, job in JOBS.items():
    assert 50 <= job.reward <= (300 if k == 'tc_dugtrio' else 700 if k[:3] in ('df_', 'lg_', 'cm_', 'fo_') else 250) and job.goal >= 2
    if k in spawns:
        assert job.target == spawns[k]['species']
for place in ('r2_', 'vf_', 'pw_', 'r3_', 'lua_', 'df_', 'lg_', 'cm_', 'fo_'):
    assert any(k.startswith(place) for k in JOBS)

with TemporaryDirectory() as d:
    path = Path(d) / 'save.json'
    g = Game(Growth.begin(path, 'squirtle'), tactical=True)
    g.audio = lambda *a: None
    vale.start(g)
    pr = g.progress
    # Rondas: paradas em chão livre, na ordem, e o prêmio sai uma vez.
    for k in ('ronda_floresta', 'ronda_rota3', 'ronda_lua'):
        pr.journal.select(k)
        for n, (name, cell) in enumerate(JOBS[k].stops):
            at = vale.point(*cell)
            assert walkable(at), (k, name)
            g.pos = at + V(300, 0)
            contracts.patrol(g)
            assert pr.journal.counts.get(k, 0) == n
            g.pos = at
            contracts.patrol(g)
            assert pr.journal.counts[k] == n + 1
        assert pr.journal.select(k) == JOBS[k].reward and not pr.journal.active
    # O mural abre qualquer página e aceita pela tecla.
    g.keydown(p.K_l)
    for i in range(len(jobs.PAGES)):
        g.click(V(jobs.tab(i).center), 1)
        assert g.board_page == i
        g.draw()
    g.keydown(p.K_1)
    assert pr.journal.active == jobs.PAGES[-1][0]

    # Prêmios: todos existem, só saem com o objetivo feito e uma única vez.
    assert len({q.key for q in records.GOALS}) == len(records.GOALS) and all(q.key and (q.coins or q.items) for q in records.GOALS)
    first = records.GOALS[0]
    assert not records.claim(g, first)
    pr.crystal_loot = True
    had = pr.pack[:]
    goals.show(g)
    assert records.GOALS[g.goals] is first                  # abre no prêmio que espera
    g.draw()
    g.click(V(goals.MARK.center), 1)
    assert pr.pack[1] == had[1] + 2 and first.key in Growth(path).claimed
    assert g.goals is not None and not records.claim(g, first)
    g.draw()
    g.keydown(p.K_ESCAPE)
    # Quem já tinha terminado recebe também, e o aviso no campo aparece uma vez.
    records.remind(g)
    pr.delivered = True
    records.remind(g)
    assert 'Entrega no Centro' in g.note
    g.note = ''
    records.remind(g)
    assert not g.note
    assert goals.row(len(records.GOALS) - 1).bottom < goals.MARK.y - 20

    # O servidor não aceita que um prêmio recebido volte.
    a = pr.payload()
    b = dict(a, claimed=[])
    assert not ledger.excess(a, a, 1) and ledger.excess(a, b, 1)
print('prizes ok')
