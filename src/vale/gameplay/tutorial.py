"""Primeiros minutos: Carvalho acompanha Kaio pela Pokédex.

Cada aula observa o estado do jogo e avança sozinha. Nada fica bloqueado e
Backspace encerra. `Growth.lesson` guarda a aula; None significa concluído.
"""
from heapq import heappop, heappush
from math import ceil
from pygame import Vector2 as V
from vale import controls
from vale.gameplay import bodies, economy

LESSONS = ('walk', 'meet', 'attack', 'dodge', 'catch', 'heal', 'done')
EASY = ('pidgey', 'rattata', 'caterpie')
GIFT = (3, 150)         # Pokébolas e moedas ao concluir
DONE_TIME = 9.
TIP_TIME = 6.


def step_name(g):
    i = g.progress.lesson
    return None if i is None else LESSONS[i]


def active(g):
    from vale.world import vale
    return g.progress.lesson is not None and g.tactical and vale.here(g.pos)


def advance(g, to=None):
    pr = g.progress
    pr.lesson = pr.lesson + 1 if to is None else to
    if pr.lesson is not None and pr.lesson >= len(LESSONS):
        pr.lesson = None
    g.lesson_time, g.lesson_base = 0., None
    pr.save()


def skip(g):
    if not active(g):
        return False
    g.progress.lesson = None
    g.progress.save()
    g.audio('dismiss')
    g.msg('Aulas encerradas   •   Esc mostra todos os comandos')
    return True


def pupil(g):
    """Selvagem fácil da aula: o alvo atual ou o mais próximo de Kaio."""
    sel = g.spawns.selected
    if sel and sel.alive and sel.species in EASY:
        return sel
    near = [s for s in g.spawns.spawns if s.alive and s.species in EASY and s.level <= 6]
    return min(near, key=lambda s: s.pos.distance_to(g.pos), default=None)


def goal(g):
    """Ponto para onde a seta aponta."""
    from vale.world import vale
    name = step_name(g)
    if g.room or name in ('walk', 'done', None):
        return None
    if name == 'heal':
        return vale.door(vale.nearest(g.pos)[1])
    if name == 'catch' and not g.progress.ball_count() and not g.progress.available_balls():
        return vale.door(vale.nearest(g.pos)[2])
    if name == 'catch' and (body := bodies.nearest(g, 700)):
        return body.pos
    sp = pupil(g)
    if sp is None:
        return None
    return g.foe if sp is g.spawns.selected else sp.pos


def clear(g, a, b):
    way = b - a
    n = int(way.length() / 14) + 1
    return all(g.field.free(a + way * (i / n)) for i in range(1, n + 1))


def route(g, end):
    """Pontos de meia célula por onde Kaio pode andar até perto do destino."""
    step = 32
    first = (0, 0)
    prev = {first: None}
    best, best_dist = first, end.distance_to(g.pos)
    heap = [(best_dist, 0, first)]
    while heap and len(prev) < 5000:
        _, cost, at = heappop(heap)
        q = g.pos + V(at) * step
        gap = q.distance_to(end)
        if gap < best_dist:
            best, best_dist = at, gap
        if gap < 40:
            break
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            to = at[0] + d[0], at[1] + d[1]
            if to not in prev and clear(g, q, q + V(d) * step):
                prev[to] = at
                heappush(heap, (cost + step + (q + V(d) * step).distance_to(end), cost + step, to))
    path = []
    while best is not None:
        path.append(g.pos + V(best) * step)
        best = prev[best]
    return path[::-1]


def waypoint(g):
    """Próxima curva do caminho até o objetivo, recalculada quando preciso."""
    end = goal(g)
    if end is None:
        g.lesson_path = None
        return None
    if g.pos.distance_to(end) < 130 and clear(g, g.pos, end):
        return end
    kept = g.lesson_path
    if (not kept or kept[0].distance_to(end) > 130 or g.t - kept[2] > 1.5
            or not clear(g, g.pos, kept[1][0])):
        kept = g.lesson_path = [end.copy(), route(g, end), g.t]
    points = kept[1]
    while len(points) > 1 and (points[0].distance_to(g.pos) < 14 or clear(g, g.pos, points[1])):
        points.pop(0)
    return points[0]


def spare(g, amount, shot=False):
    """O Pokémon da aula aguenta até a hora da captura. Vale para um único indivíduo."""
    if not amount or not active(g) or g.spawns.selected is None or g.spawns.selected is not g.lesson_foe:
        return amount
    name = step_name(g)
    if name in ('attack', 'dodge'):
        floor = ceil(g.target_max_hp * .45)
    else:
        return amount
    return max(0, min(amount, g.hp - floor - (g.pending if shot else 0)))


