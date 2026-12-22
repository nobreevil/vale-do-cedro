"""Duelo com outro jogador, visto por um jogo. Quem decide é `arena.py`, no servidor.

Fica em `Game.duel` como os duelos de treinador, com `live` ligado: o rival é um
WildSpawn que segue o parceiro do vizinho, e vida, dano e efeitos chegam prontos.
Ao terminar, a equipe volta a ficar como estava antes.
"""
from math import inf
from random import Random

import pygame as pg
from pygame import Vector2 as V

from vale.gameplay import flow, instinct, mob, party
from vale.gameplay.combat import MOVES_BY_ID
from vale.gameplay.pokemon import default_ivs
from vale.net.protocol import clean_text, number

RESULT = 4.5            # tempo do resultado na tela
BLOCKED = {pg.K_z: 'Itens não valem no duelo.', pg.K_i: 'A mochila fica fechada no duelo.', pg.K_g: 'O suporte não vale no duelo.',
           pg.K_e: 'Não se captura o Pokémon de outro treinador.', pg.K_x: 'Termine o duelo antes de explorar.'}
DICE = Random()
SILENT = (pg.K_l, pg.K_m, pg.K_k, pg.K_n, pg.K_c, pg.K_t, pg.K_b, pg.K_y, pg.K_j)


def whole(*values):
    return all(type(v) is int for v in values)


