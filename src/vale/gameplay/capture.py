"""One simulation clock for the throw, beam, rocking, feedback and release.

Uses the 6-frame PokeXGames-style RGBA strips in assets/pokeballs/<ball>.png:
  0: idle_icon   1: throw   2: open_beam
  3: shake_left  4: shake_right  5: capture_success
"""
from math import pi
from vale.gameplay.combat import *
from vale.paths import pokeball_path

RADIUS = 9
FRAME_SIZE = 64
WORLD_SIZE = 34  # 64px cell -> ~21px sphere, matching RADIUS=9 on the trail

BALL_IDS = ('pokeball', 'greatball', 'ultraball', 'safariball', 'masterball')

BALL_NAMES = {
    'pokeball': 'Pokébola',
    'greatball': 'Great Ball',
    'ultraball': 'Ultra Ball',
    'safariball': 'Safari Ball',
    'masterball': 'Master Ball',
}

BALL_SHORT = {
    'pokeball': 'Poké',
    'greatball': 'Great',
    'ultraball': 'Ultra',
    'safariball': 'Safari',
    'masterball': 'Master',
}

BALL_CATCH_RATE = {
    'pokeball': 1.0,
    'greatball': 1.5,
    'ultraball': 2.0,
    'safariball': 1.5,
    'masterball': 999.0,
}

# Beam / glow accent per ball id: (rgb_glow, hex_spark)
BALL_COLORS = {
    'pokeball': ((238, 62, 68), 'ff6e62'),
    'greatball': ((48, 198, 255), '7ee6ff'),
    'ultraball': ((255, 206, 60), 'ffe87a'),
    'safariball': ((68, 224, 126), '82ffae'),
    'masterball': ((232, 92, 232), 'ff96ff'),
}


def catch_chance(ball: str, hp_pct: float, berry: bool = False, status: str | None = None) -> float:
    """Return capture probability in [0, 1] for the given ball, target HP%, Berry buff, and status."""
    ball = _normalize_ball(ball)
    if ball == 'masterball':
        return 1.0
    base = 0.85 - 0.01 * hp_pct
    chance = base if ball == 'pokeball' else base * BALL_CATCH_RATE[ball]
    if berry:
        chance += 0.20
    if status:
        from vale.gameplay.tactics import status_capture_bonus
        chance += status_capture_bonus(status)
    return chance if (ball == 'pokeball' and not berry and not status) else min(0.98, max(0.05, chance))


def chain_bonuses(chain: int) -> dict[str, float]:
    """Progressive PXG-style Catch Chain bonuses capped for balance."""
    n = max(0, int(chain))
    return {
        'xp_mult': 1.0 + min(0.50, n * 0.10),
        'shiny_bonus': min(0.12, n * 0.02),
        'stone_bonus': min(0.08, n * 0.01),
    }


def _normalize_ball(ball: str) -> str:
    return ball if ball in BALL_COLORS else 'pokeball'


@lru_cache(None)
def frames(ball: str = 'pokeball') -> tuple:
    """Return the 6 raw 64x64 RGBA Surface frames for the given Pokeball id."""
    ball = _normalize_ball(ball)
    raw = p.image.load(str(pokeball_path(ball)))
    if p.display.get_surface() is not None:
        raw = raw.convert_alpha()
    return tuple(raw.subsurface((i * FRAME_SIZE, 0, FRAME_SIZE, FRAME_SIZE)).copy() for i in range(6))


@lru_cache(64)
def world_frame(ball: str, index: int, size: int = WORLD_SIZE, flip_x: bool = False):
    im = frames(ball)[index]
    if flip_x:
        im = p.transform.flip(im, True, False)
    if size != FRAME_SIZE:
        im = p.transform.smoothscale(im, (size, size))
    return im