def tick(g, dt):
    """Uma vez por passo da simulação, também dentro das casas."""
    if g.paused or g.shop or g.board or g.dex is not None or g.trial:
        return
    g.tip_time = max(0., g.tip_time - dt)
    if not active(g):
        hint(g)
        return
    name = step_name(g)
    g.lesson_time += dt
    if name == 'walk':
        if g.lesson_base is None:
            g.lesson_base = [g.pos.copy(), 0.]
        last = g.lesson_base
        last[1] += min(20, last[0].distance_to(g.pos))
        last[0] = g.pos.copy()
        if last[1] > 170 or g.room:
            advance(g)
    elif name == 'meet':
        sp = pupil(g)
        if g.active or (sp and sp.pos.distance_to(g.pos) < 250):
            advance(g)
    elif name in ('attack', 'dodge', 'catch'):
        if g.net and g.lesson_foe is not None and not g.lesson_foe.alive:
            g.lesson_foe = None         # outro jogador derrotou ou capturou o Pokémon da aula
        if g.active and g.lesson_foe is None and g.spawns.selected and g.spawns.selected.species in EASY:
            g.lesson_foe = g.spawns.selected
        if g.lesson_base is None:
            g.lesson_base = (g.t, len(g.progress.instances))
        since, owned = g.lesson_base
        if len(g.progress.instances) > owned:
            advance(g, LESSONS.index('heal'))
        elif name == 'attack' and g.active and g.hit >= since and g.hp < g.target_max_hp:
            advance(g)
        elif name == 'dodge' and g.counter and g.t < g.dodge_invuln:
            advance(g)
    elif name == 'heal':
        if g.room in ('care', 'vr_care', 'pw_care', 'r3_care') and g.room_note.startswith(('Sua equipe', 'Lia')):
            balls, money = GIFT
            g.progress.pack[economy.POKEBALL_IDX] += balls
            economy.add_coins(g.progress, money)
            g.audio('won')
            advance(g)
    elif g.lesson_time > DONE_TIME and not g.room:
        advance(g)


def hint(g):
    """Depois das aulas, uma dica por assunto, na primeira vez que ela serve."""
    if not g.progress.starter or not g.tactical or not g.active or g.tip_time or g.room or g.versus:
        return
    seen = g.progress.cleared
    res = g.last_result
    if 'tip_life' not in seen and 0 < g.life < .35 * g.progress.max_hp and g.progress.pack[economy.POTION_IDX]:
        key, g.tip = 'tip_life', ('Vida baixa!', 'Aperte I e clique na Poção, ou troque', 'de parceiro com P.')
    elif 'tip_peril' not in seen and g.exposed:
        key, g.tip = 'tip_peril', ('Corra!', 'Sem Pokémon de pé, os selvagens atacam', 'você. Se cair, perde moedas e experiência.')
    elif 'tip_type' not in seen and res is not None and res.effectiveness < 1 and g.t - g.hit < 1:
        key, g.tip = 'tip_type', ('Pouco efetivo', 'Este tipo resiste ao seu golpe. Tente', 'outro golpe ou outro parceiro.')
    else:
        return
    seen.add(key)
    g.tip_time = TIP_TIME
    g.progress.save()
    g.audio('tick')


def lines(g):
    """Título e duas linhas do cartão, conforme a situação."""
    name = step_name(g)
    if not active(g):
        return g.tip if g.tip_time else None
    if name == 'walk':
        return 'Bem-vindo, Kaio!', 'Sou o Professor Carvalho. Para andar,', f'use {controls.walking()} ou setas. {controls.of("run")} corre.'
    if name == 'meet':
        return 'Um Pokémon por perto', 'Siga a seta dourada até um selvagem', 'fácil. Ele não ataca primeiro.'
    if name == 'attack':
        if not g.active and not g.target_locked:
            return 'Escolha o alvo', 'Aperte T para mirar no selvagem', 'mais próximo.'
        return 'Hora de lutar', 'Use os golpes com 1, 2 e 3. Se estiver', 'longe, chegue mais perto.'
    if name == 'dodge':
        if g.counter:
            return 'Agora!', 'Aperte Espaço para esquivar', 'antes do golpe acertar.'
        return 'Aprenda a esquivar', 'Quando o círculo aparecer no chão,', 'aperte Espaço.'
    if name == 'catch':
        if not g.progress.available_balls():
            return 'Acabaram as Pokébolas', 'Compre no balcão do Poké Mart. A seta', 'mostra o caminho.'
        if g.bodies:
            if any(b.throw for b in g.bodies):
                return 'Torça!', 'Se ele escapar, derrote outro', 'e tente de novo.'
            return 'Lance a Pokébola!', 'Chegue perto do Pokémon caído', f'e aperte {controls.of("catch")}. É uma por corpo.'
        if not g.active:
            return 'Vamos capturar', 'Siga a seta, mire com T e ataque', 'outro selvagem fácil.'
        return 'Derrote o selvagem', 'Ataque até ele cair. A Pokébola', 'é lançada no corpo.'
    if name == 'heal':
        if g.room:
            return 'Quase lá', 'Suba até o balcão e aperte Enter', 'para curar a equipe.'
        return 'Belo trabalho!', 'Cure a equipe no Centro Pokémon.', 'Siga a seta e aperte Enter na porta.'
    balls, money = GIFT
    return 'Você está pronto!', f'Tome {balls} Pokébolas e {money} moedas.', 'J: objetivos. Y: ficha. M: mapa.'
