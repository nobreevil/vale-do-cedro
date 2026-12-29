"""Interiores e história do leste: Cerulean, Casa do Bill, Vermilion e S.S. Anne.

Cada sala tem título, o que Enter faz no balcão e a conversa. Os marcos da história ficam em
`Growth.cleared`: bill_convite, selo_lua, selo_registro, selo_cais, lanterna e agua_*.
"""
from functools import lru_cache

import pygame as p
from vale.gameplay import economy as eco

ROOMS = {
    "ce_aqua": ("Aquário de Cerulean", "Conversar com a bióloga"),
    "ce_bike": ("Casa das Bicicletas", "Conversar com a mecânica"),
    "ce_water": ("Estação de água", "Conversar com o engenheiro"),
    "ce_house": ("Casa da Marina", "Conversar com a Marina"),
    "ce_flora": ("Floricultura de Cerulean", "Conversar com a florista"),
    "ce_flats": ("Residencial Cascata", "Conversar com o porteiro"),
    "bill": ("Casa do Bill", "Conversar com o Bill"),
    "ve_fans": ("Clube dos Fãs de Pokémon", "Conversar com o presidente"),
    "ve_hotel": ("Hotel de Vermilion", "Pedir informações"),
    "ve_diglett": ("Centro da Caverna de Diglett", "Conversar com a guia"),
    "ve_ferry": ("Terminal de passageiros", "Ver as partidas"),
    "ve_fish": ("Mercado de peixe", "Trocar 1 fruta por 1 isca especial"),
    "ve_sailor": ("Casa do marinheiro", "Conversar com o marinheiro"),
    "ve_ship": ("S.S. Anne", "Conversar com o capitão"),
}
SHARED = {
    "ce_care": "vr_care", "ve_care": "vr_care", "ce_shop": "vr_shop", "ve_shop": "vr_shop",
    # Centro-Sul & Planalto de Kanto (sul.py)
    "cl_care": "vr_care", "cl_shop": "vr_shop", "cl_hotel": "vr_inn", "cl_tea": "ce_flora",
    "sf_care": "vr_care", "sf_shop": "vr_shop", "sf_dojo": "vr_dojo", "sf_silph": "pw_museum", "sf_lab": "ce_water",
    "lv_care": "vr_care", "lv_shop": "vr_shop", "lv_tower": "archive", "lv_house": "herbs",
    "fu_care": "vr_care", "fu_shop": "vr_shop", "fu_ward": "vr_guard", "fu_dojo": "vr_dojo",
    "cn_care": "vr_care", "cn_shop": "vr_shop", "cn_lab": "lab", "cn_mansion": "ve_hotel",
    "in_care": "vr_care", "in_shop": "vr_shop",
}
VALVES = ("agua_1", "agua_2", "agua_3")
SEALS = ("selo_lua", "selo_registro", "selo_cais")
ORDER = (p.K_3, p.K_1, p.K_2)           # lua, água e terra
CABLES = "1 Água   •   2 Terra   •   3 Lua"
CLUB = 20           # nível do Pokémon que impressiona o clube
TANKS = 6           # espécies de água para o prêmio do aquário


def pay(pr, coins=0, items=()):
    if coins:
        eco.add_coins(pr, coins)
    for i, n in items:
        pr.pack[i] += n


def slot(name):
    from vale.gameplay import gear
    return gear.slots()[name]


def tide(pr):
    """Espécies de água já vistas."""
    from vale.catalog import get_catalog
    names = get_catalog().species
    return sum("water" in names[k]["types"] for k in pr.seen if k in names)


def prompt(g):
    if g.room == "bill" and "bill_ajuda" in g.progress.cleared and "bill_convite" not in g.progress.cleared:
        return "Ligar os cabos na ordem     •     " + CABLES
    return ROOMS[g.room][1]


def keys(g, k):
    """Teclas próprias de uma sala, além de Enter."""
    return g.room == "bill" and k in ORDER and "bill_ajuda" in g.progress.cleared and "bill_convite" not in g.progress.cleared


