"""Conversa dos treinadores: convite, vitória e revanche, com o retrato solto na cena."""
from functools import lru_cache
import pygame as pg
from vale.engine.stage import shrink
from pygame import Vector2 as V
from vale.gameplay import duel
from vale.gameplay.capture import shell
from vale.ui import interface as ux
from vale.ui.design import GOLD, PAPER, SOFT, button, label, portrait

ACCEPT, LATER = ux.YES, ux.NO


@lru_cache(8)
def figure(key, height=236):
    from vale.actors.actors import RIGS
    from vale.engine.motion import Motion
    im = Motion(RIGS[key], 1, seed=1).pose(0)[0]
    im = im.subsurface(im.get_bounding_rect())
    return shrink(im, (round(im.get_width() * height / im.get_height()), height))


def key(g, k):
    enter = k in (pg.K_RETURN, pg.K_KP_ENTER)
    if g.trial == 'dare' and (enter or k == pg.K_1):
        if g.life > 0:
            duel.start(g)
        else:
            g.audio('dismiss')
    elif enter or k == pg.K_ESCAPE:
        duel.leave(g)


def click(g, q):
    if ACCEPT.collidepoint(q):
        key(g, pg.K_RETURN)
    elif g.trial == 'dare' and LATER.collidepoint(q):
        key(g, pg.K_ESCAPE)


def draw(g, s):
    cfg = duel.TRAINERS[g.rival]
    dare, won = g.trial == 'dare', duel.beaten(g.progress, g.rival)
    text = cfg['again' if won else 'offer'] if dare else cfg['lost']
    if dare and not g.life:
        text = 'Seu parceiro está sem energia. Passe no Centro do acampamento e volte aqui!'
    ux.speech(s, cfg['leader'], figure(cfg['who']), text, cfg['role'])
    if dare:
        for i, (species, level) in enumerate(cfg['team']):
            x = 800 + 122 * i
            s.blit(portrait(species, 44), (x, 452))
            label(s, x + 52, 464, species.capitalize(), ux.fit(species.capitalize(), 66, 15), PAPER, 'midleft', True)
            label(s, x + 52, 484, f'Nv. {level}', 14, GOLD, 'midleft', True)
        if cfg['field'] > 1:
            label(s, 1040, 438, 'Dois ao mesmo tempo', 15, GOLD, 'midright', True)
        button(s, g, *ACCEPT, 'Enter    Aceitar duelo', g.life > 0)
        button(s, g, *LATER, 'Esc    Agora não')
        return
    if g.trial == 'beaten':
        for i, (n, name) in enumerate(((cfg['coins'], 'moedas'), (cfg['xp'], 'XP'))):
            label(s, 730 + 150 * i, 597, f'+{n}', 30, GOLD, 'midright', True, True)
            label(s, 738 + 150 * i, 599, name, 16, SOFT, 'midleft')
    button(s, g, *ACCEPT, 'Enter    Continuar', True)


def marks(g, s):
    """Pokébola sobre quem ainda não foi vencido."""
    if g.duel or g.hidden:
        return
    for name, cfg in duel.TRAINERS.items():
        actor, pos = g.residents[cfg['who']]
        q = pos - g.cam - V(0, actor.rig.tag + 16)
        if duel.beaten(g.progress, name) or not s.get_rect().inflate(60, 60).collidepoint(q):
            continue
        im = shell()
        s.blit(im, im.get_rect(center=q + V(0, round(3 * V(1, 0).rotate(g.t * 160).y))))
