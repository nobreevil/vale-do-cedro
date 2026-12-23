"""Rota 3: percurso com parceiro, paredões, acampamento, selvagens, mapa e tabela de áreas."""
import _bootstrap
from collections import deque
from pathlib import Path
from tempfile import TemporaryDirectory

from vale.game import Game, V, ensure_display, p
from vale.engine import music
from vale.gameplay import economy, instinct, mob, records, session
from vale.gameplay.pokemon import xp_for_level
from vale.gameplay.progress import Growth
from vale.ui import atlas, goals
from vale.world import areas, east, pallet, route3, vale

ensure_display()
W = vale.world()


def play(path=None, starter='squirtle', level=13):
    pr = Growth.begin(path, starter)
    pr.lesson = None
    pr.delivered = True
    pr.instances[starter].xp_total = pr.total[starter] = xp_for_level(level)
    pr.refresh()
    g = Game(pr, tactical=True)
    g.audio = lambda *a: None
    vale.start(g)
    g.life = pr.max_hp
    return g


def go(g, name, limit=140):
    """Anda até o lugar do mapa seguindo a mesma rota que a seta mostra."""
    i = next(i for i, q in enumerate(atlas.PLACES) if q[0] == name)
    trip = atlas.Route(name, atlas.target(i))
    seen, apart, t = [], 0, 0
    while g.pos.distance_to(trip.goal) > 40:
        g.step(1 / 30, (trip.ahead(g.pos) - g.pos).normalize())
        t += 1 / 30
        assert t < limit, (name, vale.cell(g.pos))
        assert W.free(g.pos), vale.cell(g.pos)
        apart = max(apart, g.pos.distance_to(g.pet))
        if vale.region(g.pos) not in seen:
            seen.append(vale.region(g.pos))
    return seen, apart


# A tabela de áreas responde por região, piso, música, câmera e volta à rua.
for a in areas.AREAS:
    spot = vale.point(*vale.SPECIAL[a.leave][:2])
    assert vale.area(spot) is a and vale.region(spot) == a.name and vale.nearest(spot)[0] == a.city
    assert not vale.area(vale.point(*a.entry)) and W.free(vale.point(*a.entry)), a.name
    assert a.theme in music.LEVEL
assert not vale.area(vale.point(57, 10)) and areas.at((67, 5)) is None

for starter in ('bulbasaur', 'charmander', 'squirtle', 'pikachu'):
    g = play(starter=starter)
    vale.arrive(g, vale.door('pw_care'))
    out, gap = go(g, route3.CAMP)
    assert out == ['Pewter', 'Rota 3', route3.CAMP] and gap < 300, (starter, out, gap)
    back, gap = go(g, 'Pewter')
    assert back == [route3.CAMP, 'Rota 3', 'Pewter'] and gap < 300, (starter, back, gap)
    # A estrada nunca obriga a lutar.
    assert not g.active and g.life == g.progress.max_hp and not mob.fighting(g), starter

# Cada paredão só abre na subida.
for line, climb in route3.LEDGES:
    x = line[0][0] + 1.6
    while x < min(line[-1][0], 57):
        y = float(route3.lip(line, x))
        if abs(x - climb) > route3.STEP + .3:
            assert W.material(vale.point(x, y + .5)) == 5 and not W.free(vale.point(x, y + .5)), (x, y)
        x += .25
    y = float(route3.lip(line, climb))
    assert all(W.free(vale.point(climb + dx, y + dy / 10)) for dx in (-.6, 0, .6) for dy in range(-6, 18)), climb

# Fechadas as duas subidas, o acampamento fica isolado: não há atalho.
def reach(blocked):
    seen, queue = {(21, -62)}, deque([(21, -62)])
    while queue:
        x, y = queue.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            c = x + dx, y + dy
            if c in seen or not (15 <= c[0] <= 62 and -72 <= c[1] <= -52):
                continue
            path = [vale.point(x + dx * k / 6, y + dy * k / 6) for k in range(1, 7)]
            if all(W.free(q) for q in path) and not any(blocked(*((q - vale.ORIGIN) / 64)) for q in path):
                seen.add(c)
                queue.append(c)
    return seen


full = reach(lambda x, y: False)
assert {(43, -65), (34, -55), (44, -61)} <= full
for line, climb in route3.LEDGES:
    shut = reach(lambda x, y: abs(x - climb) < 1.4 and 0 < y - float(route3.lip(line, x)) < 1.2)
    assert (43, -65) not in shut and (34, -55) in shut, climb

# Selvagens: espécies, níveis, grupos, chão livre e distância da estrada.
g = play()
wild = [s for s in g.spawns.spawns if s.id.startswith('r3_')]
assert {s.species for s in wild} == {'spearow', 'ekans', 'jigglypuff'}
for key in route3.HUNTS:
    group = [s for s in wild if s.id.split('#')[0] == key]
    assert len(group) >= 2, key
    for s in group:
        assert 11 <= s.level_range[0] <= s.level_range[1] <= 14 and vale.region(s.home) == 'Rota 3'
        for a, b in zip(s.route_pts, s.route_pts[1:]):
            assert all(W.free(V(a).lerp(V(b), k / 12)) for k in range(13)), s.id
