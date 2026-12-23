"""Bake the supplied sheets once. Requires ncnn, numpy and Pillow only here.

Use scale2.0x_model.{param,bin} from nihui/waifu2x-ncnn-vulkan,
models/models-upconv_7_anime_style_art_rgb. Pass their directory as argv[1].
Com --cenario, refaz só pessoas e peças do mapa. Com --chao, só o terreno
(rode depois de vale_land.py).
"""

from pathlib import Path
import sys, hashlib, json
import numpy as np, ncnn
from PIL import Image, ImageFilter, ImageChops

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from vale.catalog import get_catalog

ASSETS = ROOT / "assets"
DEST = ASSETS / "detail"


def network(directory):
    net = ncnn.Net()
    net.opt.num_threads = 2
    for suffix, expected, load in [
        (
            "param",
            "413195ffde05b4d43807792c6c020c916cecdf25dcf002ee83f5e28d5cc246c6",
            net.load_param,
        ),
        (
            "bin",
            "27d880903ff81390a3b4a900b67af3381c465279e34297546c9a58781855f7ef",
            net.load_model,
        ),
    ]:
        path = directory / ("scale2.0x_model." + suffix)
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected or load(str(path)):
            raise ValueError(path)
    return net


def up(a):
    a = np.ascontiguousarray(
        np.pad(a, ((7, 7), (7, 7), (0, 0)), mode="edge").transpose(2, 0, 1),
        dtype=np.float32,
    )
    with net.create_extractor() as ex:
        ex.input("Input1", ncnn.Mat(a))
        rc, b = ex.extract("Eltwise4")
        assert not rc
        return np.array(b).transpose(1, 2, 0).clip(0, 1)


def enhance(im):
    a = np.asarray(im, dtype="f") / 255
    black = a[:, :, :3] * a[:, :, 3:]
    b = up(black)
    w = up(black + 1 - a[:, :, 3:])
    alpha = (1 - (w - b).mean(2, keepdims=True)).clip(0, 1)
    c = b / np.maximum(0.01, alpha)
    return Image.fromarray(
        (np.dstack([c, alpha]).clip(0, 1) * 255 + 0.5).astype("uint8")
    )


def frame(cell, scale):
    # Pad each pose independently. A wing in a neighbouring frame must never
    # be interpreted as part of the current silhouette.
    x, y, r, b = cell.getbbox()
    rect = (x - 3, y - 3, r + 3, b + 3)
    crop = cell.crop(rect)
    out = enhance(crop)
    if scale == 3:
        out = enhance(out).resize(
            tuple(i * scale for i in crop.size), Image.Resampling.LANCZOS
        )
    rgba = np.array(out)
    rgba[rgba[:, :, 3] < 14] = 0
    rgba[rgba[:, :, 3] > 244, 3] = 255
    tile = Image.new("RGBA", (64 * scale, 64 * scale))
    tile.paste(Image.fromarray(rgba), (rect[0] * scale, rect[1] * scale))
    return tile


def preserve_effects(src, im, atlas):
    # Translucent spray and psychic glows must not become opaque fragments.
    if src.parent.name in ("surf", "teleport"):
        scale = atlas.width // im.width
        for y in range(0, im.height, 64):
            for x in range(0, im.width, 64):
                a = im.crop((x, y, x + 64, y + 64)).getchannel("A")
                tile = atlas.crop(
                    (x * scale, y * scale, (x + 64) * scale, (y + 64) * scale)
                )
                lo = a.filter(ImageFilter.MinFilter(3)).resize(
                    tile.size, Image.Resampling.NEAREST
                )
                hi = a.filter(ImageFilter.MaxFilter(3)).resize(
                    tile.size, Image.Resampling.NEAREST
                )
                tile.putalpha(
                    ImageChops.lighter(lo, ImageChops.darker(hi, tile.getchannel("A")))
                )
                atlas.paste(tile, (x * scale, y * scale))


def bake(src, scale):
    im = Image.open(src).convert("RGBA")
    dest = DEST / src.relative_to(ASSETS)
    dest.parent.mkdir(exist_ok=True, parents=True)
    atlas = Image.new("RGBA", tuple(i * scale for i in im.size))
    for y in range(0, im.height, 64):
        for x in range(0, im.width, 64):
            atlas.paste(
                frame(im.crop((x, y, x + 64, y + 64)), scale), (x * scale, y * scale)
            )
    preserve_effects(src, im, atlas)
    atlas.save(dest)


