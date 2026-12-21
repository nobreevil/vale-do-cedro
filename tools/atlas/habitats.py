"""Generate the habitat ledger from the live encounters and planned Kanto routes."""

from progressao import BASE, D, get_catalog, STARTERS
from vale.gameplay.evolution import LEVEL_EVOS, STONE_EVOS
from vale.gameplay.fishing import RIVER
from vale.gameplay.tactics import type_multiplier

# Ordered by route number. Last column is an uncommon encounter.
ROUTES = """3–6|Campina|pidgey rattata|spearow
5–10|Orla da floresta|caterpie weedle|pidgeotto
10–14|Encosta seca|spearow ekans|jigglypuff
12–16|Cascalho|sandshrew rattata|mankey
14–19|Prados|meowth oddish|abra
16–21|Riacho|psyduck poliwag|bellsprout
19–24|Sebes|vulpix meowth|growlithe
19–25|Colinas|ekans growlithe|abra
18–23|Escarpa|geodude spearow|machop
20–26|Margem da usina|voltorb magnemite|electabuzz
18–23|Pastos|drowzee ekans|farfetchd
26–34|Cais|krabby goldeen|slowpoke
29–35|Brejo|venonat oddish|gloom
30–36|Matagal|bellsprout venonat|ditto
32–38|Bosque|pidgeotto gloom|venomoth
26–32|Pasto alto|doduo rattata|raticate
31–37|Declive|doduo fearow|ponyta
33–39|Colina costeira|spearow doduo|dodrio
38–44|Mar aberto|tentacool horsea|tentacruel
40–47|Grutas de maré|seel shellder|dewgong
40–48|Recife ao largo|staryu horsea|seadra
5–10|Campo oeste|mankey spearow|nidoran-f nidoran-m
46–55|Passo rochoso|graveler primeape|onix
13–18|Juncos|bellsprout oddish|abra
14–19|Enseada|pidgey caterpie|venonat"""
SPECIAL = {
    "Vegetação costeira da Rota 21": "tangela",
    "Floresta de Viridian": "kakuna metapod butterfree beedrill",
    "Monte Lua": "paras clefairy geodude zubat",
    "Caverna de Diglett": "diglett dugtrio",
    "Túnel de Pedra": "onix machop geodude",
    "Torre de Lavender": "gastly haunter cubone",
    "Zona Safari": "lickitung rhyhorn scyther pinsir chansey kangaskhan exeggcute tauros dratini",
    "Usina de Kanto": "magnemite voltorb electabuzz",
    "Mansão de Cinnabar": "koffing grimer magmar",
    "Ilhas Seafoam": "jynx seel shellder",
    "Encontros raros após o litoral distante": "lapras gyarados",
    "Encontros de estrada nas rotas 12 e 16": "snorlax",
    "Trocas e ofícios de Celadon": "mr-mime eevee porygon",
    "Dojo de Saffron": "hitmonlee hitmonchan",
    "Fósseis de Cinnabar": "omanyte kabuto aerodactyl",
    "Encontros únicos em Seafoam, Usina, Victory Road e Caverna de Cerulean": "articuno zapdos moltres mewtwo",
    "Evento especial": "mew",
}


def build():
    c = get_catalog()
    seen = set()

    def names(ids):
        group = ids.split()
        assert all(i in c.species for i in group)
        seen.update(group)
        return ", ".join(n.capitalize() for n in group)

    lines = [
        "# Etapa 1.3 · Habitats de Kanto",
        "",
        "## Áreas jogáveis",
        "",
        "| Área | Pokémon | Nível | Retorno |",
        "|---|---|---|---|",
    ]
    for m in c.maps.values():
        for sp in m.get("extra_spawns", []) + (
            [m["primary"]] if "primary" in m else []
        ):
            a, b = sp["level_range"]
            lines.append(
                f"| {sp.get('area',sp.get('contract',sp['habitat'].capitalize()))} | {names(sp['species'])} | {a}–{b} | {sp.get('respawn',18)} s |"
            )
    for key, pool in RIVER.items():
        lines.extend(
            [
                "",
                f"**{key}** · {names(' '.join(sorted(pool)))}. A isca e o nível de pesca determinam quais podem ser fisgados.",
            ]
        )
    lines += [
        "",
        "## Alternativas antes de Brock",
        "",
        "Oddish na margem leste e Poliwag na pesca com isca simples estão disponíveis aos quatro iniciais. Aproveite a fraqueza de Geodude e Onix a Planta e Água. O acesso independe de Lia, insígnias e montarias.",
        "",
    ]
    for partner in ("oddish", "poliwag"):
        skill = c.species[partner]["learnset"][0]
        move = c.moves[skill["move"]]
        assert skill["level"] == 1 and all(
            type_multiplier(move["element"], c.species[t]["types"]) > 1
            for t in ("geodude", "onix")
        )
        lines.append(f"- {partner.capitalize()} aprende {move['name']} no nível 1.")
    lines += [
        "",
        "## Distribuição proposta para as próximas áreas",
        "",
        "Cada rota admite caça livre. Os níveis indicam o perigo local. A Rota 21 concentra os encontros longe do cais de Pallet. Há alternativas terrestres de treino às travessias marítimas.",
        "",
        "| Rota | Níveis | Habitat | Frequentes | Menos comuns |",
        "|---|---|---|---|---|",
    ]
    rows = ROUTES.splitlines()
    assert {r["number"] for r in D["routes"] if r["number"]} == set(
        range(1, len(rows) + 1)
    )
    for i, row in enumerate(rows, 1):
        lv, kind, a, b = row.split("|")
        lines.append(f"| {i} | {lv} | {kind} | {names(a)} | {names(b)} |")
    lines += ["", "## Outras fontes planejadas", ""]
    for site, group in SPECIAL.items():
        lines.append(f"- **{site}** · {names(group)}")
    assert not seen.intersection(STARTERS)
    lines += [
        "",
        "**Escolha inicial** · "
        + names(" ".join(sorted(STARTERS)))
        + ". Nenhum inicial aparece nas tabelas comuns.",
        "",
        "## Formas restantes por evolução",
        "",
    ]
    while True:
        previous = seen.copy()
        for src in sorted(previous):
            targets = set(STONE_EVOS.get(src, {}).values())
            if src in LEVEL_EVOS:
                targets.add(LEVEL_EVOS[src]["to"])
            targets -= seen
            if targets:
                lines.append(
                    f"- {src.capitalize()} → " + names(" ".join(sorted(targets)))
                )
        if previous == seen:
            break
    missing = set(c.species) - seen - {"stantler"}
    assert not missing, missing
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    (BASE / "habitats.md").write_text(build(), encoding="utf8")
