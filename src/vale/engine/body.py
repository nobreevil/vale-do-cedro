"""Corpo em ação: preparo, corrida, choque e salto de volta de quem ataca.

O desenho das folhas continua o mesmo. Aqui só se decide, pela idade do golpe, qual
passo aparece, quanto o corpo abaixa, inclina e sai do chão. Não guarda estado: pausa,
câmera lenta e mundo online funcionam sozinhos. Nunca muda dano, alcance ou o
instante do impacto. Vale para toda espécie, sem cadastro.
"""
from dataclasses import dataclass, replace
from functools import lru_cache
from math import asin, cos, degrees, pi, radians, sin

import pygame as pg
from pygame import Vector2 as V

from vale.engine.stage import along
from vale.gameplay.combat import fade, pulse, unit

HOLD = .08          # contato com o alvo antes de voltar
BACK = .40          # salto de volta
BOUND = 62          # distância de um pulo da corrida
BACKSTEP = 9        # recuo de quem toma impulso
TURN = 4            # graus entre duas inclinações guardadas

LEAP = {'Stomp': 46}                                            # cai de cima
LOW = ('Skull Bash', 'Zen Headbutt', 'Megahorn', 'Take Down', 'Quick Attack')   # cabeça baixa
TWIRL = {'Rapid Spin': 2, 'Aqua Tail': 1}                       # voltas do corpo


READY, HIT, CAST, HURT = 1, 2, 3, 4     # colunas de actions.png


@dataclass
class Stance:
    squat: float = 0        # -1 esticado, 1 agachado
    lean: float = 0         # graus: positivo para a frente
    sway: float = 0         # graus para os lados, de frente e de costas
    lift: float = 0         # altura do pulo
    gait: int = 0           # 1 a 4: passo desenhado; 0 deixa o repouso
    turn: int = 0           # oitavos de volta
    dust: float | None = None
    act: int = 0            # pose de luta desenhada, para quem tem: READY, HIT, CAST ou HURT

    def __add__(self, o):
        return Stance(self.squat + o.squat, self.lean + o.lean, self.sway + o.sway, max(self.lift, o.lift),
                      self.gait or o.gait, self.turn or o.turn, o.dust if self.dust is None else self.dust, self.act or o.act)


def reach(move, age, early=0):
    """Parte do caminho até o alvo já percorrida, de 0 a 1."""
    start = move.release * .6 - early
    if age <= move.impact:
        k = unit((age - start) / (move.impact - start))
        return k ** 1.7
    return 1 - fade(age, move.impact + HOLD, move.impact + HOLD + BACK)


def gap(own, other, way):
    """Distância entre os corpos no choque, para quem ataca encostar sem sumir atrás do alvo."""
    room = 10 + own.shadow[0] * .8 + getattr(other, 'shadow', (24, 0))[0] * .7
    if way.y > 0:       # vem de cima da tela: o corpo do alvo cobriria o atacante
        room += other.tag * .3 * way.y / way.length()
    return room


def route(move, age, way, room, early=0):
    """Deslocamento no chão de quem ataca corpo a corpo."""
    far = way.length()
    if far < 1:
        return V()
    start = move.release * .6 - early
    wind = BACKSTEP * pulse(age + early, start + early + .05)      # recua um passo antes de disparar
    push = 7 * pulse(age - move.impact + .03, HOLD + .06)
    return way / far * (max(0, far - room) * reach(move, age, early) - wind + push)