def stately(src, size, scale):
    """Folha de gente ou peça do cenário, em células de `size`. O alfa duro fica limpo."""
    im = Image.open(src).convert("RGBA")
    w, h = size or im.size
    atlas = Image.new("RGBA", tuple(i * scale for i in im.size))
    for y in range(0, im.height, h):
        for x in range(0, im.width, w):
            cell = im.crop((x, y, min(im.width, x + w), min(im.height, y + h)))
            if not cell.getbbox():
                continue
            pad = Image.new("RGBA", (cell.width + 8, cell.height + 8))
            pad.paste(cell, (4, 4))
            out = enhance(pad)
            if scale == 4:
                out = enhance(out)
            rgba = np.array(out)
            rgba[rgba[:, :, 3] < 14] = 0
            rgba[rgba[:, :, 3] > 244, 3] = 255
            if src.name == "sheet.png":     # degraus da borda viram curva
                a = Image.fromarray(rgba[:, :, 3]).filter(ImageFilter.GaussianBlur(1.5))
                rgba[:, :, 3] = ((np.asarray(a, "f") - 88) * 255 / 80).clip(0, 255)
            out = Image.fromarray(rgba).crop((4 * scale, 4 * scale, (4 + cell.width) * scale, (4 + cell.height) * scale))
            atlas.paste(out, (x * scale, y * scale))
    dest = DEST / src.relative_to(ASSETS)
    dest.parent.mkdir(exist_ok=True, parents=True)
    atlas.save(dest, optimize=True)


def terrain(part=0, parts=1, only=()):
    """Chão do Vale em dobro, com a vizinhança em volta para não marcar emendas."""
    folder = ASSETS / "maps/vale/ground"
    tiles = [q for q in sorted(folder.glob("[0-9]*.png")) if not only or q.stem in only]
    pad = 12
    for path in tiles[part::parts]:
        i, j = map(int, path.stem.split("-"))
        n = Image.open(path).width
        wide = Image.new("RGB", (n + 2 * pad,) * 2)
        wide.paste(Image.open(path).convert("RGB").resize(wide.size), (0, 0))
        for u in (-1, 1, 0):
            for v in (-1, 1, 0):
                near = folder / f"{i + u}-{j + v}.png"
                if near.exists():
                    wide.paste(Image.open(near).convert("RGB"), (pad + u * n, pad + v * n))
        out = up(np.asarray(wide, "f") / 255)[2 * pad:-2 * pad, 2 * pad:-2 * pad]
        seal = hashlib.sha256(path.read_bytes()).hexdigest()[:8]
        dest = DEST / path.relative_to(ASSETS).with_name(f"{path.stem}-{seal}.webp")
        for old in dest.parent.glob(path.stem + "-*.webp"):
            old.unlink()
        dest.parent.mkdir(exist_ok=True, parents=True)
        Image.fromarray((out * 255 + .5).astype("uint8")).save(dest, quality=86, method=4)


def scenery():
    """Kaio, Lia, Stantler, moradores e peças do Vale. As fachadas da biblioteca já são grandes."""
    index = json.loads((DEST / "sources.json").read_text())
    jobs = [(ASSETS / "sprites" / n / "sheet.png", tuple(json.loads((ASSETS / "sprites" / n / "meta.json").read_text())["cell_size"]), 2)
            for n in ("trainer", "attendant", "stantler")]
    jobs += [(ASSETS / "maps/vale" / n, (100, 100), 2) for n in ("moradores.png", "especialistas.png")]
    jobs += [(ASSETS / "field" / n / "player.png", (64, 64), 2) for n in ("ride", "fly", "surf")]
    jobs += [(q, None, 4) for q in sorted((ASSETS / "maps/vale").glob("*.png")) if q.stem.isdigit()]
    only = [a[2:] for a in sys.argv if a.startswith("--") and a != "--cenario"]
    for src, size, scale in jobs:
        if only and src.parent.name not in only:
            continue
        if not src.exists():
            continue
        stately(src, size, scale)
        index[src.relative_to(ASSETS).as_posix()] = hashlib.sha256(src.read_bytes()).hexdigest()
        print(src.stem, scale, flush=True)
    (DEST / "sources.json").write_text(json.dumps(index, indent=2, sort_keys=True) + "\n")


def build():
    species = get_catalog().species
    index = json.loads((DEST / "sources.json").read_text()) if (DEST / "sources.json").exists() else {}
    for src in sorted(ASSETS.glob("field/*/*.png")) + sorted(
        ASSETS.glob("sprites/*/sheet.png")
    ):
        ride = src.stem != "sheet"
        sid = src.stem if ride else src.parent.name
        if sid not in species or sid == "stantler":
            continue
        span = species[sid]["field"]["span"]
        scale = 3 if span >= 108 or (ride and src.parent.name == "fly") else 2
        bake(src, scale)
        index[src.relative_to(ASSETS).as_posix()] = hashlib.sha256(
            src.read_bytes()
        ).hexdigest()
        print(len(index), sid, scale, flush=True)
    (DEST / "sources.json").write_text(
        json.dumps(index, indent=2, sort_keys=True) + "\n"
    )


if __name__ == "__main__":
    net = network(Path(sys.argv[1]))
    if "--chao" in sys.argv:        # --chao [parte] [de quantas], ou só os blocos dados: --chao 3-4 4-4
        rest = sys.argv[sys.argv.index("--chao") + 1:]
        if any("-" in q for q in rest):
            terrain(only=rest)
        else:
            terrain(*map(int, rest))
        sys.exit()
    if "--cenario" not in sys.argv:
        build()
        terrain()
    scenery()
