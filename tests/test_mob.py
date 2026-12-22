"""Luta contra vários selvagens: golpes em área, grupo que ataca junto, troca de alvo e fim do encontro."""
import _bootstrap  # noqa: F401
from dataclasses import replace
from random import Random
from vale.game import Game, V, p, ensure_display
from vale.gameplay import mob, rules
from vale.gameplay.progress import Growth, xp_for_level
from vale.gameplay.skills import BOOKS, KEYS
from vale.world import vale

ensure_display()


def group(starter='squirtle', level=20, count=4, foes=6, seed=5, spawn='campina'):
    """Uma roda de selvagens em volta do parceiro, todos do elenco do mapa."""
    progress = Growth.begin(None, starter)
    progress.lesson = None
    progress.instances[starter].xp_total = progress.total[starter] = xp_for_level(level)
    progress.refresh()
    g = Game(progress, tactical=True)
    g.audio = lambda *a: None
    g.roll = Random(seed)
    vale.start(g)
    g.life = progress.max_hp
    g.auto_attack = False
    first = next(s for s in g.spawns.spawns if s.id == spawn)
    base = first.pos.copy()
    # Longe dali, os outros não entram na conta.
    pack = [first] + [s for s in g.spawns.spawns if s is not first and s.species in ('pidgey', 'rattata', 'caterpie', 'oddish')][:count - 1]
    assert len(pack) == count
    for sp in g.spawns.spawns:
        sp.alive = sp in pack
    for i, sp in enumerate(pack):
        sp.pos = base + V(0, [0, 52, -52, 0, 52, -52][i]) + V(64 * (i > 2), 0)
        sp.home = sp.ai.home = sp.pos.copy()
        sp.ai.trail = [sp.home.copy()]
        sp.level = foes
        sp.ai.profile = replace(sp.ai.profile, flee_health=0)       # aqui ninguém foge ferido
        sp.max_hp = sp.hp = rules.wild_top(foes)
    g.pet = base + V(-120, 0)
    g.pos = g.pet + V(-60, 20)
    g.calm_until = 0
    g.spawns.focus(g, first)
    g.target_locked = True
    g._cam_pos = g._cam_target()
    return g, pack


def run(g, seconds, test=lambda: False, draw=False):
    for i in range(round(seconds * 60)):
        if test():
            return True
        g.step(1 / 60, V())
        if draw and not i % 6:
            g.draw()
    return test()


def key(g, name):
    return KEYS[next(i for i, s in enumerate(g.book) if s.name == name)]