def charge(move, age, far, hovering=False, early=0, warn=0):
    """Pose de um golpe corpo a corpo. `warn` é o tempo do aviso antes da idade zero."""
    start = move.release * .6 - early
    if age < start:
        # Agacha e puxa o corpo para trás. No aviso longo, cisca o chão.
        k = unit((age + warn) / max(.05, min(.35, start + warn)))
        paw = 1 + 2 * (int((age + warn) / .13) % 2) if warn > .4 and not hovering else 1
        return Stance(k, -14 * k, 2.5 * sin(age * 21) * k, 0, paw if k > .4 else 0, act=READY)
    low = move.name in LOW
    if age < move.impact:
        k = unit((age - start) / (move.impact - start))
        n = max(1, min(3, round(far / BOUND)))
        beat = k * n
        act = HIT if beat > n - .85 else 0          # o último pulo já é o golpe
        up = sin(pi * (beat % 1))
        if hovering:
            return Stance(-.3, 20 * unit(k * 3), 8 * sin(k * 7), 12 * sin(pi * k), 1 + int(age / .05) % 4, spun(move, age), act=act)
        if move.name in LEAP:
            return Stance(-.5 + .3 * k, 16 * cos(pi * k), 0, LEAP[move.name] * sin(pi * k ** .8), 1 if k < .6 else 3, spun(move, age), act=act)
        # Estica no ar, encolhe ao tocar o chão, trocando as patas a cada pulo.
        side = 1 if int(beat) % 2 else -1
        return Stance(.7 - 1.5 * up, (26 if low else 21) - 9 * up, 9 * side * up, (6 if low else 14) * up,
                      (1 if side < 0 else 3) if up > .45 else 2, spun(move, age), beat * pi, act)
    since = age - move.impact
    if since < HOLD:
        k = sin(pi * since / HOLD)
        if move.name in LEAP:
            return Stance(1, 0, 0, 0, 2, act=HIT)
        if move.name == 'Bite':
            return Stance(.3 + .4 * k, 12 + 14 * k, 9 * k, 0, 1, act=HIT)
        return Stance(.25, 22 + 6 * k, 6 * k, 0, 3, spun(move, age), act=HIT)
    if since < HOLD + BACK:
        # Volta em um salto só, de frente para o alvo, e amortece a queda.
        k = (since - HOLD) / BACK
        air = sin(pi * unit(k / .8))
        land = pulse(k - .74, .3)
        return Stance(land - .5 * air, -16 * air, 0, (18 if far > 40 else 8) * air, 3 if .12 < k < .78 else 2, 0,
                      1.4 if land > .5 else None, HIT if k < .28 else 0)
    return Stance(.35 * (1 - unit((since - HOLD - BACK) / .1)))


def spun(move, age):
    turns = TWIRL.get(move.name)
    if not turns:
        return 0
    first = move.release if turns > 1 else move.impact - .12
    return round(8 * turns * unit((age - first) / (move.impact + HOLD - first))) % 8


def shoot(move, age, warn=0):
    """Golpe a distância: junta força, solta o corpo para a frente e sente o coice."""
    if age < move.release:
        k = unit((age + warn) / max(.05, min(.4, move.release + warn)))
        return Stance(.75 * k, -10 * k, 1.6 * sin(age * 26) * k, 0, 1 if k > .5 else 0, act=READY)
    end = move.impact + move.sustain
    if age < end + .22:
        snap = 1 - unit((age - move.release) / .14)
        out = 1 - fade(age, end, end + .22)
        return Stance(.25 * out - .7 * snap, (8 + 11 * snap) * out, 1.4 * sin(age * 34) * out, 5 * pulse(age - move.release, .16), 3 if out > .3 else 0, act=CAST if out > .3 else 0)
    return Stance()


def jab(age):
    """Ataque básico: um bote curto."""
    if not 0 <= age < .3:
        return Stance()
    k = pulse(age, .3)
    return Stance(.6 * pulse(age - .18, .12) - .4 * k, 15 * k, 5 * k, 6 * k, 1 if k > .4 else 2, act=HIT if k > .4 else 0)


def struck(age, flying=False):
    """Quem apanha joga o corpo para trás e se firma de novo."""
    if not 0 <= age < .42:
        return Stance()
    k = (1 - age / .42) ** 1.4 * unit(age / .03)
    return Stance(.7 * pulse(age - .16, .26), -17 * k, 7 * sin(age * 30) * k, 0 if flying else 7 * pulse(age, .2), act=HURT if age < .3 else 0)


def hop(age, length=.3):
    """Volta de um golpe interrompido por outro."""
    if not 0 <= age < length:
        return Stance()
    k = pulse(age, length)
    return Stance(-.3 * k, -10 * k, 0, 10 * k, 3)


def of(move, contact, age, far, hovering=False, early=0, warn=0):
    """Pose do golpe `move`, ou o repouso fora dele."""
    if move is None or move.power < 0 or not -warn <= age < move.duration:
        return Stance()
    return charge(move, age, far, hovering, early, warn) if contact else shoot(move, age, warn)


def heading(actor, turn=0):
    """1 olhando para a direita, -1 para a esquerda e 0 de frente ou de costas."""
    return (1, 1, 0, -1, -1, -1, 0, 1)[(actor.facing + turn) % 8]


