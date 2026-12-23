"""Gera comparativo visual lado a lado (A: Atual, B: PXG Nítido, C: PXG Moderno/HD-2D) em Pallet."""
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')

_ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ROOT / 'src')]

import numpy as np
import pygame as pg
from pygame import Vector2 as V

from vale.engine import spritesheet as ss
from vale.game import Game, ensure_display, font, C
from vale.gameplay.progress import Growth
from vale.paths import PREVIEWS_DIR, sprite_dir
from vale.world import vale

OUT_PNG = PREVIEWS_DIR / 'comparativo-estilo-pokemon.png'


def raw_idle_sprite(actor_id: str) -> pg.Surface:
    """Carrega o frame parado da folha original (sem waifu2x / sem smoothscale)."""
    d = sprite_dir(actor_id)
    meta = ss._metadata(actor_id)
    sheet = pg.image.load(str(d / 'sheet.png')).convert_alpha()
    cw, ch = meta['cell_size']
    if meta.get('layout') == 'cardinal':
        # Linha 0 = 'front' (ou 'down'), coluna 0 = idle
        src = sheet.subsurface((0, 0, cw, ch)).copy()
    else:
        src = sheet.subsurface((0, 0, cw, ch)).copy()
    box = src.get_bounding_rect()
    return src.subsurface(box).copy() if box.w and box.h else src


def add_outline(im: pg.Surface, color=(22, 20, 26, 255), thickness=1) -> pg.Surface:
    w, h = im.get_size()
    out = pg.Surface((w + thickness * 2, h + thickness * 2), pg.SRCALPHA)
    mask = pg.mask.from_surface(im, 120)
    edge = mask.to_surface(setcolor=color, unsetcolor=(0, 0, 0, 0))
    for dx in range(-thickness, thickness + 1):
        for dy in range(-thickness, thickness + 1):
            if dx or dy:
                if abs(dx) + abs(dy) <= thickness + (1 if thickness > 1 else 0):
                    out.blit(edge, (thickness + dx, thickness + dy))
    out.blit(im, (thickness, thickness))
    return out


def grade_to_pallet(im: pg.Surface, warm=0.10, desat=0.12, foot_ao=0.22) -> pg.Surface:
    """Harmoniza temperatura/saturação com o cenário de Pallet e ancora os pés com AO."""
    out = im.copy()
    arr = pg.surfarray.pixels3d(out).astype(np.float32)
    alpha = pg.surfarray.pixels_alpha(out)
    mask = alpha > 40
    if not np.any(mask):
        del arr, alpha
        return out
    # Leve dessaturação para casar com a paleta terrosa de Pallet
    gray = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    for ch in range(3):
        arr[:, :, ch] = np.where(mask, arr[:, :, ch] * (1.0 - desat) + gray * desat, arr[:, :, ch])
    # Temperatura quente da luz solar de Pallet (leve puxada dourada)
    arr[:, :, 0] = np.where(mask, np.clip(arr[:, :, 0] * (1.0 + warm * 0.45) + 4 * warm, 0, 255), arr[:, :, 0])
    arr[:, :, 1] = np.where(mask, np.clip(arr[:, :, 1] * (1.0 + warm * 0.20) + 2 * warm, 0, 255), arr[:, :, 1])
    arr[:, :, 2] = np.where(mask, np.clip(arr[:, :, 2] * (1.0 - warm * 0.45), 0, 255), arr[:, :, 2])
    # Oclusão de contato nos 24% inferiores (ancora os pés no chão)
    h = out.get_height()
    foot_h = max(3, int(h * 0.24))
    y0 = h - foot_h
    for y in range(y0, h):
        k = ((y - y0 + 1) / foot_h) ** 1.4 * foot_ao
        arr[:, y, 0] = np.where(mask[:, y], arr[:, y, 0] * (1.0 - k), arr[:, y, 0])
        arr[:, y, 1] = np.where(mask[:, y], arr[:, y, 1] * (1.0 - k * 0.95), arr[:, y, 1])
        arr[:, y, 2] = np.where(mask[:, y], arr[:, y, 2] * (1.0 - k * 0.85), arr[:, y, 2])
    pg.surfarray.pixels3d(out)[:] = np.clip(arr, 0, 255).astype(np.uint8)
    del arr, alpha
    return out


def cast_shadow(surface: pg.Surface, im: pg.Surface, foot_x: int, foot_y: int, style: str):
    w = im.get_width()
    if style == 'a':
        rx, ry = max(14, round(w * 0.34)), max(6, round(w * 0.12))
        sh = pg.Surface((rx * 2, ry * 2), pg.SRCALPHA)
        pg.draw.ellipse(sh, (16, 18, 22, 90), sh.get_rect())
        surface.blit(sh, sh.get_rect(center=(foot_x, foot_y - 2)))
    elif style == 'b':
        # Sombra de contato PXG compacta e firme
        rx, ry = max(14, round(w * 0.38)), max(6, round(w * 0.14))
        sh = pg.Surface((rx * 2, ry * 2), pg.SRCALPHA)
        pg.draw.ellipse(sh, (12, 14, 16, 135), sh.get_rect())
        pg.draw.ellipse(sh, (8, 10, 12, 165), sh.get_rect().inflate(-rx * 0.45, -ry * 0.45))
        surface.blit(sh, sh.get_rect(center=(foot_x, foot_y - 2)))
    else:
        # Sombra projetada direcional (sol alto-esquerda -> sombra baixo-direita, igual às casas!)
        rx, ry = max(16, round(w * 0.44)), max(7, round(w * 0.16))
        sh = pg.Surface((rx * 2 + 18, ry * 2 + 12), pg.SRCALPHA)
        pg.draw.ellipse(sh, (18, 20, 26, 95), (14, 6, rx * 2, ry * 2))
        pg.draw.ellipse(sh, (12, 14, 18, 145), (4, 3, round(rx * 1.55), round(ry * 1.45)))
        surface.blit(sh, (foot_x - round(rx * 0.85), foot_y - round(ry * 0.9)))


