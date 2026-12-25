"""Etapa 5: Rancho Vivo / Base Secreta do Vale.

- Tira os Pokémon do PC Box da "geladeira": aloque Pokémon em 4 estações produtivas que
  acumulam recursos continuamente enquanto você explora o mundo aberto!
  1. Horta do Vale (Planta / Inseto / Fada)       -> Frutas + moedas
  2. Pedreira Elemental (Rocha / Terra / Fogo / Lutador) -> Fragmentos -> Pedras Elementais!
  3. Gerador Relâmpago (Elétrico / Psíquico / Fantasma / Aço) -> Acelera Ovos + -15% custo Boost!
  4. Lago Cristalino (Água / Gelo / Dragão / Voador) -> Iscas Especiais/Supremas + Redes Elétricas
- Customização da Base: 4 decorações compráveis com moedas que aparecem no Rancho e dão bônus reais.
- Atalho `'` (Aspas) ou botão `Rancho` no HUD abre a tela animada do Rancho Vivo.
"""
from dataclasses import dataclass
from math import cos, pi, sin
import pygame as pg
from pygame import Vector2 as V

from vale.actors.actors import RIGS
from vale.catalog import get_catalog
from vale.engine.forest import C
from vale.engine.motion import Motion

CYCLE_SECONDS = 32.0   # 1 ciclo de produção (reduzido com Moinho de Vento)
SHARDS_PER_STONE = 3
BOOST_DISCOUNT = 0.85  # -15% moedas na Máquina de Boost com Gerador ativo


@dataclass(frozen=True)
class StationSpec:
    id: str
    name: str
    types: frozenset[str]
    color: str
    reward_desc: str
    area: tuple[int, int, int, int]  # (x, y, w, h) no pasto do Rancho (1100 x 660)


STATIONS: tuple[StationSpec, ...] = (
    StationSpec(
        'garden', 'Horta do Vale',
        frozenset({'grass', 'bug', 'fairy', 'normal'}), '6ef5a4',
        'Produz Frutas e moedas', (64, 120, 444, 176),
    ),
    StationSpec(
        'quarry', 'Pedreira Elemental',
        frozenset({'rock', 'ground', 'fire', 'fighting'}), 'ff9457',
        'Minera Fragmentos -> Pedras Elementais', (592, 120, 444, 176),
    ),
    StationSpec(
        'generator', 'Gerador Relâmpago',
        frozenset({'electric', 'psychic', 'ghost', 'steel'}), 'ffe45c',
        'Acelera Ovos + -15% custo Boost', (64, 326, 444, 176),
    ),
    StationSpec(
        'pond', 'Lago Cristalino',
        frozenset({'water', 'ice', 'dragon', 'flying', 'poison'}), '4fd2ff',
        'Gera Iscas de Pesca e Redes Elétricas', (592, 326, 444, 176),
    ),
)
STATION_BY_ID = {s.id: s for s in STATIONS}


@dataclass(frozen=True)
class DecorSpec:
    id: str
    name: str
    price: int
    color: str
    desc: str


DECORS: tuple[DecorSpec, ...] = (
    DecorSpec('windmill', 'Moinho de Vento', 300, 'ffe066', '+25% velocidade de produção'),
    DecorSpec('greenhouse', 'Estufa de Cristal', 400, '6ef5a4', '+1 Fruta extra na Horta'),
    DecorSpec('forge', 'Forja de Pedras', 500, 'ff9457', '+1 Fragmento extra na Pedreira'),
    DecorSpec('fountain', 'Fonte da Sorte', 600, '4fd2ff', 'Gera Isca Suprema no Lago'),
)
DECOR_BY_ID = {d.id: d for d in DECORS}


def ensure_state(progress) -> dict:
    """Garante estrutura persistida `progress.ranch` limpa e válida."""
    raw = getattr(progress, 'ranch', None)
    if not isinstance(raw, dict):
        raw = {}
        progress.ranch = raw
    raw.setdefault('residents', {})   # station_id -> uid
    raw.setdefault('progress', {})    # station_id -> float (0..CYCLE_SECONDS)
    raw.setdefault('stock', {'berries': 0, 'shards': 0, 'baits': 0, 'supreme': 0, 'nets': 0, 'coins': 0, 'egg_boost': 0})
    raw.setdefault('shards_bank', 0)  # fragmentos acumulados rumo a 1 Pedra Elemental
    raw.setdefault('decors', [])      # list[str]
    # Remove residentes que não existem mais na conta
    for sid, uid in list(raw['residents'].items()):
        if sid not in STATION_BY_ID or uid not in progress.instances:
            raw['residents'].pop(sid, None)
    return raw


