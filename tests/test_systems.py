"""Ficha e apelido, objetivos, PC com ordem, filtro e soltura, Pokédex de vistos e capturados."""
import _bootstrap  # noqa: F401
import json
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from vale.game import Game, V, p, ensure_display
from vale.gameplay import records
from vale.gameplay.pokemon import NATURES, STAT_KEYS
from vale.gameplay.progress import Growth, xp_for_level
from vale.ui import atlas, box, goals, interface as ux, summary
from vale.world import depths, vale, village

ensure_display()


def play(path=None, starter='squirtle', extra=()):
    progress = Growth.begin(path, starter)
    progress.lesson = None
    rng = Random(3)
    for species, level, shiny in extra:
        progress.add_captured(species, level, shiny=shiny, rng=rng, location='Rota 1')
    g = Game(progress, tactical=True)
    g.audio = lambda *a: None
    g.roll = Random(5)
    vale.start(g)
    g.life = progress.max_hp
    return g


def ticks(g, seconds):
    for _ in range(int(seconds * 60)):
        g.step(1 / 60, V())


CROWD = [('pidgey', 4, False), ('rattata', 7, False), ('caterpie', 3, True), ('pidgey', 9, False),
         ('oddish', 8, False), ('geodude', 14, False), ('pidgey', 6, False), ('magikarp', 5, False)]