def make_sprite(actor_id: str, style: str, target_h: int) -> pg.Surface:
    if style == 'a':
        # Atual: exatamente o pipeline do jogo (gallery / waifu2x + smoothscale + _field_outline)
        _, frames = ss.load_spritesheet(actor_id)
        view = 'front' if 'front' in frames else next(iter(frames))
        key = 'idle' if 'idle' in frames[view] else next(iter(frames[view]))
        im = frames[view][key]
        box = im.get_bounding_rect()
        return im.subsurface(box).copy() if box.w and box.h else im.copy()

    raw = raw_idle_sprite(actor_id)
    rw, rh = raw.get_size()
    if style == 'b':
        # PXG Nítido: pixel art crocante (nearest-neighbor), contorno preto 1px, leve ajuste quente
        scale = max(1.0, target_h / max(1, rh))
        # Arredonda para escala quase inteira/limpa
        nw, nh = max(16, round(rw * scale)), max(16, round(rh * scale))
        im = pg.transform.scale(raw, (nw, nh))
        im = grade_to_pallet(im, warm=0.06, desat=0.05, foot_ao=0.14)
        return add_outline(im, color=(20, 18, 24, 255), thickness=1)
    else:
        # PXG Moderno / HD-2D: nítido, harmonia de cor forte com Pallet, contorno escuro suave + AO nos pés
        nw, nh = max(16, round(rw * (target_h / max(1, rh)))), max(16, target_h)
        # Primeiro nearest-neighbor 2x para preservar formas, depois smoothscale controlado
        up = pg.transform.scale(raw, (rw * 2, rh * 2))
        im = pg.transform.smoothscale(up, (nw, nh))
        im = grade_to_pallet(im, warm=0.14, desat=0.14, foot_ao=0.26)
        return add_outline(im, color=(32, 26, 30, 238), thickness=1)


def main():
    ensure_display()
    with TemporaryDirectory() as sd:
        pr = Growth.begin(Path(sd) / 'cmp.json', 'squirtle')
        g = Game(pr, tactical=True)
        g.book_mode = True
        vale.start(g)
        g.hour = 14.2
        g.step(1 / 30, V())
        g.draw(show_hud=False)
        # Captura um recorte limpo da praça de Pallet (540x520) centrado em Kaio
        bg_full = g.ui.copy()

    # Recorte 540x500 focado na rua + frente do PC + grama de Pallet
    crop = pg.Rect(280, 95, 540, 500)
    base_bg = bg_full.subsurface(crop).copy()

    # Carrega o sprite atual do Kaio para referência fixa de escala no centro!
    kaio_im = raw_idle_sprite('kaio') if (sprite_dir('kaio') / 'sheet.png').exists() else None

    # Posições no recorte 540x500 (todos pisando na calçada/grama real de Pallet)
    # (actor_id, (x, y), altura_b_pxg, altura_c_moderno)
    cast_list = [
        ('charizard', (152, 285), 86, 94),
        ('blastoise', (385, 290), 80, 88),
        ('pikachu', (218, 355), 40, 44),
        ('stantler', (335, 368), 68, 74),
    ]

    panels = [
        ('a', 'A) ATUAL (waifu2x + smoothscale)', 'ff8f86', 'Borrão suave • contorno roxo • escala grande'),
        ('b', 'B) PXG NÍTIDO (Pixel Art 1:1)', '7ee6ff', 'Nearest-neighbor • contorno preto 1px • escala PXG'),
        ('c', 'C) PXG MODERNO / HD-2D', '6ef5a4', 'Paleta casada c/ Pallet • AO nos pés • sombra direcional'),
    ]

    W_ALL, H_ALL = 1656, 600
    out = pg.Surface((W_ALL, H_ALL))
    out.fill(C('0e1624'))

    hdr = font(24).render('Comparativo Visual em Pallet   •   Qual estilo integra melhor os Pokémon ao mundo?', True, C('ffe066'))
    out.blit(hdr, hdr.get_rect(center=(W_ALL // 2, 26)))

    for idx, (style, title, col_hex, sub) in enumerate(panels):
        px = 12 + idx * 548
        py = 52
        panel = base_bg.copy()
        # Desenha os 4 Pokémon na ordem de profundidade Y
        for actor_id, (x, y), hb, hc in sorted(cast_list, key=lambda r: r[1][1]):
            im = make_sprite(actor_id, style, hb if style == 'b' else hc)
            cast_shadow(panel, im, x, y, style)
            panel.blit(im, im.get_rect(midbottom=(x, y)))

        # Moldura e legendas do painel
        pg.draw.rect(out, C(col_hex), (px - 2, py - 2, 544, 504), 2, border_radius=8)
        out.blit(panel, (px, py))
        pg.draw.rect(out, C('141e30'), (px, py + 506, 540, 38), border_radius=6)
        t_im = font(17).render(title, True, C(col_hex))
        s_im = font(13).render(sub, True, C('cbd5e1'))
        out.blit(t_im, t_im.get_rect(center=(px + 270, py + 517)))
        out.blit(s_im, s_im.get_rect(center=(px + 270, py + 534)))

    OUT_PNG.parent.mkdir(parents=True, exist_ok=True)
    pg.image.save(out, str(OUT_PNG))
    print(f'Saved comparison: {OUT_PNG} ({W_ALL}x{H_ALL})')


if __name__ == '__main__':
    main()
