"""Build game data from the two supplied ZIPs and PokeAPI CSV files. No image conversion."""

import csv, json, sys, re
from pathlib import Path
from zipfile import ZipFile
from struct import unpack

ROOT = Path(__file__).resolve().parents[2]
TYPES = "normal fighting flying poison ground rock bug ghost steel fire water grass electric psychic ice dragon dark fairy".split()
SKILL_SOUNDS = {
    "bubble",
    "ember",
    "fire_fang",
    "headbutt",
    "poison_powder",
    "quick_attack",
    "razor_leaf",
    "scratch",
    "tackle",
    "thunder_shock",
    "thunder_wave",
    "thunderbolt",
    "vine_whip",
    "water_gun",
}
SOUNDS = dict(
    fighting="m_stomp",
    flying="m_aqua_tail",
    poison="bubbles",
    ground="m_skull_bash",
    rock="m_stomp",
    bug="m_megahorn",
    ghost="psy",
    water="watergun",
    grass="m_aqua_tail",
    electric="thunder",
    psychic="m_psybeam",
    ice="beam",
    dragon="m_hydro_cannon",
    fire="m_hydro_cannon",
)


def build(pack, archive, tables):
    def rows(name):
        with (Path(tables) / (name + ".csv")).open(encoding="utf-8") as f:
            return list(csv.DictReader(f))

    def png(dest, z, source, size=None):
        data = z.read(source)
        if not data.startswith(b"\x89PNG") or (
            size and unpack(">II", data[16:24]) != size
        ):
            raise ValueError(source)
        out = ROOT / "assets" / dest
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)

    meta = json.loads(pack.read("kanto_skills_map.json"))
    assert [p["dex_id"] for p in meta["pokemon"]] == list(range(1, 152))
    for key, rec in meta["vfx_catalog"].items():
        assert re.fullmatch("[a-z_]+", key)
        for n in (32, 64):
            png(f"kanto/icons/{key}_{n}.png", pack, rec[f"icon_{n}"], (n, n))
        for n in (64, 128) if rec["has_128px"] else (64,):
            png(
                f"kanto/vfx/{key}_{n}.png",
                pack,
                f"{rec['path']}/{n}x{n}_transparente/{key}_sheet_{n}x{n}.png",
                (4 * n, n),
            )
    stats = rows("pokemon_stats")
    species = {int(r["id"]): r for r in rows("pokemon")}
    attacks = {r["identifier"]: r for r in rows("moves")}
    old = json.loads((ROOT / "data/moves.json").read_text())
    data = dict(species={}, moves={})
    for rec in meta["pokemon"]:
        dex = rec["dex_id"]
        row = species[dex]
        sid = row["identifier"]
        assert sid == rec["name"].lower().replace("'", "").replace(". ", "-")
        folder = f"{dex:03}_{sid.replace('-','_')}"
        png(
            f"sprites/{sid}/sheet.png",
            archive,
            f"{folder}/64x64_transparente/{folder}_spritesheet_64x64.png",
            (192, 256),
        )
        size = max(56, min(128, 40 + int(row["height"]) * 4))
        if sid in ("bulbasaur", "geodude"):
            size = 64
        floating = dex in (
            12,
            15,
            22,
            41,
            42,
            49,
            63,
            74,
            81,
            82,
            92,
            93,
            94,
            109,
            110,
            144,
            145,
            146,
            151,
        )
        anchor = round(size * 0.96) + 8 + (7 if floating else 0)
        sheet = dict(
            id=sid,
            layout="cardinal",
            cell_size=[64, 64],
            display_size=size,
            anchor=anchor,
            pixel_step=1,
            hovering=floating,
            views="south north west east".split(),
            columns="idle step_a step_b".split(),
        )
        if sid == "blastoise":
            sheet["muzzles"] = dict(
                south=[[-34, -73], [34, -73]],
                north=[[-33, -78], [33, -78]],
                west=[[-22, -87]],
                east=[[22, -87]],
            )
        if sid == "geodude":
            sheet["offsets"] = dict(
                north=[[0, 0], [0, 3], [1, 3]],
                west=[[-1, 0], [-5, 0], [-3, 0]],
                east=[[1, 0], [4, 0], [2, 0]],
            )
        (ROOT / "assets/sprites" / sid / "meta.json").write_text(
            json.dumps(sheet, indent=2) + "\n"
        )

        base = {
            ("hp", "atk", "def", "sp_atk", "sp_def", "speed")[
                int(s["stat_id"]) - 1
            ]: int(s["base_stat"])
            for s in stats
            if int(s["pokemon_id"]) == dex
        }
        assert len(base) == 6
        learn = []
        assert rec["skill_count"] == len(rec["moves"])
        for i, entry in enumerate(rec["moves"]):
            assert entry["slot"] == f"m{i+1}"
            name = entry["name"]
            fx = entry["vfx_id"]
            assert fx in meta["vfx_catalog"]
            mid = name.lower().replace(" ", "_").replace("-", "_")
            rule = attacks.get(mid.replace("_", "-"), {})
            kind = TYPES[int(rule.get("type_id", 4 if mid == "toxic_aura" else 14)) - 1]
            category = ["status", "physical", "special"][
                int(rule.get("damage_class_id", 1)) - 1
            ]
            status = category == "status"
            contact = category == "physical" and mid not in (
                "rock_throw",
                "rock_slide",
                "earthquake",
                "bonemerang",
                "pin_missile",
                "razor_leaf",
                "explosion",
                "self_destruct",
            )
            power = (
                0 if status else min(46, round(int(rule.get("power") or 65) * 0.32) + 5)
            )
            move = dict(
                old.get(
                    mid,
                    (
                        old.get("bubbles")
                        if mid == "bubble"
                        else dict(
                            element=kind,
                            power=power,
                            category=category,
                            contact=contact,
                            release=0.18,
                            impact=0.49,
                            sustain=0.24,
                            recovery=0.44,
                            sound=SOUNDS.get(kind, "m_tackle"),
                        )
                    ),
                )
            )
            move.update(name=name, vfx=fx, large=entry["has_128px"])
            if mid in SKILL_SOUNDS:
                move["sound"] = f"skill_{mid}"
            data["moves"][mid] = move
            level = [1, 1, 5, 10, 16, 20, 30, 36, 45][i]
            if sid == "bulbasaur" and i == 1:
                level = 4
            if sid == "geodude" and i == 2:
                level = 5
            learn.append(
                dict(
                    move=mid,
                    level=level,
                    reach=255 if move["contact"] else 310,
                    cooldown=round(1.6 + 0.45 * i + (3 if status else 0), 2),
                )
            )
        data["species"][sid] = dict(
            field_size=size,
            anchor=anchor,
            name=rec["name"],
            dex_number=dex,
            types=[t.lower() for t in rec["types"]],
            stage=rec["stage"],
            height=f"{int(row['height'])/10:.1f} m".replace(".", ","),
            weight=f"{int(row['weight'])/10:.1f} kg".replace(".", ","),
            base_stats=base,
            learnset=learn,
        )
    (ROOT / "data/kanto.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as pack, ZipFile(sys.argv[2]) as archive:
        build(pack, archive, sys.argv[3])
