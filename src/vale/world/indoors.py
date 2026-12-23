"""Vida dentro das salas: atendentes, visitantes, Pokémon em repouso, janelas, telas e tanques.

As contas usam a grade das salas, de 550 x 330. O desenho sai no dobro. A agenda dos visitantes
depende só do relógio do mundo e da sala, então quem joga junto encontra as mesmas pessoas.
Ninguém daqui barra o caminho, luta ou aparece como jogador.
"""
from __future__ import annotations

import json
from functools import lru_cache
from math import pi, sin
from random import Random

import numpy as np
import pygame as pg
from pygame import Vector2 as V

from vale.engine.sky import DAY_SECONDS
from vale.engine.stage import at as fine, give, raw, shrink
from vale.paths import MAPS_DIR, data_path

ZOOM = 2
COUNTER = 118           # borda de trás do balcão
FOOT = 145              # pés de quem atende
DOOR, HALL = V(275, 318), V(275, 288)
PERIOD = 104.           # uma visita completa, com a sala vazia no fim
HASTE = 1.4             # pressa de quem parou para falar com o jogador
GREET, TOUCH = 34, 44
HEAL_TIME = 3.
HEAL_SPOTS = [(319 + i % 3 * 21, 104 + i // 3 * 8) for i in range(6)]

# Quem frequenta cada tipo de sala: (morador, Pokémon que o acompanha, fala com Enter, conversa no balcão).
PEOPLE = dict(
    centro=(
        ("ines", None, "O Centro é de graça. Passe aqui antes de entrar numa caverna.", ("Meu Pidgey melhorou?", "Já está ótimo!")),
        ("joca", "poliwag", "O Poliwag cansou na última luta. Dois minutos aqui e ele pula de novo.", ("Ele só estava cansado.", "Descanso resolve!")),
        ("teresa", "growlithe", "O Growlithe só dorme no sofá daqui. Em casa ele não para.", ("Volto amanhã.", "Vou esperar vocês!")),
        ("rui", None, "O PC do Centro guarda quem não couber na sua equipe.", ("O PC está livre?", "Pode usar!")),
        ("nara", "clefairy", "A Clefairy veio do Monte Lua. Ela fica animada em noite de lua.", ("Ela dança à noite.", "Que graça!")),
        ("davi", None, "Guarde as Pokébolas para o corpo do selvagem no chão. É ali que se lança.", ("Obrigado!", "Boa viagem!")),
    ),
    loja=(
        ("sonia", "meowth", "O Meowth não larga a prateleira do canto. Já avisei que não compro.", ("Tem Great Ball?", "Chegou hoje!")),
        ("caio", None, "Compro Poção aqui e uso com Z no meio da luta.", ("Cinco Poções.", "É pra já!")),
        ("bia", None, "O balcão também compra itens que você não usa.", ("Quanto por isto?", "Deixe eu ver.")),
        ("rui", None, "Loja cheia é sinal de caverna difícil por perto.", ("Só olhando.", "Fique à vontade!")),
        ("teresa", "oddish", "O Oddish gosta de ficar perto da geladeira.", ("Pilha de Éter?", "No fim do corredor.")),
    ),
    pouso=(
        ("davi", None, "Viajei o dia todo. Hoje só saio daqui para jantar.", ("Quarto para um.", "Aqui está a chave.")),
        ("nara", "vulpix", "O Vulpix escolheu o quarto. É o que pega sol de manhã.", ("Aceita Pokémon?", "Claro que sim!")),
        ("otavio", None, "De noite as estradas mudam. Outros Pokémon aparecem no mato.", ("A que horas fecha?", "Nunca fechamos.")),
        ("ines", None, "Dormi com o barulho da chuva. Melhor noite da semana.", ("Dormi muito bem.", "Que bom ouvir isso!")),
    ),
    estudo=(
        ("caio", None, "Li que o tipo do golpe pesa mais que a força dele.", ("Tem este livro?", "Segunda estante.")),
        ("bia", "pikachu", "O Pikachu me ajuda a estudar os tipos. Ele é o exemplo do Elétrico.", ("Terminei a lição.", "Muito bem!")),
        ("otavio", None, "Anotei tudo. Agora falta ver de perto.", ("Posso copiar?", "Com cuidado.")),
        ("teresa", None, "A Pokédex mostra onde cada espécie já vista aparece.", ("Onde fica o mapa?", "Ali na parede.")),
    ),
    oficio=(
        ("rui", "machop", "O Machop carrega as encomendas. Eu só carrego a conta.", ("Ficou pronto?", "Hoje à tarde.")),
        ("sonia", None, "Trabalho bem feito demora. Eu espero.", ("Sem pressa.", "Já estou acabando.")),
        ("joca", None, "Vim só olhar. Adoro ver gente que sabe o que faz.", ("Posso olhar?", "À vontade!")),
        ("davi", None, "Voltei para buscar uma encomenda da semana passada.", ("Vim buscar.", "Está separado.")),
    ),
    mar=(
        ("otavio", "psyduck", "O Psyduck enjoa em barco e mora no porto. Vai entender.", ("Como está o mar?", "Calmo hoje.")),
        ("joca", None, "Peixe grande morde melhor quando chove.", ("Mordeu algum?", "Um Magikarp!")),
        ("sonia", None, "Cheiro de maresia é cheiro de casa.", ("Chegou barco?", "Logo cedo.")),
        ("bia", "poliwag", "O Poliwag quis vir ver a água.", ("Ele sabe nadar.", "Eu imagino!")),
    ),
    verde=(
        ("teresa", "oddish", "De noite o Oddish se planta no vaso. De manhã preciso procurar.", ("Pega bem sol?", "O dia inteiro.")),
        ("nara", None, "O cheiro daqui devia vir em frasco.", ("Que perfume!", "É da estação.")),
        ("caio", None, "Trouxe uma muda que caiu com o vento.", ("Ela vive?", "Com água, sim.")),
        ("ines", "bellsprout", "O Bellsprout conversa com as plantas. Acho que elas respondem.", ("Ele adorou!", "Volte sempre!")),
    ),
    trilha=(
        ("davi", "growlithe", "O Growlithe sente o cheiro da trilha antes de mim.", ("Trilha livre?", "Tudo calmo.")),
        ("otavio", None, "Selvagem territorial avisa antes de atacar. Repare no chão.", ("Vi um Onix.", "Onde foi isso?")),
        ("bia", "machop", "O Machop treina comigo de manhã.", ("Mais uma série?", "Mais uma!")),
        ("rui", None, "Aperte Espaço na hora do golpe. Esquivar é metade da luta.", ("Quase caí!", "Mas não caiu.")),
    ),
)
KINDS = dict(
    vr_care="centro", vr_shop="loja", vr_inn="pouso", ve_hotel="pouso", inn="pouso", ce_flats="pouso",
    school="estudo", archive="estudo", pw_museum="estudo", vale_lab="estudo", bill=None, ce_aqua="mar",
    baker="oficio", tailor="oficio", mill="oficio", vr_forge="oficio", pw_mason="oficio", ce_bike="oficio", ce_water="oficio", ve_fans="estudo",
    net="mar", wharf="mar", beacon="mar", ve_ferry="mar", ve_fish="mar", ve_ship="mar", ve_sailor=None, ce_house=None,
    herbs="verde", vr_garden="verde", vr_bees="verde", ce_flora="verde", vr_dojo="trilha", vr_guard="trilha", guild="trilha", ve_diglett="trilha",
)
CROWDED = {"vr_care", "vr_shop", "ve_hotel", "ve_ferry", "school", "vr_dojo", "pw_museum"}     # três visitantes; as outras salas, dois
# Pokémon da casa: (espécie, canto, o que acontece ao fazer carinho).
PETS = dict(
    vr_care=(("chansey", "R", "A Chansey ajeita o ovo e sorri. Está tudo bem com a sua equipe."),),
    vr_shop=(("meowth", "L", "O Meowth olha para as suas moedas. Melhor segurar o bolso."),),
    vale_lab=(("eevee", "L", "O Eevee cheira a sua mochila. Ele gosta de gente nova."),),
    vale_home=(("jigglypuff", "R", "O Jigglypuff cantarola. É melhor sair antes do refrão."),),
    baker=(("pidgey", "L", "O Pidgey procura migalhas no chão."),),
    tailor=(("caterpie", "R", "O Caterpie fabrica um fio de seda para o ateliê."),),
    mill=(("magnemite", "L", "O Magnemite gira devagar junto das baterias."),),
    school=(("abra", "R", "O Abra dorme sentado e mesmo assim acerta a lição."),),
    archive=(("drowzee", "R", "O Drowzee parece ler os livros sem abrir."),),
    net=(("krabby", "L", "O Krabby estala a pinça. É o jeito dele de cumprimentar."),),
    wharf=(("machop", "R", "O Machop mostra os braços, orgulhoso."),),
    beacon=(("psyduck", "R", "O Psyduck segura a cabeça e olha para a lâmpada."),),
    guild=(("growlithe", "R", "O Growlithe abana o rabo e quer sair para a trilha."),),
    inn=(("vulpix", "R", "O Vulpix enrola as caudas e se encosta em você."),),
    herbs=(("bulbasaur", "L", "O Bulbasaur deixa você cheirar o bulbo."),),
    pw_museum=(("sandshrew", "R", "O Sandshrew quer ajudar a escavar o museu."),),
    pw_mason=(("geodude", "L", "O Geodude finge que é uma pedra. Quase convence."),),
    vr_forge=(("magnemite", "L", "O Magnemite segura as peças de metal no ar."),),
    vr_guard=(("growlithe", "R", "O Growlithe da patrulha confere as suas botas."),),
    vr_dojo=(("mankey", "R", "O Mankey dá dois pulinhos e espera você copiar."),),
    vr_bees=(("butterfree", "R", "O Butterfree pousa um instante e volta a voar."),),
    vr_inn=(("persian", "R", "O Persian aceita o carinho, mas só um."),),
    ce_aqua=(("staryu", "R", "O Staryu pisca a joia para você."),),
    ce_bike=(("rattata", "R", "O Rattata corre atrás das rodas."),),
    ce_water=(("poliwag", "R", "O Poliwag faz a espiral girar para você."),),
    ce_house=(("poliwag", "L", "O Poliwag da Marina pula no lugar."), ("psyduck", "R", "O Psyduck da Marina inclina a cabeça.")),
    ce_flora=(("oddish", "L", "O Oddish balança as folhas."),),
    ce_flats=(("eevee", "R", "O Eevee do prédio conhece todos os moradores."),),
    bill=(("porygon", "R", "O Porygon repete o seu movimento, um passo depois."),),
    ve_fans=(("clefairy", "L", "A Clefairy faz pose para a foto."), ("ponyta", "R", "A crina da Ponyta está morna. Ela confia em você.")),
    ve_hotel=(("persian", "R", "O Persian olha você de cima a baixo e aprova."),),
    ve_diglett=(("diglett", "L", "O Diglett afunda um pouco e volta."),),
    ve_ferry=(("pidgey", "R", "O Pidgey espera o próximo barco."),),
    ve_fish=(("krabby", "R", "O Krabby vigia o balcão de gelo."),),
    ve_sailor=(("machop", "R", "O Machop do marinheiro puxa uma corda invisível."),),
    ve_ship=(("tentacool", "R", "O Tentacool balança como se estivesse no mar."),),
)
NAMES = dict(ines="Inês", joca="Joca", teresa="Teresa", rui="Rui", nara="Nara", davi="Davi", sonia="Sônia", caio="Caio", bia="Bia", otavio="Otávio")


@lru_cache(1)
def tables():
    return json.loads(data_path("rooms.json").read_text(encoding="utf8"))


def room_of(g):
    """Desenho em uso: os Centros e as lojas usam o mesmo, e a casa e o laboratório do Vale têm o próprio."""
    from vale.world import pewter, vale
    room = pewter.ROOMS.get(g.room, g.room)
    return "vale_" + room if room in ("home", "lab") and vale.here(g.pos) else room


# ----- lugares ------------------------------------------------------------------------------
def clear(room, x, y, reach=17):
    """Afasta o ponto dos móveis, na direção do meio da sala."""
    # Quem para logo atrás de um móvel também conta: o móvel está pintado no fundo e ficaria por baixo.
    solid = [pg.Rect(u - reach, v - 40, w + 2 * reach, h + 46) for u, v, w, h in tables()[room]["solid"]]
    side = 1 if x < 275 else -1
    while pg.Rect(x, y, 1, 1).collidelist(solid) != -1 and abs(x - 275) > 95:
        x += side * 3
    return V(x, y)


@lru_cache(None)
def spots(room, slot):
    """Onde cada visitante para, com o lado para onde olha."""
    taken = {q[1] for q in PETS.get(room, ())}
    out = []
    many = room in CROWDED
    if slot < 2:
        side = -1 if slot == 0 else 1
        x = 275 + side * 137
        out.append((clear(room, x, 202), (side, 0)))
        if ("L", "R")[slot] not in taken:
            out.append((clear(room, x, 284), (side, 0)))
    if slot == 2 or not many:
        # Com três visitantes, quem usa o balcão fica mais ao meio, longe de quem olha as laterais.
        wide = 62 if many else 88
        out += [(V(275 + s * wide, 199), (-s * .3, -1)) for s in ((-1, 1) if slot == 2 else (-1,) if slot == 0 else (1,))]
    return out


def nook(room, side):
    x = 275 + (-1 if side == "L" else 1) * 122
    return clear(room, x, 286, 30)


# ----- agenda -------------------------------------------------------------------------------
class Visit:
    """Uma visita inteira: entra, olha duas coisas e sai. É função do instante, sem guardar estado."""

    def __init__(self, room, place, slot, n):
        from vale.actors.actors import RIGS
        r = Random(f"{place}:{slot}:{n}")
        pool = PEOPLE[KINDS[room]]
        total = 3 if room in CROWDED else 2
        self.who, self.pet, self.line, self.chat = r.choice(pool[slot::total])
        if self.pet in {q[0] for q in PETS.get(room, ())}:
            self.pet = None         # a sala já tem um da mesma espécie
        speed = RIGS[self.who].speed
        options = spots(room, slot)
        stops = r.sample(options, min(2, len(options)))
        self.legs, t, here = [], r.uniform(0, 5), V(DOOR)
        self.start = t
        for goal, face in [(HALL, None), *stops, (HALL, None), (DOOR, None)]:
            time = here.distance_to(goal) / speed
            self.legs.append((t, t + time, here, V(goal), None))
            t, here = t + time, V(goal)
            if face:
                stay = r.uniform(19, 27) * (1.5 if len(stops) == 1 else 1)
                self.legs.append((t, t + stay, here, here, face))
                t += stay
        self.end = t

    def at(self, t):
        """(posição, lado para onde olha) ou None quando não está na sala."""
        if not self.start <= t < self.end:
            return None
        for a, b, p, q, face in self.legs:
            if t < b:
                return p.lerp(q, (t - a) / (b - a) if b > a else 1), face
        return None


class Guest:
    def __init__(self, room, place, slot, total):
        self.room, self.place, self.slot = room, place, slot
        self.shift = slot * PERIOD / total
        self.still = False
        self.n = self.visit = self.actor = self.pet = self.pos = self.by = None
        self.late, self.talk = 0., False       # `talk`: o jogador puxou conversa

    def step(self, now, dt, player):
        from vale.actors.actors import RIGS
        from vale.engine.motion import Motion
        n, t = divmod(now + self.shift, PERIOD)
        # Quem se atrasou conversando termina a visita antes de a próxima começar.
        if self.n is not None and n == self.n + 1 and self.pos and self.visit.at(t + PERIOD - self.late):
            n, t = self.n, t + PERIOD
        if n != self.n:
            self.n, self.late, self.pos = n, 0., None
            self.visit = Visit(self.room, self.place, self.slot, int(n))
            self.actor = Motion(RIGS[self.visit.who], seed=int(n) % 97 + self.slot)
            self.pet = Motion(RIGS[self.visit.pet], seed=int(n) % 89 + 7) if self.visit.pet else None
        a = self.actor
        a.walking = False
        # Parado, cumprimenta quem chega perto. Andando, só para se o jogador falar com ele.
        near = self.pos is not None and player is not None and self.pos.distance_to(player) < TOUCH and (
            self.talk or self.still and self.pos.distance_to(player) < GREET)
        self.talk = self.talk and near
        if near:
            self.late += dt
        else:
            self.late = max(0., self.late - dt * (HASTE - 1))
        spot = self.visit.at(t - self.late)
        if spot is None:
            self.pos = self.by = None
            return
        goal, face = spot
        self.still = face is not None
        if self.pos is None:
            self.pos, self.by = V(goal), V(goal) + (V(0, 14) if goal == DOOR else V(26 if goal.x < 275 else -26, 6))
        delta = goal - self.pos
        if near:
            a.look(player - self.pos)
        elif delta.length() > .05:
            a.move(self.pos, delta, dt * 3, lambda _: True, delta.length())
        elif face:
            # Vira a cabeça de vez em quando, sem sair do lugar.
            side = Random(f"{self.n}:{self.slot}:{int(t // 3.3)}").choice((0, 0, 0, 38, -38))
            a.look(V(face).rotate(side))
        a.react(dt, focus=player - self.pos if near else None)
        if self.pet:
            m, delta = self.pet, self.pos - self.by
            m.walking = False
            if delta.length() > 30:
                m.move(self.by, delta, dt * min(2.2, delta.length() / 30 * a.rig.speed / m.rig.speed), lambda _: True, delta.length() - 29)
            m.react(dt, focus=(player if near else self.pos) - self.by)

    @property
    def desk(self):
        """Está parado no balcão."""
        return self.pos is not None and self.pos.y < 200 and not self.actor.walking


class Pet:
    """Pokémon da casa: descansa num canto, dá uma volta curta e gosta de carinho."""

    def __init__(self, room, i):
        from vale.actors.actors import RIGS
        from vale.engine.motion import Motion
        self.species, side, self.line = PETS[room][i]
        self.home = nook(room, side)
        self.pos, self.goal = V(self.home), V(self.home)
        self.random = Random(f"{room}{i}")
        self.actor = Motion(RIGS[self.species], seed=31 + i)
        self.actor.facing = 2
        self.until, self.love = self.random.uniform(1, 5), -9.

    def step(self, now, dt, player):
        a, r = self.actor, self.random
        a.walking = False
        near = player is not None and self.pos.distance_to(player) < TOUCH + 8
        if near:
            a.look(player - self.pos)
            self.goal, self.until = V(self.pos), now + 1.2
        elif self.pos.distance_to(self.goal) > 1:
            gap = self.goal - self.pos
            a.move(self.pos, gap, dt * .45, lambda _: True, gap.length())
        elif now > self.until or self.until > now + 60:
            self.until = now + r.uniform(2.4, 7)
            if r.random() < .45:
                self.goal = self.home + V(r.uniform(-9, 9), r.uniform(-6, 8))
            else:
                a.facing = r.choice((1, 2, 3, 0, 4))
        a.react(dt, focus=player - self.pos if near else None)


class Keeper:
    """Atendente: recebe quem chega ao balcão e, sozinho, arruma as prateleiras."""

    def __init__(self, room):
        from vale.actors.actors import RIGS
        from vale.engine.motion import Motion
        q = tables()[room]
        self.who, self.hue = q["who"], q["hue"]
        self.pos, self.goal = V(275, FOOT), V(275, FOOT)
        self.random, self.until, self.busy = Random(room), 4., False
        self.actor = None if isinstance(self.who, int) else Motion(RIGS[self.who], seed=4)
        if self.actor:
            self.actor.facing = 2

    def step(self, now, dt, client):
        a = self.actor
        if not a:
            return
        a.walking = False
        if client is not None:
            self.goal, self.busy = V(max(256, min(294, client.x)), FOOT), False
            self.until = now + 3
        elif now > self.until or self.until > now + 60:
            self.busy = not self.busy
            self.goal = V(self.random.choice((246, 304)) if self.busy else 275, FOOT)
            self.until = now + self.random.uniform(3.5, 7)
        gap = self.goal - self.pos
        if gap.length() > .5:
            a.move(self.pos, gap, dt * .8, lambda _: True, gap.length())
        else:
            a.look(client - self.pos if client is not None else V(-1 if self.goal.x < 275 else 1, -1) if self.busy else V(0, 1))
        a.react(dt, focus=client - self.pos if client is not None else None)


class Indoors:
    def __init__(self, g, place):
        from vale.world import vale
        self.place, self.room = place, room_of(g)
        self.now = g.hour / 24 * DAY_SECONDS
        self.keeper = Keeper(self.room) if tables()[self.room]["who"] is not None else None
        live = vale.here(g.pos) and not g.legacy
        n = 0 if not live or not KINDS.get(self.room) else 3 if self.room in CROWDED else 2
        self.guests = [Guest(self.room, place, i, n) for i in range(n)]
        self.pets = [Pet(self.room, i) for i in range(len(PETS.get(self.room, ())) if live else 0)]
        self.note = None
        for q in self.guests:
            q.step(self.now, 0, None)

    def step(self, g, dt):
        # Sozinho, o relógio do mundo para dentro das salas: a visita segue o próprio.
        self.now = g.hour / 24 * DAY_SECONDS if g.net else self.now + dt
        player = g.indoor / ZOOM
        for q in self.guests:
            q.step(self.now, dt, player)
        for q in self.pets:
            q.step(self.now, dt, player)
        if self.keeper:
            client = player if at_counter(g) else next((q.pos for q in self.guests if q.desk), None)
            self.keeper.step(self.now, dt, client)
        if self.note and g.room_note == self.note[0] and self.note[1].distance_to(player) > TOUCH + 12:
            g.room_note, self.note = "", None


def at_counter(g):
    return g.indoor.y <= 430 and abs(g.indoor.x - 550) <= 190


def scene(g):
    from vale.net.online import place
    from vale.world import vale
    key = place(g), vale.here(g.pos)
    now = getattr(g, "indoors", None)
    if now is None or now.place != key:
        now = g.indoors = Indoors(g, key)
    return now


def step(g, dt):
    if room_of(g) in tables():
        scene(g).step(g, dt)


# ----- conversa ------------------------------------------------------------------------------
def near(g):
    """Visitante ou Pokémon ao alcance. O balcão e a saída têm preferência."""
    if room_of(g) not in tables() or at_counter(g) or g.indoor.y > 530 and abs(g.indoor.x - 550) < 75:
        return None
    me, best = g.indoor / ZOOM, None
    c = scene(g)
    for q in (*c.pets, *c.guests):
        if q.pos is not None and (far := q.pos.distance_to(me)) < TOUCH and (best is None or far < best[0]):
            best = far, q
    return best and best[1]


def prompt(g):
    q = near(g)
    if q is None:
        return None
    return f"Fazer carinho em {q.species.capitalize()}" if isinstance(q, Pet) else "Conversar com " + NAMES[q.visit.who]


def interact(g):
    q = near(g)
    if q is None:
        return False
    c = scene(g)
    if isinstance(q, Pet):
        q.love = g.clock
        g.room_note = q.line
    else:
        q.talk = True
        g.room_note = f"{NAMES[q.visit.who]}   •   {q.visit.line}"
    c.note = g.room_note, V(q.pos)
    g.audio("tick")
    return True


# ----- desenho -------------------------------------------------------------------------------
@lru_cache(160)
def zoomed(image):
    """Pose no dobro do tamanho, feita da versão nítida. As pernas dos moradores só existem em 1 e 2 pontos."""
    sharp, (w, h) = fine(image, ZOOM), image.get_size()
    size = lambda k: (round(w * ZOOM * k), round(h * ZOOM * k))
    make = lambda k: sharp if sharp.get_size() == size(k) else pg.transform.smoothscale(sharp, size(k))
    return give(make(1).copy(), make)


@lru_cache(64)
def dyed(image, hue):
    """Outra roupa para a mesma anatomia. Pele, cabelo e couro ficam como estão."""
    if not hue:
        return image

    def paint(im):
        im = im.copy()
        rgb = pg.surfarray.pixels3d(im)
        a = rgb.astype(float) / 255
        solid = pg.surfarray.array_alpha(im) > 0
        top, low = a.max(2), a.min(2)
        span = top - low
        s = np.where(top > 0, span / np.maximum(top, 1e-6), 0)
        d = np.maximum(span, 1e-6)
        r, g, b = a[..., 0], a[..., 1], a[..., 2]
        h = np.where(top == r, (g - b) / d % 6, np.where(top == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
        pick = solid & (s > .22) & (h > 52) & (h < 325)
        h = (h + hue) % 360
        f = lambda n: top - top * s * np.clip(np.minimum((n + h / 60) % 6, 4 - (n + h / 60) % 6), 0, 1)
        rgb[pick] = (np.stack((f(5), f(3), f(1)), 2)[pick] * 255).round()
        del rgb
        return im
    return give(paint(image), lambda k: paint(fine(image, k)))


@lru_cache(8)
def bust(i):
    """Atendente desenhado só de frente."""
    art = pg.image.load(MAPS_DIR / "vale" / f"{i}.png").convert_alpha()
    art = art.subsurface(art.get_bounding_rect()).copy()
    return shrink(art, (round(art.get_width() * 76 / art.get_height()), 76))


@lru_cache(16)
def shade(w):
    s = pg.Surface((w, max(8, w // 4)), pg.SRCALPHA)
    pg.draw.ellipse(s, (27, 16, 14, 104), s.get_rect())
    return s


def staff(g, s, c):
    k = c.keeper
    if not k:
        return
    if k.actor is None:
        from vale.engine.spritesheet import breathing
        air = round((sin(g.clock * 1.9) + 1) * 1.5)
        im = zoomed(breathing(bust(k.who), air, 0))
        x, top = 550 - im.get_width() // 2, FOOT * ZOOM - im.get_height()
    else:
        im = zoomed(dyed(k.actor.pose(g.clock)[0], k.hue))
        x, top = round(k.pos.x * ZOOM) - im.get_width() // 2, FOOT * ZOOM - k.actor.rig.anchor * ZOOM
    s.blit(im, (x, top), (0, 0, im.get_width(), COUNTER * ZOOM - top))


def sheer(hour):
    """Cor do céu no vidro: noite, amanhecer, dia e entardecer."""
    keys = ((0, (44, 58, 104)), (4.6, (44, 58, 104)), (6, (222, 164, 150)), (7.6, (255, 255, 255)), (16.6, (255, 255, 255)),
            (18.2, (250, 168, 112)), (19.6, (74, 76, 128)), (21, (44, 58, 104)), (24, (44, 58, 104)))
    for (a, p), (b, q) in zip(keys, keys[1:]):
        if a <= hour <= b:
            u = (hour - a) / (b - a)
            return tuple(round(x + (y - x) * u) for x, y in zip(p, q))
    return keys[0][1]


@lru_cache(64)
def porthole(w, tint):
    s = pg.Surface((w, w))
    s.fill((255, 255, 255))
    pg.draw.circle(s, tint, (w // 2, w // 2), w // 2 - 1)
    return s


FISH = ("#f0803a", "#e6505a", "#f2c84a", "#f4f0e6")


def fish(s, x, y, d, c, z, t):
    wag = 2 * sin(t * 9) * z / 2
    pg.draw.polygon(s, c, [(x - 4 * d * z, y), (x - 10 * d * z, y + 4 * z + wag), (x - 10 * d * z, y - 4 * z + wag)])
    pg.draw.ellipse(s, c, (x - 6 * z, y - 3.4 * z, 12 * z, 7 * z))
    pg.draw.circle(s, "#2a1712", (x + 3 * d * z, y - z), max(1, round(z * .8)))


def school(s, r, n, z, t, seed):
    for i in range(n):
        w = r.w - 26 * z
        u = (t * (.045 + .017 * (i % 3)) + i * .37 + seed) % 2
        d = 1 if u < 1 else -1
        x = r.x + 13 * z + w * (u if u < 1 else 2 - u)
        y = r.y + r.h * (.2 + .6 * ((i * .618 + seed) % 1)) + 3 * z * sin(t * 1.3 + i * 2)
        fish(s, x, y, d, FISH[i % len(FISH)], z, t + i)


def bubbles(s, r, n, t, seed=0):
    for i in range(n):
        u = (t * (.22 + .05 * (i % 3)) + i * .41 + seed) % 1
        x = r.x + r.w * ((i * .618 + seed) % 1) + 3 * sin(t * 2.4 + i)
        pg.draw.circle(s, (226, 250, 255), (min(r.right - 4, max(r.x + 4, x)), r.bottom - 4 - (r.h - 8) * u), 2 + i % 2, 1)


def gadgets(g, s, c):
    from vale.gameplay.combat import light
    t, tint, rain = g.clock, sheer(g.hour % 24), g.weather.rain
    box = lambda q: pg.Rect(q[0] * ZOOM, q[1] * ZOOM, q[2] * ZOOM, q[3] * ZOOM)
    for n, (kind, *q) in enumerate(tables()[c.room]["live"]):
        if kind == "vidro":
            for i, r in enumerate(map(box, q[0])):
                if min(tint) < 250:
                    s.fill(tint, r, pg.BLEND_RGB_MULT)
                if tint[0] < 90 and i < 2:          # estrelas nos vidros de cima
                    for j in range(3):
                        if sin(t * 1.7 + j * 2 + i + n) > -.6:
                            s.fill((214, 224, 255), (r.x + 5 + (j * 13 + n * 7 + i * 5) % max(1, r.w - 9), r.y + 5 + (j * 17 + i * 9) % max(1, r.h // 2), 2, 2))
                for j in range(round(rain * 4)):
                    x = r.x + 3 + (j * 11 + i * 7) % max(1, r.w - 7)
                    y = r.y + (t * 210 + j * 23 + i * 31) % max(1, r.h - 13)
                    pg.draw.line(s, (198, 220, 236), (x, y), (x - 2, y + 11), 1)
        elif kind == "vigia":
            if min(tint) < 250:
                r = pg.Rect(0, 0, q[0][2] * 4, q[0][2] * 4)
                r.center = q[0][0] * ZOOM, q[0][1] * ZOOM
                s.blit(porthole(r.w, tuple(v // 8 * 8 for v in tint)), r, special_flags=pg.BLEND_RGB_MULT)
        elif kind == "tela":
            r = box(q[0])
            y = r.y + (t * 34 + n * 21) % (r.h + 16) - 16
            band = pg.Rect(r.x, y, r.w, 14).clip(r)
            if band.h > 0:
                s.fill((16, 24, 28), band, pg.BLEND_RGB_ADD)
            light(s, V(r.center), 46, tuple(v // 7 for v in pg.Color(q[1])[:3]), .55 + .45 * sin(t * 1.8 + n))
        elif kind == "partidas":
            r = box(q[0])
            row = int(t * .8 + n) % 5
            s.fill((34, 40, 44), pg.Rect(r.x + 6, r.y + 6 + row * (r.h - 12) // 5, r.w - 12, (r.h - 12) // 5), pg.BLEND_RGB_ADD)
        elif kind in ("peixes", "mar"):
            r = box(q[0])
            sea = kind == "mar"
            school(s, r.inflate(0, -14), 5 if sea else 4, 1.6 if sea else 1.8, t, n * .43)
            bubbles(s, r, 6 if sea else 4, t, n * .29)
        elif kind == "ondas":
            for i, (b, color, slow) in enumerate(zip(q, ("#6fd6e8", "#8ff0b4"), (3.1, 2.2))):
                r = box(b)
                pts = [(r.x + 6 + j * 6, r.centery + 15 * sin(j * (.9 - .3 * i) - t * slow) * (.45 + .05 * j)) for j in range(12)]
                pg.draw.lines(s, color, False, pts, 3)
        elif kind == "bolhas":
            r = box(q[0])
            bubbles(s, r, 5, t)
            light(s, V(r.center), 60, (6, 44, 40), .6 + .3 * sin(t * 2))
        elif kind == "luzes":
            for i, (x, y) in enumerate(q):
                light(s, V(x, y) * ZOOM, 26, ((30, 60, 84), (84, 64, 20), (24, 78, 44))[i], .5 + .5 * sin(t * 2.2 + i * 2.1))
        elif kind == "tv":
            beat = Random(int(t * 5)).random()
            light(s, V(q[0]) * ZOOM, 70, (22, 34, 46), .45 + .4 * beat)


def healing(g, s):
    """A equipe na máquina: uma Pokébola por parceiro, com luz enquanto recupera. A cura já foi feita."""
    from vale.gameplay.capture import shell
    from vale.gameplay.combat import light
    age = g.clock - getattr(g, "healed_at", -99)
    if not 0 <= age < HEAL_TIME:
        return
    ball = shrink(shell(), (18, 18))
    for i in range(getattr(g, "healed", 1)):
        if age > i * .14:
            q = V(HEAL_SPOTS[i]) * ZOOM
            s.blit(ball, ball.get_rect(center=q))
            if age > 1:
                light(s, q, 24, (70, 110, 90), max(0, sin((age - 1) * pi * 2)) * (1 if age < 2.5 else 0))


def heart(s, x, y, age):
    z = 1 + .25 * sin(min(1, age * 4) * pi)
    y -= 22 * min(1, age)
    for w, c in ((3, "#5a1626"), (0, "#ff5f7c")):
        r = 6 * z + w / 2
        pg.draw.circle(s, c, (x - 5 * z, y), r)
        pg.draw.circle(s, c, (x + 5 * z, y), r)
        pg.draw.polygon(s, c, [(x - 10.4 * z - w / 2, y + 3 * z), (x + 10.4 * z + w / 2, y + 3 * z), (x, y + 14 * z + w)])


def back(g, s):
    """Fundo vivo e atendente, antes de quem está no piso."""
    if room_of(g) not in tables():
        return
    c = scene(g)
    if g.effects:
        gadgets(g, s, c)
    staff(g, s, c)
    if c.room == "vr_care":
        healing(g, s)


def cast(g):
    """Quem está no piso: (posição na tela, função que desenha)."""
    if room_of(g) not in tables():
        return []
    c, out = scene(g), []

    def figure(pos, actor):
        def draw(s):
            im = zoomed(actor.pose(g.clock)[0])
            x, y = round(pos.x * ZOOM), round(pos.y * ZOOM)
            w = min(150, round(actor.rig.shadow[0] * 4.4))
            dark = shade(w)
            s.blit(dark, dark.get_rect(center=(x, y - 2)))
            s.blit(im, (x - im.get_width() // 2, y - actor.rig.anchor * ZOOM))
        return draw
    for q in c.guests:
        if q.pos is not None:
            out.append((q.pos * ZOOM, figure(q.pos, q.actor)))
            if q.pet:
                out.append((q.by * ZOOM, figure(q.by, q.pet)))
    out += [(q.pos * ZOOM, figure(q.pos, q.actor)) for q in c.pets]
    return out


def front(g, s):
    """Corações e a conversa no balcão, por cima de todos."""
    if room_of(g) not in tables():
        return
    from vale.world.pallet_life import speech
    c = scene(g)
    for q in c.pets:
        age = g.clock - q.love
        if 0 <= age < 1.5:
            tall = q.actor.pose(g.clock)[0].get_bounding_rect().h * ZOOM
            heart(s, q.pos.x * ZOOM, q.pos.y * ZOOM - tall - 10, age)
    if at_counter(g) or not c.keeper:
        return
    for q in c.guests:
        if q.desk and not (q.pos.distance_to(g.indoor / ZOOM) < GREET):
            t = (c.now + q.slot * 5) % 13
            ask, reply = q.visit.chat
            if t < 2.6:
                speech(s, V(q.pos.x * ZOOM, q.pos.y * ZOOM - 142), ask)
            elif 3 < t < 5.6:
                speech(s, V(c.keeper.pos.x * ZOOM, 134), reply)
            return
