"""Offline campaign model. Uses Growth with no save file, never mutates the game."""

import json, sys
from pathlib import Path
from itertools import pairwise, product

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from vale.gameplay.progress import LINES, STARTERS, START_LEVEL, Growth, xp_for_level
from vale.catalog import get_catalog
from vale.gameplay.contracts import hunt_xp, JOBS

BASE = ROOT / "planejamento"
C = json.loads((BASE / "progressao.json").read_text())
D = json.loads((BASE / "kanto.json").read_text())
P = D["places"]
EDGES = {frozenset((r["start"], r["end"])): r for r in D["routes"]}


def budget(i):
    a, b = C["bands"][i : i + 2]
    target = xp_for_level(b) - xp_for_level(a)
    per = hunt_xp(a)
    wins = (target + per - 1) // per
    return target, wins, per, 0


def independent(starter, style, goal=65):
    """No badges, deliveries or plot flags. Fixed Pallet rewards are a lower bound."""
    g = Growth.begin(None, starter)
    j = g.journal
    while g.level < goal:
        if style == "hunt":
            amount = hunt_xp(6)
        elif style == "patrol":
            j.select("patrol")
            for _ in JOBS["patrol"].stops:
                j.record("")
            amount = j.select("patrol")
        elif style == "mixed":
            j.select("forest")
            j.record("stantler", 3)
            amount = 3 * hunt_xp(6) + j.select("forest")
        else:
            raise ValueError(style)
        j.xp += amount
        g.gain(amount)
    assert not g.delivered and not g.crystal_loot
    return g


def walk(start, path):
    points = C["paths"][path]
    assert start == points[0], (start, path)
    for a, b in pairwise(points):
        assert frozenset((a, b)) in EDGES, (a, b)
    return points[-1]


def simulate(starter, south_first, west, boat):
    g = Growth.begin(None, starter)
    pos = "pallet"
    flags = set()
    badges = set()
    log = []

    def travel(path):
        nonlocal pos
        pos = walk(pos, path)

    def grant(name):
        if name in flags:
            return
        flags.add(name)

    def advance(place):
        i = len(badges)
        assert pos == place and place not in badges
        need = C["suggested_order"][i] if i < 8 else "indigo"
        assert place in (need if isinstance(need, list) else [need])
        # Sample gym tour. Wins carry over, plot events give no mandatory XP.
        _, _, per, _ = budget(i)
        while g.level < C["bands"][i + 1]:
            g.gain(per)
        assert g.level == C["bands"][i + 1]
        if i < 8:
            badges.add(place)
        if place == "fuchsia":
            grant("carta")
        if place == "saffron":
            grant("lente")
        log.append((place, g.level, g.form))

    travel("pewter")
    advance(pos)
    travel("cerulean")
    advance(pos)
    travel("bill")
    grant("convite")
    assert "convite" in flags
    travel("vermilion")
    advance(pos)
    grant("lanterna")
    assert "lanterna" in flags
    travel("celadon")
    advance(pos)
    grant("scope")
    travel("flute")
    assert "scope" in flags
    grant("flauta")
    if south_first:
        assert "flauta" in flags
        travel("west" if west else "east")
        advance(pos)
        travel("south_first")
        advance(pos)
        travel("return_south")
    else:
        travel("silph")
        advance(pos)
        assert "flauta" in flags
        if west:
            travel("north_first")
        else:
            pos = walk(pos, "back_east")
            travel("east")
        advance(pos)
    assert {"saffron", "fuchsia"} <= badges
    assert {"carta", "lente"} <= flags
    if boat:
        assert pos == "fuchsia" and "carta" in flags
    else:
        # A qualified captured partner, independent of the choice of starter.
        surf = json.loads((ROOT / "data/field_actions.json").read_text())["Surf"]
        # Temporary test fixture, not a planned encounter or reward.
        uid, _ = g.add_captured("lapras", g.level)
        assert uid in g.party_uids
        lv, _, _, form, *_ = g.instances[uid].compute(LINES)
        assert form in surf["species"].split() and surf["level"] <= lv
    travel("cinnabar")
    advance(pos)
    travel("viridian")
    advance(pos)
    assert badges == set(C["gyms"])
    travel("league")
    advance(pos)
    return log


