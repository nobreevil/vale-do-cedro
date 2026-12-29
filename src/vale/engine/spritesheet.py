"""Data-driven multi-frame 2D pixel-art spritesheet player (zero sticker squash/stretch)."""

from functools import lru_cache
import json
from math import tau
import pygame as pg
from pygame import Vector2 as V
from vale.engine.behavior import Expression
from vale.engine import detail
from vale.engine.stage import along, give
from vale.paths import sprite_dir
from vale.catalog import get_catalog

VIEW_ORDER = ("front", "down", "side", "up", "back")


def _grade_world(image):
    """Harmonia leve de paleta com o cenário (calor solar + leve dessaturação) em cache."""
    import numpy as np
    out = image.copy()
    arr = pg.surfarray.pixels3d(out).astype(np.float32)
    alpha = pg.surfarray.pixels_alpha(out)
    mask = alpha > 40
    if np.any(mask):
        desat, warm = 0.06, 0.07
        gray = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
        for ch in range(3):
            arr[:, :, ch] = np.where(mask, arr[:, :, ch] * (1.0 - desat) + gray * desat, arr[:, :, ch])
        arr[:, :, 0] = np.where(mask, np.clip(arr[:, :, 0] * (1.0 + warm * 0.45) + 3.0 * warm, 0, 255), arr[:, :, 0])
        arr[:, :, 1] = np.where(mask, np.clip(arr[:, :, 1] * (1.0 + warm * 0.18) + 1.5 * warm, 0, 255), arr[:, :, 1])
        arr[:, :, 2] = np.where(mask, np.clip(arr[:, :, 2] * (1.0 - warm * 0.45), 0, 255), arr[:, :, 2])
        pg.surfarray.pixels3d(out)[:] = np.clip(arr, 0, 255).astype(np.uint8)
    del arr, alpha
    return out


def _lit(image, k):
    """Harmonia de paleta, luz suave no alto à esquerda e base assentada no chão (sem borda binária)."""
    out = _grade_world(image)
    box = out.get_bounding_rect()
    if not box:
        return out
    foot = max(2, round(box.h * .22))
    for y in range(foot):
        c = ((y + 1) / foot) ** 1.35
        out.fill((round(255 - 40 * c), round(255 - 35 * c), round(255 - 38 * c)), (box.x, box.bottom - foot + y, box.w, 1), pg.BLEND_RGB_MULT)
    return out


def _field_outline(image, k=1):
    """Acabamento HD moderno: nitidez suave apenas no interior + contorno escuro anti-aliased contínuo."""
    from PIL import Image, ImageChops, ImageFilter
    import numpy as np

    image = _lit(image, k)
    raw = pg.image.tobytes(image, "RGBA")
    pil = Image.frombytes("RGBA", image.get_size(), raw)
    r, g, b, a = pil.split()

    # Nitidez leve aplicada SOMENTE no miolo opaco (evita halo/serrilha nas bordas transparentes)
    rgb = Image.merge("RGB", (r, g, b))
    sharp = rgb.filter(ImageFilter.UnsharpMask(radius=0.95, percent=105, threshold=3))
    a_np = np.asarray(a, dtype=np.float32) / 255.0
    # Peso de nitidez = 0 nas bordas suaves, 1 no miolo sólido
    w = np.clip((a_np - 0.80) / 0.20, 0.0, 1.0)[:, :, None]
    rgb_np = np.asarray(rgb, dtype=np.float32) * (1.0 - w) + np.asarray(sharp, dtype=np.float32) * w
    rgb_clean = Image.fromarray(np.clip(rgb_np, 0, 255).astype(np.uint8), "RGB")

    # Rim light suave (sem máscara binária): deslocamento contínuo do canal alpha
    n = max(1, round(k))
    a_shift = ImageChops.offset(a, n, n)
    # Zera bordas que deram wrap-around no offset
    a_s_np = np.asarray(a_shift, dtype=np.float32).copy()
    a_s_np[:n, :] = 0
    a_s_np[:, :n] = 0
    rim = np.clip((a_np - a_s_np / 255.0) * a_np, 0.0, 1.0)[:, :, None]
    rgb_lit = np.asarray(rgb_clean, dtype=np.float32) + rim * np.array([22.0, 20.0, 14.0], dtype=np.float32)
    fg = Image.merge("RGBA", (*Image.fromarray(np.clip(rgb_lit, 0, 255).astype(np.uint8), "RGB").split(), a))

    # Contorno escuro contínuo anti-aliased a partir do próprio canal alpha (zero recorte 1-bit!)
    a_dil = a.filter(ImageFilter.MaxFilter(3))
    if n >= 2:
        a_dil = a_dil.filter(ImageFilter.MaxFilter(3))
    a_dil = a_dil.filter(ImageFilter.GaussianBlur(0.55 * n))
    a_out = a_dil.point(lambda p: min(215, int(p * 1.05)))

    bg = Image.new("RGBA", pil.size, (22, 20, 28, 0))
    bg.putalpha(a_out)
    bg.alpha_composite(fg)

    surf = pg.image.frombytes(bg.tobytes(), bg.size, "RGBA")
    return surf.convert_alpha() if pg.display.get_surface() is not None else surf


