"""Pallet's west ward. Coordinates here are global, except for room interiors."""

from functools import lru_cache
from math import sin
from vale.world import contact, vale, shore, viridian, cities, pewter, east_rooms, indoors
import pygame as pg
from pygame import Vector2 as V
from vale.paths import map_path
from vale.ui import design as ui, nursery, tale
from vale.gameplay import stories

SITES = {
    "lab": ((-1155, -396), "Laboratório do Professor Carvalho"),
    "home": ((-1256, 129), "Casa de Kaio"),
    "herbs": ((-430, -402), "Farmácia de Pallet"),
    "market": (cities.PALLET.market, "Poké Mart de Pallet • Comprar e vender"),
    "well": ((-1016, 90), "Examinar o chafariz"),
    "hive": ((-1390, 337), "Examinar as colmeias"),
    "wreck": ((-355, 470), "Inspecionar o barco"),
    "pier": ((-770, 677), "Cais de Pallet"),
    "north": ((-770, -686), "Caminho de Viridian"),
    "east": ((-186, -360), "Placa da praça"),
}


SITES.update({key: ((x, y), title) for key, (x, y, title, _) in shore.PLACES.items()})
SITES.update(
    {key: ((x, y), title) for key, (x, y, title, *_) in viridian.DOORS.items()}
)
SITES.update({k: ((x, y), title) for k, (x, y, title, *_) in pewter.DOORS.items()})
TOWN_ROOMS = set(viridian.DOORS) | set(pewter.DOORS) | {"r3_care"}
TOWN_ROOMS |= set(east_rooms.ROOMS) | set(east_rooms.SHARED)
pewter.ROOMS.update(east_rooms.SHARED)
SITES["harbor"] = ((-3020, 744), "Píer dos pescadores")


def allowed(q):
    x, y = q
    if y < -727:
        return viridian.allowed(x, y)
    if shore.passable(x, y):
        return not any(abs(x - u) < 13 and abs(y - v) < 8 for u, v in shore.LIGHTS)
    if -1480 < x < -620 and 346 < y <= 401:
        return True
    if -1480 <= x <= 207 and -410 <= y <= -266:
        return True
    if -835 <= x <= -707 and -727 <= y <= 427:
        return True
    if -818 < x < -722 and 416 <= y <= 694:
        return True
    if -1442 <= x <= -213 and 114 <= y <= 259:
        return True
    if -1390 <= x <= -276 and -272 < y < 114:
        if -1450 < x < -1090 and y > -124:
            return False
        if -597 < x < -214 and y > -107:
            return False
        if (x + 1016) ** 2 + (y - 39) ** 2 < 52**2:
            return False
        return True
    if -1442 <= x <= -920 and 259 < y <= 385:
        return not (-1340 < x < -1210 and 303 < y < 355)
    if -646 <= x <= -276 and 259 < y <= 456:
        return not (y < 376 and (x < -550 or x > -385))
    return False


def start(g):
    g.pos = V(-1155, -359)
    g.pet = g.pos + V(83, 9)
    g._cam_pos = g._cam_target()
    g.world_state = g.observers.snapshot(g)
    g.msg("Praça e Centro a leste   •   Casa e cais ao sul")


@lru_cache(12)
def interior(room):
    return pg.image.load(map_path("pallet/" + room + ".png")).convert()


def pallet_room(room):
    """Casa de Kaio e laboratório do Vale. As salas de mesmo nome sem o prefixo são do mapa antigo."""
    return interior("vale_" + room)


def near(g):
    if vale.here(g.pos):return vale.near(g)
    if g.pos.x > 1310 or g.active or g.field.busy:
        return
    for key, (point, label) in SITES.items():
        if g.pos.distance_to(point) < 92:
            return key