def check():
    assert START_LEVEL == C["start_level"] == C["bands"][0]
    assert set(C["routes"]) == {str(r["number"]) for r in D["routes"] if r["number"]}
    for name, path in C["paths"].items():
        walk(path[0], name)
    assert len({x["badge"] for x in C["gyms"].values()}) == 8
    ids = (
        {s for v in C["gyms"].values() for s in v["team"]}
        | set(C["rival"].values())
        | {r[2] for r in C["league"] if r[2]}
    )
    assert ids <= set(get_catalog().species)
    assert set(C["rival"]) == set(STARTERS)
    cases = list(product(STARTERS, [True, False], [True, False], [True, False]))
    for args in cases:
        log = simulate(*args)
        assert log[4][0] == ("fuchsia" if args[1] else "saffron")
        assert log[-1][0:2] == ("indigo", 65)
    print(len(cases), "cenários de progressão conferidos")


def tables():
    out = [
        "# Caderno de progressão • Etapa 1.2",
        "",
        "Itinerário opcional. Os níveis se referem ao Pokémon de referência da equipe. A quinta e a sexta posições são intercambiáveis.",
        "",
        "## Referência para hunts sem XP da história",
        "",
        "| Destino | Níveis | XP necessária | Vitórias estimadas | XP por vitória | XP obrigatória da história |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for i, name in enumerate(
        [
            "Brock",
            "Misty",
            "Lt. Surge",
            "Erika",
            "Koga ou Sabrina",
            "Líder restante",
            "Blaine",
            "Giovanni",
            "Liga",
        ]
    ):
        target, n, per, q = budget(i)
        out.append(
            f"| {name} | {C['bands'][i]}–{C['bands'][i+1]} | {target} | {n} | {per} | {q} |"
        )
    out += [
        "",
        "Cada linha parte da faixa anterior com 0 XP excedente e usa um alvo do nível inicial dela. São estimativas independentes de encontros futuros. Contratos, capturas e XP acumulada reduzem o número. Os ginásios são referências de dificuldade.",
        "",
        "## Ginásios",
        "",
    ]
    for i, (k, g) in enumerate(C["gyms"].items()):
        n = C["bands"][i + 1]
        text = "39 ou 44" if i in (4, 5) else str(n)
        out += [
            f"### {P[k]['name']} • {g['leader']} • Nv. {text}",
            "",
            g["quest"],
            "",
            f"Insígnia {g['badge']} · Tipo {g['type']} · "
            + " / ".join(s.title().replace("Mr-Mime", "Mr. Mime") for s in g["team"]),
            "",
            g["tactic"],
            "",
            g["reward"] + " " + g["return"],
            "",
        ]
    out += [
        "## Rotas",
        "",
        "| Rota | Nível sugerido | Motivo da viagem |",
        "|---|---|---|",
    ]
    for k, (a, b, line) in C["routes"].items():
        out.append(f"| {k} | {a}–{b} | {line} |")
    out += [
        "",
        "## Planalto Índigo",
        "",
        "| Desafio | Especialidade | Nível | Leitura da luta |",
        "|---|---|---|---|",
    ]
    for name, kind, sid, lv, tactic in C["league"]:
        out.append(
            f'| {name} | {kind} · {sid.title() if sid else "variável"} | {lv} | {tactic} |'
        )
    out += ["", "## Depois do título", ""]
    for name, a, b, task in C["post"]:
        out.append(f"- **{name} · Nv. {a}–{b}.** {task}")
    (BASE / "desafios.md").write_text("\n".join(out) + "\n")


if __name__ == "__main__":
    check()
    tables()
