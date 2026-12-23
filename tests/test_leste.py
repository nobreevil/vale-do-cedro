"""Leste de Kanto: Cerulean, Casa do Bill, Vermilion, a história da região e os dois ginásios novos."""
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
import _bootstrap  # noqa: F401
from vale.game import Game, Growth, V, ensure_display, p
from vale.gameplay import contracts, duel, gear, gym, records
from vale.gameplay.pokemon import xp_for_level
from vale.engine import music
from vale.ui import atlas, jobs
from vale.world import depths, east_rooms, leste, vale

ensure_display()


def play(path=None, starter='squirtle', level=20):
    pr = Growth.begin(path, starter)
    pr.instances[starter].xp_total = pr.total[starter] = xp_for_level(level)
    pr.lesson = None
    pr.refresh()
    g = Game(pr, tactical=True)
    g.audio = lambda *_: None
    vale.start(g)
    g.roll = Random(5)
    return g


def use(g, key):
    """Chega perto e aperta Enter."""
    at = vale.point(*vale.SPECIAL[key][:2])
    vale.arrive(g, next(at + d for d in (V(0, 40), V(0, 64), V(0, 0), V(-50, 10), V(50, 10), V(0, -50)) if g.field.free(at + d)))
    assert vale.near(g) == key, (key, vale.near(g))
    g.keydown(p.K_RETURN)


def visit(g, room, *keys):
    vale.arrive(g, vale.door(room))
    g.keydown(p.K_RETURN)
    assert g.room == room
    g.indoor = V(550, 420)
    notes = []
    for k in keys:
        east = east_rooms.serve(g, k)
        g.room_note = east
        notes.append(east)
    g.draw()
    g.keydown(p.K_ESCAPE)
    assert not g.room
    return notes


with TemporaryDirectory() as tmp:
    path = Path(tmp) / 'save.json'
    g = play(path)
    pr = g.progress
    enter = p.K_RETURN

    # Fósseis: pede confirmação e só um pode ser levado.
    vale.arrive(g, vale.point(81.9, -72.2))
    use(g, 'fossil_omanyte')
    assert not records.FOSSILS.keys() & pr.cleared
    g.keydown(enter)
    assert 'fossil_omanyte' in pr.cleared and east_rooms.gone(g, 'fossil_kabuto')

    # Água de Cerulean: as válvulas só respondem depois da tarefa, e o prêmio sai uma vez.
    assert all(east_rooms.gone(g, k) for k in east_rooms.VALVES)
    visit(g, 'ce_water', enter)
    for k in east_rooms.VALVES:
        use(g, k)
    item, coins = gear.slots()['mystic_water'], pr.pack[4]
    visit(g, 'ce_water', enter, enter)
    assert pr.pack[item] == 1 and pr.pack[4] == coins + 700

    # O navio só abre com o convite. No Bill, a ordem errada recomeça.
    use(g, 'ship')
    assert not g.room
    lua, agua, terra = east_rooms.ORDER
    visit(g, 'bill', enter, lua, terra)
    assert 'bill_convite' not in pr.cleared and g.wires == 0
    visit(g, 'bill', lua, agua, terra)
    assert 'bill_convite' in pr.cleared
    use(g, 'ship')
    assert g.room == 've_ship'
    east_rooms.serve(g, enter)
    g.draw()
    g.keydown(p.K_ESCAPE)
    use(g, 'selo_lua')
    use(g, 'selo_cais')
    assert set(east_rooms.SEALS) <= pr.cleared
    assert Growth(path).cleared == pr.cleared
    keys = {q.key: q for q in records.GOALS}
    assert all(keys[k].done(g) for k in ('fossil', 'agua', 'bill', 'selos'))

    # Toda sala nova abre, conversa e tem música própria da cidade.
    for key in leste.BUILDINGS:
        if key in east_rooms.ROOMS:
            assert all(visit(g, key, enter, enter)), key
            g.room = key
            assert music.place(g) == ('cerulean' if key[:2] in ('ce', 'bi') else 'porto'), key
            g.room = None

    # Terminais levam ao mural da própria cidade, e cada contrato existe.
    assert jobs.TABS[vale.TERMINALS['cerulean'][2]] == 'Cerulean' and jobs.TABS[vale.TERMINALS['vermilion'][2]] == 'Vermilion'
    assert len(jobs.TABS) == len(jobs.PAGES) and all(k in contracts.JOBS for page in jobs.PAGES for k in page)
    assert all(not jobs.tab(a).colliderect(jobs.tab(b)) for a in range(len(jobs.TABS)) for b in range(a))

    # Do sul de Pallet ao navio, e de volta, sempre pela passagem mais curta.
    assert vale.region(depths.hop(vale.door('care'), vale.door('ve_care'))) == 'Rota 2'
    assert vale.region(depths.hop(vale.door('ce_care'), vale.door('pw_care'))) == 'Rota 4'

    # Selvagens do leste: chão livre, fora da trilha segura e longe das cidades.
    for key, at in leste.HUNTS.items():
        for q in vale.patrol_route(*at):
            assert g.field.free(V(q)) and vale.world().material(V(q)) != 1, key
            assert vale.region(V(q)).startswith('Rota'), (key, vale.region(V(q)))


def challenge(key, starter='squirtle', level=22):
    g = play(None, starter, level)
    vale.arrive(g, vale.point(*gym.GYMS[key]['kaio']))
    gym.start(g, key)
    for _ in range(300):
        if g.active:
            break
        g.step(1 / 30, V())
    return g


def signature(g, moves):
    """Leva o duelo até o último Pokémon e espera a assinatura do líder."""
    for _ in range(4000):
        g.life = g.progress.max_hp
        g.statuses.clear_all()
        if g.duel.lane:
            return g.duel.lane
        if g.active and g.duel.foe.species != g.duel.ace:
            g.hp = g.duel.foe.hp = min(1, g.hp)
        g.step(1 / 30, V())
    raise AssertionError('sem assinatura')


for key in ('cerulean', 'vermilion'):
    g = challenge(key)
    lane = signature(g, 1)
    # Aviso longo, com chão seco ao alcance de uma esquiva, e resposta aberta em seguida.
    assert lane.impact - lane.start >= .85
    assert not lane.outside(g.pet), key
    way = lane.escape(g.pet)
    assert any(lane.outside(g.pet + way * d) and g.field.free(g.pet + way * d) for d in range(20, 190, 6)), key
    g.draw()
    seen = []
    while g.duel.lane:
        g.life = g.progress.max_hp
        if g.duel.lane not in seen:
            seen.append(g.duel.lane)
            assert g.duel.lane.impact - g.t >= .85 or len(seen) == 1
        g.step(1 / 30, V())
    assert g.duel.exposed > g.t and len(seen) == (2 if key == 'vermilion' else 1), (key, len(seen))
    if key == 'vermilion':
        assert set(seen[0].bands).isdisjoint(seen[1].bands)         # o segundo choque usa as outras faixas
    # A insígnia é única, e a revanche não paga de novo.
    g.duel.win(g)
    assert g.progress.badges == [key] and g.trial == 'badge'
    g.draw()
    g.keydown(p.K_RETURN)
    coins = g.progress.pack[4]
    gym.start(g, key)
    g.duel.win(g)
    assert g.trial == 'again' and g.progress.pack[4] == coins and g.progress.badges == [key]
print('Leste OK')
