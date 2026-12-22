"""Data-driven multi-frame 2D pixel-art spritesheet player (zero sticker squash/stretch)."""

from functools import lru_cache
import json
from math import tau
import pygame as pg
from pygame import Vector2 as V
from vale.engine.behavior import Expression
from vale.engine import detail
from vale.paths import sprite_dir
from vale.catalog import get_catalog

VIEW_ORDER = ("front", "down", "side", "up", "back")


def _field_outline(image):
    """Cache a one-pixel contact edge beneath the original transparent pixels."""
    mask = pg.mask.from_surface(image, 125)
    edge = mask.to_surface(setcolor=(22, 15, 27, 210), unsetcolor=(0, 0, 0, 0))
    result = pg.Surface(image.get_size(), pg.SRCALPHA)
    for delta in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        result.blit(edge, delta)
    result.blit(image, (0, 0))
    return result


def has_spritesheet(actor_id: str) -> bool:
    d = sprite_dir(actor_id)
    return (d / "meta.json").exists() and (d / "sheet.png").exists()


@lru_cache(None)
def _metadata(actor_id):
    meta = json.loads((sprite_dir(actor_id) / "meta.json").read_text(encoding="utf-8"))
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
    cw, ch = meta["cell_size"]
    frames = {}
    if meta.get("layout") == "cardinal":
        views, columns = meta["views"], meta["columns"]
        if sheet.get_size() != (cw * len(columns), ch * len(views)):
            raise ValueError(f"Folha de sprites inválida para {actor_id}")
        hd = detail.atlas(d / "sheet.png", sheet.get_size())
        if hd:
            sheet, ratio = hd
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
                width, height = round(cw * factor), round(ch * factor)
                w, h = cw * ratio, ch * ratio
                src = sheet.subsurface((x * w, y * h, w, h))
                image = pg.transform.smoothscale(src, (width, height))
                bottom = meta.get("bottoms", [ch] * len(views))[y]
                baseline = meta["anchor"] - (9 if meta.get("hovering") else 0)
                canvas = pg.Surface((width + 24, meta["anchor"] + 12), pg.SRCALPHA)
                canvas.blit(
                    image,
                    (
                        12 + round(dx * factor),
                        baseline - round((bottom - dy) * height / ch),
                    ),
                )
                frames[view][name] = _field_outline(canvas)
        return meta, frames
    rows = meta["rows"]
    for col, view in enumerate(meta.get("views", VIEW_ORDER)):
        frames[view] = {}
        for r_idx, row_name in enumerate(rows):
            rect = pg.Rect(col * cw, r_idx * ch, cw, ch)
            frame = sheet.subsurface(rect)
            frames[view][row_name] = (
                pg.transform.smoothscale_by(frame, meta["factor"])
                if "factor" in meta
                else frame.copy()
            )
    return meta, frames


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
    out = pg.Surface((w, h), pg.SRCALPHA)
    bounds = src.get_bounding_rect()
    if bounds.width and bounds.height:
        # Clamp strictly inside 3px margin so nothing ever clips
        dx = max(3 - bounds.left, min((w - 3) - bounds.right, dx))
        dy = max(3 - bounds.top, min((h - 3) - bounds.bottom, dy))
    out.blit(src, (dx, dy))
    if flash > 0.05:
        amt = min(220, round(220 * flash))
        mask = pg.mask.from_surface(out, 80)
        white = mask.to_surface(setcolor=(255, 248, 240, amt), unsetcolor=(0, 0, 0, 0))
        out.blit(white, (0, 0))
    return out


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
    kinds = {str(k).lower() for k in get_catalog().species.get(actor_id, {}).get("types", ())}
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
    w = image.get_width()
    out = pg.Surface(image.get_size(), pg.SRCALPHA)
    # Pontos onde o tronco estica uma linha, do peito ao quadril.
    cuts = [box.top + round(box.h * k) for k in (.5, .62, .74)[:lift]]
    for y in range(image.get_height()):
        up = sum(y < c for c in cuts)
        k = max(0, min(1, (box.bottom - y) / box.h))
        dx = round(lean * k * k)
        out.blit(image, (dx, y - up), (0, y, w, 1))
        if y in cuts:
            out.blit(image, (dx, y - up - 1), (0, y, w, 1))
    return out


@lru_cache(512)
def floating(image, dy):
    box = image.get_bounding_rect()
    dy = max(2 - box.top, min(image.get_height() - 2 - box.bottom, dy))
    out = pg.Surface(image.get_size(), pg.SRCALPHA)
    out.blit(image, (0, dy))
    return out


def make_spritesheet_draw(actor_id: str):
    """Return a Motion/Rig-compatible draw function backed by true multi-frame sheets."""
    meta = _metadata(actor_id)
    step = meta.get("pixel_step", 2)
    cardinal = meta.get("layout") == "cardinal"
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

        attack_val = max(brace, kick * 0.8, ram, order)
        hurt_val = max(hurt, shock)

        if cardinal:
            frame_name = "idle"
            if hurt_val <= 0.35:
                if attack_val > 0.25:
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
        base_img = frames[view][frame_name]
        if cardinal and hurt_val <= .35 and attack_val <= .25:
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
