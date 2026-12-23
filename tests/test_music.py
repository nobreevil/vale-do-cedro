"""Temas por lugar e por luta, transições, vinhetas e passos por piso."""
import _bootstrap
from arena import arena
from vale.engine import music
from vale.engine.lighting import mix_forest
from vale.game import V, p
from vale.gameplay import combat
from vale.gameplay.combat import sound
from vale.settings import VOLUME
from vale.world import vale

DT = 1 / 30
spot, fight = p.mixer.Channel(music.PLACE), p.mixer.Channel(music.FIGHT)
g = arena(tactical=True)
vale.start(g)
deck = music.deck
deck.reset()


def run(seconds, step=False):
    for _ in range(round(seconds / DT)):
        if step:
            g.step(DT, V())
        deck.watch(g, DT)
        mix_forest(12, dt=DT)


# Cada lugar tem o seu tema e todo tema carrega.
for name in music.LEVEL:
    assert 45 < sound(name).get_length() < 90, name
w = vale.world()
spots = {}
for c in w.tiles:
    spots.setdefault(vale.region(vale.point(*c)), vale.point(*c))
wanted = {'Pallet': 'cidade', 'Viridian': 'cidade', 'Pewter': 'cidade', 'Rota 1': 'cedros', 'Rota 2': 'cedros',
          'Floresta de Viridian': 'cedros', 'Gruta dos Cristais': 'gruta', 'Ginásio de Pewter': 'ginasio'}
home = g.pos.copy()
for name, theme in wanted.items():
    g.pos = spots[name].copy()
    assert music.place(g) == theme, name
g.pos = home
g.room = 'home'
assert music.place(g) == 'cidade'
g.room = None

# Entre lugares o tema antigo some antes de o novo entrar.
run(3)
assert deck.theme == 'cidade' and spot.get_sound() == sound('cidade') and deck.gain[music.PLACE] == 1
g.pos = spots['Rota 1'].copy()
run(.3)
assert spot.get_sound() == sound('cidade') and 0 < deck.gain[music.PLACE] < 1
run(1.6)
assert spot.get_sound() == sound('cedros') and deck.gain[music.PLACE] == 1
assert not fight.get_busy()

# A luta entra depressa, a música do lugar espera em pausa e volta depois.
g.active, g.hp, g.life = True, 40, 40
run(.8)
assert deck.theme == 'batalha' and fight.get_sound() == sound('batalha')
assert deck.gain == {music.PLACE: 0, music.FIGHT: 1} and deck.held
g.active = False
run(1)
assert deck.theme == 'batalha', 'a pausa entre dois inimigos não troca a música'
g.active = True
run(.2)
g.active = False
run(music.HOLD + 2)
assert deck.theme == 'cedros' and not deck.held and not fight.get_busy()
assert spot.get_sound() == sound('cedros') and deck.gain[music.PLACE] == 1

# Com vários selvagens, a luta dura até o último.
sp = next(s for s in g.spawns.spawns if s is not g.spawns.selected and s.alive)
sp.engaged = True
run(.5)
assert deck.theme == 'batalha'
sp.engaged = False
run(music.HOLD + 2)
assert deck.theme == 'cedros'

# No ginásio, o desafio usa o tema do ginásio, mesmo em combate.
from vale.gameplay import duel, gym
g.duel, g.active = duel.Duel(g, 'nico'), True
deck.watch(g, .1)
assert deck.theme == 'treinador'    # duelo na estrada tem tema próprio
deck.play(.5)
assert fight.get_sound() == sound('treinador')
g.duel = gym.Duel(g)
run(.5)
assert deck.theme == 'ginasio'
g.duel, g.active = None, False
run(3)
assert deck.theme == 'cedros'

# Vinhetas baixam a música. Volume zero cala tudo.
combat.play('won')
run(.6)
assert deck.duck < .5
run(5)
assert deck.duck > .95
g.settings.set('music', 0)
run(.1)
assert spot.get_volume() == fight.get_volume() == 0
g.settings.set('music', .7)

# Esc pausa os efeitos, mas não a música.
g.active = True
run(1)
g.keydown(p.K_ESCAPE)
assert g.paused and fight.get_busy()
run(.2)
assert fight.get_volume() > 0
g.keydown(p.K_ESCAPE)
g.active = False

# Todo piso do mapa tem som, e cada um tem o seu.
names = [f'step_{k}{i}' for k in ('grass', 'dirt', 'stone', 'wood') for i in (0, 1)]
assert len({sound(n).get_raw() for n in names}) == 8
assert all(sound(n).get_length() < .3 for n in names)
found = set()
for c in w.tiles:
    g.pos = vale.point(*c)
    kind = music.surface(g)
    assert f'step_{kind}0' in names
    found.add(kind)
assert found == {'grass', 'dirt', 'stone', 'wood'}
g.pos = home.copy()
g.room = 'home'
assert music.surface(g) == 'wood'
g.room = 'pw_museum'
assert music.surface(g) == 'stone'
g.room = None

# Dois passos por ciclo, alternando os pés. Parado, montado ou em pausa não há passos.
heard = []
g.tread = heard.append
walk = g.hero
start = g.pos.copy()
count = 0
for _ in range(90):
    before = g.pos.copy()
    g.step(DT, V(1, 0) if _ < 45 else V(-1, 0))
    count += before.distance_to(g.pos)
steps = count / (walk.rig.stride / 2)
assert abs(len(heard) - steps) <= 2 and len(heard) > 4, (len(heard), steps)
assert all(a[-1] != b[-1] for a, b in zip(heard, heard[1:]))
heard.clear()
for _ in range(20):
    g.step(DT, V())
assert not heard
g.paused = True
for _ in range(20):
    g.step(DT, V(1, 0))
assert not heard

# Uma queda em grupo toca um som só, e não quatro sobrepostos.
p.mixer.stop()
p.time.wait(combat.REPEAT + 10)
for _ in range(4):
    combat.play('faint')
assert sound('faint').get_num_channels() == 1
p.time.wait(combat.REPEAT + 10)
combat.play('faint')
assert sound('faint').get_num_channels() == 2
print('Música e passos OK')
