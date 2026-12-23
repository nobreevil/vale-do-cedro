"""Rota 1 and Viridian. Street axes and thresholds are shared with the sector baker."""

import pygame as p
from vale.gameplay import economy as eco

from vale.world import woodlands, pewter

NORTH = woodlands.TOP
CENTER = -1370
ROUTE = [
    (-770, -705),
    (-770, -1020),
    (-875, -1200),
    (-1160, -1340),
    (-1220, -1510),
    (-1160, -1720),
    (-1370, -1970),
    (-1370, -2550),
]
ROWS = (-3260, -2550)
# threshold x, y, sign, facade tile, interior tile, width
DOORS = {
    "vr_forge": (-2430, -3360, "Oficina de Pokébolas", 2, 2, 354),
    "vr_guard": (-1770, -3360, "Posto da patrulha", 0, 0, 416),
    "vr_dojo": (-970, -3360, "Dojo da Folha", 5, 5, 394),
    "vr_bees": (-310, -3360, "Casa do Mel", 7, 6, 340),
    "vr_inn": (-2430, -2650, "Hotel de Viridian", 8, 7, 352),
    "vr_care": (-1770, -2650, "Centro Pokémon de Viridian", 3, 4, 342),
    "vr_shop": (-970, -2650, "Poké Mart de Viridian", 4, 3, 368),
    "vr_garden": (-310, -2650, "Viveiro", 1, 1, 365),
}
AISLES = (CENTER, -2690, -46)
ROADS = [((-2690, y), (-46, y)) for y in ROWS] + [
    ((x, ROWS[0]), (x, ROWS[1])) for x in AISLES
]
SEGMENTS = [(p.Vector2(a), p.Vector2(b) - a) for a, b in zip(ROUTE, ROUTE[1:])]


def allowed(x, y):
    if woodlands.allowed(x, y):
        return True
    if x >= 0 or y > -715 or y < -3360:
        return False
    if any(abs(x - u) < 59 and v <= y <= v + 100 for u, v, *_ in DOORS.values()):
        return True
    if any(abs(y - v) < 74 and -2740 < x < 6 for v in ROWS):
        return True
    if ROWS[0] <= y <= ROWS[1] and any(abs(x - u) < 68 for u in AISLES):
        return True
    q = p.Vector2(x, y)
    for a, d in SEGMENTS:
        t = max(0, min(1, (q - a).dot(d) / d.length_squared()))
        if (a + t * d).distance_squared_to(q) < 56**2:
            return True
    return False


def errand(flags):
    """A patrulha pediu mudas e elas ainda não saíram daqui."""
    return "vr_task" in flags and not {"vr_seed", "vr_planted"} & flags


def prompt(g):
    from vale.world import east_rooms
    if g.room in east_rooms.ROOMS:
        return east_rooms.prompt(g)
    if g.room == "vr_bees" and "vr_seed" in g.progress.cleared:
        return "Entregar as mudas"
    return {
        "pw_museum": "Ouvir a curadora",
        "pw_mason": "Conversar com o minerador",
        "vr_forge": "Montar 1 Great Ball com 2 Pokébolas + 65 moedas",
        "vr_bees": "Trocar 1 fruta por 1 isca especial",
        "vr_care": "Curar equipe     •     P   PC e depósito",
        "vr_shop": "Comprar ou vender",
        "vr_dojo": "Conversar com o mestre",
        "vr_inn": "Pedir informações",
        "vr_guard": "Conversar com a guarda",
        "vr_garden": "Pegar as mudas" if errand(g.progress.cleared) else "Deixar um par na creche",
    }[pewter.ROOMS.get(g.room, g.room)]


OFFER = "A patrulha cuida das colmeias e das trilhas.   T   Ajudar a Casa do Mel"