def has_spritesheet(actor_id: str) -> bool:
    d = sprite_dir(actor_id)
    return (d / "meta.json").exists() and (d / "sheet.png").exists()


@lru_cache(None)
def _metadata(actor_id):
    meta = json.loads((sprite_dir(actor_id) / "meta.json").read_text(encoding="utf-8"))
    if actor_id in get_catalog().megas:
        # Pouco maior que a espécie, na escala da folha própria.
        field = get_catalog().species[get_catalog().megas[actor_id]["base"]]["field"]
        tall = field["height"] * field["factor"]
        tall *= 1.25
        meta["factor"] = min(tall / meta["box"][1], 214 / meta["box"][0])
        lift = 14 + (9 if meta["hovering"] else 0)
        meta["tall"] = round(meta["box"][1] * meta["factor"]) + lift       # parado, para o nome
        meta["anchor"] = round(meta["rise"] * meta["factor"]) + lift        # com as asas no alto
    field = get_catalog().species.get(actor_id, {}).get("field")
    if field:
        factor = field["factor"]
        meta["factor"] = factor
        if meta.get("layout") == "cardinal":
            # Existing muzzle positions use the original padded field coordinates.
            ratio = factor * (meta["cell_size"][0] + 16) / (meta["display_size"] + 16)
            meta["bottoms"] = field["bottoms"]
        else:
            ratio = factor
        meta["anchor"] = field["anchor"]
        meta["muzzles"] = {
            view: [[round(x * ratio), round(y * ratio)] for x, y in pts]
            for view, pts in meta.get("muzzles", {}).items()
        }
    return meta


