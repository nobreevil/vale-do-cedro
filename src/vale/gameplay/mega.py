"""Mega Evolução do parceiro em luta: ativar, contar o tempo e voltar ao normal.

`Growth.form` continua sendo a espécie, que cuida de golpes, montaria e progresso. A Mega
troca só o corpo em cena, os tipos e os atributos, por `Game.body_form`. As contas e os
tempos estão em rules.py, usados também pelo servidor. Nada disto é gravado.
"""
from dataclasses import dataclass

from pygame import Vector2 as V

from vale.catalog import get_catalog
from vale.engine.motion import Motion
from vale.gameplay import rules

RISE = .7               # clarão da transformação


@dataclass
class Surge:
    uid: str
    form: str
    start: float
    until: float


def stone(g):
    """Forma Mega que o parceiro em campo pode assumir com a pedra que carrega, ou None."""
    return rules.mega_for(g.progress.instance().held, g.progress.form)


def name(form):
    return get_catalog().megas[form]['name']


def start(g):
    """A tecla da Mega. Devolve True quando a transformação começa ou foi pedida ao servidor."""
    form = stone(g)
    if g.legacy or not g.tactical or g.area or g.room or g.paused or g.swapping or g.attempt or g.growing is not None or g.field.busy:
        return False
    if g.mega:
        g.msg(f'{name(g.mega.form)}   •   {max(0, g.mega.until - g.t):.0f} s')
    elif not form:
        g.msg(f'{g.progress.name()} precisa carregar a Mega Pedra da espécie.')
    elif not g.life or not g.hp or g.caught or not g.active:
        g.msg('A Mega Evolução só acontece em luta.')
    elif g.t < g.mega_ready:
        g.msg('A Mega já foi usada neste duelo.' if g.versus else f'Mega Evolução em {g.mega_ready - g.t:.0f} s')
    elif g.versus:
        if g.versus.phase == 'fight':
            g.net.link.send(dict(t='mega', u=g.progress.key))       # no duelo quem confirma é o servidor
            return True
    else:
        if g.net:
            g.net.link.send(dict(t='mega', u=g.progress.key))
        begin(g, form, rules.MEGA_TIME)
        return True
    return False


def begin(g, form, time):
    g.mega = Surge(g.progress.key, form, g.t, g.t + time)
    change(g, form)
    g.audio('evolve')
    g.popup(g.pet - V(0, g.companion.rig.tag + 26), name(form).upper() + '!', 'ffe9a6', 24, 1.4)


def change(g, form):
    from vale.actors.actors import RIGS
    old = g.companion
    g.companion = Motion(RIGS[form], old.facing, seed=23)
    g.companion.phase, g.companion.walking = old.phase, old.walking


def finish(g, rest=rules.MEGA_REST):
    """Volta ao normal. A espera vale para a equipe toda."""
    if not g.mega:
        return
    here = g.mega.uid == g.progress.key
    g.mega, g.mega_ready = None, g.t + rest
    if here:
        change(g, g.progress.form)
        g.audio('dismiss')


def tick(g):
    q = g.mega
    if q and (g.t >= q.until and not (g.versus and g.versus.live) or not g.life or q.uid != g.progress.key
              or stone(g) != q.form or g.growing is not None):
        finish(g)
