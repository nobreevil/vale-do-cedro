"""Vida nas salas: atendentes, visitantes, Pokémon, telas e janelas."""
import _bootstrap  # noqa: F401
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools/world"))
import rooms
from vale.game import Game, Growth, V, ensure_display, p
from vale.world import indoors, pallet, vale
from vale.world.indoors import FOOT, KINDS, PEOPLE, PERIOD, PETS, Guest, Indoors, Visit, spots

ensure_display()
g = Game(Growth.begin(None, "charmander"), tactical=True)
g.audio = lambda *_: None
vale.start(g)
g.progress.lesson = None


def go(door, room=None, at=(550, 470), hour=11.):
    vale.arrive(g, vale.door(door))
    g.hour, g.weather.rain, g.indoors = hour, 0, None
    pallet.enter(g, room or door)
    g.indoor = V(at)
    return indoors.scene(g)


# A tabela do jogo acompanha as salas pintadas, e toda sala tem quem frequente.
table = indoors.tables()
assert table == json.loads(json.dumps({k: rooms.table(k) for k in rooms.ROOMS})), "rode tools/world/rooms.py"
assert set(PETS) | {k for k, v in KINDS.items() if v} >= set(table), set(table) - set(PETS)
from vale.actors.actors import RIGS
for pool in PEOPLE.values():
    for who, pet, line, chat in pool:
        assert who in indoors.NAMES and who in RIGS and (pet is None or pet in RIGS) and len(chat) == 2
        assert pallet.ui.span(indoors.NAMES[who] + "   •   " + line, 15) < 1060, line
for pets in PETS.values():
    for species, side, line in pets:
        assert species in RIGS and side in "LR" and pallet.ui.span(line, 15) < 1060, line

# Visitas: ninguém pisa em móvel ou no balcão, cada uma cabe no período, e a agenda é a mesma para todos.
desk = p.Rect(166, 119, 218, 49)
for room, kind in KINDS.items():
    if not kind:
        continue
    total = 3 if room in indoors.CROWDED else 2
    solid = [p.Rect(q) for q in table[room]["solid"]]
    for slot in range(total):
        assert spots(room, slot), (room, slot)
        for q, _ in spots(room, slot):
            assert p.Rect(q.x, q.y, 1, 1).collidelist(solid) == -1 and 132 <= q.x <= 422 and 184 < q.y < 300, (room, slot, q)
        for n in range(12):
            v, twin = Visit(room, "x", slot, n), Visit(room, "x", slot, n)
            assert v.pet is None or v.pet not in {q[0] for q in PETS.get(room, ())}
            assert v.end < PERIOD and (v.who, v.legs) == (twin.who, twin.legs)
            for i in range(int(PERIOD * 4)):
                spot = v.at(i / 4)
                assert (spot is None) == (not v.start <= i / 4 < v.end)
                assert spot is None or not desk.inflate(20, 0).collidepoint(spot[0]), (room, slot, spot)
    places = [[q for q, _ in spots(room, slot)] for slot in range(total)]
    assert all(a.distance_to(b) > 54 for i, k in enumerate(places) for n in places[i + 1:] for a in k for b in n), room
    # Dois visitantes nunca são a mesma pessoa.
    pools = [{q[0] for q in PEOPLE[kind][i::total]} for i in range(total)]
    assert sum(map(len, pools)) == len(set().union(*pools)), room

# As pessoas entram pela porta, andam sem saltar, param em lugares diferentes e vão embora.
q = Guest("vr_care", "x", 0, 3)
seen, stops, last = 0, set(), None
for i in range(int(PERIOD * 40)):
    q.step(i / 20, 1 / 20, None)
    if q.pos is None:
        last = None
        continue
    if last is None:
        assert q.pos.distance_to(indoors.DOOR) < 4 or i == 0
    else:
        assert q.pos.distance_to(last) < 4.5, (i, q.pos, last)
        assert q.actor.walking == (q.pos != last)
    last, seen = V(q.pos), seen + 1
    if q.still:
        stops.add(tuple(map(round, q.pos)))
assert PERIOD * 40 * .4 < seen < PERIOD * 40 and len(stops) >= 2

# Quem conversa espera o jogador e depois alcança o próprio horário, sem sumir na frente dele.
q = next(k for k in (Guest("school", "y", i, 3) for i in range(3)) if k.step(20 - k.shift % PERIOD, 0, None) or k.pos)
now = 20 - q.shift % PERIOD
while not q.still:
    now += .05
    q.step(now, .05, None)