@lru_cache(32)
def load_spritesheet(actor_id: str) -> tuple:
    d = sprite_dir(actor_id)
    meta = _metadata(actor_id)
    sheet = pg.image.load(str(d / "sheet.png"))
    if pg.display.get_surface() is not None:
        sheet = sheet.convert_alpha()
    elif sheet.get_bitsize() < 24:
        # Indexed PNGs can be cached before the display exists. Preserve alpha
        # and allow smoothscale for the party bar and Pokédex portraits.
        rgba = pg.Surface(sheet.get_size(), pg.SRCALPHA, 32)
        rgba.blit(sheet, (0, 0))
        sheet = rgba
    cat = get_catalog()
    is_mon = actor_id in cat.species or actor_id in cat.megas
    cw, ch = meta["cell_size"]
    frames = {}
    if meta.get("layout") == "cardinal":
        views, columns = meta["views"], meta["columns"]
        if sheet.get_size() != (cw * len(columns), ch * len(views)):
            raise ValueError(f"Folha de sprites inválida para {actor_id}")
        # Usa as folhas HD de assets/detail/ (2x–3x) + smoothscale para todos os Pokémon e NPCs,
        # eliminando o serrilhado pixelado em Pokémon grandes (Charizard, Blastoise, Gyarados, etc.).
        hd = detail.atlas(d / "sheet.png", sheet.get_size())
        if hd:
            sheet, ratio = hd
            if pg.display.get_surface() is not None:
                sheet = sheet.convert_alpha()
        else:
            ratio = 1
        for y, view in enumerate(views):
            frames[view] = {}
            offsets = meta.get("offsets", {}).get(view, [(0, 0)] * len(columns))
            for x, name in enumerate(columns):
                # One scale for all poses. Register the whole row to the ground
                # so a raised foot never changes the size or moves the torso.
                dx, dy = offsets[x]
                factor = meta.get("factor", 1)
                w, h = cw * ratio, ch * ratio
                src = sheet.subsurface((x * w, y * h, w, h))
                bottom = meta.get("bottoms", [ch] * len(views))[y]
                baseline = meta["anchor"] - (9 if meta.get("hovering") else 0)

                def cut(k, src=src, dx=dx, dy=dy, bottom=bottom, factor=factor, baseline=baseline):
                    """O mesmo quadro com k pontos por unidade, suave e nítido em HD."""
                    width, height = round(cw * factor), round(ch * factor)
                    size = round((width + 24) * k), round((meta["anchor"] + 12) * k)
                    image = pg.transform.smoothscale(src, (round(width * k), round(height * k)))
                    canvas = pg.Surface(size, pg.SRCALPHA)
                    canvas.blit(image, (round((12 + round(dx * factor)) * k),
                                        round((baseline - round((bottom - dy) * height / ch)) * k)))
                    return _field_outline(canvas, k)

                frames[view][name] = give(cut(1), cut)
        return meta, frames
    rows = meta["rows"]
    hd = detail.atlas(d / "sheet.png", sheet.get_size())
    if hd and pg.display.get_surface() is not None:
        hd = (hd[0].convert_alpha(), hd[1])
    for col, view in enumerate(meta.get("views", VIEW_ORDER)):
        frames[view] = {}
        for r_idx, row_name in enumerate(rows):
            rect = pg.Rect(col * cw, r_idx * ch, cw, ch)
            if hd:
                big, ratio = hd
                cell = big.subsurface((rect.x * ratio, rect.y * ratio, cw * ratio, ch * ratio))
            else:
                cell = sheet.subsurface(rect)
            if "factor" in meta:
                nw, nh = max(1, round(cw * meta["factor"])), max(1, round(ch * meta["factor"]))
                frame = pg.transform.smoothscale(cell, (nw, nh))
            else:
                frame = pg.transform.smoothscale(cell, (cw, ch)) if hd else cell.copy()
            if is_mon:
                frame = _field_outline(frame, 1)
                def _cut_mon(k, src_cell=cell, sz=frame.get_size()):
                    return _field_outline(pg.transform.smoothscale(src_cell, (round(sz[0] * k), round(sz[1] * k))), k)
                give(frame, _cut_mon)
            elif hd:
                give(frame, lambda k, cell=cell, size=frame.get_size(): pg.transform.smoothscale(
                    cell, (round(size[0] * k), round(size[1] * k))))
            frames[view][row_name] = frame
    return meta, frames


@lru_cache(None)
def _actions(actor_id):
    path = sprite_dir(actor_id) / "actions.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