def serve(g, k):
    pr, flags, r = g.progress, g.progress.cleared, g.room

    def once(flag, coins=0, items=()):
        if flag in flags:
            return False
        flags.add(flag)
        pay(pr, coins, items)
        pr.save()
        g.audio("won")
        return True

    def turn(*lines):
        """Conversa com mais de uma fala: cada Enter mostra a próxima."""
        i = lines.index(g.room_note) + 1 if g.room_note in lines else 0
        return lines[i % len(lines)]

    if r == "ce_aqua":
        n = tide(pr)
        if n >= TANKS and once("aquario", 600, ((5, 5),)):
            return f"Você já viu {n} espécies de água!   +5 Great Balls   •   +600 moedas"
        return ("Staryu dorme de dia e pisca à noite. O tanque dele nunca apaga." if "aquario" in flags else
                f"Quero completar os tanques. Você viu {n} de {TANKS} espécies de água.")
    if r == "ce_bike":
        return turn("A bicicleta do mostruário custa um milhão. Ninguém comprou ainda.",
                    "Quando a ciclovia de Celadon abrir, volte aqui para um passeio.")
    if r == "ce_water":
        done = sum(v in flags for v in VALVES)
        if done == len(VALVES):
            if once("agua_paga", 700, ((slot("mystic_water"), 1),)):
                return "A água voltou a correr limpa!   +1 Água Mística   •   +700 moedas"
            return "Os chafarizes da Misty nunca funcionaram tão bem."
        if once("agua_tarefa"):
            pass
        return f"A mina encheu os canos de cascalho. Abra as três válvulas de Cerulean.   {done}/3"
    if r == "ce_house":
        return turn("Da minha janela dá para ver a Ponte Nugget inteira.",
                    "Treinadores fortes param perto da Rota 24. Passe no Centro antes.")
    if r == "ce_flora":
        if "buque" in flags:
            return "A semente gosta de sol. Deixe com um Pokémon de Planta."
        if g.room_note.startswith("Troco"):
            if pr.pack[eco.BERRY_IDX] < 3:
                return "Faltam frutas. Oddish e Bellsprout costumam guardar algumas."
            pr.pack[eco.BERRY_IDX] -= 3
            once("buque", 0, ((slot("miracle_seed"), 1),))
            return "+1 Semente Milagrosa   •   Cuide bem dela!"
        return "Troco três frutas por uma Semente Milagrosa.   Enter para confirmar"
    if r == "ce_flats":
        return turn("O prédio inteiro treina de manhã, no jardim ao sul.",
                    "Meu Abra some toda vez que chega visita. Deve estar na Rota 5.")
    if r == "bill":
        if "bill_convite" in flags:
            return ("O S.S. Anne está no porto de Vermilion. Desça as rotas 5 e 6 e mostre o convite." if "selo_registro" not in flags else
                    "Selos falsos da Silph? Guarde essas pistas. Vou perguntar em Saffron.")
        if "bill_ajuda" not in flags:
            flags.add("bill_ajuda")
            pr.save()
            g.wires = 0
            return "Meu teleporte travou! Ligue primeiro a Lua, depois a Água, por fim a Terra."
        if k == p.K_RETURN:
            return "Primeiro a Lua, depois a Água, por fim a Terra.   " + CABLES
        step = getattr(g, "wires", 0)
        if k != ORDER[step]:
            g.wires = 0
            g.audio("dismiss")
            return "Faísca! Recomece pela Lua.   " + CABLES
        g.wires = step + 1
        if g.wires < 3:
            g.audio("tick")
            return ("A Lua acendeu. Agora a Água.   " if g.wires == 1 else "A Água acendeu. Falta a Terra.   ") + CABLES
        g.wires = 0
        once("bill_convite", 800, ((slot("twisted_spoon"), 1),))
        return "Funcionou! Fique com o meu convite do S.S. Anne.   +1 Colher Torta   •   +800 moedas"
    if r == "ve_fans":
        top = max(i.compute(lines())[0] for i in pr.instances.values())
        if top >= CLUB and once("clube", 900, ((2, 2),)):
            return "Que Pokémon bem cuidado! O clube faz questão.   +2 Éteres   •   +900 moedas"
        return ("Volte sempre! Ainda não contei da minha Rapidash." if "clube" in flags else
                f"Adoro Pokémon bem treinados. Traga um no nível {CLUB} e conto a você um segredo.")
    if r == "ve_hotel":
        return turn("Do terraço dá para ver o S.S. Anne inteiro, iluminado à noite.",
                    "Os marinheiros dizem que caixas estranhas chegaram ao cais.")
    if r == "ve_diglett":
        return turn("A caverna liga Vermilion à Rota 2. É o caminho mais curto para Pewter.",
                    "Diglett some no chão quando se assusta. Espere e ele volta.",
                    "O Dugtrio mora no salão do norte. Leve um Pokémon de Água ou de Planta.")
    if r == "ve_ferry":
        if "bill_convite" in flags:
            return "Convite do Bill? A escada do S.S. Anne fica no fim do píer grande."
        return "Só embarca quem tem convite. O Bill, ao norte de Cerulean, recebeu alguns."
    if r == "ve_fish":
        if not g.room_note or g.room_note.startswith("Isca"):
            return "Trocar 1 fruta por 1 isca especial?    Enter para confirmar"
        if not pr.pack[eco.BERRY_IDX]:
            return "Você precisa de uma fruta para preparar a isca."
        pr.pack[eco.BERRY_IDX] -= 1
        pr.baits["special"] += 1
        pr.save()
        g.audio("won")
        return "Isca especial guardada!   Enter para trocar mais uma"
    if r == "ve_sailor":
        return turn("O Surge serviu no mesmo navio que eu. Nas faixas de cobre dele, nunca fique parado.",
                    "O segundo choque vem nas faixas que estavam apagadas. Volte para onde veio.",
                    "Pokémon de Terra não sentem choque nenhum. Tem Diglett aqui do lado.")
    if "selo_registro" not in flags:
        once("selo_registro", 1000, ((1, 5),))
        return "Este registro traz caixas com o selo da Silph, mas a letra é falsa. Leve a cópia.   +5 Poções   •   +1000 moedas"
    if "lanterna" not in flags:
        once("lanterna")
        return "Leve também a lanterna de bordo. O Túnel de Pedra é escuro como o porão."
    return ("As caixas do registro ficaram no cais, perto dos guindastes." if "selo_cais" not in flags else
            "Já avisei a guarda do porto sobre os selos falsos. Bom trabalho!")