here, me = V(q.pos), q.pos + V(0, 24)
for _ in range(20 * 90):
    now += .05
    q.step(now, .05, me)
    assert q.pos == here and not q.actor.walking
assert q.late > 85
for _ in range(20 * 260):
    now += .05
    before = q.pos and V(q.pos)
    q.step(now, .05, None)
    assert before is None or q.pos is None or before.distance_to(q.pos) < 5
assert q.late < 1

# O atendente anda atrás do balcão e volta quando o jogador chega.
c = go("ce_aqua")
c.guests = []
xs = set()
for _ in range(20 * 60):
    pallet.room_step(g, 1 / 20, V())
    xs.add(round(c.keeper.pos.x))
    assert c.keeper.pos.y == FOOT and 240 <= c.keeper.pos.x <= 310
assert min(xs) < 250 or max(xs) > 300
g.indoor = V(550, 410)
for _ in range(80):
    pallet.room_step(g, 1 / 20, V())
assert abs(c.keeper.pos.x - 275) < 20 and c.keeper.actor.facing == 2

# Conversa com visitante e carinho no Pokémon. No balcão e na porta, Enter continua com a função da sala.
c = go("care", "vr_care")
pet = c.pets[0]
g.indoor = pet.pos * 2 + V(-60, 0)
assert indoors.near(g) is pet and "Chansey" in indoors.prompt(g)
pallet.room_key(g, p.K_RETURN)
assert g.room_note == pet.line and g.clock - pet.love < .1
g.draw()
g.indoor = V(420, 460)
c.guests = []
pallet.room_step(g, .05, V())
assert not g.room_note
c = go("care", "vr_care")
for _ in range(20 * 40):
    pallet.room_step(g, 1 / 20, V())
    guest = next((k for k in c.guests if k.still and not k.desk), None)
    if guest:
        break
g.indoor = guest.pos * 2 + V(0, 40)
if g.indoor.y > 530:
    g.indoor.y = 520
assert indoors.near(g) is guest
pallet.room_key(g, p.K_RETURN)
assert guest.visit.line in g.room_note and guest.talk
g.indoor = V(550, 420)
assert indoors.near(g) is None
pallet.room_key(g, p.K_RETURN)
assert "recuperada" in g.room_note and g.healed_at == g.clock
frames = []
for _ in range(3):
    g.veil = 0
    g.draw()
    g.veil = 0
    g.draw()
    frames.append(p.surfarray.array3d(g.ui.subsurface((610, 180, 144, 64))).astype(int))
    for _ in range(26):
        pallet.room_step(g, 1 / 20, V())
assert abs(frames[0] - frames[1]).mean() > 2 and abs(frames[0] - frames[2]).mean() > .5
g.indoor = V(550, 580)
pallet.room_key(g, p.K_RETURN)
assert g.room is None

# As janelas seguem a hora, e telas e tanques se mexem. F8 desliga só o movimento.
def shot():
    g.draw()
    g.veil = 0
    g.draw()
    return p.surfarray.array3d(g.ui).astype(int)


go("ce_flora", hour=12.)
pane = (slice(36, 70), slice(44, 86))
noon = shot()[pane].mean()
g.hour = 23.
assert shot()[pane].mean() < noon * .5
go("ce_aqua")
a = shot()[30:320, 60:190]
g.clock += 1.3
assert abs(shot()[30:320, 60:190] - a).mean() > 1
assert indoors.sheer(12) == (255, 255, 255) and all(len(indoors.sheer(h / 4)) == 3 for h in range(97))

# Sala particular não recebe estranhos, e o mapa antigo continua sem visitantes.
c = go("home")
assert not c.guests and c.pets and not c.keeper
old = Game()
old.audio = lambda *_: None
old.room, old.indoor, old.room_note = "vr_shop", V(550, 500), ""
assert not indoors.scene(old).guests and not indoors.scene(old).pets and indoors.scene(old).keeper

# O quadro da sala cheia cabe no tempo.
go("shop", "vr_shop", hour=21.)
g.weather.rain = 1.
for _ in range(400):
    pallet.room_step(g, 1 / 20, V())
for _ in range(60):
    pallet.room_step(g, 1 / 30, V())
    g.draw()
start = time.process_time()
for _ in range(120):
    pallet.room_step(g, 1 / 60, V())
    g.draw()
cost = (time.process_time() - start) / 120 * 1000
assert cost < 14, cost
print(f"indoors ok   {cost:.1f} ms")