if __name__ == '__main__':
    # Um golpe em área derruba o grupo e soma a experiência de todos.
    g, pack = group('bulbasaur', 40)
    before = g.progress.total['bulbasaur']
    g.hp = 30
    for sp in pack:
        sp.hp = 30      # o elenco tem resistências diferentes
    g.keydown(key(g, 'Razor Leaf'))
    assert run(g, 3, lambda: not any(sp.alive for sp in pack), True), [(sp.hp, sp.pos) for sp in pack]
    assert len(g.fallen) == 4 and any('4 DERROTADOS' in str(q) for q in g.popups)
    assert g.progress.total['bulbasaur'] > before
    run(g, 1)
    assert not g.active and g.tally is None and not g.lensed
    assert all(sp.respawn_at for sp in pack)
    assert run(g, 30, lambda: all(sp.alive for sp in pack))
    assert all(not sp.engaged and sp.hp == sp.max_hp for sp in pack)

    # Golpe de contato acerta só o alvo.
    g, pack = group('squirtle', 5)
    g.keydown(key(g, 'Tackle'))
    run(g, 1)
    assert pack[0].hp < pack[0].max_hp or g.hp < g.target_max_hp
    assert all(sp.hp == sp.max_hp and not sp.engaged for sp in pack[1:])

    # Quem é atingido entra na luta, cada um com sua vida e seu ataque.
    g, pack = group('squirtle', 14, foes=14)
    g.keydown(key(g, 'Bubble'))
    run(g, 1.2)
    assert g.active and len(mob.fighting(g)) == 3 and all(0 < sp.hp < sp.max_hp for sp in pack[1:])
    attackers, most, hurt = set(), 0, 0
    g.life = life = g.progress.max_hp
    for _ in range(60 * 9):
        g.step(1 / 60, V())
        g.life = max(g.life, 40)
        ahead = [tg for tg in mob.warnings(g) if tg.impact > g.t]
        most = max(most, len(ahead))
        assert all(tg.impact - tg.start >= .84 for tg in ahead)
        attackers |= {sp.id for sp in mob.fighting(g) if sp.fight['counter']}
        if g.counter:
            attackers.add(g.spawns.selected.id)
        hurt |= g.life < life
        if not _ % 12:
            g.draw()
    assert len(attackers) >= 3 and hurt and most <= mob.WARNINGS, (attackers, hurt, most)
    bodies = [sp.pos for sp in mob.fighting(g)] + [g.foe]
    assert min(a.distance_to(b) for i, a in enumerate(bodies) for b in bodies[:i]) > 40

    # Trocar de alvo mantém os dois na luta, com vida e efeitos de cada um.
    g, pack = group('squirtle', 14, foes=20)
    g.keydown(key(g, 'Bubble'))
    run(g, 1.2)
    a, b = pack[:2]
    g.statuses.apply('foe', 'poison', g.t)
    hp_a, hp_b = g.hp, b.hp
    g.spawns.focus(g, b)
    assert g.hp == hp_b and a.hp == hp_a and a.engaged and not b.engaged and g.active
    assert not g.statuses.get('foe', g.t) and g.statuses.get(a, g.t).kind == 'poison'
    run(g, 2)
    assert a.hp < hp_a
    g.spawns.focus(g, a)
    assert g.statuses.get('foe', g.t).kind == 'poison' and b.engaged

    # Derrubar o alvo passa a luta para o próximo sem intervalo.
    g.hp = 1
    g.cooldowns.clear()
    g.keydown(key(g, 'Tackle'))
    assert run(g, 2, lambda: not a.alive)
    assert g.active and g.spawns.selected in pack[1:] and g.target_locked and g.hp > 0

    # Captura no meio do grupo: a Pokébola vai no corpo e a luta continua.
    g.life = g.progress.max_hp
    run(g, .6)
    rest = [sp.pos.copy() for sp in mob.fighting(g)]
    owned = len(g.progress.instances)
    assert rest
    dice, g.roll.random = g.roll.random, lambda: 0.
    g.keydown(p.K_e)
    g.roll.random = dice
    assert g.bodies[0].throw and not g.attempt, g.note
    run(g, 1)
    assert g.active and [sp.pos for sp in mob.fighting(g)] != rest
    assert run(g, 8, lambda: not g.bodies) and len(g.progress.instances) == owned + 1
    assert g.active or not mob.fighting(g)

    g.life = g.progress.max_hp
    # Fugir encerra tudo e cada um volta para casa recuperado.
    g.pos = g.pet = vale.point(16, 12.8)
    run(g, .5)
    assert run(g, 40, lambda: not g.active and not mob.fighting(g))
    g.pos = g.pet = pack[0].home + V(-600, 0)       # a mais de 1100 de distância ninguém é simulado
    assert run(g, 40, lambda: all(sp.hp == sp.max_hp for sp in pack if sp.alive and sp is not g.spawns.selected)), [(sp.id, sp.hp, sp.max_hp, sp.ai.state, sp.engaged, sp.pos, sp.home) for sp in pack]

    # Territoriais por perto entram sozinhos na luta. Ariscos só reagem.
    g, pack = group('squirtle', 30, foes=30)
    from vale.gameplay.instinct import territory
    pack[1].ai.profile = territory('agressivo')
    g.active = True
    g.next = g.t + 9
    assert not run(g, 3, lambda: pack[1].engaged)       # Kaio na trilha: seguro
    g.pos = next(q for r in range(20, 240, 10) for a in range(0, 360, 30) for q in [g.pet + V(r, 0).rotate(a)]
                 if vale.world().free(q) and vale.world().material(q) not in (1, 2))
    assert run(g, 5, lambda: pack[1].engaged)
    assert not pack[2].engaged

    # Todo golpe de todas as espécies tem área definida ou é de um alvo só, e desenha sem erro.
    g, pack = group('squirtle', 30, foes=30)
    seen = set()
    for book in BOOKS.values():
        for skill in book:
            if skill.move in seen:
                continue
            seen.add(skill.move)
            area = mob.reach_of(skill.move)
            assert area is None or area[0] in ('wave', 'burst', 'line')
            mob.floor(g.ui, g, skill.move, .5)
    assert {mob.reach_of(m)[0] for m in seen if mob.reach_of(m)} >= {'burst', 'line', 'wave'}
    # Todos os iniciais têm um golpe em área até o nível 5.
    for starter in ('pikachu', 'charmander', 'squirtle', 'bulbasaur'):
        assert any(mob.reach_of(s.move) and s.level <= 5 for s in BOOKS[starter]), starter

    # Indivíduos extras: chão livre, fora da trilha e com reaparecimento próprio.
    extra = [s for s in g.spawns.spawns if '#' in s.id]
    assert len(extra) >= 12 and len({s.id for s in g.spawns.spawns}) == len(g.spawns.spawns)
    for sp in extra:
        assert all(vale.world().free(q) for q in sp.route_pts), sp.id
    print('Grupo OK')
