"""Gera o campo da água e os quadros da superfície. Rode depois de vale_land.py.

water.png: 0 = sem água. Os 7 bits baixos são LAND + distância até a margem, em
pixels de arte (menor que LAND fica na areia molhada). O bit 128 marca a sombra
de pontes e píeres. waves.png: FRAMES ladrilhos contínuos com a rede de luz.
"""
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from vale.world.water import FRAMES, LAND, SIZE

GROUND = ROOT / "assets/maps/vale/ground"


EDGE = 4096         # a superfície e os andares além dela são calculados à parte


def field():
    from vale.world import areas
    mat = np.array(Image.open(GROUND / "materials.png"))
    x0, y0, x1, y1 = areas.FORNO.bounds
    mat[(y0 + 80) * 32:(y1 + 81) * 32, x0 * 32 + 1024:] = 5       # a lava não é água
    return np.hstack([measure(mat[:, :EDGE], 8), measure(mat[:, EDGE:], 9)])


def measure(mat, seed):
    water, deck = mat == 3, mat == 4
    # O tabuleiro só interrompe o desenho: a água continua por baixo dele.
    body = water | deck
    rng = np.random.default_rng(seed)
    noise = gaussian_filter(rng.normal(size=mat.shape).astype(np.float32), 5)
    noise /= noise.std()
    grain = rng.random(mat.shape)
    deep = distance_transform_edt(body)
    # Leve ondulação e pontilhado impedem faixas perfeitas de profundidade.
    deep = deep + noise * np.clip(deep / 9, 0, 2.6) + (grain - .5) * np.clip(deep / 9, 0, 3)
    beach = distance_transform_edt(~body)
    out = np.zeros(mat.shape, np.uint8)
    out[water] = np.clip(LAND + deep, LAND + 1, 127)[water]
    # Areia que a onda alcança. Na gruta e perto de calçada a margem é firme.
    wet = (mat == 0) & (beach < LAND)
    out[wet] = np.clip(LAND - beach + 1, 1, LAND)[wet]
    shade = np.zeros_like(deck)
    for k in range(3, 11):
        shade |= np.roll(deck, (k, 2), (0, 1))
    out[water & shade] |= 128
    return out


def waves():
    """Rede de luz: borda entre células que giram em círculos fechados."""
    rng = np.random.default_rng(31)
    n, cols = 62, 8
    base, turn, size = rng.random((n, 2)) * SIZE, rng.random(n) * 6.283, rng.uniform(4, 11, n)
    spin = rng.choice([-1, 1], n)
    y, x = np.mgrid[:SIZE, :SIZE].astype(np.float32)
    sheet = np.zeros((SIZE * (FRAMES // cols), SIZE * cols), np.uint8)
    for f in range(FRAMES):
        a = turn + spin * 6.283 * f / FRAMES
        near, far = np.full(x.shape, 1e9, np.float32), np.full(x.shape, 1e9, np.float32)
        # Dobra as coordenadas de forma periódica, para as linhas não ficarem retas.
        w = 6.283 / SIZE
        u = x + 5 * np.sin(y * w * 3 + 6.283 * f / FRAMES) + 3 * np.sin(y * w * 7)
        v = y + 3 * np.sin(x * w * 4 - 6.283 * f / FRAMES)
        for i in range(n):
            dx = (u - base[i, 0] - size[i] * np.cos(a[i]) + SIZE / 2) % SIZE - SIZE / 2
            dy = (v - base[i, 1] - size[i] * np.sin(a[i]) * .5 + SIZE / 2) % SIZE - SIZE / 2
            d = np.hypot(dx, dy * 1.75)
            far = np.where(d < near, near, np.minimum(far, d))
            near = np.minimum(near, d)
        line = np.clip(1 - (far - near) / 7.5, 0, 1) ** 1.6
        swell = np.clip(near / 30, 0, 1)
        value = np.clip(255 * (.3 * swell + .75 * line), 0, 255)
        j, i = divmod(f, cols)
        sheet[j * SIZE:(j + 1) * SIZE, i * SIZE:(i + 1) * SIZE] = value.astype(np.uint8) // 8 * 8
    return sheet


if __name__ == "__main__":
    Image.fromarray(field()).save(GROUND / "water.png", optimize=True)
    Image.fromarray(waves()).save(GROUND / "waves.png", optimize=True)