class Attempt:
    def __init__(self, success, ball: str = 'pokeball'):
        self.age = 0.0
        self.success = success
        self.ball = _normalize_ball(ball)
        self.rocks = [1.8, 2.78, 3.76][:3 if success else 2]
        self.result = self.rocks[-1] + 0.86
        self.end = self.result + (1.65 if success else 1.52)
        self.events = [(0.55, 'beam'), (1.46, 'land')] + [(x, 'rock') for x in self.rocks]
        self.events.append((self.result, 'won' if success else 'lost'))
        if not success:
            self.events.append((self.result + 0.91, 'release'))

    def advance(self, dt, play):
        for at, key in self.events:
            if self.age < at <= self.age + dt:
                play(key)
        self.age += dt
        return self.age >= self.end

    def size(self):
        return 1 - fade(self.age, 0.55, 1.02) + (0 if self.success else fade(self.age, self.result + 0.93, self.result + 1.38))

    def angle(self):
        for j, start in enumerate(self.rocks):
            k = (self.age - start) / 0.66
            if 0 < k < 1:
                return (-1) ** j * 39 * sin(pi * k) ** 2
        return 0

    def frame_index(self) -> int:
        """Select the sprite frame index (0..5) for the current attempt age."""
        t = self.age
        e = t - self.result
        if t < 0.55:
            return 1  # throw
        if 0.54 < t < 1.09:
            return 2  # open_beam (absorbing wild Pokémon)
        if not self.success and 0.9 < e < 1.46:
            return 2  # open_beam (escaping wild Pokémon)
        if e >= 0:
            return 5 if self.success else 0
        for j, start in enumerate(self.rocks):
            k = (t - start) / 0.66
            if 0 < k < 1:
                # Tip toward the shake side (alternating left/right each rock)
                return 3 if j % 2 == 0 else 4
        return 0  # idle / resting

    def absorb(self, img, anchor):
        k = self.size()
        if k <= 0:
            return
        glow_rgb, _ = BALL_COLORS[self.ball]
        if k < 1:
            img = p.transform.smoothscale_by(img, max(0.025, k))
            img.fill(
                (int(glow_rgb[0] * (1 - k)), int(glow_rgb[1] * (1 - k)), int(glow_rgb[2] * (1 - k))),
                special_flags=p.BLEND_RGB_ADD,
            )
        pos = round(anchor * k + ((70 if self.age < 1.2 else RADIUS) * (1 - k)))
        return img, pos

    def draw(self, s, h, f, fx):
        t = self.age
        e = t - self.result
        k = unit(t / 0.55)
        dist = f - h
        start = h + V(26 if dist.x > 0 else -26, -49)
        end = f - V(0, 75)
        q = start.lerp(end, k) - V(0, 300 * k * (1 - k))
        q.y += (75 - RADIUS) * unit((t - 1.03) / 0.43) ** 2
        a = self.angle()
        q.x -= a * 0.155
        glow_rgb, spark_hex = BALL_COLORS[self.ball]

        if t < 0.55:
            for j in range(11, 0, -1):
                z = max(0, k - j * 0.016)
                v = start.lerp(end, z) - V(0, 300 * z * (1 - z))
                dot(s, spark_hex if j > 5 else 'fff6d4', *v, max(1, 4 - j // 2))

        if t > 1.02:
            r = round(4 + 7 * unit((t - 1.03) / 0.43))
            shadow(s, f.x - a * 0.155, f.y, r, 4)

        if 1.46 <= t < 1.8:
            ripple(s, f, 26 * fade(t, 1.46, 1.8), 'ffe4a0')

        for j, at in enumerate(self.rocks):
            u = (t - at) / 0.66
            if 0 < u < 1:
                for z in range(5):
                    v = q + V((-1) ** j * (11 + z), -4 + z * 2)
                    dot(s, 'fff2ab', *v, max(1, int(2 * sin(pi * u))))

        opening = (0.54 < t < 1.09) or (not self.success and 0.9 < e < 1.46)
        if opening:
            burst = u = unit((t - 0.54) / 0.55 if t < 1.1 else (e - 0.9) / 0.56)
            for j in range(22):
                v = q + V(0, (1 - u if t < 1.1 else u) * (38 + 13 * (j % 4))).rotate(137 * j + u * 55)
                star(s, v, 5 * sin(pi * u), spark_hex if j % 2 else 'fff8e4')
            if fx:
                light(s, q, 120, glow_rgb, sin(pi * u))

        if not self.success and e > 1.05:
            return

        color = '16ff82' if self.success else 'ff2337'
        result_glow = (12, 208, 84) if self.success else (246, 12, 23)
        if e >= 0:
            if fx:
                light(s, q, 42, result_glow, 0.5 + 0.3 * cos(e * 6))
            for j in range(3 if self.success else 8):
                u = unit(e / 0.94)
                if self.success:
                    v = q + V((j - 1) * 31 * u ** 0.5, -(50 - 14 * abs(j - 1)) * sin(u * pi * 0.8))
                    star(s, v, 9 * sin(u * pi), 'ffbe26')
                    star(s, v, 6 * sin(u * pi), 'fffed2')
                else:
                    v = V(1, 0).rotate(45 * j + 22)
                    if u < 0.6:
                        p.draw.line(s, C('ff715c'), q + v * (11 + 30 * u), q + v * (16 + 35 * u), 2)

        idx = self.frame_index()
        # Beam sprite points up-right by default; flip if throwing from the right side
        flip_beam = (idx == 2 and dist.x < 0)
        img = world_frame(self.ball, idx, WORLD_SIZE, flip_beam)
        if t < 0.55:
            spin = round((-360 * k) / 10) * 10
            img = p.transform.rotate(img, spin)
        elif idx in (3, 4):
            tilt = round((a * 0.45) / 5) * 5
            if tilt:
                img = p.transform.rotate(img, tilt)
        s.blit(img, img.get_rect(center=q))

        if e >= 0:
            dot(s, color, *q, 3)
            dot(s, 'aaffc3' if self.success else 'ffa896', q.x - 1, q.y - 1, 1)
        if fx and e >= 0:
            light(s, q, 15, result_glow, 0.55)
        if opening:
            star(s, q, 22 * sin(pi * burst), 'fff4de')


@lru_cache(90)
def shell(angle=0, ball: str = 'pokeball'):
    """Icon / miniature closed Pokeball sprite (<=20px) backed by the PXG pack."""
    im = frames(ball)[0]
    rect = im.get_bounding_rect()
    cut = im.subsurface(rect).copy()
    side = max(cut.get_size())
    base = p.transform.smoothscale(cut, (round(cut.get_width() * 20 / side), round(cut.get_height() * 20 / side)))
    if angle:
        rotated = p.transform.rotate(base, angle)
        if max(rotated.get_size()) > 20:
            scale = 20 / max(rotated.get_size())
            rotated = p.transform.smoothscale_by(rotated, scale)
        return rotated
    return base