def interact(g):
    key = near(g)
    if not key:
        return False
    if vale.here(g.pos):
        if vale.interact(g,key):return True
        key={"care":"vr_care","shop":"vr_shop"}.get(key,key)
    if key == "harbor":
        g.msg("O rio do Salto é um bom ponto de pesca. Use K na margem.")
    elif key in TOWN_ROOMS or key in shore.PLACES or key in ("home", "lab", "herbs"):
        enter(g, key)
    elif key == "market":
        g.open_shop()
    elif key in ("hive", "wreck"):
        flag = "pallet_" + key
        if flag in g.progress.cleared:
            g.msg("Você já recolheu o achado deste lugar.")
        else:
            g.progress.cleared.add(flag)
            if key == "hive":
                g.progress.pack[3] += 2
                g.msg("Duas frutas escondidas entre as colmeias!")
            else:
                g.progress.baits["special"] += 3
                g.msg("Na caixa do pescador   •   +3 iscas especiais")
            g.progress.save()
            g.audio("won")
    else:
        g.msg(
            {
                "north": "Rota 1 • Viridian ao norte. Atravesse a paliçada.",
                "pier": "Rota 21 • Cinnabar ao sul. Travessia indisponível.",
                "east": "Leste • Centro Pokémon e ponte para as hunts",
                "well": "Uma abelha bebeu na borda do chafariz e voou para oeste.",
            }[key]
        )
    return True


def enter(g, key):
    g.room = key
    if room_is(g, "vr_shop") or key == "pw_shop":
        g.shop_arrival = g.clock
        g.shop_welcome = 0
    g.indoor = V(550, 540)
    g.hero.look(V(0, -1))
    g.hero.walking = False
    g.room_note = ""
    g.audio("clinic_in")


def leave(g):
    g.room = None
    g.hero.walking = False
    g.hero.look(V(0, 1))
    g.audio("clinic_in")


SURVEY = (
    "Carvalho   •   Estou estudando as flores do pomar.   T   Participar da pesquisa"
)


def counter_limit(room):
    return 430


def room_key(g, k):
    if g.menu == "depot":
        from vale.world import village

        village.control(g, k)
        return
    if k == pg.K_ESCAPE:
        leave(g)
    elif k == pg.K_RETURN and indoors.interact(g):
        pass
    elif k == pg.K_RETURN and indoors.at_counter(g) and (q := stories.at_room(g)):
        stories.show(g, q)
    elif (
        g.room == "lab" and k == pg.K_t and g.indoor.y <= 530 and g.room_note == SURVEY
    ):
        g.progress.cleared.add("survey")
        g.progress.save()
        g.room_note = (
            "Carvalho   •   Observe Pidgey e Caterpie ao sul do Centro, sem lutar."
        )
        g.audio("accept")
    elif g.room in TOWN_ROOMS and g.indoor.y <= 530:
        if g.indoor.y > counter_limit(g.room) or abs(g.indoor.x - 550) > 190:
            if k == pg.K_RETURN:
                g.room_note = "Aproxime-se do balcão."
            return
        if pewter.ROOMS.get(g.room) == "vr_care" and k == pg.K_p:
            g.menu = "depot"
            g.row = g.tab = g.page = g.until = 0
            g.room_note = ""
            g.audio("accept")
        elif k == pg.K_RETURN or (
            g.room == "vr_guard" and k == pg.K_t and g.room_note == viridian.OFFER
        ) or east_rooms.keys(g, k):
            g.room_note = viridian.serve(g, k)
    elif k == pg.K_RETURN:
        if g.indoor.y > 530:
            leave(g)
        elif g.room in shore.PLACES:
            g.room_note = shore.conversation(g)
        elif g.room == "lab":
            flags = g.progress.cleared
            if "survey_paid" in flags:
                g.room_note = "Carvalho   •   Procure Oddish e Poliwag perto da água."
            elif "survey" not in flags:
                g.room_note = SURVEY
            elif {"seen_caterpie", "seen_pidgey"} <= flags:
                flags.add("survey_paid")
                g.progress.pack[0] += 3
                g.progress.save()
                g.audio("won")
                g.room_note = "Carvalho   •   Agora sei quem visita as flores do pomar. Tome três Pokébolas!"
            else:
                g.progress.save()
                g.room_note = "Carvalho   •   Ao sul do Centro, observe Pidgey e Caterpie de perto, sem lutar."
        elif g.room == "herbs":
            g.room_note = ""
            if g.indoor.y <= 530:
                if g.progress.pack[3] < 2:
                    g.room_note = "Faltam frutas. Procure perto das colmeias."
                else:
                    g.progress.pack[3] -= 2
                    g.progress.pack[1] += 1
                    g.progress.save()
                    g.audio("won")
                    g.room_note = "Poção guardada na mochila!   •   Enter   Trocar mais duas frutas"
        else:
            g.room_note = (
                "Mapa de pesca   •   Há uma caixa sob o barco velho na praia."
            )
        g.audio("tick")