@lru_cache(32)
def load_actions(actor_id):
    """Poses de luta desenhadas (preparar, golpe, soltar, pancada): quadros[vista][pose]."""
    info, meta = _actions(actor_id), _metadata(actor_id)
    sheet = pg.image.load(str(sprite_dir(actor_id) / "actions.png"))
    if pg.display.get_surface() is not None:
        sheet = sheet.convert_alpha()
    cw, ch = info["cell"]
    n, factor = info["sharp"], meta["factor"]
    ground = meta["anchor"] - (9 if meta.get("hovering") else 0)
    size = round(cw * factor) + 8, meta["anchor"] + 12
    frames = {}
    for y, view in enumerate(info["views"]):
        for x, act in enumerate(info["acts"]):
            src = sheet.subsurface((x * cw * n, y * ch * n, cw * n, ch * n))

            def cut(k, src=src):
                """Mesmo chão, altura e escala do desenho parado, num quadro mais largo."""
                body = pg.transform.smoothscale(src, (round(cw * factor * k), round(ch * factor * k)))
                canvas = pg.Surface((round(size[0] * k), round(size[1] * k)), pg.SRCALPHA)
                canvas.blit(body, ((canvas.get_width() - body.get_width()) // 2, round((ground - info["floor"] * factor) * k)))
                return _field_outline(canvas, k)

            frames.setdefault(view, {})[act] = give(cut(1), cut)
    return frames


def _pick_frame_name(
    rows: list,
    phase: float,
    walking: bool,
    attack_val: float,
    hurt_val: float,
    breath_val: float,
) -> str:
    if hurt_val > 0.35 and "hurt" in rows:
        return "hurt"
    if attack_val > 0.25 and "attack" in rows:
        return "attack"
    if walking:
        idx = int(((phase % tau) / tau) * 4) % 4
        name = f"walk{idx}"
        if name in rows:
            return name
    if breath_val > 0.25 and "idle_b" in rows:
        return "idle_b"
    return "idle"


def _apply_crisp_offset(
    src: pg.Surface,
    dx: int,
    dy: int,
    step: int,
    flash: float = 0.0,
) -> pg.Surface:
    """Apply crisp pixel-snapped recoil offset and impact flash with zero rubbery scaling."""
    dx = round(dx / step) * step
    dy = round(dy / step) * step
    if dx == 0 and dy == 0 and flash <= 0.05:
        return src  # Zero-allocation fast path!

    w, h = src.get_size()
    bounds = src.get_bounding_rect()
    if bounds.width and bounds.height:
        # Clamp strictly inside 3px margin so nothing ever clips
        dx = max(3 - bounds.left, min((w - 3) - bounds.right, dx))
        dy = max(3 - bounds.top, min((h - 3) - bounds.bottom, dy))
    def change(im, k):
        out = pg.Surface(im.get_size(), pg.SRCALPHA)
        out.blit(im, (round(dx * k), round(dy * k)))
        if flash > 0.05:
            # Um brilho curto que ainda deixa ver o desenho.
            glow = round(105 * min(1, flash))
            out.fill((glow, round(glow * .9), round(glow * .74), 0), special_flags=pg.BLEND_RGBA_ADD)
        return out

    return along(change(src, 1), src, change)


@lru_cache(512)
def _contact_socket(image, anchor):
    # Curved silhouettes may wrap around an empty center, especially Gyarados.
    mask = pg.mask.from_surface(image, 80)
    cx, cy = image.get_bounding_rect().center
    for radius in range(max(image.get_size())):
        for y in range(max(0, cy - radius), min(image.get_height(), cy + radius + 1)):
            for x in range(
                max(0, cx - radius), min(image.get_width(), cx + radius + 1)
            ):
                if mask.get_at((x, y)):
                    return V(x - image.get_width() / 2, y - anchor)
    raise ValueError("Quadro sem pixels visíveis")


@lru_cache(None)
def winged(actor_id):
    """Quem tem asas e flutua bate as asas sem parar; os outros só flutuam."""
    kinds = {str(k).lower() for k in get_catalog().body(actor_id).get("types", ())}
    return bool(kinds & {"flying", "bug", "voador", "inseto"})


@lru_cache(None)
def shuffles(actor_id, view, name):
    """Só mexe as patas parado quando o quadro de passo mantém a postura de repouso."""
    _, frames = load_spritesheet(actor_id)
    rest, step = frames[view]["idle"], frames[view][name]
    a, b = pg.mask.from_surface(rest, 125), pg.mask.from_surface(step, 125)
    shared = a.overlap_area(b, (0, 0))
    feet = rest.get_bounding_rect(125).bottom - step.get_bounding_rect(125).bottom
    return shared / max(1, a.count() + b.count() - shared) > .78 and abs(feet) <= 3


def idle_key(face, walking, hovering):
    """Estados do repouso: ar no peito (0 a 3), peso do corpo (-2 a 2) e batida de asa."""
    air = round(max(0, min(1, (face.breath + 1) / 2)) * 3)
    beat = int(face.wing % tau * 4 / tau) % 4 if hovering else 0
    if walking and not hovering:
        return 0, 0, 0
    return air, 0 if walking else round(face.sway * 2), beat


@lru_cache(1024)
def breathing(image, air, lean):
    """Peito e cabeça sobem poucos pixels e o peso muda de lado, com os pés firmes no chão.

    Linhas inteiras são repetidas ou deslocadas: não há escala nem borrão no desenho original.
    """
    box = image.get_bounding_rect(min_alpha=80)
    lift = min(round(max(1, min(3, box.h * .04)) * air / 3), max(0, box.top - 2))
    if not lift and not lean:
        return image
    # Pontos onde o tronco estica uma linha, do peito ao quadril.
    cuts = [box.top + round(box.h * k) for k in (.5, .62, .74)[:lift]]

    def change(im, n):
        w, out = im.get_width(), pg.Surface(im.get_size(), pg.SRCALPHA)
        # Em alta definição cada linha do corte vira n linhas, espalhadas pelo tronco.
        lines = [round(c * n) + j * 3 for c in cuts for j in range(round(n))]
        for y in range(im.get_height()):
            up = sum(y < c for c in lines)
            k = max(0, min(1, (box.bottom - y / n) / box.h))
            dx = round(lean * k * k * n)
            out.blit(im, (dx, y - up), (0, y, w, 1))
            if y in lines:
                out.blit(im, (dx, y - up - 1), (0, y, w, 1))
        return out

    return along(change(image, 1), image, change)


@lru_cache(512)
def floating(image, dy):
    box = image.get_bounding_rect()
    dy = max(2 - box.top, min(image.get_height() - 2 - box.bottom, dy))
    def change(im, k):
        out = pg.Surface(im.get_size(), pg.SRCALPHA)
        out.blit(im, (0, round(dy * k)))
        return out

    return along(change(image, 1), image, change)


def make_spritesheet_draw(actor_id: str):
    """Return a Motion/Rig-compatible draw function backed by true multi-frame sheets."""
    meta = _metadata(actor_id)
    step = meta.get("pixel_step", 2)
    cardinal = meta.get("layout") == "cardinal"
    drawn = _actions(actor_id)
    hovering = meta.get("hovering", False)
    wings = hovering and winged(actor_id)
    rows = meta.get("rows", [])
    sockets_map = meta.get("muzzles", {})
    vec_sockets = {
        view: [V(pt[0], pt[1]) for pt in pts] for view, pts in sockets_map.items()
    }
    lean_map = {"front": 0.0, "down": 0.7, "side": 1.0, "up": 0.7, "back": 0.0}

    def draw(t, phase, walking, view, mood=None, **action):
        _, frames = load_spritesheet(actor_id)
        e = mood or Expression()
        brace = float(action.get("brace", 0.0))
        kick = float(action.get("kick", 0.0))
        ram = float(action.get("ram", 0.0))
        hurt = float(action.get("hurt", 0.0))
        shock = float(action.get("shock", 0.0))
        order = float(action.get("order", 0.0))

        gait = round(float(action.get("gait", 0)))
        act = round(float(action.get("act", 0)))
        if act and drawn:
            name = drawn["acts"][act - 1]
            flash = max(0.0, (max(hurt, shock) - 0.35) / 0.65)
            image = _apply_crisp_offset(load_actions(actor_id)[view][name], 0, 0, step, flash=flash)
            if name == "cast":
                x, y = drawn["mouth"][view]
                return image, [V(x * meta["factor"], y * meta["factor"])]
            return image, [_contact_socket(image, meta["anchor"])]

        attack_val = max(brace, kick * 0.8, ram, order)
        hurt_val = max(hurt, shock)

        if cardinal:
            frame_name = "idle"
            if hurt_val <= 0.35:
                if gait:
                    frame_name = ("step_a", "idle", "step_b", "idle")[gait - 1]
                elif attack_val > 0.25:
                    frame_name = "step_a"
                elif not walking and not wings and abs(e.sway) > .75:
                    # Troca o apoio das patas no auge do balanço.
                    name = "step_a" if e.sway > 0 else "step_b"
                    frame_name = name if shuffles(actor_id, view, name) else "idle"
                elif walking or wings:
                    # Asas seguem o relógio próprio e também a distância voada.
                    beat = idle_key(e, walking, hovering)[2] if wings else 0
                    stride = int(phase % tau * 4 / tau) if walking else 1
                    cycle = ("step_a", "idle", "step_b", "idle")
                    frame_name = cycle[(stride + beat) % 4]
        else:
            frame_name = _pick_frame_name(
                rows, phase, walking, attack_val, hurt_val, e.breath
            )
            if gait and hurt_val <= .35 and f"walk{gait - 1}" in rows:
                frame_name = f"walk{gait - 1}"
        base_img = frames[view][frame_name]
        if cardinal and hurt_val <= .35 and attack_val <= .25 and not gait:
            air, lean, _ = idle_key(e, walking, hovering)
            if hovering:
                base_img = floating(base_img, air * 2 - 3)
            elif not walking:
                base_img = breathing(base_img, air, lean)
        if actor_id == "trainer" and walking and frame_name.startswith("walk"):
            from vale.engine.gait import walk
            base_img = walk(frames[view]["idle"],view,phase)

        f = lean_map.get(view, {"east": 1, "west": -1}.get(view, 0))
        # No artificial walk bob or squash-stretch: the drawn multi-frame strip drives the motion!
        dx = 0
        dy = 0
        if hurt_val > 0.35:
            dx = -int(round(f * hurt_val * 4))
        elif kick > 0.2:
            dx = -int(round(f * kick * 3))
        elif ram > 0.35:
            dx = int(round(f * ram * 3))

        flash = max(0.0, (hurt_val - 0.35) / 0.65)
        img = _apply_crisp_offset(base_img, dx, dy, step, flash=flash)

        raw_sockets = vec_sockets.get(view, [])
        if cardinal and not raw_sockets:
            raw_sockets = [_contact_socket(base_img, meta["anchor"])]
        snapped_dx = round(dx / step) * step
        snapped_dy = round(dy / step) * step
        if snapped_dx == 0 and snapped_dy == 0:
            sockets = list(raw_sockets)
        else:
            offset = V(snapped_dx, snapped_dy)
            sockets = [pt + offset for pt in raw_sockets]
        return img, sockets

    draw.acts = bool(drawn)
    return draw, meta


@lru_cache(48)
def gallery(actor_id, facing, max_width, max_height):
    """Render UI art directly from the idle master, never a tiny map icon."""
    meta = _metadata(actor_id)
    if meta.get("layout") == "cardinal":
        from vale.engine.motion import CARDINAL_VIEWS

        path = sprite_dir(actor_id) / "sheet.png"
        w, h = meta["cell_size"]
        cols, rows = meta["columns"], meta["views"]
        hd = detail.atlas(path, (w * len(cols), h * len(rows)))
        sheet, ratio = hd if hd else (pg.image.load(path), 1)
        x = cols.index("idle") * w * ratio
        y = rows.index(CARDINAL_VIEWS[facing]) * h * ratio
        img = sheet.subsurface((x, y, w * ratio, h * ratio))
    else:
        from vale.engine.motion import Motion
        from vale.actors.actors import RIGS

        img = Motion(RIGS[actor_id], facing, seed=23).pose(0)[0]
    cut = img.subsurface(img.get_bounding_rect(min_alpha=64))
    factor = min(max_width / cut.get_width(), max_height / cut.get_height())
    return pg.transform.smoothscale_by(cut, factor)
