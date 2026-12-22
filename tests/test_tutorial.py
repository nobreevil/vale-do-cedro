"""Aulas de Carvalho: percurso completo pelo teclado, pular, retomar e casos difíceis."""
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
import _bootstrap  # noqa: F401
from vale.game import Game, V, p
from vale.gameplay import bodies, economy, tutorial
from vale.gameplay.progress import Growth, STARTERS
from vale.ui import tutorial as card
from vale.ui.design import face
from vale.world import vale


def play(progress, seed=1):
    g = Game(progress, tactical=True)
    g.audio = lambda _: None
    vale.start(g)
    g.roll = Random(seed)
    return g


def walk(g, goal, near, limit=60):
    """Anda até o ponto da seta, na direção que ela indica."""
    for _ in range(limit * 30):
        q = goal() if callable(goal) else goal
        if q is None or q.distance_to(g.pos) < near:
            return True
        g.step(1 / 30, tutorial.waypoint(g) - g.pos)
    return False


def lesson(g, seconds=1):
    for _ in range(round(seconds * 30)):
        g.step(1 / 30, V())


def follow(g, frame=None):
    """Segue só o que o cartão pede, com as mesmas teclas do jogador."""
    seen = [tutorial.step_name(g)]
    frame = frame or (lambda: None)
    for i in range(30 * 240):
        name = tutorial.step_name(g)
        for line in tutorial.lines(g) or ():
            assert 118 + face(15).size(line)[0] <= card.RECT.right - 10, line
        if name != seen[-1]:
            seen.append(name)
            g.draw()
        if name is None:
            return seen
        d = V()
        if name == 'walk':
            d = V(-1, 0)
        elif name == 'heal' and not g.room:
            door = tutorial.goal(g)
            if door.distance_to(g.pos) < 60 and not g.active:
                g.keydown(p.K_RETURN)
            else:
                assert walk(g, door, 55), 'caminho ao Centro'
        elif name == 'heal':
            d = V(0, -1) if g.indoor.y > 415 else V()
            if not d and i % 15 == 0:
                g.keydown(p.K_RETURN)
        elif name == 'done' and g.room:
            g.keydown(p.K_ESCAPE)
        elif name in ('meet', 'attack', 'dodge', 'catch'):
            goal = tutorial.goal(g)
            if goal is not None and goal.distance_to(g.pos) > 190:
                assert walk(g, lambda: tutorial.goal(g), 180), name
            elif name != 'meet' and not g.active and not g.target_locked:
                g.keydown(p.K_t)
            elif name == 'catch' and g.bodies:
                if bodies.nearest(g) and not i % 6:
                    g.keydown(p.K_e)
            elif name in ('attack', 'catch'):
                if i % 12 == 0:
                    g.keydown(p.K_1 + i // 12 % 3)
            elif name == 'dodge' and g.counter and g.t - g.pulse > .4:
                g.keydown(p.K_SPACE)
        g.step(1 / 30, d)
        frame()
    raise AssertionError(('tempo esgotado', seen))


if __name__ == '__main__':
    with TemporaryDirectory() as d:
        path = Path(d) / 'save.json'
        for seed, starter in enumerate(STARTERS):
            g = play(Growth.begin(path, starter), seed)
            coins = economy.coins(g.progress)
            assert follow(g) == [*tutorial.LESSONS, None], starter
            assert len(g.progress.instances) == 2 and economy.coins(g.progress) >= coins + 150
            assert Growth(path).lesson is None
            print(starter, 'concluiu em', round(g.t), 's')

        # Pular pelo teclado ou pelo botão, com registro no arquivo.
        for button in (False, True):
            g = play(Growth.begin(path, 'squirtle'))
            assert tutorial.lines(g)
            if button:
                g.click(V(card.SKIP.center), 1)
            else:
                g.keydown(p.K_BACKSPACE)
            assert Growth(path).lesson is None and tutorial.lines(g) is None
        # A aula continua de onde parou. Arquivos antigos e a simulação não têm aulas.
        g = play(Growth.begin(path, 'squirtle'))
        tutorial.advance(g, 4)
        assert tutorial.step_name(play(Growth(path))) == 'catch'
        import json
        data = json.loads(path.read_text())
        for bad in (99, -1, 'x', True):
            data['lesson'] = bad
            path.write_text(json.dumps(data))
            assert Growth(path).lesson is None
        del data['lesson']
        path.write_text(json.dumps(data))
        assert Growth(path).lesson is None and Growth().lesson is None

        # Só o Pokémon da aula é poupado, até a hora da captura; sem Pokébolas a seta leva ao Mart.
        g = play(Growth.begin(path, 'squirtle'))
        sp = next(s for s in g.spawns.spawns if s.id == 'campina')
        g.spawns.focus(g, sp)
        g.lesson_foe = sp
        tutorial.advance(g, 2)
        assert tutorial.spare(g, 999) < g.hp
        g.lesson_foe = None
        assert tutorial.spare(g, 999) == 999
        g.lesson_foe = sp
        tutorial.advance(g, 4)
        assert tutorial.spare(g, 999) == 999, 'na aula da captura ele precisa cair'
        g.progress.pack[0] = 0
        assert tutorial.goal(g) == vale.door('shop') and 'Mart' in tutorial.lines(g)[1]

        # Dicas posteriores aparecem uma única vez.
        tutorial.skip(g)
        g.pet = g.foe + V(-90, 0)
        g.pos = g.pet + V(-50, 0)
        g.active, g.life, g.next, g.foe_jab = True, 5, g.t + 99, g.t + 99
        g.step(1 / 30, V())
        assert tutorial.lines(g)[0] == 'Vida baixa!'
        g.draw()
        lesson(g, 7)
        assert tutorial.lines(g) is None and 'tip_life' in Growth(path).cleared
    print('Tutorial OK')
