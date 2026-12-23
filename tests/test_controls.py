"""Teclas trocáveis, setas, corrida, controle de videogame e mapa da região."""
import json
from pathlib import Path
import tempfile
import _bootstrap  # noqa: F401
from vale import controls
from vale.game import Game, V, p, ensure_display
from vale.gameplay.progress import Growth
from vale.settings import Settings
from vale.ui import atlas
from vale.world import depths, pallet, vale

ensure_display()


def play(starter='squirtle', settings=None):
    progress = Growth.begin(None, starter)
    progress.lesson = None
    g = Game(progress, tactical=True, settings=settings)
    g.audio = lambda _: None
    vale.start(g)
    return g


class Held(dict):
    def __missing__(self, _):
        return False


# Troca, conflito, teclas fixas, arquivo salvo e arquivo estragado.
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / 'configuracoes.json'
    st = Settings(path)
    assert controls.bind('catch', p.K_r) and controls.bind('bag', p.K_t)
    assert controls.keys['target'] == p.K_i, 'conflito troca as duas'
    assert not controls.bind('catch', p.K_1) and not controls.bind('catch', p.K_ESCAPE)
    st.save()
    controls.load(None)
    Settings(path)
    assert controls.keys['catch'] == p.K_r and controls.keys['bag'] == p.K_t
    assert controls.translate(p.K_r) == p.K_e and controls.translate(p.K_e) == p.K_r
    assert controls.translate(p.K_5) == p.K_5
    assert controls.localize('E    Capturar Oddish') == 'R    Capturar Oddish'
    assert controls.localize('Aperte E. Se ele escapar, tente') == 'Aperte R. Se ele escapar, tente'
    assert controls.localize('J: objetivo. E: capturar.') == 'J: objetivo. R: capturar.'
    assert controls.localize('Enter    Marcar destino') == 'Enter    Marcar destino'
    g = play(settings=Settings(path))
    g.press(p.K_i)
    assert not g.bag
    g.press(p.K_t)
    assert g.bag
    g.press(p.K_ESCAPE)
    # Quem já usava O em outra ação continua com ela, e a conversa fica com a tecla que sobrou.
    path.write_text(json.dumps({'keys': {'catch': p.K_o}}))
    Settings(path)
    assert controls.keys['catch'] == p.K_o and controls.keys['chat'] == p.K_e
    for bad in ({'keys': {'catch': 'x', 'bag': 49, 'nada': 5}}, {'keys': {'catch': p.K_t}}, {'keys': 3}, []):
        path.write_text(json.dumps(bad))
        Settings(path)
        assert controls.keys == controls.DEFAULT, bad

# Tela de teclas: escolher, trocar, recusar e restaurar.
g = play()
g.press(p.K_ESCAPE)
g.press(p.K_o)
g.options.click(g.options.row_rect(8).center)
from vale.ui import options
names = list(controls.ACTIONS)
g.options.click(options.key_rect(names.index('dodge')).center)
g.press(p.K_RETURN)
assert controls.keys['dodge'] == p.K_SPACE and 'fixa' in g.options.note
g.options.click(options.key_rect(names.index('dodge')).center)
g.press(p.K_r)
assert controls.keys['dodge'] == p.K_r
g.draw()
g.options.click(options.RESET.center)
assert controls.keys == controls.DEFAULT
g.press(p.K_ESCAPE)
assert g.options and g.options.page is None
g.press(p.K_ESCAPE)
g.press(p.K_ESCAPE)
assert not g.options and not g.paused

# WASD e setas somam a mesma direção, sem dobrar a velocidade.
assert controls.axis(Held({p.K_RIGHT: True, p.K_d: True, p.K_UP: True})) == V(1, -1)
assert controls.sprint(Held({p.K_LSHIFT: True})) and not controls.sprint(Held())
assert controls.sprint(Held(), always=True) and not controls.sprint(Held({p.K_LSHIFT: True}), always=True)


def walk(g, seconds, d, sprint):
    a = g.pos.copy()
    g.sprint = sprint
    for _ in range(int(seconds * 30)):
        g.step(1 / 30, d)
    return g.pos.distance_to(a)


# Correr é mais rápido fora da luta, e cada inicial acompanha.
for starter in ('squirtle', 'pikachu', 'charmander', 'bulbasaur'):
    g = play(starter)
    vale.arrive(g, vale.point(-10, 15.5))
    slow = walk(g, 1.5, V(1, 0), False)
    fast = walk(g, 3.5, V(1, 0), True) * 1.5 / 3.5
    assert 1.5 < fast / slow < 1.7, (starter, slow, fast)
    assert g.pet.distance_to(g.pos) < 260, (starter, g.pet.distance_to(g.pos))
g.active = True
assert g.pace() == 1
g.active = False
vale.arrive(g, vale.door('care'))
assert pallet.interact(g) and g.room
start = g.indoor.copy()
g.sprint = True
g.step(.1, V(1, 0))
assert abs(g.indoor.x - start.x - 25.6) < .5

# Controle: eventos viram as teclas padrão, com direções nos menus.
pad = controls.Pad()