def room_is(g, name):
    return pewter.ROOMS.get(g.room, g.room) == name


def room_step(g, dt, d):
    g.clock += dt
    indoors.step(g, dt)
    if room_is(g, "vr_garden"):
        nursery.room_step(g, dt)
    if g.menu == "depot" or g.crib or g.birth:
        return

    def permit(q):
        top = (
            counter_limit(g.room) - 48
            if g.room in TOWN_ROOMS
            else 427 if g.room == "lab" else 368
        )
        if vale.here(g.pos):
            if pewter.ROOMS.get(g.room) == "vr_care":
                top = 403  # Keep a gap between Kaio and the staff behind the counter.
            elif g.room == "lab":
                top = 405
        return (
            265 < q.x < 844 and top < q.y < 602 or 492 < q.x < 608 and 540 < q.y < 656
        )

    g.hero.move(g.indoor, d, dt * g.pace(), permit)
    if room_is(g, "vr_shop") or g.room == "pw_shop":
        nearby = g.indoor.y <= counter_limit(g.room) and abs(g.indoor.x - 550) <= 190
        g.shop_welcome = getattr(g, "shop_welcome", 0) + dt if nearby else 0
    if (g.room in TOWN_ROOMS or g.room == "lab") and d.length_squared():
        g.room_note = ""
    g.hero.react(dt)
    if g.indoor.y > 640:
        leave(g)


# Room backgrounds and counter staff are authored at 550 x 330.
# Apply the same zoom to every trainer pose, anchored to the floor.
ROOM_SCALE = 2


@lru_cache(1)
def _room_shadow():
    shadow = pg.Surface((84, 22), pg.SRCALPHA)
    pg.draw.ellipse(shadow, (27, 16, 14, 112), shadow.get_rect())
    return shadow


# Fogo pintado de cada sala, em pixels da tela.
FIRES = {
    "baker": (902, 116, 84, 76),
}


