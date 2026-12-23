"""Tema musical de cada lugar e situação, e os passos de Kaio por piso.

O canal 3 leva a música do lugar e o 5 a de luta. A do lugar fica em pausa durante o
combate e continua de onde parou. Nada aqui altera a simulação.
"""
from math import pi

import pygame as p

PLACE, FIGHT = 3, 5
RESERVED, CHANNELS = 6, 20
LEVEL = dict(cerulean=.46, porto=.42, cedros=.51, cidade=.44, gruta=.5, lua=.48, lago=.48, cume=.47, fornalha=.46, batalha=.47, treinador=.47, ginasio=.42)
BATTLES = ('batalha', 'treinador')
TOWNS = {**dict.fromkeys(('Pallet', 'Viridian', 'Pewter'), 'cidade'), 'Cerulean': 'cerulean', 'Vermilion': 'porto', 'Porto de Vermilion': 'porto'}
HOLD = 2.6        # segundos sem inimigos antes de a música do lugar voltar
JINGLES = ('won', 'evolve', 'level', 'evo_rise', 'evo_done', 'won_rare', 'won_shiny', 'catch', 'clinic_ok', 'dance')
PAVED = ('ce_aqua', 'ce_water', 'ce_bike', 'bill', 've_diglett', 've_fish', 've_ferry', 'vr_forge', 'pw_museum', 'pw_mason', 'lab', 'mill', 'baker', 'archive', 'beacon', 'wharf', 'herbs')   # interiores com piso de pedra ou ladrilho
STRIDE = .34      # volume dos passos em relação aos efeitos


def place(g):
    """Tema do lugar em que Kaio está."""
    from vale.world import east, vale
    if g.area or g.room:
        return {'ce': 'cerulean', 'bi': 'cerulean', 've': 'porto'}.get((g.room or '')[:2], 'cidade')
    if vale.here(g.pos):
        name = vale.region(g.pos)
        inner = vale.area(g.pos)
        if inner:
            return inner.theme
        return TOWNS.get(name, 'cedros')
    return 'gruta' if east.inside(g.pos) else 'cedros'


def fighting(g):
    from vale.gameplay import mob
    if g.area or g.room or not g.standing or g.whiteout_age is not None:
        return False
    return bool(g.active and g.hp and not g.caught or mob.fighting(g))


class Deck:
    """Cuida dos dois canais: um tema sai enquanto o outro entra."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.theme = self.scene = 'cedros'
        self.on = None                    # tema carregado no canal do lugar
        self.brawl = 'batalha'            # tema carregado no canal de luta
        self.gain = {PLACE: 1., FIGHT: 0.}
        self.quiet = self.calm = 0.
        self.duck = 1.
        self.held = False                 # canal do lugar em pausa

    def watch(self, g, dt):
        """Escolhe o tema pelo estado do jogo. Uma luta curta não corta a música a cada queda."""
        self.scene = place(g)
        if self.scene == 'ginasio' or g.duel:
            self.theme = g.duel.theme if g.duel else 'ginasio'
            self.calm = 0
        elif fighting(g):
            self.theme, self.calm = 'batalha', HOLD
        else:
            if g.net or not (g.paused or g.bag or g.dex is not None):
                self.calm = max(0, self.calm - dt)
            if g.area or g.room or not g.standing or not self.calm:
                self.theme = self.scene

    def play(self, dt=0.):
        from vale.gameplay.combat import sound
        from vale.settings import VOLUME
        if p.mixer.get_num_channels() < CHANNELS:
            p.mixer.set_num_channels(CHANNELS)
        p.mixer.set_reserved(RESERVED)
        battle = self.theme in BATTLES
        spot, fight = p.mixer.Channel(PLACE), p.mixer.Channel(FIGHT)
        base = self.scene if battle else self.theme
        # Lugar: o tema antigo some antes de o novo começar.
        change = self.on != base
        target = 0. if battle or change and self.on else 1.
        self._glide(PLACE, target, dt, .35 if battle else .7)
        if change and (self.on is None or self.gain[PLACE] <= 0):
            self.on = base
            spot.stop()
            self.gain[PLACE] = 0. if battle or dt else 1.
            self.held = False
        if not spot.get_busy():
            spot.play(sound(self.on), loops=-1)
        hold = battle and self.gain[PLACE] <= 0
        if hold != self.held:
            (spot.pause if hold else spot.unpause)()
            self.held = hold
        # Luta: entra depressa e sai com calma.
        self._glide(FIGHT, 1. if battle else 0., dt, .3 if battle else 1.4)
        if battle and (self.brawl != self.theme or not fight.get_busy()):
            self.brawl = self.theme
            fight.play(sound(self.theme), loops=-1)
        elif not battle and self.gain[FIGHT] <= 0 and fight.get_busy():
            fight.stop()
        self.quiet = max(0., self.quiet - dt)
        self.duck += ((.35 if self.quiet else 1.) - self.duck) * min(1., dt * 6)
        level = VOLUME['music'] * self.duck
        spot.set_volume(LEVEL[self.on] * self.gain[PLACE] * level)
        fight.set_volume(LEVEL[self.brawl] * self.gain[FIGHT] * level)

    def _glide(self, channel, target, dt, seconds):
        now, step = self.gain[channel], dt / seconds
        self.gain[channel] = min(target, now + step) if target > now else max(target, now - step)


deck = Deck()


def jingle(key, seconds):
    """Vinhetas curtas ficam na frente da música."""
    if key in JINGLES:
        deck.quiet = max(deck.quiet, min(3.5, seconds))


def preload():
    """Decodifica os temas antes de jogar, para a primeira luta não travar o quadro."""
    if p.mixer.get_init():
        from vale.gameplay.combat import sound
        for name in LEVEL:
            sound(name)


def surface(g):
    """Piso sob os pés de Kaio: grass, dirt, stone ou wood."""
    from vale.world import vale
    if g.area or g.room:
        return 'stone' if g.room in PAVED else 'wood'
    if vale.here(g.pos):
        c = vale.cell(g.pos)
        if vale.area(g.pos):
            return 'stone'
        if vale.world().tiles.get(c) == 'H':
            return 'stone'
        return ('grass', 'dirt', 'stone', 'grass', 'wood')[min(4, vale.world().material(g.pos))]
    from vale.world import east
    return 'stone' if east.inside(g.pos) else 'grass'


def tread(key):
    from vale.gameplay.combat import play
    play(key, STRIDE)


class Tread:
    """Um passo a cada pé no chão, tirado da mesma fase que move as pernas."""

    def __init__(self):
        self.phase = 0.

    def tick(self, g):
        phase, before = g.hero.phase, self.phase
        self.phase = phase
        if not g.hero.walking or phase == before or g.field.mode or g.field.casting:
            return
        side = int(phase // pi)
        if side != int(before // pi):
            g.tread(f'step_{surface(g)}{side % 2}')