def down(b, menu=False):
    keys = pad.event(p.event.Event(p.CONTROLLERBUTTONDOWN, button=b, instance_id=0), menu)
    if b != p.CONTROLLER_BUTTON_LEFTSHOULDER:
        pad.event(p.event.Event(p.CONTROLLERBUTTONUP, button=b, instance_id=0), menu)
    return keys


def tilt(axis, value, menu=False):
    return pad.event(p.event.Event(p.CONTROLLERAXISMOTION, axis=axis, value=value, instance_id=0), menu)


assert down(p.CONTROLLER_BUTTON_X) == [p.K_1] and down(p.CONTROLLER_BUTTON_X, True) == [controls.ERASE]
assert down(p.CONTROLLER_BUTTON_START) == [p.K_ESCAPE] and down(p.CONTROLLER_BUTTON_START, True) == [controls.DONE]
assert down(p.CONTROLLER_BUTTON_B) == [p.K_SPACE] and down(p.CONTROLLER_BUTTON_B, True) == [p.K_ESCAPE]
assert down(p.CONTROLLER_BUTTON_DPAD_UP) == [p.K_t] and down(p.CONTROLLER_BUTTON_DPAD_UP, True) == [p.K_UP]
tilt(p.CONTROLLER_AXIS_LEFTX, 5000)
assert pad.move() == V()
assert tilt(p.CONTROLLER_AXIS_LEFTX, 32767, True) == [p.K_RIGHT] and tilt(p.CONTROLLER_AXIS_LEFTX, 32000, True) == []
assert pad.move().x > .9
assert tilt(p.CONTROLLER_AXIS_TRIGGERRIGHT, 30000) == [p.K_4] and tilt(p.CONTROLLER_AXIS_TRIGGERRIGHT, 32000) == []
tilt(p.CONTROLLER_AXIS_TRIGGERLEFT, 30000)
assert pad.run and controls.sprint(Held(), pad)
down(p.CONTROLLER_BUTTON_LEFTSHOULDER)
assert down(p.CONTROLLER_BUTTON_X) == [p.K_5] and down(p.CONTROLLER_BUTTON_BACK) == [p.K_TAB]
pad.event(p.event.Event(p.CONTROLLERDEVICEREMOVED, instance_id=0))
assert pad.move() == V() and not pad.run and not pad.shift

# Mapa: todo selvagem fixo tem lugar, todo destino é alcançável e a simulação para.
g = play()
known = {i for q in atlas.PLACES for i in q[3]}
wild = {g.primary_spec['id'], *(s.id.split('#')[0] for s in g.spawns.spawns if not getattr(s, 'boss', False))}
assert known == wild, (known - wild, wild - known)
for i, place in enumerate(atlas.PLACES):
    # O caminho pode passar pela montanha ou pela Caverna de Diglett: cada trecho é andável até a próxima passagem.
    pos = vale.door('care')
    for _ in range(9):
        q = atlas.target(i, pos)
        assert atlas.Route(place[0], q).start(pos) is not None, (place, vale.cell(pos))
        if q == atlas.final(i):
            break
        pos = min(((vale.point(*d[1]).distance_to(q), n, vale.point(*d[3])) for n, d in enumerate(depths.doors())))[2]
    assert q == atlas.final(i), place
    # A gruta é marcada na entrada, que ainda fica na Rota 1.
    where = {'Gruta dos Cristais': 'Rota 1', 'Casa do Bill': 'Rota 25'}.get(place[0], place[0])
    where = 'Acampamento do Sopé' if where == 'Monte Lua' else where
    assert vale.region(atlas.final(i)) == where, (place, vale.region(atlas.final(i)))
g.press(p.K_m)
t = g.t
g.step(.5, V(1, 0))
assert g.atlas is not None and g.t == t
for i in range(len(atlas.PLACES)):
    g.atlas = atlas.members(atlas.side(i))[0]
    g.click(V(atlas.row(i).center), 1)
    if g.atlas is None:     # clicar no lugar já escolhido marca o destino
        g.trip = None
        g.press(p.K_m)
        continue
    assert g.atlas == i
    g.draw()
g.press(p.K_ESCAPE)
assert g.atlas is None and not g.paused

# Seguir a seta leva de Pallet até Viridian.
g.press(p.K_m)
g.click(V(atlas.row([q[0] for q in atlas.PLACES].index('Viridian')).center), 1)
g.press(p.K_RETURN)
assert g.trip.name == 'Viridian' and g.atlas is None
g.sprint = True
far = 0
for n in range(30 * 90):
    if not g.trip:
        break
    g.step(1 / 30, g.trip.ahead(g.pos) - g.pos)
    far = max(far, g.pos.distance_to(g.pet))
    if n % 200 == 0:
        g.draw()
assert g.trip is None and g.pos.distance_to(vale.door('vr_care')) < 110, (n, vale.cell(g.pos))
for _ in range(90):
    g.step(1 / 30, V())
assert far < 420 and g.pos.distance_to(g.pet) < 200, (far, g.pos.distance_to(g.pet))
vale.arrive(g, vale.point(81.5, -20))
g.trip = atlas.Route('Pallet', vale.door('care'))
g.draw()
controls.load(None)
print('Teclas, corrida, controle e mapa conferidos.')