def pose(actor, t, stance, **action):
    """(imagem, pontos de saída) do ator na postura pedida, no mesmo quadro e na mesma base."""
    if stance.turn:
        from copy import copy
        actor = copy(actor)
        actor.facing = (actor.facing + stance.turn) % 8
    drawn = stance.act and getattr(actor.rig.draw, 'acts', False)
    if drawn:
        # O desenho já traz a postura: sobra só um pouco de balanço, para não parar.
        action['act'] = stance.act
        stance = replace(stance, lean=stance.lean * .35, sway=stance.sway * 1.6, squat=stance.squat * .45)
    elif stance.gait:
        action['gait'] = stance.gait
    image, ports = actor.pose(t, **action)
    side = heading(actor)
    angle = stance.lean * side + stance.sway * (1 if not side else .4)
    # De frente e de costas a inclinação aparece como corpo encurtado.
    squat = stance.squat + (0 if side else abs(stance.lean) / 40)
    angle, squat = round(max(-28, min(28, angle)) / TURN), round(max(-1, min(1, squat)) * 4)
    if not angle and not squat:
        return image, ports
    out, follow = bend(image, angle, squat)
    if out is image:
        return image, ports
    base, now = V(image.get_width() / 2, actor.rig.anchor), V(out.get_width() / 2, actor.rig.anchor)
    return out, [follow(q + base) - now for q in ports]


@lru_cache(640)
def bend(image, angle, squat):
    """(imagem, para onde vai cada ponto do desenho). Pernas e tronco dobram; a cabeça mantém o desenho."""
    box = image.get_bounding_rect(min_alpha=80)
    if box.w < 8 or box.h < 8:
        return image, None
    drop = round(box.h * .15 * squat / 4)
    drop = max(drop, 3 - box.top)
    # Corpo comprido inclina menos, para a ponta não sair do quadro.
    spin = angle * TURN
    most = degrees(asin(min(1, box.h * .3 / box.w + .06)))
    spin = max(-most, min(most, spin))

    def frame(im, k):
        return pg.Rect(round(box.x * k), round(box.y * k), round(box.w * k), round(box.h * k)).inflate(2, 2).clip(im.get_rect())

    def turned(im, k):
        cut = im.subsurface(frame(im, k))
        w, h = cut.get_size()
        head, less = round(h * .42), round(drop * k)
        if less:
            low = pg.Surface((w, h - less), pg.SRCALPHA)
            low.blit(cut, (0, 0), (0, 0, w, head))
            low.blit(pg.transform.smoothscale(cut.subsurface((0, head, w, h - head)), (w, h - less - head)), (0, head))
            cut = low
        return pg.transform.rotozoom(cut, -spin, 1) if spin else cut

    # Estica e inclina só até onde cabe acima da base.
    while (drop < 0 or abs(spin) > .5) and turned(image, 1).get_bounding_rect(min_alpha=20).h > box.bottom - 2:
        if drop < 0:
            drop += 1
        else:
            spin *= .7
    trial = turned(image, 1).get_bounding_rect(min_alpha=80)
    size = V(image.get_size())
    wide = image.get_width() + 2 * max(0, round((trial.w - box.w) / 2 + box.h * abs(sin(radians(spin))) * .5) + 3)
    # O corpo gira em volta dos pés: o meio vai para o lado da inclinação.
    slide = V(box.h * .5 * sin(radians(spin)), 0)

    def corner(body, k):
        seen = body.get_bounding_rect(min_alpha=80)
        x = ((wide - size.x) / 2 + box.centerx + slide.x) * k
        return round(x - seen.centerx), round(box.bottom * k - seen.bottom)

    def change(im, k):
        body = turned(im, k)
        out = pg.Surface((round(wide * k), round(size.y * k)), pg.SRCALPHA)
        out.blit(body, corner(body, k))
        return out

    whole = turned(image, 1)
    middle = V(corner(whole, 1)) + V(whole.get_size()) / 2
    cut = frame(image, 1)
    head = round(cut.h * .42)

    def follow(q):
        v = q - V(cut.topleft)
        if v.y > head:
            v.y = head + (v.y - head) * (cut.h - drop - head) / (cut.h - head)
        return middle + (v - V(cut.w, cut.h - drop) / 2).rotate(spin)

    return along(change(image, 1), image, change), follow


@dataclass
class Air:
    """Acompanha a peça em `draw_group`: quem pula sobe, e a sombra fica no chão."""
    lift: float
    dust: float | None


def entry(at, image, actor, stance):
    if not stance.lift and stance.dust is None:
        return at, image, actor
    # Corpo grande quase não sai do chão, a não ser para cair em cima do alvo.
    lift = stance.lift if stance.lift > 30 else stance.lift * min(1, 62 / actor.rig.tag)
    return at, image, actor, actor.rig.anchor + round(lift), Air(lift, stance.dust)
