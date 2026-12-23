"""Palco em alta definição. Todo o desenho continua em unidades do jogo.

O quadro final tem 1650 × 990 pontos. O mundo do Vale mostra 825 × 495 unidades
(2 pontos por unidade) e a interface usa 1100 × 660 (1,5 ponto por unidade).
`Canvas` recebe coordenadas em unidades e escreve em pontos: quem desenha não
precisa saber disso. O chão é pintado em unidades numa superfície comum e
ampliado uma vez só (`Stage.lift`).

Uma imagem pode ter uma versão mais nítida, registrada com `give`. Sem ela, a
imagem é ampliada. Nunca pinte por cima de uma imagem que já foi mostrada: faça
uma cópia, ou marque com `live` as que mudam sempre.
"""
from concurrent.futures import ThreadPoolExecutor
from math import gcd
from weakref import WeakKeyDictionary

import numpy as np
import pygame as pg

UI = (1100, 660)
WORLD = (825, 495)
FRAME = (1650, 990)

_twins = WeakKeyDictionary()


class _Twin:
    __slots__ = ('make', 'done', 'seen')

    def __init__(self, make=None):
        self.make, self.done, self.seen = make, {}, 0


def give(image, make):
    """Registra `make(k)`, que devolve a mesma imagem com k pontos por unidade."""
    _twins[image] = _Twin(make)
    return image


def live(image):
    """Imagem repintada a cada quadro: amplia sempre, sem guardar."""
    twin = _twins[image] = _Twin()
    twin.seen = -1
    return image


_crew = ThreadPoolExecutor(3, 'palco')
_plans = {}