@lru_cache(80)
def _flames(room, n):
    x, y, w, h = FIRES[room]
    a = interior(room).subsurface((x, y, w, h))
    a = pg.transform.scale(a, (w // 2, h // 2)).convert()
    a = contact.sway(a, a.get_rect(), n / contact.FRAMES, 1.7)
    return pg.transform.scale(a, (w, h))


def fire(g, s, room):
    if room not in FIRES:
        return
    from vale.gameplay.combat import light
    r = pg.Rect(FIRES[room])
    s.blit(_flames(room, contact.frame(g.clock)), r)
    beat = sin(g.clock * 7.3) + .6 * sin(g.clock * 12.7 + 1)
    light(s, pg.Vector2(r.midbottom), 150, (58, 28, 8), .5 + .17 * beat)


def room_draw(g, s):
    room = pewter.ROOMS.get(g.room, g.room)
    if vale.here(g.pos) and room == "vr_care":
        image = vale.reception()
    elif vale.here(g.pos) and room in ("home", "lab"):
        image = pallet_room(room)
    else:
        image = interior(room)
    s.blit(image, (0, 0))
    fire(g, s, room)
    indoors.back(g, s)
    if vale.here(g.pos) and room == "vr_shop":
        vale.life.merchant(g, s)
    if room == "vr_garden":
        nursery.room_draw(g, s)
    people = [(g.indoor, g.hero, None)]
    if g.net:
        from vale.net.online import place
        people += [(q.pos, q.hero, q) for q in g.net.visible(place(g))]
    from vale.actors import looks
    for at, hero, q in sorted(people + [(at, draw, None) for at, draw in indoors.cast(g)], key=lambda v: v[0].y):
        if callable(hero):
            hero(s)
            continue
        im, foot = looks.big(hero, q.look if q else g.look, g.clock, ROOM_SCALE)
        x, y = round(at.x), round(at.y)
        s.blit(_room_shadow(), (x - 42, y - 13))
        s.blit(im, (x - im.width // 2, y - foot))
    if g.net:
        from vale.ui.chat import indoors as talk
        talk(g, s, [(at, q) for at, _, q in people])
    indoors.front(g, s)
    if (q := stories.at_room(g)) and not g.tale and (c := indoors.scene(g)).keeper:
        tale.sign(s, V(c.keeper.pos.x * ROOM_SCALE, 104), g.clock, not stories.begun(g, q))
    label = (
        "Sair"
        if g.indoor.y > 530
        else (
            "Conversar com Carvalho"
            if g.room == "lab"
            else (
                "Trocar 2 frutas por 1 Poção"
                if g.room == "herbs"
                else "Ler o mapa de pesca"
            )
        )
    )
    if g.room in TOWN_ROOMS and g.indoor.y <= 530:
        label = (
            viridian.prompt(g)
            if g.indoor.y <= counter_limit(g.room) and abs(g.indoor.x - 550) <= 190
            else "Aproxime-se do balcão"
        )
    if g.room in shore.PLACES and g.indoor.y <= 530:
        label = "Conversar • " + shore.PLACES[g.room][2]
    if g.crib or g.tale:
        return
    if indoors.at_counter(g) and stories.at_room(g):
        label = "Conversar"
    label = indoors.prompt(g) or label
    hint = "Enter    " + label + "   •   Esc    Voltar à rua"
    if label == "Aproxime-se do balcão":
        hint = label + "   •   Esc    Voltar à rua"
    elif label == "Sair":
        hint = "Enter    Voltar à rua"
    message = g.room_note or hint
    size = 17 if ui.span(message, 17) < 1040 else 15
    width = round(ui.span(message, size)) + 40
    # Keep the exit visible as the trainer walks south.
    x = 1080 - width // 2 if label == "Sair" and not g.room_note else 550
    ui.box(s, x - width // 2, 602, width, 40, 220)
    ui.caption(s, x, 621, message, size)


def coast(s, cam, t):
    shore.waves(s, cam, t)
    shore.landmarks(s, cam, t)


def observe(g, dt):
    flags = g.progress.cleared
    if "survey" not in flags or "survey_paid" in flags:
        return
    if g.active or g.attempt or g.field.busy:
        g.sighting = None
        return
    for sp in g.spawns.spawns:
        flag = "seen_" + sp.species
        if (
            sp.alive
            and sp.species in ("pidgey", "caterpie")
            and flag not in flags
            and sp.pos.distance_to(g.pos) < 160
        ):
            if getattr(g, "sighting", None) != flag:
                g.sighting = flag
                g.observe_time = 0
            g.observe_time += dt
            if g.observe_time >= 1.2:
                flags.add(flag)
                g.progress.save()
                both = {"seen_pidgey", "seen_caterpie"} <= flags
                g.msg(
                    sp.species.capitalize()
                    + " observado   •   "
                    + ("2/2   Volte ao laboratório" if both else "1/2")
                )
                g.audio("tick")
            return
    g.sighting = None