def lines():
    from vale.gameplay.progress import LINES
    return LINES


# ----- pontos de história na rua --------------------------------------------
SPECIAL = dict(
    agua_1=(12.4, 78.8, "Válvula do jardim"),
    agua_2=(41.2, 77.2, "Válvula do lago"),
    agua_3=(43.2, 57.6, "Válvula do rio"),
    selo_cais=(39.6, 125.6, "Examinar a caixa"),
    selo_lua=(77.6, -68.4, "Examinar a caixa"),
    ship=(25.0, 136.2, "Embarcar no S.S. Anne"),
    fossil_omanyte=(81.9, -73.0, "Fóssil Helix"),
    fossil_kabuto=(84.6, -73.0, "Fóssil Dome"),
)
FOSSILS = dict(fossil_omanyte="Omanyte", fossil_kabuto="Kabuto")


def gone(g, key):
    flags = g.progress.cleared
    if key in FOSSILS:
        return any(k in flags for k in FOSSILS)
    if key in VALVES:
        return key in flags or "agua_tarefa" not in flags
    return key in ("selo_cais", "selo_lua") and key in flags or key == "selo_cais" and "selo_registro" not in flags


def interact(g, key):
    pr, flags = g.progress, g.progress.cleared
    if key == "ship":
        if "bill_convite" not in flags:
            g.msg("O S.S. Anne só recebe convidados   •   O Bill, ao norte de Cerulean, tem convites")
            g.audio("dismiss")
            return
        from vale.world.pallet import enter
        enter(g, "ve_ship")
        return
    if gone(g, key):
        return
    if key in FOSSILS:
        asked, until = getattr(g, "dare", (None, -9))
        if asked != key or g.t > until:
            g.dare = key, g.t + 6
            g.msg(f"{SPECIAL[key][2]}   •   {FOSSILS[key]}   •   Só dá para levar um   •   Enter    Escolher este")
            g.audio("lock")
            return
        g.dare = None, -9
        flags.add(key)
        text = f"{SPECIAL[key][2]} guardado   •   O museu de Pewter cuida dele até o laboratório de Cinnabar"
    elif key in VALVES:
        flags.add(key)
        n = sum(v in flags for v in VALVES)
        text = f"Válvula aberta   •   {n}/3" + ("   •   Volte à estação de água" if n == 3 else "")
    else:
        flags.add(key)
        pay(pr, 400)
        n = sum(v in flags for v in SEALS)
        text = f"O selo da Silph nesta caixa é falso   •   Pista {n}/3   •   +400 moedas"
    pr.save()
    g.audio("won")
    g.msg(text)