assert next(s for s in east.MAPS['rota3']['extra_spawns'] if s['species'] == 'jigglypuff')['respawn'] >= 40

# Uma luta de verdade com cada espécie, com um e com vários golpes no ar.
for key in route3.HUNTS:
    g = play(level=16)
    s = next(q for q in g.spawns.spawns if q.id == key)
    vale.arrive(g, s.pos + V(-90, 20))
    g.spawns.focus(g, s)
    g.calm_until = 0
    hurt = s.max_hp
    for n in range(30 * 25):
        if n % 12 == 0 and g.hp:
            g.keydown((p.K_1, p.K_2, p.K_3)[n // 12 % 3])
        g.step(1 / 30, V())
        if n % 40 == 0:
            g.draw()
        if not g.hp or not s.alive or not g.life:
            break
    assert g.hp < hurt or not s.alive, key

# Acampamento: balcão da Lia, banca ao ar livre e objetivo da jornada.
with TemporaryDirectory() as tmp:
    path = Path(tmp) / 'save.json'
    g = play(path)
    pr = g.progress
    goal = next(q for q in records.GOALS if q.title == 'Ao pé do Monte Lua')
    assert not goal.done(g)
    vale.arrive(g, vale.door('r3_care'))
    g.life = 1
    g.keydown(p.K_RETURN)
    assert g.room == 'r3_care'
    for _ in range(34):
        g.step(1 / 30, V(0, -1))
    g.draw()
    g.keydown(p.K_RETURN)
    assert g.life == pr.max_hp and goal.done(g) and goal.done(play(None)) is False
    g.keydown(p.K_p)
    assert g.menu == 'depot'
    g.draw()
    g.keydown(p.K_ESCAPE)
    g.keydown(p.K_ESCAPE)
    assert not g.room and vale.region(g.pos) == route3.CAMP
    assert 'r3_camp' in Growth(path).cleared
    vale.arrive(g, vale.door('r3_shop'))
    assert pallet.near(g) == 'r3_shop'
    economy.add_coins(pr, 500)
    g.keydown(p.K_RETURN)
    assert g.shop and not g.room
    before = economy.coins(pr)
    g.click(V(g.shop.action_rect(0).center), 1)
    assert economy.coins(pr) < before
    g.draw()
    g.keydown(p.K_ESCAPE)
    assert not g.shop
    for who in ('vendor', 'climber'):
        assert g.field.free(g.residents[who][1]), who
    # Os moradores não barram a passagem até a gruta, em nenhum ponto da ronda.
    vale.arrive(g, vale.point(44, -65.4))
    for n in range(900):
        x = 54 if n // 225 % 2 == 0 else 44
        before = g.pos.copy()
        way = vale.point(x, -65.3) - g.pos
        g.step(1 / 30, way.normalize() if way.length() > 6 else V())
        assert way.length() <= 6 or g.pos.distance_to(before) > 1, vale.cell(g.pos)
    vale.arrive(g, vale.point(54.4, -65.6))
    assert pallet.near(g) == 'moon'
    g.keydown(p.K_RETURN)
    assert vale.region(g.pos) == 'Monte Lua'
    vale.arrive(g, vale.point(44, -65.4))
    # Derrota, voo e bússola apontam para o Centro mais próximo.
    assert vale.nearest(vale.point(40, -56))[1] == 'r3_care' and vale.nearest(vale.point(24, -62))[1] == 'pw_care'
    assert 'mascate' in vale.directions(g, True)
    # Sessão salva no meio da rota.
    vale.arrive(g, vale.point(44, -61.4))
    session.capture(g)
    h = Game(Growth(path), tactical=True)
    h.audio = lambda *a: None
    vale.start(h)
    pr.save()
    h = Game(Growth(path), tactical=True)
    h.audio = lambda *a: None
    vale.start(h)
    session.restore(h)
    assert vale.region(h.pos) == 'Rota 3', vale.region(h.pos)

# Mapa: lugares, moradores e janelas dentro do espaço.
g = play()
names = [q[0] for q in atlas.PLACES]
i = names.index('Rota 3')
assert set(atlas.dwellers(g, i)) == {'spearow', 'ekans', 'jigglypuff'}
assert any('Rota 3' in q for q in records.where(g, 'jigglypuff'))
assert max(atlas.row(k).bottom for k in range(len(names))) + 8 + 21 + 47 + 42 <= atlas.MARK.y
assert goals.row(len(records.GOALS) - 1).bottom < goals.MARK.y
for n in range(len(names)):
    assert atlas.side(n).rect.collidepoint(atlas.screen(atlas.final(n))), names[n]
    g.atlas = n
    g.draw()
g.atlas = None
g.pos = vale.point(44, -61.4)
assert music.place(g) == 'cedros' and names[atlas.current(g)] == 'Rota 3'
print('Rota 3 OK')
