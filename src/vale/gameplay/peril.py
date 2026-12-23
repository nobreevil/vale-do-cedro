"""Kaio sem Pokémon de pé: os selvagens da luta passam a atacar o próprio treinador.

Ele tem vida (`Game.vigor`), pode correr, esquivar e fugir. Se cair, perde parte
das moedas e da experiência do nível atual e acorda no Centro. Duelos e ginásios
não chegam aqui: lá a derrota só encerra o desafio.
"""
from pygame import Vector2 as V
from vale.gameplay import career, economy, flow

WARNING = 1.6           # tempo entre a queda do último parceiro e o primeiro golpe em Kaio
LEAST, MOST = 14, 45    # dano de um golpe
REST, HEAL = 6., 12.    # espera sem levar golpe e vida recuperada por segundo
CHASE = 140             # quanto mais longe perseguem o treinador
NICK = 4                # ataque básico em Kaio
DASH, PACE = .24, 3.    # esquiva de Kaio
WAIT = 2.2
COINS, COINS_MAX = .10, 5000
XP = .10                # parte da experiência que o nível atual pede


def spent(g):
    """Nenhum parceiro da equipe está de pé."""
    from vale.gameplay import party
    return g.life <= 0 and not any(party.stats(g, k)[1] > 0 for k in party.roster(g))


def exposed(g):
    return bool(g.life <= 0 and g.tactical and not g.duel and not g.herd.selected and not g.swapping
                and g.whiteout_age is None and spent(g))


def begin(g):
    """O último parceiro caiu."""
    if not spent(g) or g.whiteout_age is not None:
        return
    if g.duel or g.herd.selected or not g.active:
        g.whiteout_age = 0.
        g.msg('Equipe sem energia! Retornando ao Centro Pokémon...')
        return
    from vale.gameplay import mob
    g.pending, g.status_due, g.counter = 0, False, False
    g.telegraphs.clear()
    g.auto_shots.clear()
    g.foe_shots.clear()
    g.foe_blows = []
    flow.clear(g)
    g.next = max(g.next, g.t + WARNING)
    for sp in mob.fighting(g):
        if sp.fight:
            sp.fight.update(counter=False, telegraphs=[], foe_blows=[], next=max(sp.fight['next'], g.t + WARNING + .8 * g.roll.random()))
    g.roll_ready = g.t
    g.audio('lock')
    g.popup(g.pos - V(0, g.hero.rig.tag + 30), 'CORRA!', 'ff8a6e', 26, 1.6)


def hurt(g):
    """O golpe do selvagem alcança Kaio. Golpe mais forte e nível mais alto doem mais."""
    from vale.gameplay import party
    move = g.foe_move
    if not move.power:
        return 0
    best = max(party.stats(g, k)[0].level for k in party.roster(g))
    gap = max(-10, min(10, g._tactical_stats(False)[1] - best))
    damage = round(max(LEAST, min(MOST, (14 + .5 * move.power) * (1 + .04 * gap))))
    g.vigor = max(0, g.vigor - damage)
    g.hurt_at = g.t
    g.popup(g.pos + V(-38, -g.hero.rig.tag + 14), f'-{damage}', 'ff5e7c', 28)
    if g.effects:
        g.hitstop = .05
    if not g.vigor:
        fall(g)
    return damage


def nick(g):
    """Ataque básico do selvagem em Kaio."""
    g.vigor = max(0, g.vigor - NICK)
    g.hurt_at = g.t
    g.popup(g.pos - V(38, g.hero.rig.tag - 14), f'-{NICK}', 'ff9aa8', 16, .6)
    if not g.vigor:
        fall(g)


def fall(g):
    g.whiteout_age = 0.
    g.telegraphs.clear()
    g.popups.clear()
    g.audio('faint')
    g.loss = lose(g)


def lose(g):
    """Cobra a queda na hora, para que fechar o jogo não a evite. Devolve (moedas, experiência)."""
    pr = g.progress
    if pr.lesson is not None:       # aulas de Carvalho
        return 0, 0
    from vale.gameplay import party
    from vale.gameplay.progress import LINES
    coins = min(COINS_MAX, round(COINS * economy.coins(pr)))
    pr.pack[economy.COIN_IDX] -= coins
    gone = 0
    for uid in party.roster(g):
        q = pr.instances[uid]
        _, have, need, *_ = q.compute(LINES)
        part = min(have, round(XP * need))      # nunca desce de nível
        q.xp_total -= part
        pr.total[uid] = q.xp_total
        gone += part
    pr.refresh()
    pr.save()
    return coins, gone


def bill(loss):
    """'Você perdeu 120 moedas e 85 de XP da equipe', ou ''."""
    parts = [f'{n} {name}' for n, name in zip(loss, ('moedas', 'de XP da equipe')) if n]
    return 'Você perdeu ' + ' e '.join(parts) if parts else ''


def roll(g):
    """Esquiva do próprio Kaio, para longe do golpe."""
    if g.t < g.roll_ready:
        g.msg(f'Esquiva em {g.roll_ready - g.t:.1f} s')
        return False
    from vale.gameplay import mob
    marks = [tg for tg in mob.warnings(g) if tg.impact >= g.t and hasattr(tg, 'center')]
    mark = next((tg for tg in marks if not tg.outside(g.pos)), None)
    away = g.pos - g.foe
    if g.wish.length() > .1:            # para onde o jogador já anda
        away = g.wish.copy()
    elif mark and (g.pos - mark.center).length() > 12:
        away = g.pos - mark.center
    away = away.normalize() if away.length() > .1 else V(1, 0)
    g.roll_way = next((q for q in (away.rotate(a) for a in (0, 35, -35, 70, -70, 110, -110, 180)) if g.field.free(g.pos + q * 60)), away)
    g.roll_until = g.t + DASH
    g.dodge_invuln = g.t + DASH + .1
    g.roll_ready = g.t + WAIT
    g.dodge_trail = [(g.pos + g.roll_way * 26 * k, g.t + .38) for k in range(4)]
    g.audio('bubbles')
    g.popup(g.pos - V(0, g.hero.rig.tag + 6), 'ESQUIVA!', '66f6ff', 17, .75)
    return True


def recalled(g):
    """Quanto do último parceiro caído já voltou para a Pokébola, de 0 a 1."""
    if not g.pet_down or not exposed(g) and g.whiteout_age is None or g.duel:
        return 0.
    return max(0., min(1., (g.t - g.pet_down[0] - .9) / .4))


def step(g, dt):
    top = career.vigor(g.progress.journal)
    if g.vigor < top and g.whiteout_age is None and g.t - g.hurt_at > REST:
        g.vigor = min(top, g.vigor + HEAL * dt)


def escaped(g):
    """Kaio saiu do alcance de quem o perseguia."""
    if exposed(g):
        g.calm_until = max(g.calm_until, g.t + 4)
        g.msg('Você escapou!   •   C    Achar um Centro')


def bar(g, s, head):
    """Vida de Kaio, só quando importa."""
    top = career.vigor(g.progress.journal)
    if g.vigor < top or exposed(g) and g.active:
        import pygame as pg
        box = pg.Rect(0, 0, 58, 7)
        box.midtop = round(head.x), round(head.y)
        pg.draw.rect(s, (14, 15, 18), box)
        k = g.vigor / top
        color = (112, 214, 128) if k > .5 else (240, 190, 84) if k > .25 else (238, 92, 84)
        pg.draw.rect(s, color, (box.x + 1, box.y + 1, round((box.w - 2) * k), box.h - 2))