def serve(g, k):
    from vale.world import east_rooms
    if g.room in east_rooms.ROOMS:
        return east_rooms.serve(g, k)
    pr = g.progress
    flags = pr.cleared
    r = pewter.ROOMS.get(g.room, g.room)
    if r == "pw_museum":
        found = next((n for k, n in east_rooms.FOSSILS.items() if k in flags), None)
        if found and "fossil_museu" not in flags:
            flags.add("fossil_museu")
            pr.pack[eco.COIN_IDX] += 500
            pr.save()
            g.audio("won")
            return f"Um fóssil de {found} inteiro! Fica guardado até Cinnabar poder acordá-lo.   +500 moedas"
        if found:
            return f"O seu fóssil de {found} está na reserva, longe da luz."
        return "Vê a espiral na rocha? É um fóssil de Helix. Aqui já foi fundo de mar."
    if r == "pw_mason":
        return "Antes de cortar uma pedra, bato nela. Se ela revidar, é um Geodude!"
    if r == "vr_dojo":
        return "Meu primeiro parceiro foi um Mankey. Foi ele que me ensinou a cair."
    elif r == "vr_guard":
        if "vr_paid" in flags:
            return "As mudas pegaram. Obrigado por cuidar da Casa do Mel!"
        if "vr_task" not in flags and k != p.K_t:
            return OFFER
        if "vr_planted" in flags:
            flags.add("vr_paid")
            pr.pack[eco.COIN_IDX] += 180
            note = "As abelhas voltaram!   +180 moedas pela patrulha"
        else:
            flags.add("vr_task")
            note = (
                "Leve as mudas à Casa do Mel, no nordeste."
                if "vr_seed" in flags
                else "Faltam flores na Casa do Mel. Busque mudas no viveiro, a sudeste."
            )
    elif r == "vr_garden":
        if not errand(flags):
            from vale.ui import nursery

            nursery.show(g)
            return ""
        flags.add("vr_seed")
        note = "Mudas de hortênsia guardadas. Leve à Casa do Mel pela rua a leste."
    elif r == "vr_bees":
        if "vr_seed" in flags and "vr_planted" not in flags:
            flags.remove("vr_seed")
            flags.add("vr_planted")
            note = "Hortênsias plantadas! Avise os guardas na rua de cima."
        elif not g.room_note or g.room_note.startswith("Hortênsias"):
            return "Trocar 1 fruta por 1 isca especial?    Enter para confirmar"
        elif not pr.pack[eco.BERRY_IDX]:
            return "Você precisa de uma fruta para preparar a isca."
        else:
            pr.pack[eco.BERRY_IDX] -= 1
            pr.baits["special"] += 1
            note = "+1 isca especial   •   Enter para trocar mais uma fruta"
    elif r == "vr_forge":
        if pr.pack[0] < 2 or eco.coins(pr) < 65:
            return "Traga duas Pokébolas e 65 moedas para a oficina."
        pr.pack[0] -= 2
        pr.pack[eco.COIN_IDX] -= 65
        pr.pack[eco.GREATBALL_IDX] += 1
        note = "+1 Great Ball   •   Enter para montar outra com mais duas e 65 moedas"
    elif r == "vr_care":
        from vale.gameplay import party

        g.life = pr.max_hp
        for key in party.roster(g):
            if key != pr.key:
                profile, _, ready = party.stats(g, key)
                g.reserve[key] = (profile.max_hp, ready)
        g.audio("clinic_ok")
        g.healed_at, g.healed = g.clock, len(party.roster(g))
        if g.room == "r3_care" and "r3_camp" not in flags:
            flags.add("r3_camp")
            pr.save()
        from vale.world import vale
        if vale.here(g.pos) and vale.nearest(g.pos)[0]=='Pallet' and pr.crystal_loot and not pr.delivered:
            pr.delivered=True
            pr.pack[2]+=1
            pr.save()
            return "Lia   •   Obrigada pelo estojo! Receba um Éter."
        return "Sua equipe está recuperada!    P   PC e depósito"
    elif r == "vr_shop":
        g.open_shop()
        return ""
    else:
        return "À noite, dá pra ouvir o bater das asas dos Zubat lá do terraço."
    pr.save()
    g.audio("won")
    return note


def garden(screen, cam, progress):
    if "vr_planted" not in progress.cleared:
        return
    from vale.world.library import sprite

    x, y = p.Vector2(DOORS["vr_bees"][:2]) - cam
    if not -300 < x < screen.width + 300 or not -100 < y < screen.height + 200:
        return
    for dx, scale in [(-140, 38), (-103, 45), (-65, 32)]:
        flowers = sprite("hydrangea", scale)
        screen.blit(flowers, flowers.get_rect(midbottom=(x + dx, y + 5)))
