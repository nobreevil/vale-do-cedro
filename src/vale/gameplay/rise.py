"""Subida de nível e evolução do parceiro.

Subir de nível nunca para o jogo: `Cheer` guarda o que mudou, e a luz e o cartão saem dali.
A evolução espera a luta acabar (`Morph`) e abre a cena de `ui/evolve.py`. Se a luta não acabar
em PATIENCE segundos, o corpo muda no próprio campo, sem cena. O progresso já está salvo antes disso.
"""
from dataclasses import dataclass, field

from pygame import Vector2 as V

from vale.catalog import get_catalog
from vale.engine.motion import Motion
from vale.gameplay.pokemon import STAT_KEYS

SHOW, SHOW_MOVE = 4.4, 6.5      # segundos do cartão, sem e com golpe novo
CALM = 1.1                      # sossego antes de abrir a cena
PATIENCE = 9.


def snapshot(g):
    """Nível, forma, atributos e golpes de agora, para comparar depois."""
    pr = g.progress
    stats = pr.instance().stat_block(pr.level, pr.form)
    stats['hp'] = pr.max_hp
    return dict(level=pr.level, form=pr.form, stats=stats, known=known(pr))


def known(pr):
    from vale.gameplay.skills import BOOKS
    return [s.name for s in BOOKS[pr.form] if s.level <= pr.level]


def learned(g, before):
    from vale.gameplay.skills import BOOKS
    return [(i, s) for i, s in enumerate(BOOKS[g.progress.form]) if s.level <= g.progress.level and s.name not in before['known']]


@dataclass
class Cheer:
    uid: str
    form: str
    before: dict
    level: int
    gains: dict
    moves: list
    born: float
    evolved: bool = False
    seen: bool = False          # a cena já mostrou os ganhos: ficam só a luz e a casa acesa

    @property
    def length(self):
        return SHOW_MOVE if self.moves or self.evolved else SHOW


@dataclass
class Morph:
    uid: str
    old: str
    before: dict
    since: float
    calm: float = field(default=0.)


def cheer(g):
    """A comemoração à vista, ou None."""
    q = g.cheer
    return q if q and 0 <= g.t - q.born < q.length else None


def gains(g, before):
    now = snapshot(g)['stats']
    return {k: now[k] - before['stats'][k] for k in STAT_KEYS if now[k] > before['stats'][k]}


def celebrate(g, before):
    """Chamado logo depois de o parceiro ganhar experiência."""
    pr = g.progress
    if pr.level <= before['level']:
        return
    last = cheer(g)
    since = last.before if last and last.uid == pr.key and not last.evolved else before     # níveis seguidos somam no mesmo cartão
    if pr.form != before['form']:
        await_scene(g, before)
    waiting = any(q.uid == pr.key for q in g.morphs)
    g.cheer = Cheer(pr.key, before['form'] if waiting else pr.form, since, pr.level, gains(g, since) if not waiting else {},
                    [] if waiting else learned(g, since), g.t)
    at = g.pet - V(0, g.companion.rig.tag + 30)
    for q in g.popups:              # Kaio pode subir junto: o aviso dele fica na linha de cima
        if q.born == g.t and q.text.startswith('TREINADOR'):
            q.pos = V(q.pos.x, min(q.pos.y, at.y - 32))
    g.popup(at, f'NÍVEL {pr.level}!', 'ffe27a', 26, 1.5)
    g.audio('level')


def title(g, q):
    """Apelido, ou a espécie que ainda está à vista."""
    inst = g.progress.instances.get(q.uid)
    return inst.nickname if inst and inst.nickname else get_catalog().species[q.form]['name']


def note(g, old, new):
    names = get_catalog().species
    g.journal.add(f"{names[old]['name']} evoluiu para {names[new]['name']}!", 'up')


def await_scene(g, before):
    pr = g.progress
    g.evolving = True
    if not any(q.uid == pr.key for q in g.morphs):
        g.morphs.append(Morph(pr.key, before['form'], before, g.t))


def quiet(g):
    from vale.engine import music
    return not (music.fighting(g) or g.pending or g.duel or g.window() or g.attempt or g.swapping or g.bag or g.growing is not None
                or g.field.busy or g.fishing.active or g.whiteout_age is not None or not g.life or g.versus or g.flow)


def embody(g, uid):
    """O parceiro em campo passa a ter o corpo da forma atual."""
    from vale.actors.actors import RIGS
    if uid == g.progress.key and g.companion.rig is not RIGS[g.body_form]:
        old = g.companion
        g.companion = Motion(RIGS[g.body_form], old.facing, seed=23)
        g.companion.phase, g.companion.walking = old.phase, old.walking


def tick(g, dt):
    """Uma vez por passo da simulação."""
    if not g.morphs:
        return
    q = g.morphs[0]
    if q.uid not in g.progress.instances:
        g.morphs.pop(0)
        return
    q.calm = q.calm + dt if quiet(g) else 0.
    if q.calm >= CALM:
        from vale.ui import evolve
        g.morphs.pop(0)
        evolve.show(g, q)
    elif g.t - q.since > PATIENCE and q.uid == g.progress.key and g.life and not g.swapping:
        g.morphs.pop(0)
        embody(g, q.uid)
        note(g, q.old, g.progress.form)
        g.cheer = Cheer(q.uid, g.progress.form, q.before, g.progress.level, gains(g, q.before), learned(g, q.before), g.t, True)
        g.audio('evo_done')
