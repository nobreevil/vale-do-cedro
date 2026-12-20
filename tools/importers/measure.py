"""Measure every pose once, keeping the art-directed target span for each species."""

from pathlib import Path
import json
import pygame as pg

ROOT = Path(__file__).resolve().parents[2]
TABLE = ROOT / "data/field_sizes.json"


def measure(sid, span):
    folder = ROOT / "assets/sprites" / sid
    meta = json.loads((folder / "meta.json").read_text())
    image = pg.image.load(folder / "sheet.png")
    w, h = meta["cell_size"]
    cardinal = meta.get("layout") == "cardinal"
    rects = []
    bottoms = []
    for i, view in enumerate(meta["views"]):
        row = []
        for j in range(len(meta["columns"] if cardinal else meta["rows"])):
            x, y = (j, i) if cardinal else (i, j)
            r = image.subsurface((x * w, y * h, w, h)).get_bounding_rect()
            if not r:
                raise ValueError((sid, view, j))
            if cardinal and view in meta.get("offsets", {}):
                r.move_ip(*meta["offsets"][view][j])
            row.append(r)
        rects.extend(row)
        bottoms.append(max(r.bottom for r in row) if cardinal else meta["anchor"])
    width = max(r.width for r in rects)
    height = max(r.height for r in rects)
    anchor = (
        round(height * span / max(width, height))
        + 12
        + (9 if meta.get("hovering") else 0)
        if cardinal
        else round(meta["anchor"] * span / max(width, height))
    )
    return dict(span=span, width=width, height=height, bottoms=bottoms, anchor=anchor)


def main():
    table = json.loads(TABLE.read_text())
    for sid, entry in table.items():
        table[sid] = measure(sid, entry["span"] if isinstance(entry, dict) else entry)
    TABLE.write_text(
        "{\n"
        + ",\n".join(f'  "{sid}": {json.dumps(entry)}' for sid, entry in table.items())
        + "\n}\n"
    )


if __name__ == "__main__":
    main()