def has_generator(progress) -> bool:
    st = ensure_state(progress)
    uid = st['residents'].get('generator')
    return bool(uid and uid in progress.instances)


def species_types(progress, uid: str) -> tuple[str, ...]:
    form = progress.form_of(uid)
    return tuple(get_catalog().body(form).get('types') or ('normal',))


def compatible_uids(progress, station_id: str) -> list[str]:
    """Lista UIDs compatíveis com a estação, priorizando Pokémon do PC Box sobre a equipe."""
    spec = STATION_BY_ID[station_id]
    st = ensure_state(progress)
    assigned_other = {u for s, u in st['residents'].items() if s != station_id}
    in_party = set(progress.party_uids)
    cands = []
    for uid in progress.instances:
        if uid in assigned_other:
            continue
        types = set(species_types(progress, uid))
        if types & spec.types:
            # Prioridade: PC Box (box != None) primeiro, depois equipe!
            cands.append((0 if uid not in in_party else 1, uid))
    cands.sort()
    return [u for _, u in cands]


class RanchSystem:
    """Controlador do Rancho Vivo (simulação contínua em background + tela interativa)."""

    def __init__(self):
        self.open: bool = False
        self.anim_t: float = 0.0
        self._actors: dict[str, Motion] = {}
        self.notice: str = ''
        self.notice_until: float = 0.0

    def toggle(self, g) -> bool:
        if self.open:
            self.open = False
            g.audio('dismiss')
            return False
        if getattr(g, 'legacy', False) or g.active or g.duel or g.attempt or g.area or g.room or g.field.busy:
            g.msg('Saia do combate para visitar o Rancho Vivo.')
            g.audio('dismiss')
            return False
        ensure_state(g.progress)
        self.open = True
        self._sync_actors(g)
        g.audio('open')
        return True

    def _sync_actors(self, g):
        st = ensure_state(g.progress)
        active_uids = set(st['residents'].values())
        for uid in list(self._actors):
            if uid not in active_uids:
                self._actors.pop(uid, None)
        for sid, uid in st['residents'].items():
            form = g.progress.form_of(uid)
            if uid not in self._actors or self._actors[uid].rig is not RIGS[form]:
                self._actors[uid] = Motion(RIGS[form], 2, seed=131 + len(self._actors) * 13)

    def _say(self, g, text: str):
        self.notice = text
        self.notice_until = self.anim_t + 3.2
        g.msg(text)

    # ---- alocação, coleta e customização -----------------------------------

    def assign_next(self, g, station_id: str) -> tuple[bool, str]:
        """Aloca (ou cicla) o próximo Pokémon compatível do PC Box / equipe na estação."""
        st = ensure_state(g.progress)
        cands = compatible_uids(g.progress, station_id)
        if not cands:
            spec = STATION_BY_ID[station_id]
            return False, f'Nenhum Pokémon compatível para {spec.name}.'
        cur = st['residents'].get(station_id)
        if cur in cands:
            idx = (cands.index(cur) + 1) % len(cands)
            chosen = cands[idx]
        else:
            chosen = cands[0]
        st['residents'][station_id] = chosen
        st['progress'].setdefault(station_id, 0.0)
        g.progress.save()
        self._sync_actors(g)
        name = g.progress.name(chosen)
        spec = STATION_BY_ID[station_id]
        return True, f'{name} alocado em {spec.name}!'

    def buy_decor(self, g, decor_id: str) -> tuple[bool, str]:
        from vale.gameplay import economy
        spec = DECOR_BY_ID.get(decor_id)
        if spec is None:
            return False, 'Decoração inválida.'
        st = ensure_state(g.progress)
        if decor_id in st['decors']:
            return False, f'{spec.name} já instalada no Rancho!'
        if economy.coins(g.progress) < spec.price:
            return False, f'Precisa de {spec.price} moedas para {spec.name}.'
        g.progress.pack[economy.COIN_IDX] -= spec.price
        st['decors'].append(decor_id)
        g.progress.save()
        return True, f'{spec.name} instalada no Rancho! ({spec.desc})'

    def pending_total(self, progress) -> int:
        st = ensure_state(progress)['stock']
        return sum(int(st.get(k, 0)) for k in ('berries', 'shards', 'baits', 'supreme', 'nets', 'coins', 'egg_boost'))

    def collect_all(self, g) -> tuple[bool, str]:
        """Coleta toda a produção acumulada do Rancho para a mochila e converte fragmentos em Pedras!"""
        from vale.gameplay import economy, evolution
        st = ensure_state(g.progress)
        stock = st['stock']
        parts = []

        berries = int(stock.get('berries', 0))
        if berries > 0:
            g.progress.pack[economy.BERRY_IDX] += berries
            stock['berries'] = 0
            parts.append(f'+{berries} Fruta(s)')

        coins_g = int(stock.get('coins', 0))
        if coins_g > 0:
            g.progress.pack[economy.COIN_IDX] += coins_g
            stock['coins'] = 0
            parts.append(f'+{coins_g}m')

        shards = int(stock.get('shards', 0))
        if shards > 0:
            st['shards_bank'] = int(st.get('shards_bank', 0)) + shards
            stock['shards'] = 0
            forged = 0
            stone_pool = list(evolution.STONES.keys())
            while st['shards_bank'] >= SHARDS_PER_STONE:
                st['shards_bank'] -= SHARDS_PER_STONE
                sid = g.roll.choice(stone_pool)
                g.progress.add_stone(sid, 1)
                forged += 1
            if forged > 0:
                parts.append(f'+{forged} Pedra Elemental!')
            else:
                parts.append(f'+{shards} Frag. ({st["shards_bank"]}/{SHARDS_PER_STONE})')

        baits = int(stock.get('baits', 0))
        if baits > 0:
            g.progress.baits['special'] = int(g.progress.baits.get('special', 0)) + baits
            stock['baits'] = 0
            parts.append(f'+{baits} Isca Esp.')

        sup = int(stock.get('supreme', 0))
        if sup > 0:
            g.progress.baits['supreme'] = int(g.progress.baits.get('supreme', 0)) + sup
            stock['supreme'] = 0
            parts.append(f'+{sup} Isca Sup.')

        nets = int(stock.get('nets', 0))
        if nets > 0:
            g.progress.traps['net'] = int(g.progress.traps.get('net', 0)) + nets
            stock['nets'] = 0
            parts.append(f'+{nets} Rede Elét.')

        egg_b = int(stock.get('egg_boost', 0))
        if egg_b > 0:
            stock['egg_boost'] = 0
            # Acelera ovos ativos na mochila!
            for egg in getattr(g.progress, 'eggs', ()):
                if isinstance(egg, dict) and 'steps' in egg:
                    egg['steps'] = max(0, int(egg['steps']) - egg_b * 120)
            parts.append(f'Energia +{egg_b} (Ovos/Boost)')

        if not parts:
            return False, 'Nada pronto para coletar ainda — aloque Pokémon nas estações!'

        g.progress.save()
        return True, 'Colheita do Rancho: ' + ' • '.join(parts)

    # ---- simulação contínua (funciona em background enquanto você joga!) ----

    def tick(self, g, dt: float):
        if getattr(g, 'legacy', False):
            return
        self.anim_t += dt
        st = ensure_state(g.progress)
        decors = set(st['decors'])
        speed = 1.25 if 'windmill' in decors else 1.0
        stock = st['stock']

        for spec in STATIONS:
            sid = spec.id
            uid = st['residents'].get(sid)
            if not uid or uid not in g.progress.instances:
                continue
            prog = float(st['progress'].get(sid, 0.0)) + dt * speed
            if prog >= CYCLE_SECONDS:
                cycles = int(prog // CYCLE_SECONDS)
                prog -= cycles * CYCLE_SECONDS
                if sid == 'garden':
                    stock['berries'] = int(stock.get('berries', 0)) + cycles * (2 if 'greenhouse' in decors else 1)
                    stock['coins'] = int(stock.get('coins', 0)) + cycles * 35
                elif sid == 'quarry':
                    stock['shards'] = int(stock.get('shards', 0)) + cycles * (2 if 'forge' in decors else 1)
                elif sid == 'generator':
                    stock['egg_boost'] = int(stock.get('egg_boost', 0)) + cycles
                    stock['coins'] = int(stock.get('coins', 0)) + cycles * 45
                elif sid == 'pond':
                    stock['baits'] = int(stock.get('baits', 0)) + cycles
                    stock['nets'] = int(stock.get('nets', 0)) + cycles
                    if 'fountain' in decors:
                        stock['supreme'] = int(stock.get('supreme', 0)) + cycles
            st['progress'][sid] = prog

        if self.open:
            self._sync_actors(g)
            for act in self._actors.values():
                act.walking = True
                act.phase = (act.phase + dt * 4.5) % (2 * pi)
                act.react(dt, False, 1.0)

    # ---- tela interativa do Rancho Vivo (1100 × 660 lógico) -----------------

    def _bg(self) -> pg.Surface | None:
        if not hasattr(self, '_bg_surf'):
            from vale.paths import ASSETS_DIR
            p = ASSETS_DIR / 'ui' / 'ranch_bg.png'
            self._bg_surf = pg.image.load(str(p)).convert() if p.exists() else None
        return self._bg_surf

    def draw_screen(self, s, g):
        if not self.open:
            return
        from vale.gameplay import economy, party
        from vale.ui import interface as ux

        st = ensure_state(g.progress)
        decors = set(st['decors'])
        t = self.anim_t

        # 1. Cenário ilustrado do Rancho Vivo em tela cheia
        bg = self._bg()
        if bg is not None:
            s.blit(bg, (0, 0))
        else:
            s.fill(C('1c3124'))

        # Vinheta sutil no topo e base para máxima legibilidade da UI translúcida
        top_fade = pg.Surface((1100, 74), pg.SRCALPHA)
        top_fade.fill((12, 16, 22, 155))
        s.blit(top_fade, (0, 0))
        bot_fade = pg.Surface((1100, 92), pg.SRCALPHA)
        bot_fade.fill((12, 16, 22, 175))
        s.blit(bot_fade, (0, 568))

        # 2. Barra superior limpa no estilo nativo do Vale (design.py)
        ux.box(s, 18, 12, 1064, 52, 215)
        ux.label(s, 34, 30, 'Rancho Vivo do Vale', 22, ux.GOLD, 'midleft', True)
        gen_tag = '  •  Gerador ativo (-15% Boost)' if has_generator(g.progress) else ''
        ux.label(s, 34, 50, f'Clique nas estações (1–4) para alocar Pokémon do PC Box{gen_tag}', 13, ux.SOFT, 'midleft')
        coins = economy.coins(g.progress)
        ux.label(s, 1066, 30, f'{coins} moedas   •   Fragmentos: {st.get("shards_bank", 0)}/{SHARDS_PER_STONE}', 15, ux.PAPER, 'midright', True)
        ux.label(s, 1066, 50, 'Enter: Coletar Tudo   •   5–8: Melhorias   •   Esc: Voltar', 12, ux.MUTED, 'midright')

        # Pontos naturais do mapa onde cada Pokémon passeia + posição do cartão flutuante
        zone_spots = {
            'garden':    (265, 225, 90, 92),
            'quarry':    (825, 210, 680, 92),
            'generator': (285, 430, 90, 488),
            'pond':      (805, 455, 680, 488),
        }

        # 3. Residentes vivos caminhando sobre o cenário + cartões flutuantes translúcidos
        for i, spec in enumerate(STATIONS):
            rx, ry, rw, rh = spec.area
            r = pg.Rect(rx, ry, rw, rh)
            hov = r.collidepoint(g.cursor)
            uid = st['residents'].get(spec.id)
            wx, wy, cx, cy = zone_spots[spec.id]

            # Destaque sutil no chão apenas ao passar o mouse
            if hov:
                hl = pg.Surface((rw, rh), pg.SRCALPHA)
                col = pg.Color('#' + spec.color)
                pg.draw.rect(hl, (col.r, col.g, col.b, 26), (0, 0, rw, rh), border_radius=12)
                pg.draw.rect(hl, (col.r, col.g, col.b, 175), (0, 0, rw, rh), 2, border_radius=12)
                s.blit(hl, (rx, ry))

            # Brilho discreto das melhorias instaladas na zona
            if spec.id == 'garden' and 'greenhouse' in decors:
                gl = pg.Surface((96, 44), pg.SRCALPHA)
                pg.draw.ellipse(gl, (110, 245, 164, round(38 + 20 * sin(t * 4))), (0, 0, 96, 44))
                s.blit(gl, (wx - 48, wy - 20))
            elif spec.id == 'quarry' and 'forge' in decors:
                gl = pg.Surface((96, 44), pg.SRCALPHA)
                pg.draw.ellipse(gl, (255, 148, 87, round(44 + 22 * sin(t * 5))), (0, 0, 96, 44))
                s.blit(gl, (wx - 48, wy - 20))
            elif spec.id == 'pond' and 'fountain' in decors:
                gl = pg.Surface((110, 48), pg.SRCALPHA)
                pg.draw.ellipse(gl, (126, 240, 255, round(42 + 22 * sin(t * 4.5))), (0, 0, 110, 48), 2)
                s.blit(gl, (wx - 55, wy - 22))

            # Pokémon real caminhando no pasto/horta/pedreira/lago
            if uid and uid in self._actors:
                act = self._actors[uid]
                im, _ = act.pose(t)
                inst = g.progress.instance(uid)
                if inst.shiny:
                    from vale.engine import shiny as shiny_fx
                    im = shiny_fx.recolor_shiny(im, g.progress.form_of(uid))
                walk_x = wx + round(28 * sin(t * 1.25 + i * 1.4))
                walk_y = wy + round(8 * cos(t * 1.9 + i))
                # Sombra suave no chão
                sh = pg.Surface((52, 18), pg.SRCALPHA)
                pg.draw.ellipse(sh, (16, 20, 14, 125), (0, 0, 52, 18))
                s.blit(sh, (walk_x - 26, walk_y - 7))
                s.blit(im, im.get_rect(midbottom=(walk_x, walk_y + 4)))

            # Cartão compacto e elegante da estação (estilo ux.box nativo)
            cw, ch = 330, 58
            card_r = pg.Rect(cx, cy, cw, ch)
            ux.box(s, card_r.x, card_r.y, card_r.w, card_r.h, 224 if (uid or hov) else 192)
            pg.draw.rect(s, C(spec.color if (uid or hov) else ux.EDGE), card_r, 2 if hov else 1)
            s.fill(C(spec.color), (card_r.x, card_r.y, 4, card_r.h))

            if uid and uid in g.progress.instances:
                inst = g.progress.instance(uid)
                pic = party.portrait(g.progress.form_of(uid), 'circle', 40, inst.shiny)
                s.blit(pic, (card_r.x + 10, card_r.y + 9))
                tx = card_r.x + 58
                ux.label(s, tx, card_r.y + 15, f'{i + 1}. {spec.name}', 14, spec.color, 'midleft', True)
                ux.label(s, card_r.right - 10, card_r.y + 15, g.progress.name(uid), 13, ux.GOLD if inst.shiny else ux.PAPER, 'midright', True)
                ux.label(s, tx, card_r.y + 32, ux.clip(spec.reward_desc, cw - 72, 12), 12, ux.SOFT, 'midleft')
                prog = float(st['progress'].get(spec.id, 0.0))
                ratio = max(0.0, min(1.0, prog / CYCLE_SECONDS))
                ux.meter(s, tx, card_r.bottom - 12, cw - 70, 6, ratio, spec.color)
            else:
                ux.label(s, card_r.x + 14, card_r.y + 17, f'{i + 1}. {spec.name}', 15, spec.color, 'midleft', True)
                ux.label(s, card_r.x + 14, card_r.y + 37, f'Clique ou aperte {i + 1} para alocar Pokémon', 12, ux.MUTED, 'midleft')

        # 4. Dock inferior translúcido: 4 Melhorias + Botão Coletar Tudo
        for i, dec in enumerate(DECORS):
            dr = decor_rect(i)
            owned = dec.id in decors
            hov = dr.collidepoint(g.cursor)
            ux.box(s, dr.x, dr.y, dr.w, dr.h, 224 if (owned or hov) else 200)
            pg.draw.rect(s, C(dec.color if (owned or hov) else ux.EDGE), dr, 2 if hov else 1)
            ux.label(s, dr.x + 10, dr.y + 16, f'{i + 5}. {dec.name}', 13, dec.color if owned else ux.PAPER, 'midleft', True)
            sub = 'Instalada' if owned else ux.clip(f'{dec.price}m • {dec.desc}', dr.w - 20, 11)
            ux.label(s, dr.x + 10, dr.y + 35, sub, 11, ux.JADE if owned else ux.SOFT, 'midleft', owned)

        cr = collect_rect()
        pend = self.pending_total(g.progress)
        hov_c = cr.collidepoint(g.cursor)
        ux.box(s, cr.x, cr.y, cr.w, cr.h, 236)
        pg.draw.rect(s, C(ux.JADE if pend > 0 else (ux.GOLD if hov_c else ux.EDGE)), cr, 2)
        ux.label(s, cr.centerx, cr.y + 18, 'Coletar Tudo (Enter)', 15, ux.JADE if pend > 0 else ux.PAPER, 'center', True)
        ux.label(s, cr.centerx, cr.y + 37, f'{pend} item(ns) pronto(s)' if pend > 0 else 'Produzindo recursos...', 12, ux.SOFT if pend > 0 else ux.MUTED, 'center')

        if self.notice and self.anim_t < self.notice_until:
            ux.toast(s, self.notice, 558)

    def key(self, g, k: int) -> bool:
        if not self.open:
            return False
        if k in (pg.K_ESCAPE, pg.K_QUOTE):
            self.open = False
            g.audio('dismiss')
            return True
        if k in (pg.K_RETURN, pg.K_KP_ENTER):
            ok, info = self.collect_all(g)
            self._say(g, info)
            g.audio('won' if ok else 'dismiss')
            return True
        if pg.K_1 <= k <= pg.K_4:
            spec = STATIONS[k - pg.K_1]
            ok, info = self.assign_next(g, spec.id)
            self._say(g, info)
            g.audio('lock' if ok else 'dismiss')
            return True
        if pg.K_5 <= k <= pg.K_8:
            dec = DECORS[k - pg.K_5]
            ok, info = self.buy_decor(g, dec.id)
            self._say(g, info)
            g.audio('won' if ok else 'dismiss')
            return True
        return True

    def click(self, g, q: V, button: int) -> bool:
        if not self.open or button != 1:
            return False
        for spec in STATIONS:
            if pg.Rect(*spec.area).collidepoint(q):
                ok, info = self.assign_next(g, spec.id)
                self._say(g, info)
                g.audio('lock' if ok else 'dismiss')
                return True
        for i, dec in enumerate(DECORS):
            if decor_rect(i).collidepoint(q):
                ok, info = self.buy_decor(g, dec.id)
                self._say(g, info)
                g.audio('won' if ok else 'dismiss')
                return True
        if collect_rect().collidepoint(q):
            ok, info = self.collect_all(g)
            self._say(g, info)
            g.audio('won' if ok else 'dismiss')
            return True
        return True


def decor_rect(i: int) -> pg.Rect:
    return pg.Rect(18 + i * 208, 594, 200, 52)


def collect_rect() -> pg.Rect:
    return pg.Rect(854, 594, 228, 52)


def hud_button_rect(g) -> pg.Rect:
    """Botão `Rancho` integrado na barra única de utilidades (sem sobrepor o Registro)."""
    from vale.gameplay import camp as camp_mod
    cr = camp_mod.camp_button_rect(g)
    return pg.Rect(cr.right + 4, cr.y, 64, 22)


def draw_hud_button(s, g):
    if getattr(g, 'legacy', False) or g.area or g.room or g.attempt or g.bag or g.hidden or not g.book_mode:
        return
    from vale.ui import interface as ux
    r = hud_button_rect(g)
    pend = g.ranch.pending_total(g.progress)
    over = r.collidepoint(g.cursor)
    ux.box(s, r.x, r.y, r.w, r.h, 212 if (pend > 0 or over) else 188)
    if pend > 0 or over:
        pg.draw.rect(s, C(ux.JADE if pend > 0 else ux.GOLD), r, 1)
    lbl = f'Rancho {pend}' if pend > 0 else 'Rancho'
    ux.label(s, r.centerx, r.centery, lbl, 11, ux.JADE if pend > 0 else ux.SOFT, 'center', pend > 0)