class Versus:
    live, gym, theme = True, False, 'treinador'
    exposed = 0.
    sure = False        # desistir pede um segundo toque

    def __init__(self, g, net, msg):
        self.net, self.uid = net, msg['id']
        self.name = net.people[self.uid][0]
        self.cfg = dict(who=None, leader=self.name, team=[(q[0], q[1]) for q in msg['foes']], field=1)
        self.roster, self.cap = msg['foes'], msg['cap']
        self.tops = dict(msg['mine'])
        self.phase, self.age, self.wait = 'count', 0., float(msg['wait'])
        self.down = set()           # posições já derrotadas do rival
        self.at, self.foes = 0, []
        self.sounds, self.asked, self.owed = [], -9., 0
        self.begin(g)

    # ----- consultas usadas pelos duelos de treinador ----------------------------
    @property
    def spots(self):
        return [sp.pos for sp in self.foes] or [V(q.pos) for q in (self.peer,) if q]

    @property
    def peer(self):
        return self.net.peers.get(self.uid)

    @property
    def wave(self):
        return []

    @property
    def fallen(self):
        return len(self.down)

    def special(self, g):
        return False

    def endure(self, g, amount):
        return amount

    # ----- começo e fim -----------------------------------------------------------
    def begin(self, g):
        from vale.net.ties import Ties
        Ties.shut(g)
        g.fishing.cancel()
        g.hidden = False
        g.swapping = g.growing = g.goal = g.trip = None
        if g.spawns.selected:
            g.spawns.release(g)
        mob.scatter(g)
        g.active = False
        self.clear(g)
        from vale.gameplay import mega
        mega.finish(g)
        self.kept = dict(mega=g.mega_ready, key=g.progress.key, life=g.life, support=g.support_ready, reserve=dict(g.reserve), cooldowns=dict(g.cooldowns))
        g.duel = self
        g.progress.tops = self.tops
        team = [u for u in party.roster(g) if u in self.tops]
        g.reserve.update({u: (self.tops[u], 0) for u in team})
        g.cooldowns.clear()
        g.swap_ready = g.mega_ready = 0
        self.place(g, next(iter(self.tops)))
        g.audio('accept')
        self.enter(g, 0)

    @staticmethod
    def clear(g):
        g.statuses.clear_all()
        g.telegraphs.clear(), g.auto_shots.clear()
        g.pending, g.counter, g.status_due = 0, False, False
        g.guard_until = g.copy_until = g.pet_immune = 0
        g.hit = g.pulse = g.cast_at = -10
        g.impact_position = g.cast_move = None
        g.foe_blows = []
        flow.clear(g)

    @staticmethod
    def place(g, uid):
        """Põe um parceiro em campo sem animação de troca."""
        if uid != g.progress.key and uid in g.progress.instances:
            party.deploy(g, uid)
        else:
            g.progress.refresh()
            g.life = g.reserve.get(uid, (g.progress.max_hp, 0))[0]

    def finish(self, g, win, why):
        from vale.gameplay import mega
        mega.finish(g)
        g.mega_ready = self.kept['mega']
        self.withdraw(g)
        self.clear(g)
        g.duel, g.active, g.swapping, g.target_locked = None, False, None, False
        g.progress.tops = {}
        kept = self.kept
        g.reserve[kept['key']] = kept['life'], kept['support']
        self.place(g, kept['key'])
        g.reserve = kept['reserve']
        g.life, g.support_ready, g.cooldowns = kept['life'], kept['support'], kept['cooldowns']
        g.reserve.pop(kept['key'], None)
        g.swap_ready = 0
        g.pet_down = None
        g.calm_until = g.t + 6
        g.note, g.expire = '', 0
        self.net.result = dict(win=win, name=self.name, why=why, at=self.net.t)
        g.audio('won' if win == self.net.id else 'dismiss')
        if self.owed:
            g.earn(self.owed)

    def withdraw(self, g):
        """Tira de campo o Pokémon do rival."""
        for sp in self.foes:
            if g.spawns.selected is sp:
                g.spawns.release(g)
            if sp in g.spawns.spawns:
                g.spawns.spawns.remove(sp)
        self.foes = []

    def enter(self, g, i):
        from vale.gameplay.spawns import WildSpawn
        self.withdraw(g)
        self.at = i
        form, level, top, shiny = self.roster[i]
        at = V(self.peer.pet_pos if self.peer else g.pos)
        sp = WildSpawn(dict(id=f'vs_{i}', species=form, level_range=(level, level), route=[tuple(at)]), 800 + i, DICE)
        sp.trainer = self.name
        sp.traits.update(shiny=bool(shiny), ivs=default_ivs(15), nature='Dócil')
        sp.shiny, sp.guest = bool(shiny), True
        sp.max_hp = sp.hp = top
        self.foes = [sp]
        g.spawns.spawns.append(sp)
        g.statuses.clear('foe')
        g.spawns.focus(g, sp)
        g.target_locked = True
        g.active = self.phase == 'fight'

    # ----- o que o jogador faz --------------------------------------------------------
    def blocks(self, g, k):
        """True quando a tecla não vale durante o duelo."""
        if k in BLOCKED:
            g.msg(BLOCKED[k])
        return k in BLOCKED or k in SILENT

    def cast(self, g, move):
        """O golpe sai depois do aviso no chão, para os dois verem a mesma coisa."""
        own = move.power < 0 or move.name in instinct.SELF_MOVES or move.name == 'Teleport'
        wait = 0. if own else max(0., instinct.WINDUP - move.impact)
        g.hit = g.t + wait
        g.pending = g.damage = 0
        g.last_result, g.status_due = None, False
        self.sounds.append((g.t + wait, move.sound))

    def pick(self, g, uid):
        if self.net.t - self.asked > .6:
            self.asked = self.net.t
            self.net.link.send(dict(t='swap', u=uid))

    # ----- o que chega -----------------------------------------------------------------
    def receive(self, g, msg):
        call = getattr(self, 'on_' + str(msg.get('k')), None)
        if call:
            call(g, msg)

    def on_no(self, g, msg):
        move = MOVES_BY_ID.get(msg.get('m')) if isinstance(msg.get('m'), str) else None
        if move:
            g.cooldowns.pop((g.progress.key, move), None)
            g.flow = [b for b in g.flow if b.cast_move is not move]
            if g.cast_move is move:
                g.hit, g.cast_move = -10, None
                self.sounds.clear()
        if why := clean_text(msg.get('why')):
            g.msg(why)

    def on_cast(self, g, msg):
        """Golpe do rival: aviso no chão e a pose de ataque."""
        key, sp = msg.get('m'), self.foes[0] if self.foes else None
        if sp is None or not isinstance(key, str) or not all(number(msg.get(k), -1e6, 1e6) for k in ('x', 'y', 'wait')):
            return
        aim = V(msg['x'], msg['y'])
        if key == 'shot':
            if self.peer:
                self.peer.shots.append((g.foe - V(0, g.wild.rig.tag * .55), g.pet - V(0, g.companion.rig.tag * .5), g.t))
            return
        move = MOVES_BY_ID.get(key)
        if not move:
            return
        from vale.gameplay.tactics import Telegraph
        if last := instinct.held(g):
            g.foe_blows.append(last)
        g.foe_move, g.foe_delay, g.foe_aim, g.pulse, g.foe_sound = move, max(0., min(1., msg['wait'])), aim, g.t, False
        g.telegraphs = [q for q in g.telegraphs if g.t < q.impact]
        self.sounds.append((g.t + g.foe_delay, move.sound))
        if move.power >= 0 and move.name not in instinct.SELF_MOVES and move.name != 'Teleport':
            g.telegraphs.append(Telegraph(aim.copy(), instinct.size_of(move), g.t, g.t + g.foe_impact, move.name, instinct.color(move)))

    def mine(self, msg):
        return msg.get('to') == self.net.id

    def head(self, g, mine):
        return (g.pet - V(0, g.companion.rig.tag + 8)) if mine else (g.foe - V(0, g.wild.rig.tag + 8))

    def life(self, g, mine, hp):
        if mine:
            g.life = max(0, min(g.progress.max_hp, hp))
        elif self.foes:
            g.hp = self.foes[0].hp = max(0, min(self.foes[0].max_hp, hp))

    def on_hit(self, g, msg):
        from vale.gameplay.tactics import STATUS_META, DamageResult, effectiveness_label
        mine, n, hp, key, e, crit = self.mine(msg), msg.get('n'), msg.get('hp'), msg.get('m'), msg.get('e'), bool(msg.get('c'))
        if not whole(n, hp) or not number(e, 0, 4) or not self.foes:
            return
        head = self.head(g, mine)
        self.life(g, mine, hp)
        move = MOVES_BY_ID.get(key) if isinstance(key, str) else None
        if key in ('burn', 'poison'):
            g.popup(head - V(38, -14), f'-{n}', STATUS_META[key][1], 15, .85)
        elif key == 'confusion_hit':
            g.popup(head - V(0, 40), f'CONFUSO! -{n}', 'ffe070', 17, 1.)
        elif not mine and move:
            g.show_hit(DamageResult(n, e, False, crit, move.element), move, True)
        elif not mine:
            g.popup(head + V(38, 20), str(n), 'ffe259' if crit else 'ffe6a0', 20 if crit else 15, .65)
        else:
            big = move and (crit or e > 1)
            g.popup(head + V(-44 if big else -38, 16), f'-{n}', 'ff5e7c' if big else 'ff82c8', 30 if big else 22 if move else 15)
            if crit and move:
                g.popup(head - V(0, 66), 'CRÍTICO!', 'ff9a7a', 20, 1.05)
            if move and (label := effectiveness_label(e)):
                g.popup(head - V(0, 44), label[0], 'ff9a7a' if e > 1 else label[1], 18 if e > 1 else 15, 1.05)
        if hp > 0:
            return
        if mine:
            g.telegraphs.clear()
            g.statuses.clear('pet')
            g.hit, g.cast_move = -10, None
        else:
            self.down.add(self.at)
            self.topple(g)

    def topple(self, g):
        from vale.engine.faint import Fallen
        im = g.wild.pose(g.t, shock=.6)[0]
        if self.foes[0].shiny:
            from vale.engine.shiny import recolor_shiny
            im = recolor_shiny(im, self.foes[0].species)
        g.fallen.append(Fallen(im, g.wild.rig.anchor, g.wild, g.foe.copy(), 1 if g.foe.x >= g.pet.x else -1, g.t, True))
        g.audio('faint')
        g.statuses.clear('foe')
        g.telegraphs.clear()

    def on_heal(self, g, msg):
        n, hp, mine = msg.get('n'), msg.get('hp'), self.mine(msg)
        if whole(n, hp):
            self.life(g, mine, hp)
            g.popup(self.head(g, mine), f'+{n} HP', '78ffaa', 18)

    def on_miss(self, g, msg):
        g.popup(self.head(g, self.mine(msg)) - V(0, 44), 'ESQUIVOU!', '66f6ff', 19, .95)
        g.audio('clinic2')

    def on_late(self, g, msg):
        for skill in g.book:
            key = g.progress.key, skill.move
            g.cooldowns[key] = max(g.cooldowns.get(key, 0), g.t + 1.6)
        g.popup(self.head(g, True) - V(0, 44), 'ATRASADO!', 'e8dcae', 16, 1.)

    def on_status(self, g, msg):
        from vale.gameplay.tactics import STATUS_META
        kind, time, mine = msg.get('s'), msg.get('time'), self.mine(msg)
        if kind not in STATUS_META or not number(time, 0, 10):
            return
        effect = g.statuses.apply('pet' if mine else 'foe', kind, g.t, time)
        effect.next_tick = inf          # queimadura e veneno contam no servidor
        if mine and kind in instinct.HELPLESS:
            g.goal = None
        g.popup(self.head(g, mine) - V(-26, 26), STATUS_META[kind][0], effect.color, 16, 1.2)

    def on_swap(self, g, msg):
        i, hp, uid = msg.get('i'), msg.get('hp'), msg.get('u')
        if not whole(i, hp):
            return
        if msg.get('by') == self.net.id:
            if uid in g.progress.instances and uid in self.tops:
                g.reserve[uid] = hp, 0
                g.telegraphs.clear()
                g.hit, g.swapping, g.swap_age = -10, uid, 0
                g.audio('beam')
        elif 0 <= i < len(self.roster):
            self.enter(g, i)
            g.hp = self.foes[0].hp = hp
            g.audio('release')
            g.msg(f'{self.name} enviou {self.roster[i][0].capitalize()}!')

    def on_mega(self, g, msg):
        """Um dos lados mudou de forma. `f` vazio é a volta ao normal."""
        from vale.actors.actors import RIGS
        from vale.catalog import get_catalog
        from vale.engine.motion import Motion
        from vale.gameplay import mega
        form, time = msg.get('f'), msg.get('time')
        if not isinstance(form, str) or form and form not in get_catalog().megas or not number(time, 0, 120):
            return
        if self.mine(msg):
            if not form:
                mega.finish(g, 1e9)
            elif get_catalog().megas[form]['base'] == g.progress.form:
                mega.begin(g, form, time)
                g.mega_ready = 1e9
        elif self.foes:
            sp = self.foes[0]
            face = sp.actor.facing
            sp.actor = g.wild = Motion(RIGS[form or sp.species], face, seed=47)
            if form:
                g.audio('evolve')
                g.popup(self.head(g, False) - V(0, 40), mega.name(form).upper() + '!', 'ffe9a6', 24, 1.4)

    def on_end(self, g, msg):
        win = msg.get('win')
        self.finish(g, win if type(win) is int else 0, clean_text(msg.get('why')))

    # ----- a cada passo ------------------------------------------------------------------
    def step(self, g, dt):
        self.age += dt
        for at, name in [q for q in self.sounds if g.t >= q[0]]:
            g.audio(name)
        self.sounds = [q for q in self.sounds if g.t < q[0]]
        if self.phase == 'count':
            before, self.wait = self.wait, self.wait - dt
            if int(before) != int(self.wait) and self.wait > 0:
                g.audio('tick')
            if self.wait <= 0:
                self.phase = 'fight'
                g.active = g.target_locked = True
                g.auto_ready = g.t + 1.
                g.audio('release')
        peer = self.peer
        if peer and self.foes:
            sp = self.foes[0]
            if peer.pet and peer.form == sp.species and sp.actor is not peer.pet:
                sp.actor = g.wild = peer.pet
            g.foe.update(peer.pet_pos)
            sp.hp = g.hp

    def close(self, g):
        """A conexão caiu: o duelo termina aqui também."""
        self.finish(g, 0, 'A conexão caiu.')


def begin(g, net, msg):
    """Confere o convite aceito e abre o duelo. False se a mensagem não serve."""
    from vale.actors.actors import RIGS
    mine, foes = msg.get('mine'), msg.get('foes')
    good = (msg.get('id') in net.people and whole(msg.get('cap')) and number(msg.get('wait'), 0, 10)
            and isinstance(mine, list) and mine and isinstance(foes, list) and foes
            and all(isinstance(q, list) and len(q) == 2 and q[0] in g.progress.instances and whole(q[1]) and 0 < q[1] < 9999 for q in mine)
            and all(isinstance(q, list) and len(q) == 4 and q[0] in RIGS and whole(*q[1:]) and 1 <= q[1] <= 100 and 0 < q[2] < 9999 for q in foes))
    if not good:
        net.link.send(dict(t='yield'))
        return False
    if g.duel:
        g.duel.close(g)
    Versus(g, net, msg)
    return True