# ----- arte das peças da história -------------------------------------------
@lru_cache(None)
def thing(kind):
    """Caixa com o selo da Silph, válvula da rua (fechada ou aberta) ou fóssil no pedestal."""
    from math import cos, sin
    from vale.engine.stage import sketch

    def crate(s):
        p.draw.rect(s, (44, 28, 24), (2, 12, 56, 44), border_radius=3)
        p.draw.rect(s, (176, 124, 76), (4, 14, 52, 14))
        p.draw.rect(s, (146, 96, 58), (4, 28, 52, 26))
        for x in (17, 30, 43):
            p.draw.line(s, (104, 66, 42), (x, 28), (x, 53), 2)
        for r in ((4, 28, 6, 26), (50, 28, 6, 26), (4, 48, 52, 6)):
            p.draw.rect(s, (192, 140, 88), r)
        p.draw.line(s, (222, 176, 118), (5, 15), (54, 15), 2)
        p.draw.circle(s, (238, 236, 226), (30, 38), 9)
        p.draw.circle(s, (188, 44, 60), (30, 38), 9, 2)
        p.draw.lines(s, (188, 44, 60), False, [(34, 34), (29, 33), (27, 36), (33, 40), (31, 43), (26, 42)], 2)

    def valve(s):
        done = kind == "aberta"
        p.draw.ellipse(s, (30, 40, 52), (8, 46, 44, 14))
        p.draw.rect(s, (36, 66, 96), (22, 22, 16, 32), border_radius=4)
        p.draw.rect(s, (82, 148, 190), (24, 23, 12, 30), border_radius=3)
        p.draw.rect(s, (150, 206, 232), (25, 24, 3, 28))
        p.draw.rect(s, (36, 66, 96), (17, 46, 26, 8), border_radius=3)
        c, dark = ((72, 176, 106), (26, 84, 52)) if done else ((214, 66, 60), (108, 30, 34))
        p.draw.circle(s, dark, (30, 18), 15)
        p.draw.circle(s, c, (30, 18), 13, 5)
        for i in range(3):
            a = i * 2.094 + (0 if done else .5)
            p.draw.line(s, c, (30, 18), (30 + 11 * cos(a), 18 + 11 * sin(a)), 3)
        p.draw.circle(s, (236, 240, 244), (30, 18), 3)

    def fossil(s):
        p.draw.ellipse(s, (30, 26, 34), (4, 42, 52, 18))
        p.draw.rect(s, (74, 66, 72), (9, 34, 42, 20), border_radius=5)
        p.draw.rect(s, (134, 122, 122), (9, 32, 42, 9), border_radius=4)
        p.draw.ellipse(s, (96, 74, 58), (11, 6, 38, 32))
        p.draw.ellipse(s, (196, 164, 118), (13, 7, 34, 28))
        if kind == "Omanyte":
            pts = [(30 + (1.4 + .82 * a) * cos(a), 21 + (1.2 + .68 * a) * sin(a)) for a in (i * .4 for i in range(1, 38))]
            p.draw.lines(s, (112, 82, 58), False, pts, 3)
        else:
            p.draw.arc(s, (112, 82, 58), (18, 11, 24, 24), .1, 3.04, 3)
            p.draw.line(s, (112, 82, 58), (18, 23), (42, 23), 3)
            for x in (25, 35):
                p.draw.circle(s, (112, 82, 58), (x, 18), 2)
            for x in (22, 30, 38):
                p.draw.line(s, (112, 82, 58), (x, 24), (30 + (x - 30) * .7, 31), 2)
    return sketch((60, 62), dict(caixa=crate, fechada=valve, aberta=valve).get(kind, fossil))


def paint(g, s, cam):
    from pygame import Vector2 as V
    from vale.world.vale import point
    flags = g.progress.cleared
    for key, (x, y, _) in SPECIAL.items():
        if key == "ship" or key in FOSSILS and gone(g, key):
            continue
        kind = FOSSILS.get(key) or ("caixa" if key.startswith("selo") else "aberta" if key in flags else "fechada")
        im = thing(kind)
        rect = im.get_rect(midbottom=point(x, y) - cam + V(0, 6))
        if rect.colliderect(s.get_rect()):
            g.vale_props.append((im, V(rect.topleft), rect.bottom - 8))