if __name__ == '__main__':
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / 'save.json'
        g = play(path, extra=CROWD)
        pr = g.progress

        # Ficha: abre com Y ou clique no parceiro em campo, congela o jogo e percorre a equipe.
        g.keydown(p.K_y)
        t = g.t
        ticks(g, .5)
        assert g.summary and g.summary.uid == 'squirtle' and g.t == t
        for _ in pr.party_uids:
            g.draw()
            g.keydown(p.K_RIGHT)
        assert g.summary.uid == 'squirtle'
        g.keydown(p.K_ESCAPE)
        assert g.summary is None and not g.paused
        rects = dict(ux.team_rects(g))
        g.click(V(rects['squirtle'].center), 1)
        assert g.summary.uid == 'squirtle'
        g.click(V(summary.CLOSE.center), 1)
        g.click(V(rects['pidgey#2'].center), 3)
        assert g.summary.uid == 'pidgey#2' and pr.key == 'squirtle'

        # Apelido: a letra que abre a edição não entra, acentos valem, 12 letras no máximo.
        g.press(p.K_n)
        g.type('n')
        g.draw()
        g.type('Pé de Vento Forte')
        assert g.summary.text == 'Pé de Vento ', repr(g.summary.text)
        g.press(p.K_e)          # letras não disparam ações do jogo
        g.press(p.K_BACKSPACE)
        g.press(p.K_RETURN)
        assert pr.instance('pidgey#2').nickname == 'Pé de Vento' and pr.name('pidgey#2') == 'Pé de Vento'
        assert Growth(path).name('pidgey#2') == 'Pé de Vento'
        assert not pr.rename('pidgey#2', ' kaio ')[0] and pr.name('pidgey#2') == 'Pé de Vento'
        g.press(p.K_n)
        g.draw()
        g.summary.text = '   '
        g.press(p.K_RETURN)
        assert pr.name('pidgey#2') == 'Pidgey'
        pr.rename('pidgey#2', 'Zé')
        g.press(p.K_ESCAPE)
        assert all(summary.nature_text(n) for n in NATURES)
        broken = json.loads(path.read_text())
        broken['instances'][1]['nickname'] = ['x']
        broken['seen'] = ['pidgey', 'nada', 4]
        odd = Path(tmp) / 'odd.json'
        odd.write_text(json.dumps(broken))
        assert Growth(odd).instance('pidgey#2').nickname is None and 'nada' not in Growth(odd).seen

        # PC: ordem, filtro, ficha e soltura com confirmação.
        village.change(g, 'hall', 900, 380, 1)
        g.keydown(p.K_RETURN)
        assert g.menu == 'depot'
        total = len(pr.instances)
        assert village._depot_list(g) == list(pr.instances)
        level = {u: pr.instance(u).compute(village.LINES)[0] for u in pr.instances}
        seen = {}
        for name in village.SORTS:
            seen[village.SORTS[g.pc_sort]] = village._depot_list(g)
            g.draw()
            g.keydown(p.K_o)
        assert g.pc_sort == 0 and all(len(q) == total for q in seen.values())
        assert [level[u] for u in seen['Nível']] == sorted(level.values(), reverse=True)
        assert seen['Nome'][-1] == 'pidgey#2'
        assert [pr.instance(u).iv_pct for u in seen['Potencial']] == sorted((i.iv_pct for i in pr.instances.values()), reverse=True)
        shown = {}
        for name in village.FILTERS:
            shown[village.FILTERS[g.pc_filter]] = village._depot_list(g)
            g.draw()
            g.click(V(box.FILTER.center), 1)
        assert len(shown['Equipe']) == 6 and len(shown['Esta Box']) == total - 6 and len(shown['Shiny']) == 1
        assert len(shown['Repetidos']) == 3
        g.pc_filter = 2
        g.keydown(p.K_e)                    # Box 2 está vazia
        assert village._depot_list(g) == [] and g.menu == 'depot'
        for k in (p.K_RETURN, p.K_s, p.K_g, p.K_SPACE, p.K_DOWN):
            g.keydown(k)
        assert g.summary is None and g.freeing is None
        g.draw()
        g.keydown(p.K_q)
        prey = village._depot_list(g)[0]
        g.keydown(p.K_RETURN)
        assert g.summary.uid == prey
        g.draw()
        g.keydown(p.K_ESCAPE)
        assert g.summary is None and g.menu == 'depot'
        g.reserve[prey] = (3, 0)
        species = pr.instance(prey).line
        g.keydown(p.K_s)
        g.draw()
        assert g.freeing == prey
        g.keydown(p.K_ESCAPE)
        assert prey in pr.instances and g.menu == 'depot'
        g.keydown(p.K_s)
        g.click(V(village.FREE_YES.center), 1)
        assert prey not in pr.instances and prey not in g.reserve and species in pr.caught
        again = Growth(path)
        assert prey not in again.instances and species in again.caught and set(again.party_uids) == set(pr.party_uids)
        # O inicial e quem está na equipe não podem ser soltos.
        g.pc_filter = 0
        for uid, word in (('squirtle', 'primeiro'), (pr.party_uids[-1], 'Guarde')):
            g.row = village._depot_list(g).index(uid)
            g.keydown(p.K_s)
            assert g.freeing is None and word in g.message
        pr.store_to_box('pidgey#2', 0)
        assert not pr.release('squirtle')[0] and pr.release('pidgey#2')[0]

    # Pokédex: vistos ao passar perto, capturados para sempre, silhueta até o encontro.
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / 'save.json'
        g = play(path)
        pr = g.progress
        assert pr.caught == {'squirtle'} and records.hidden(g, 'pidgey') and not records.hidden(g, 'squirtle')
        g.keydown(p.K_TAB)
        g.draw()
        ux.dex_select(g, tuple(ux.DEX).index('pidgey'))
        g.draw()
        g.click(V(ux.dex_skill(0).center), 1)
        assert g.dex_preview is None
        g.keydown(p.K_ESCAPE)
        sp = next(s for s in g.spawns.spawns if s.id == 'campina')
        g.calm_until = 1e9
        g.pos = sp.pos + V(-150, 0)
        ticks(g, 1)
        assert 'pidgey' in pr.seen and 'pidgey' not in pr.caught and 'pidgey' in Growth(path).seen
        pr.add_captured('pidgey', 4, rng=Random(1))
        assert 'pidgey' in pr.caught
        # Evoluir registra a nova forma.
        pr.total['squirtle'] = xp_for_level(16) - 1
        pr.refresh()
        pr.gain(200)
        assert pr.form == 'wartortle' and 'wartortle' in pr.caught
        assert any('Pallet' in q for q in records.where(g, 'pidgey')) and any('Pesca' in q for q in records.where(g, 'magikarp'))
        assert any('evolução de Pidgey' in q for q in records.where(g, 'pidgeotto'))
        for species in ux.DEX:
            records.where(g, species)
        # Um arquivo sem os campos novos conta a coleção atual.
        old = json.loads(path.read_text())
        old.pop('seen'), old.pop('caught')
        path.write_text(json.dumps(old))
        assert Growth(path).caught >= {'pidgey', 'wartortle'} and Growth(path).seen >= {'pidgey'}

    # Objetivos: seguem a história e continuam depois da entrega e da insígnia.
    g = play()
    pr = g.progress
    order = []
    def now():
        q = records.current(g)
        return q.title if q else None
    assert now() == 'O estojo da Lia'
    pr.crystal_loot = True
    assert now() == 'Entrega no Centro'
    pr.delivered = True
    assert now() == 'Uma equipe de verdade' and 'Entrega concluída' not in g.objective()
    for species in ('pidgey', 'rattata'):
        pr.add_captured(species, 5, rng=Random(1))
    assert now() == 'Insígnia Pedra'
    g.keydown(p.K_j)
    t = g.t
    ticks(g, .3)
    # Abre no primeiro prêmio que espera; depois de receber os três, abre no objetivo atual.
    assert g.goals == 0 and g.t == t
    for _ in range(3):
        g.keydown(p.K_RETURN)
        g.keydown(p.K_ESCAPE)
        g.keydown(p.K_j)
    assert g.goals == 3 and g.t == t
    g.draw()
    g.keydown(p.K_DOWN)
    g.draw()
    g.keydown(p.K_UP)
    g.keydown(p.K_RETURN)
    assert g.goals is None and g.atlas is None and g.trip.name == 'Pewter'
    pr.badges.append('pewter')
    assert now() == 'Ao pé do Monte Lua'
    pr.cleared.add('r3_camp')
    assert now() == 'Luar no Monte Lua'
    pr.cleared.add('lua_pedra')
    assert now() == 'Treinadores da estrada' and records.current(g).place(g) == 'Rota 3'
    pr.cleared.update(('duel_nico', 'duel_lara', 'duel_tadeu'))
    assert records.current(g).place(g) == 'Monte Lua'
    pr.cleared.update(('duel_ivo', 'duel_dalia'))
    for flags, badge, title in ((('fossil_kabuto',), '', 'Pedra que guarda história'), ((), 'cerulean', 'Insígnia Cascata'),
                                (records.VALVES, '', 'Água limpa em Cerulean'), (tuple('duel_' + k for k in records.BRIDGE), '', 'Desafio da Ponte Nugget'),
                                (('bill_convite',), '', 'O teleporte do Bill'), ((), 'vermilion', 'Insígnia Trovão'), (records.SEALS, '', 'Selos falsos da Silph')):
        assert now() == title and records.current(g).place(g)
        pr.cleared.update(flags)
        pr.badges.extend([badge] if badge else [])
    assert now() == 'Trabalho de campo'
    pr.journal.finished = 5
    assert now() == 'Um ovo na estrada'
    pr.cleared.add('egg')
    assert now() == 'Parceiro veterano'
    pr.total['squirtle'] = xp_for_level(20)
    pr.refresh()
    assert now() == 'Mural em dia'
    pr.journal.finished = 15
    assert now() == 'Vocação e ofício'
    pr.journal.vocation, pr.journal.craft = 'mare', 'medico'
    assert now() == 'Por dentro da montanha' and records.current(g).place(g) == 'Galerias Fundas'
    pr.cleared.update('andar_' + k for k in depths.FLOORS)
    assert now() == 'Treinador de elite'
    pr.journal.xp = xp_for_level(50)
    assert now() == 'Pokédex do Vale' and records.missing_place(g) in [q[0] for q in atlas.PLACES]
    g.keydown(p.K_j)
    g.click(V(goals.row(0).center), 1)
    g.draw()
    assert goals.place(g) is None
    g.click(V(goals.CLOSE.center), 1)
    pr.caught |= records.local(g)
    assert now() is None and 'concluídos' in g.objective()
    g.keydown(p.K_j)
    g.draw()
    print('Sistemas OK')