def stretch(src, dst):
    """Ajusta `src` ao tamanho de `dst`, em faixas paralelas quando a conta fecha."""
    (w, h), (tw, th) = src.get_size(), dst.get_size()
    n = gcd(h, th)
    if tw * th < 300000 or n < 4 or src.get_bitsize() != dst.get_bitsize():
        pg.transform.smoothscale(src, (tw, th), dst)
        return dst
    plan = _plans.get((h, th))
    if plan is None:
        cuts = [round(n * i / 4) for i in range(5)]
        plan = _plans[h, th] = [(a * h // n, (b - a) * h // n, a * th // n, (b - a) * th // n) for a, b in zip(cuts, cuts[1:])]
    parts = [(src.subsurface((0, y, w, m)), dst.subsurface((0, ty, tw, tm))) for y, m, ty, tm in plan]
    jobs = [_crew.submit(pg.transform.smoothscale, a, b.get_size(), b) for a, b in parts[1:]]
    pg.transform.smoothscale(parts[0][0], parts[0][1].get_size(), parts[0][1])
    for job in jobs:
        job.result()
    return dst


def enlarge(image, k):
    """Amplia sem escurecer a borda transparente."""
    size = max(1, round(image.get_width() * k)), max(1, round(image.get_height() * k))
    if not image.get_flags() & pg.SRCALPHA or image.get_bytesize() < 4:
        return pg.transform.scale(image, size) if image.get_bitsize() < 24 else pg.transform.smoothscale(image, size)
    return pg.transform.smoothscale(image, size)


def _bleed(image, k):
    """Como `enlarge`, com a cor certa nas bordas. Mais lento, só para o que fica guardado."""
    if not image.get_flags() & pg.SRCALPHA or image.get_width() * image.get_height() > 200000:
        return enlarge(image, k)
    out = pg.transform.smoothscale(image.premul_alpha(), (max(1, round(image.get_width() * k)), max(1, round(image.get_height() * k))))
    alpha = pg.surfarray.array_alpha(out).astype(np.uint16)
    rgb = pg.surfarray.pixels3d(out)
    safe = np.maximum(alpha, 1)[..., None]
    rgb[:] = np.minimum(255, rgb.astype(np.uint16) * 255 // safe)
    del rgb
    return out


def swift(image):
    """No formato de pixel do quadro. Colar em outro formato custa várias vezes mais."""
    if image.get_masks()[0] == 0xff0000 or image.get_bitsize() != 32 or not image.get_flags() & pg.SRCALPHA or not pg.display.get_surface():
        return image
    return image.convert_alpha()


def at(image, k):
    """A imagem com k pontos por unidade."""
    if k == 1:
        return image
    twin = _twins.get(image)
    if twin is None:
        twin = _twins[image] = _Twin()
    done = twin.done.get(k)
    if done is None:
        if twin.make:
            done = twin.done[k] = swift(twin.make(k))
        else:
            # Quem aparece uma vez só costuma ser refeito a cada quadro.
            if twin.seen < 0:
                return enlarge(image, k)
            twin.seen += 1
            if twin.seen < 3:
                return enlarge(image, k)
            done = twin.done[k] = _bleed(image, k)
    return done


def sharp(image):
    """Se existe um desenho mais nítido registrado para a imagem."""
    twin = _twins.get(image)
    return bool(twin and twin.make)


def along(out, source, change):
    """`out` nasceu de `source`: repete `change(imagem, k)` na versão nítida."""
    if out is source:
        return out
    return give(out, lambda k: change(at(source, k), k))


def shrink(art, size):
    """Desenho grande reduzido ao tamanho do jogo, guardando a versão nítida."""
    return give(pg.transform.smoothscale(art, size), lambda k: pg.transform.smoothscale(art, (round(size[0] * k), round(size[1] * k))))


def sketch(size, paint):
    """Imagem composta por `paint(superfície)`, em unidades, e a versão nítida dela."""
    out = pg.Surface(size, pg.SRCALPHA)
    paint(out)

    def make(k):
        big = Canvas(pg.Surface((round(size[0] * k), round(size[1] * k)), pg.SRCALPHA), k, tuple(size))
        paint(big)
        return big.real

    return give(out, make)


def easel(size):
    """Folha em 2 pontos por unidade para compor uma cena que muda a cada quadro."""
    return Canvas(pg.Surface((round(size[0] * 2), round(size[1] * 2)), pg.SRCALPHA), 2, tuple(size))


def settle(canvas):
    """A folha pronta no tamanho do jogo, com a versão nítida guardada nela."""
    real, size = canvas.real, canvas.get_size()
    return give(pg.transform.smoothscale(real, size),
                lambda k: real if k == 2 else pg.transform.smoothscale(real, (round(size[0] * k), round(size[1] * k))))


def like(s, size=None):
    """Folha transparente na mesma definição de `s`."""
    size = size or s.get_size()
    if not isinstance(s, Canvas):
        return pg.Surface(size, pg.SRCALPHA)
    return Canvas(pg.Surface((round(size[0] * s.k), round(size[1] * s.k)), pg.SRCALPHA), s.k, tuple(size))


def scaled(rect, k):
    r = pg.Rect(rect)
    x, y = round(r.x * k), round(r.y * k)
    return pg.Rect(x, y, round((r.x + r.w) * k) - x, round((r.y + r.h) * k) - y)


class Canvas:
    """Superfície vista em unidades do jogo. `real` é a de verdade, com k pontos por unidade."""
    __slots__ = ('real', 'k', '_size', '__weakref__')

    def __init__(self, real, k, size=None):
        self.real, self.k = real, k
        self._size = size or (round(real.get_width() / k), round(real.get_height() / k))

    size = property(lambda self: self._size)
    width = property(lambda self: self._size[0])
    height = property(lambda self: self._size[1])

    def get_size(self):
        return self._size

    def get_width(self):
        return self._size[0]

    def get_height(self):
        return self._size[1]

    def get_rect(self, **kw):
        return pg.Rect((0, 0), self._size) if not kw else pg.Surface.get_rect(_probe(self._size), **kw)

    def get_flags(self):
        return self.real.get_flags()

    def blit(self, src, dest=(0, 0), area=None, special_flags=0):
        k = self.k
        x, y = dest[0], dest[1]
        if isinstance(src, Canvas):
            return self.real.blit(src.real if src.k == k else pg.transform.smoothscale(src.real, (round(src.width * k), round(src.height * k))),
                                  (round(x * k), round(y * k)), scaled(area, k) if area else None, special_flags)
        w, h = area[2:] if area is not None and len(area) == 4 else area[1] if area is not None else src.get_size()
        if x > self._size[0] or y > self._size[1] or x + w < 0 or y + h < 0:
            return pg.Rect(x, y, 0, 0)
        im = at(src, k)
        a = src.get_alpha()
        if im.get_alpha() != a:
            im.set_alpha(a)
        return self.real.blit(im, (round(x * k), round(y * k)), scaled(area, k) if area is not None else None, special_flags)

    def fill(self, color, rect=None, special_flags=0):
        return self.real.fill(color, None if rect is None else scaled(rect, self.k), special_flags)

    def early(self, image, name):
        """Começa a esticar em segundo plano uma imagem que só vai cobrir o quadro mais tarde.

        `image` não pode mudar até o `wash` que recebe o resultado."""
        size = self.real.get_size()
        buffer = _buffers.get((size, name))
        if buffer is None:
            buffer = _buffers[size, name] = pg.Surface(size).convert()
        return _crew.submit(pg.transform.smoothscale, image, size, buffer), buffer

    def wash(self, image, special_flags=0):
        """Estica uma imagem pequena sobre o quadro inteiro."""
        if isinstance(image, tuple):
            image[0].result()
            self.real.blit(image[1], (0, 0), special_flags=special_flags)
            return
        buffer = _buffer(self.real.get_size(), bool(image.get_flags() & pg.SRCALPHA))
        self.real.blit(stretch(image, buffer), (0, 0), special_flags=special_flags)

    def set_clip(self, rect=None):
        self.real.set_clip(None if rect is None else scaled(rect, self.k))

    def get_clip(self):
        r = self.real.get_clip()
        return pg.Rect(round(r.x / self.k), round(r.y / self.k), round(r.w / self.k), round(r.h / self.k))

    def get_at(self, q):
        return self.real.get_at((min(self.real.get_width() - 1, int((q[0] + .5) * self.k)), min(self.real.get_height() - 1, int((q[1] + .5) * self.k))))

    def set_at(self, q, color):
        self.real.fill(color, scaled((*q, 1, 1), self.k))

    def subsurface(self, *rect):
        r = pg.Rect(*rect)
        return Canvas(self.real.subsurface(scaled(r, self.k)), self.k, r.size)

    def copy(self):
        return Canvas(self.real.copy(), self.k, self._size)

    def set_alpha(self, a):
        self.real.set_alpha(a)

    def get_bounding_rect(self, *a, **kw):
        r, k = self.real.get_bounding_rect(*a, **kw), self.k
        x, y = int(r.x / k), int(r.y / k)
        return pg.Rect(x, y, round(r.right / k) - x, round(r.bottom / k) - y)


_buffers = {}


def _buffer(size, alpha):
    if (size, alpha) not in _buffers:
        _buffers[size, alpha] = pg.Surface(size, pg.SRCALPHA) if alpha else pg.Surface(size).convert()
    return _buffers[size, alpha]


_probes = {}


def _probe(size):
    if size not in _probes:
        _probes[size] = pg.Surface(size, 0, 8)
    return _probes[size]


def raw(s):
    """(superfície de verdade, pontos por unidade), para quem desenha traços finos."""
    return (s.real, s.k) if isinstance(s, Canvas) else (s, 1)


def wash(s, image, special_flags=0):
    if isinstance(s, Canvas):
        s.wash(image, special_flags)
    else:
        s.blit(pg.transform.smoothscale(image, s.get_size()), (0, 0), special_flags=special_flags)


# ----- pygame.draw em unidades -------------------------------------------------
def _install():
    draw = pg.draw
    if getattr(draw, 'staged', False):
        return
    raw = {name: getattr(draw, name) for name in
           ('rect', 'polygon', 'circle', 'ellipse', 'arc', 'line', 'lines', 'aaline', 'aalines')}

    def pen(w, k):
        return max(1, round(w * k)) if w > 0 else w

    def pt(q, k):
        return q[0] * k, q[1] * k

    def rect(s, color, box, width=0, border_radius=0, *more, **kw):
        if not isinstance(s, Canvas):
            return raw['rect'](s, color, box, width, border_radius, *more, **kw)
        k = s.k
        kw = {n: round(v * k) if v > 0 else v for n, v in kw.items()}
        return raw['rect'](s.real, color, scaled(box, k), pen(width, k), round(border_radius * k), *(round(v * k) if v > 0 else v for v in more), **kw)

    def polygon(s, color, points, width=0):
        if not isinstance(s, Canvas):
            return raw['polygon'](s, color, points, width)
        k = s.k
        return raw['polygon'](s.real, color, [(q[0] * k, q[1] * k) for q in points], pen(width, k))

    def circle(s, color, center, radius, width=0, *more, **kw):
        if not isinstance(s, Canvas):
            return raw['circle'](s, color, center, radius, width, *more, **kw)
        k = s.k
        return raw['circle'](s.real, color, pt(center, k), radius * k, pen(width, k), *more, **kw)

    def ellipse(s, color, box, width=0):
        if not isinstance(s, Canvas):
            return raw['ellipse'](s, color, box, width)
        return raw['ellipse'](s.real, color, scaled(box, s.k), pen(width, s.k))

    def arc(s, color, box, start, stop, width=1):
        if not isinstance(s, Canvas):
            return raw['arc'](s, color, box, start, stop, width)
        return raw['arc'](s.real, color, scaled(box, s.k), start, stop, pen(width, s.k))

    def line(s, color, a, b, width=1):
        if not isinstance(s, Canvas):
            return raw['line'](s, color, a, b, width)
        return raw['line'](s.real, color, pt(a, s.k), pt(b, s.k), pen(width, s.k))

    def lines(s, color, closed, points, width=1):
        if not isinstance(s, Canvas):
            return raw['lines'](s, color, closed, points, width)
        k = s.k
        return raw['lines'](s.real, color, closed, [(q[0] * k, q[1] * k) for q in points], pen(width, k))

    def aaline(s, color, a, b, *more, **kw):
        if not isinstance(s, Canvas):
            return raw['aaline'](s, color, a, b, *more, **kw)
        return raw['aaline'](s.real, color, pt(a, s.k), pt(b, s.k), *more, **kw)

    def aalines(s, color, closed, points, *more, **kw):
        if not isinstance(s, Canvas):
            return raw['aalines'](s, color, closed, points, *more, **kw)
        return raw['aalines'](s.real, color, closed, [pt(q, s.k) for q in points], *more, **kw)

    for fn in (rect, polygon, circle, ellipse, arc, line, lines, aaline, aalines):
        setattr(draw, fn.__name__, fn)
    draw.staged = True
    draw.plain_line = raw['line']       # para quem já desenha na superfície real


_install()


SLOW, LATE = 19, 4      # ms de trabalho por quadro que já derrubam os 60 por segundo; segundos seguidos assim


class Stage:
    """O quadro em montagem e o alvo atual de quem desenha."""

    def __init__(self):
        self.lows = {}
        self.late, self.kept = 0., False        # atraso acumulado; escolha feita, sem ajuste automático
        self.sharpen(True)

    def sharpen(self, on):
        """Alta definição, ou o quadro de 1100 × 660 para computadores mais simples."""
        self.k_full = on
        self.frame = pg.Surface(FRAME if on else UI).convert()
        self.ui = Canvas(self.frame, self.frame.get_width() / UI[0], UI)
        self.world = Canvas(self.frame, self.frame.get_width() / WORLD[0], WORLD)
        self.target = self.ui
        self._still = None

    def watch(self, ms, dt):
        """Passa para a imagem leve se o computador ficar LATE segundos sem dar conta. Diz se acabou de passar."""
        if self.k_full and not self.kept:
            self.late = max(0, self.late + (dt if ms > SLOW else -2 * dt))
            if self.late > LATE:
                self.sharpen(False)
                self.kept = True
                return True
        return False

    def floor(self, near):
        """Começa a cena: superfície comum, em unidades, para o chão."""
        size = WORLD if near else UI
        low = self.lows.get(size)
        if low is None:
            low = self.lows[size] = pg.Surface(size).convert()
        self.target = low
        self._still = None
        return low

    def lift(self, low):
        """Amplia o chão pronto e passa a desenhar em alta definição."""
        if self.target is not low or isinstance(low, Canvas):
            return self.target if low is self.lows.get(low.get_size()) else low
        stretch(low, self.frame)
        self.target = self.world if low.get_size() == WORLD else self.ui
        return self.target

    def panels(self):
        self.target = self.ui
        self._still = None
        return self.ui

    def still(self):
        """O quadro pronto em 1100 × 660, para fotografias e testes."""
        if self._still is None:
            self._still = stretch(self.frame, pg.Surface(UI).convert())
        return self._still
