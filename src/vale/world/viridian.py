"""Rota 1 and Viridian. Street axes and thresholds are shared with the sector baker."""

import pygame as p
from vale.gameplay import economy as eco

NORTH = 4123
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
    "vr_forge": (-2430, -3360, "Forja de Viridian", 2, 2, 354),
    "vr_guard": (-1770, -3360, "Casa dos guardas", 0, 0, 416),
    "vr_dojo": (-970, -3360, "Dojo da Folha", 5, 5, 394),
    "vr_bees": (-310, -3360, "Apiário", 7, 6, 340),
    "vr_inn": (-2430, -2650, "Estalagem", 8, 7, 352),
    "vr_care": (-1770, -2650, "Enfermaria", 3, 4, 342),
    "vr_shop": (-970, -2650, "Mercado de Viridian", 4, 3, 368),
    "vr_garden": (-310, -2650, "Viveiro", 1, 1, 365),
}
AISLES = (CENTER, -2690, -46)
ROADS = [((-2690, y), (-46, y)) for y in ROWS] + [
    ((x, ROWS[0]), (x, ROWS[1])) for x in AISLES
]
SEGMENTS = [(p.Vector2(a), p.Vector2(b) - a) for a, b in zip(ROUTE, ROUTE[1:])]


def allowed(x, y):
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


def prompt(g):
    if g.room == "vr_bees" and "vr_seed" in g.progress.cleared:
        return "Entregar as mudas"
    return {
        "vr_forge": "Reforjar 2 Pokébolas + 65 moedas em 1 Great Ball",
        "vr_bees": "Trocar 1 fruta por 1 isca especial",
        "vr_care": "Curar toda a equipe",
        "vr_shop": "Comprar ou vender",
        "vr_dojo": "Desafio de tipos",
        "vr_inn": "Pedir informações",
        "vr_guard": "Patrulha do apiário",
        "vr_garden": "Consultar a horticultora",
    }[g.room]


def serve(g, k):
    pr = g.progress
    flags = pr.cleared
    r = g.room
    if r == "vr_dojo":
        if "vr_exam" in flags:
            return "Treino concluído. Água e Planta são fortes contra Pedra."
        if k == p.K_RETURN:
            return "Contra Pedra, qual tipo tem vantagem?    1  Fogo     2  Água     3  Normal"
        if k != p.K_2:
            return "Tente outra vez. Pense no que desgasta uma rocha."
        flags.add("vr_exam")
        pr.pack[eco.ETHER_IDX] += 1
        note = "Isso! Água é supereficaz contra Pedra.   +1 Éter"
    elif r == "vr_guard":
        if "vr_paid" in flags:
            return "As mudas pegaram. Obrigado por cuidar do apiário!"
        if "vr_planted" in flags:
            flags.add("vr_paid")
            pr.pack[eco.COIN_IDX] += 180
            note = "As abelhas voltaram!   +180 moedas pela patrulha"
        else:
            flags.add("vr_task")
            note = (
                "Leve as mudas ao apiário, no nordeste."
                if "vr_seed" in flags
                else "Faltam flores no apiário. Busque mudas no viveiro, a sudeste."
            )
    elif r == "vr_garden":
        if "vr_task" not in flags:
            return "Os guardas precisam de ajuda. Procure a casa com duas torres."
        if "vr_planted" in flags:
            return "O jardim do apiário já está florido."
        flags.add("vr_seed")
        note = "Mudas de hortênsia guardadas. Leve ao apiário pela rua a leste."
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
            return "Traga duas Pokébolas e 65 moedas para a forja."
        pr.pack[0] -= 2
        pr.pack[eco.COIN_IDX] -= 65
        pr.pack[eco.GREATBALL_IDX] += 1
        note = "+1 Great Ball   •   Enter para reforjar mais duas por 65 moedas"
    elif r == "vr_care":
        from vale.gameplay import party

        g.life = pr.max_hp
        for key in party.roster(g):
            if key != pr.key:
                profile, _, ready = party.stats(g, key)
                g.reserve[key] = (profile.max_hp, ready)
        g.audio("clinic_ok")
        return "Sua equipe está recuperada. Boa viagem!"
    elif r == "vr_shop":
        g.open_shop()
        return ""
    else:
        return "A forja fica ao norte. Para Pallet, saia pela paliçada ao sul."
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
