"""Queda de quem perde a luta: clarão, tombo, poeira e saída de cena."""
from dataclasses import dataclass
from functools import lru_cache
import pygame as p
from pygame import Vector2 as V
from vale.engine.forest import C, blank
from vale.engine.stage import along
from vale.gameplay.combat import fade, ripple, star, unit

FALL = .46      # instante em que o corpo toca o chão
END = 1.35


@dataclass
class Fallen:
    image: p.Surface
    anchor: float
    actor: object
    pos: V
    side: int       # 1 tomba para a direita, -1 para a esquerda
    born: float
    recall: bool    # Pokémon de treinador volta para a Pokébola
    stay: float = 0.        # quanto o corpo ainda fica no chão, ver gameplay/bodies.py
    drawn: float = 0.       # parte já puxada para dentro da Pokébola, de 0 a 1
    tone: tuple = (238, 62, 68)


def topple(image, anchor, age, side):
    """Imagem e base do corpo tombando. Termina deitado, encostado no chão."""
    k = unit(age / FALL) ** 2
    if age > FALL:
        k = 1 - .09 * max(0, 1 - abs(age - FALL - .08) / .08)     # quique curto
    # Ângulos de 6 em 6 graus bastam para o movimento e limitam o cache.
    return _turn(image, anchor, -side * 6 * round(14 * k), round(k, 1))


@lru_cache(64)
def _turn(image, anchor, angle, k):
    box = image.get_bounding_rect()

    def change(im, n):
        turned = p.transform.rotate(im.subsurface(im.get_bounding_rect()), angle)
        return turned.subsurface(turned.get_bounding_rect()).copy()

    turned = along(change(image, 1), image, change)
    # A distância entre os pés e o chão some durante a queda, inclusive de quem voa.
    return turned, round(turned.get_height() + (anchor - box.bottom) * (1 - k))


def frame(fallen, now):
    """(imagem, base) no instante atual, ou None quando já saiu de cena."""
    age = now - fallen.born
    if not 0 <= age < END + fallen.stay or fallen.drawn >= 1:
        return None
    im, base = topple(fallen.image, fallen.anchor, age, fallen.side)
    flash = round(110 * (1 - unit(age / .16)))
    out = fade(age, .78 + fallen.stay, END + fallen.stay)
    if fallen.drawn:
        k = fallen.drawn

        def pull(src, n):
            now = p.transform.smoothscale_by(src, max(.04, 1 - k))
            now.fill(tuple(round(c * k) for c in fallen.tone), special_flags=p.BLEND_RGB_ADD)
            return now
        im = along(pull(im, 1), im, pull)
        return im, round(base * (1 - k) + 9 * k)
    if not flash and not out:
        return im, base         # corpo parado: a imagem guardada serve

    def change(src, n):
        now = src.copy()
        if flash:
            now.fill((flash, flash, flash), special_flags=p.BLEND_RGB_ADD)
        if fallen.recall and out:
            now.fill((round(210 * min(1, out * 2)), 0, 0), special_flags=p.BLEND_RGB_ADD)
            now = p.transform.scale(now, (max(1, round(src.get_width() * (1 - out))), max(1, round(src.get_height() * (1 - out)))))
        return now

    im = along(change(im, 1), im, change)
    if fallen.recall and out:
        base = round(im.get_height() + 26 * out)
    elif out:
        im.set_alpha(round(255 * (1 - out)))
    return im, base


def effects(s, fallen, now, cam, fx=True):
    age = now - fallen.born
    q = fallen.pos - cam
    if fx and age < .34:
        k = age / .34
        for i in range(6):
            star(s, q + V(0, -34) + V(20 + 46 * k, 0).rotate(i * 60 + 18), 11 * (1 - k), 'fff3b0')
    k = unit((age - FALL) / .5)
    if 0 < k < 1:
        ripple(s, q, 24 + 44 * k, 'e9dcb8')
        puff = blank(18, 18)
        p.draw.circle(puff, (*C('cdbd94')[:3], round(150 * (1 - k))), (9, 9), round(4 + 5 * k))
        for i in (-1, 1):
            for j in range(3):
                s.blit(puff, q + V(i * (20 + j * 9 + 30 * k) - 9, -12 - j * 4 - 12 * k))
