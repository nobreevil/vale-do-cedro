"""Bake the supplied sheets once. Requires ncnn, numpy and Pillow only here.

Use scale2.0x_model.{param,bin} from nihui/waifu2x-ncnn-vulkan,
models/models-upconv_7_anime_style_art_rgb. Pass their directory as argv[1].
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
    net.opt.num_threads = 3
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


def build():
    species = get_catalog().species
    index = {}
    for src in sorted(ASSETS.glob("field/*/*.png")) + sorted(
        ASSETS.glob("sprites/*/sheet.png")
    ):
        ride = src.stem != "sheet"
        sid = src.stem if ride else src.parent.name
        if sid not in species or sid == "stantler":
            continue
        span = species[sid]["field"]["span"]
        scale = 3 if span >= 144 or (ride and src.parent.name == "fly") else 2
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
    build()
