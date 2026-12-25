"""Per-individual progression, 6-slot party and 4 PC Boxes.

Supports both v2 individual-instance saves and legacy v1 saves transparently.
"""
from dataclasses import asdict, dataclass
from pathlib import Path
from random import Random
import json
from vale.catalog import get_catalog
from vale.gameplay import breeding, gear
from vale.gameplay.contracts import Journal
from vale.gameplay.pokemon import (
    MAX_PARTY,
    NUM_BOXES,
    BOX_CAPACITY,
    clean_name,
    PokemonInstance,
    default_ivs,
    line_for_species,
    roll_wild_traits,
    xp_for_level,
)


@dataclass(frozen=True)
class Line:
    start: int
    forms: tuple
    lessons: tuple


from vale.gameplay.session import clean
_cat = get_catalog()
STARTERS = ("pikachu", "charmander", "squirtle", "bulbasaur")
START_LEVEL = 5
KANTO_WATER = tuple(tuple(pair) for pair in _cat.evolution_chains['kanto_water'])
LINES = {
    key: Line(
        cfg['start'],
        tuple(tuple(pair) for pair in (_cat.evolution_chains[cfg['chain']] if 'chain' in cfg else cfg['forms'])),
        tuple(tuple(pair) for pair in cfg['lessons']),
    )
    for key, cfg in _cat.partner_lines.items()
}


def stage_for(level, forms=KANTO_WATER):
    if level < 1:
        raise ValueError('Nível inválido')
    return next(name for minimum, name in reversed(forms) if minimum <= level)


class Growth:
    def __init__(self, path=None, data=None, sink=None):
        """`data` e `sink` são do mundo online: o personagem vem do servidor e volta para ele."""
        self.path = Path(path) if path else None
        self.sink = sink
        self.key = 'blastoise'
        self.instances: dict[str, PokemonInstance] = {
            'blastoise': PokemonInstance('blastoise', 'blastoise', 0, dict(default_ivs(18), hp=15, speed=15), 'Firme', False, None, None, 'Inicial'),
            'squirtle': PokemonInstance('squirtle', 'squirtle', 0, default_ivs(15), 'Modesto', False, None, None, 'Inicial'),
        }
        self.party_uids: list[str] = ['blastoise', 'squirtle']
        self.total = dict.fromkeys(LINES, 0)
        self.stored: set[str] = set()
        self.pack = get_catalog().starting_pack
        self.vault = [0] * len(self.pack)
        self.selected_ball = 'pokeball'
        self.stones: dict[str, int] = {}
        self.fishing_lv: int = 1
        self.fishing_xp: int = 0
        self.selected_bait: str = 'simple'
        self.baits: dict[str, int] = {'special': 2, 'supreme': 0}
        self.tms: dict[str, int] = {}
        self.traps: dict[str, int] = {'net': 2, 'smoke': 2}
        self.ranch: dict = {}
        self.respawns = {}
        self.cleared = set()
        self.badges: list[str] = []
        self.seen: set[str] = set()
        self.caught: set[str] = set()
        self.session: dict = {}
        self.nursery: dict = {}         # par na creche, ver breeding.py
        self.eggs: list[dict] = []
        self.claimed: set[str] = set()  # objetivos com prêmio recebido
        self.lesson: int | None = None
        self.crystal_loot = False
        self.starter = None
        self.journal = Journal()
        self.delivered = False
        self.error = False
        self._load_failed = False

        if data is not None or self.path and self.path.exists():
            try:
                data = data or json.loads(self.path.read_text(encoding='utf-8'))
                if data.get('version') == 2 and isinstance(data.get('instances'), list):
                    self._load_v2(data)
                    timers = data.get("respawns", {})
                    if isinstance(timers, dict):
                        self.respawns = {k:v for k,v in timers.items() if type(v) in (float,int) and 0 < v < 10**11}
                    self.journal = Journal.load(data.get("journal"))
                    self.cleared = set(data.get("cleared", []))
                    self.badges = [b for b in dict.fromkeys(data.get("badges", [])) if isinstance(b, str)]
                    for field in ('seen', 'caught'):
                        raw = data.get(field)
                        if isinstance(raw, list):
                            setattr(self, field, {q for q in raw if isinstance(q, str) and q in _cat.species})
                    self.session = clean(data.get("session"))
                    eggs, rest = data.get('eggs'), data.get('nursery')
                    self.eggs = [dict(q) for q in eggs if breeding.good_egg(q)][:breeding.CARRY] if isinstance(eggs, list) else []
                    self.nursery = dict(rest) if breeding.good_nursery(rest, self.stored) else {}
                    done = data.get('claimed')
                    self.claimed = {q for q in done if isinstance(q, str)} if isinstance(done, list) else set()
                    lesson = data.get("lesson")
                    self.lesson = lesson if type(lesson) is int and 0 <= lesson < 7 else None
                    self.starter = data.get("starter")
                    self.delivered = data.get("delivered") is True
                    self.crystal_loot = data.get("crystal_loot") is True
                else:
                    self._load_v1(data)
            except (OSError, ValueError, KeyError, TypeError):
                self._load_failed = True
                self.error = True
        self.refresh()

    @classmethod
    def begin(cls, path, starter, sink=None):
        if starter not in STARTERS:
            raise ValueError("Parceiro inicial inválido")
        g = cls()
        g.path = Path(path) if path else None
        g.sink = sink
        g.starter = g.key = starter
        g.lesson = 0
        xp = xp_for_level(START_LEVEL)
        g.instances = {starter: PokemonInstance(starter, starter, xp, default_ivs(15),
                                               'Dócil', captured_at='Praça de Pallet')}
        g.party_uids = [starter]
        g.pack = get_catalog().journey_pack
        g.baits['special'] = 0
        g.total = {starter: xp}
        g.seen, g.caught = set(), set()
        g.refresh()
        g.save()
        return g

    def _load_v1(self, data: dict):
        if data['partner'] not in LINES:
            data['partner'] = 'blastoise'
        if not isinstance(data['xp'], dict) or data['partner'] not in data['xp']:
            raise ValueError('XP inválido')
        for key in LINES:
            n = data['xp'].get(key, 0)
            if type(n) != int or not 0 <= n <= 1_000_000:
                raise ValueError('Valor de XP inválido')
        has_stantler = bool(data.get('captured', False) or data['partner'] == 'stantler')
        self.total.update({k: data['xp'].get(k, 0) for k in LINES})
        self.instances['blastoise'].xp_total = self.total['blastoise']
        self.instances['squirtle'].xp_total = self.total['squirtle']
        if has_stantler:
            self.instances['stantler'] = PokemonInstance('stantler', 'stantler', self.total.get('stantler', 0), default_ivs(15), 'Alegre', False, None)
            if 'stantler' not in self.party_uids:
                self.party_uids.append('stantler')
        self.key = data['partner']
        raw_stored = set(data.get('stored', [])) & set(self.instances.keys()) - {self.key}
        self.stored = set()
        for uid in raw_stored:
            self.instances[uid].box = 0
            self.stored.add(uid)
            if uid in self.party_uids:
                self.party_uids.remove(uid)
        defaults = get_catalog().starting_pack
        for field in ('pack', 'vault'):
            items = data.get(field, getattr(self, field))
            if not isinstance(items, list) or not 5 <= len(items) <= len(defaults) or not all(type(v) == int and v >= 0 for v in items):
                raise ValueError('Inventário inválido')
            padded = list(items)
            if len(padded) < len(defaults):
                padded += defaults[len(padded):] if field == 'pack' else [0] * (len(defaults) - len(padded))
            setattr(self, field, padded)

    def _load_v2(self, data: dict):
        loaded: dict[str, PokemonInstance] = {}
        for item in data['instances']:
            inst = PokemonInstance.from_dict(item)
            if inst.line in LINES:
                loaded[inst.uid] = inst
        if not loaded:
            raise ValueError('Sem instâncias válidas')
        self.instances = loaded
        self.total = {uid: inst.xp_total for uid, inst in loaded.items()}
        for k in LINES:
            self.total.setdefault(k, 0)
        party_raw = [uid for uid in data.get('party', []) if uid in self.instances][:MAX_PARTY]
        self.stored = set()
        for uid, inst in self.instances.items():
            if inst.box is not None and uid not in party_raw:
                self.stored.add(uid)
            elif uid not in party_raw and len(party_raw) < MAX_PARTY:
                inst.box = None
                party_raw.append(uid)
            elif uid not in party_raw:
                inst.box = inst.box if inst.box is not None else 0
                self.stored.add(uid)
            else:
                inst.box = None
        if not party_raw:
            first_uid = next(iter(self.instances))
            self.instances[first_uid].box = None
            self.stored.discard(first_uid)
            party_raw = [first_uid]
        self.party_uids = party_raw
        partner = data.get('partner')
        self.key = partner if partner in self.party_uids else self.party_uids[0]
        defaults = get_catalog().starting_pack
        for field in ('pack', 'vault'):
            items = data.get(field, getattr(self, field))
            if not isinstance(items, list) or not 5 <= len(items) <= len(defaults) or not all(type(v) == int and v >= 0 for v in items):
                raise ValueError('Inventário inválido')
            padded = list(items)
            if len(padded) < len(defaults):
                padded += defaults[len(padded):] if field == 'pack' else [0] * (len(defaults) - len(padded))
            setattr(self, field, padded)
        sb = data.get('selected_ball', 'pokeball')
        if sb in self.ball_indices():
            self.selected_ball = sb
        raw_stones = data.get('stones')
        if isinstance(raw_stones, dict):
            from vale.gameplay.evolution import STONES
            self.stones = {k: int(v) for k, v in raw_stones.items() if k in STONES and type(v) == int and v > 0}
        flv = data.get('fishing_lv', 1)
        if type(flv) == int and flv >= 1:
            self.fishing_lv = flv
        fxp = data.get('fishing_xp', 0)
        if type(fxp) == int and fxp >= 0:
            self.fishing_xp = fxp
        sbait = data.get('selected_bait', 'simple')
        if sbait in ('simple', 'special', 'supreme'):
            self.selected_bait = sbait
        raw_baits = data.get('baits')
        if isinstance(raw_baits, dict):
            self.baits = {
                k: max(0, int(raw_baits.get(k, 0)))
                for k in ('special', 'supreme')
            }
        raw_tms = data.get('tms')
        if isinstance(raw_tms, dict):
            from vale.gameplay.tms import TMS
            self.tms = {k: int(v) for k, v in raw_tms.items() if k in TMS and type(v) == int and v > 0}
        raw_traps = data.get('traps')
        if isinstance(raw_traps, dict):
            self.traps = {
                k: max(0, int(raw_traps[k])) if type(raw_traps.get(k)) == int else self.traps.get(k, 2)
                for k in ('net', 'smoke')
            }
        raw_ranch = data.get('ranch')
        if isinstance(raw_ranch, dict):
            self.ranch = dict(raw_ranch)

    @property
    def captured(self) -> bool:
        return any(inst.line == 'stantler' for inst in self.instances.values())

    @captured.setter
    def captured(self, val: bool):
        if val:
            if 'stantler' not in self.instances:
                inst = PokemonInstance('stantler', 'stantler', self.total.get('stantler', 0), default_ivs(15), 'Alegre', False, None)
                self.instances['stantler'] = inst
                self.total.setdefault('stantler', inst.xp_total)
                if len(self.party_uids) < MAX_PARTY and 'stantler' not in self.stored:
                    self.party_uids.append('stantler')
                else:
                    box = self._first_open_box()
                    inst.box = box
                    self.stored.add('stantler')
        else:
            st_uids = [u for u, inst in self.instances.items() if inst.line == 'stantler']
            for u in st_uids:
                if u == self.key:
                    continue
                self.instances.pop(u, None)
                self.stored.discard(u)
                if u in self.party_uids:
                    self.party_uids.remove(u)

    def _first_open_box(self) -> int:
        for b in range(NUM_BOXES):
            if len(self.box_uids(b)) < BOX_CAPACITY:
                return b
        return 0

    def _sync_storage(self):
        # Honor direct mutations of self.stored made by legacy tests (e.g., pr.stored.add(key))
        for uid in list(self.stored):
            if uid not in self.instances:
                self.stored.discard(uid)
                continue
            inst = self.instances[uid]
            if inst.box is None:
                inst.box = self._first_open_box()
            if uid in self.party_uids:
                self.party_uids.remove(uid)
        for uid, inst in self.instances.items():
            if uid not in self.stored and inst.box is not None:
                inst.box = None
            if uid not in self.stored and uid not in self.party_uids and len(self.party_uids) < MAX_PARTY:
                self.party_uids.append(uid)
        if not self.party_uids and self.instances:
            first_uid = next(iter(self.instances))
            self.instances[first_uid].box = None
            self.stored.discard(first_uid)
            self.party_uids.append(first_uid)
        if self.key not in self.party_uids:
            self.key = self.party_uids[0]

    def owned_uids(self) -> list[str]:
        return list(self.instances.keys())

    def instance(self, uid: str | None = None) -> PokemonInstance:
        return self.instances[uid or self.key]

    def box_uids(self, box: int) -> list[str]:
        return [uid for uid, inst in self.instances.items() if inst.box == box]

    def _next_uid(self, species: str) -> str:
        if species == 'stantler' and 'stantler' not in self.instances:
            return 'stantler'
        n = 2
        while f'{species}#{n}' in self.instances:
            n += 1
        return f'{species}#{n}'

    def add_captured(
        self,
        species: str,
        level: int,
        *,
        ivs: dict[str, int] | None = None,
        nature: str | None = None,
        shiny: bool = False,
        location: str = 'Pallet • Trilha',
        rng: Random | None = None,
        variant: str | None = None,
    ) -> tuple[str, str]:
        self._sync_storage()
        uid = self._next_uid(species)
        line = line_for_species(species)
        traits = roll_wild_traits(rng, (level, level), shiny_chance=0.0)
        start = min(level, LINES[line].start)
        xp_total = xp_for_level(level, start)
        inst = PokemonInstance(
            uid=uid,
            line=line,
            xp_total=xp_total,
            ivs=dict(ivs) if ivs is not None else traits['ivs'],
            nature=nature or traits['nature'],
            shiny=bool(shiny),
            box=None,
            captured_at=location, start_level=start,
            evolved_form=species if (shiny or variant) else None,
            variant=variant,
        )
        self.instances[uid] = inst
        self.total[uid] = xp_total
        self.register(species)
        if len(self.party_uids) < MAX_PARTY:
            self.party_uids.append(uid)
            dest = 'party'
        else:
            box = self._first_open_box()
            inst.box = box
            self.stored.add(uid)
            dest = f'Box {box + 1}'
        self.save()
        return uid, dest

    def store_to_box(self, uid: str, box: int = 0) -> tuple[bool, str]:
        self._sync_storage()
        if uid not in self.instances:
            return False, 'Pokémon não encontrado.'
        inst = self.instances[uid]
        if inst.box == box and uid in self.stored:
            return False, 'Já está nessa Box.'
        if uid in self.party_uids and len(self.party_uids) <= 1:
            return False, 'Mantenha um parceiro na equipe.'
        if len(self.box_uids(box)) >= BOX_CAPACITY:
            return False, f'Box {box + 1} cheia.'
        if uid in self.party_uids:
            self.party_uids.remove(uid)
        inst.box = max(0, min(NUM_BOXES - 1, int(box)))
        self.stored.add(uid)
        self.save()
        return True, f'Box {inst.box + 1}'

    def withdraw_from_box(self, uid: str) -> tuple[bool, str]:
        self._sync_storage()
        if uid not in self.instances:
            return False, 'Pokémon não encontrado.'
        if uid not in self.stored:
            return False, 'Já está na equipe.'
        if uid in breeding.pair(self):
            return False, 'Está na creche de Viridian.'
        if len(self.party_uids) >= MAX_PARTY:
            return False, 'Equipe cheia (6/6).'
        inst = self.instances[uid]
        inst.box = None
        self.stored.discard(uid)
        if uid not in self.party_uids:
            self.party_uids.append(uid)
        self.save()
        return True, 'Equipe'

    def trade(self, give, get):
        """Aplica uma troca que o servidor já fez."""
        from vale.net.ledger import swap
        new = swap(self.payload(), give, get)
        self.instances = {q['uid']: self.instances.get(q['uid']) or PokemonInstance.from_dict(q) for q in new['instances']}
        self.party_uids, self.stored = new['party'], set(new['stored'])
        for uid in give['mon']:
            self.total.pop(uid, None)
            self.session.get('team', {}).pop(uid, None)
        self.pack[:], self.stones = new['pack'], new['stones']
        self.refresh()
        for q in get['mon']:
            if q['uid'] in self.instances:
                self.register(self.instances[q['uid']].compute(LINES)[3])
        self.save()

    def payload(self):
        self._sync_storage()
        # Keep total synced from instances before writing legacy xp dict
        for uid, inst in self.instances.items():
            self.total[uid] = inst.xp_total
        return {
            'version': 2,
            'journal': asdict(self.journal),
            'starter': self.starter, 'delivered': self.delivered,
            'respawns': self.respawns,
            'cleared': sorted(self.cleared),
            'badges': list(self.badges),
            'seen': sorted(self.seen), 'caught': sorted(self.caught),
            'session': self.session,
            'nursery': dict(self.nursery), 'eggs': [dict(q) for q in self.eggs], 'claimed': sorted(self.claimed),
            'lesson': self.lesson,
            'crystal_loot': self.crystal_loot,
            'partner': self.key,
            'party': list(self.party_uids),
            'instances': [inst.to_dict() for inst in self.instances.values()],
            'xp': {k: int(v) for k, v in self.total.items()},
            'captured': self.captured,
            'stored': sorted(self.stored),
            'pack': list(self.pack),
            'vault': list(self.vault),
            'selected_ball': self.selected_ball,
            'stones': {k: int(v) for k, v in self.stones.items() if v > 0},
            'fishing_lv': int(self.fishing_lv),
            'fishing_xp': int(self.fishing_xp),
            'selected_bait': self.selected_bait,
            'baits': {k: max(0, int(self.baits.get(k, 0))) for k in ('special', 'supreme')},
            'tms': {k: int(v) for k, v in self.tms.items() if v > 0},
            'traps': {k: max(0, int(self.traps.get(k, 0))) for k in ('net', 'smoke')},
            'ranch': dict(self.ranch) if isinstance(self.ranch, dict) else {},
        }

    def save(self):
        if not (self.path or self.sink) or self._load_failed:
            return
        try:
            payload = self.payload()
            if self.sink:
                self.sink(payload)
                return
            tmp = self.path.with_suffix('.tmp')
            tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding='utf-8')
            tmp.replace(self.path)
            self.error = False
        except OSError:
            self.error = True

    @staticmethod
    def ball_indices() -> dict[str, int]:
        return {it['id']: i for i, it in enumerate(get_catalog().items) if it.get('category') == 'ball'}

    def ball_count(self, ball_id: str | None = None) -> int:
        idx = self.ball_indices().get(ball_id or self.selected_ball)
        return self.pack[idx] if idx is not None and idx < len(self.pack) else 0

    def available_balls(self) -> list[str]:
        return [bid for bid, idx in self.ball_indices().items() if idx < len(self.pack) and self.pack[idx] > 0]

    def select_ball(self, ball_id: str) -> bool:
        if ball_id not in self.ball_indices():
            return False
        self.selected_ball = ball_id
        self.save()
        return True

    def cycle_ball(self) -> str:
        from vale.gameplay.capture import BALL_IDS
        order = [b for b in BALL_IDS if b in self.ball_indices()]
        avail = [b for b in order if self.ball_count(b) > 0]
        pool = avail or order
        cur = pool.index(self.selected_ball) if self.selected_ball in pool else -1
        nxt = pool[(cur + 1) % len(pool)]
        self.selected_ball = nxt
        self.save()
        return nxt

    tops = {}       # vida máxima emprestada durante um duelo entre jogadores

    def refresh(self):
        self._sync_storage()
        if self.key not in self.instances:
            self.key = self.party_uids[0]
        # Pull direct mutations of self.total[uid] made by tests into instance.xp_total
        for uid, inst in self.instances.items():
            if uid in self.total and self.total[uid] != inst.xp_total:
                inst.xp_total = max(0, min(1_000_000, int(self.total[uid])))
            else:
                self.total[uid] = inst.xp_total
        inst = self.instances[self.key]
        self.level, self.xp, self.need, self.form, self.skills, self.max_hp = inst.compute(LINES)
        self.max_hp = self.tops.get(self.key, self.max_hp)
        if self.form not in self.caught:
            self.register(*(q.compute(LINES)[3] for q in self.instances.values()))

    def register(self, *species):
        """Capturar ou evoluir conta como visto e capturado, mesmo depois de soltar."""
        self.caught.update(species)
        self.seen.update(species)

    def form_of(self, uid):
        return self.instances[uid].compute(LINES)[3]

    def name(self, uid=None):
        """Apelido, ou o nome da espécie."""
        uid = uid or self.key
        form = self.form if uid == self.key else self.instances[uid].compute(LINES)[3]
        return self.instances[uid].nickname or form.capitalize()

    def rename(self, uid, text):
        nick = clean_name(text)
        if nick and nick.lower() == 'kaio':
            return False, 'Esse nome já é do treinador.'
        self.instances[uid].nickname = nick
        self.save()
        return True, ''

    def release(self, uid):
        """Solta um Pokémon guardado no PC. Parceiros da equipe e o inicial ficam."""
        if uid not in self.instances:
            return False, 'Pokémon não encontrado.'
        if uid == self.starter:
            return False, 'Seu primeiro parceiro fica com você.'
        if uid not in self.stored:
            return False, 'Guarde no PC antes de soltar.'
        if uid in breeding.pair(self):
            return False, 'Está na creche de Viridian.'
        inst_popped = self.instances.pop(uid)
        for held_id in gear.both(inst_popped):
            self.pack[gear.slots()[held_id]] += 1
        self.stored.discard(uid)
        self.total.pop(uid, None)
        self.session.get('team', {}).pop(uid, None)
        self.save()
        return True, ''

    def switch(self):
        self._sync_storage()
        order = list(self.party_uids)
        self.key = order[(order.index(self.key) + 1) % len(order)]
        self.refresh()
        self.save()

    def stone_count(self, stone_id: str) -> int:
        return max(0, int(self.stones.get(stone_id, 0)))

    def add_stone(self, stone_id: str, qty: int = 1):
        from vale.gameplay.evolution import STONES
        if stone_id not in STONES or qty <= 0:
            return
        self.stones[stone_id] = self.stone_count(stone_id) + int(qty)
        self.save()

    def tm_count(self, tm_id: str) -> int:
        return max(0, int(self.tms.get(tm_id, 0)))

    def add_tm(self, tm_id: str, qty: int = 1):
        from vale.gameplay.tms import TMS
        if tm_id not in TMS or qty <= 0:
            return
        self.tms[tm_id] = self.tm_count(tm_id) + int(qty)
        self.save()

    def evolve_with_stone(self, stone_id: str, uid: str | None = None) -> tuple[bool, str, str]:
        """Attempt to evolve `uid` (default active partner) with `stone_id`.

        Returns (ok, old_form_or_error, new_form).
        """
        from vale.gameplay.evolution import STONES, stone_target
        if stone_id not in STONES:
            return False, 'Pedra inválida.', ''
        if self.stone_count(stone_id) <= 0:
            return False, f'Sem {STONES[stone_id]["name"]}.', ''
        target_uid = uid or self.key
        inst = self.instances[target_uid]
        if inst.shiny:
            return False, 'Pokémon Shiny não evoluem.', ''
        _, _, _, cur_form, _, _ = inst.compute(LINES)
        nxt = stone_target(cur_form, stone_id)
        if not nxt:
            return False, f'{cur_form.capitalize()} não evolui com {STONES[stone_id]["name"]}.', ''
        self.stones[stone_id] = self.stone_count(stone_id) - 1
        if self.stones[stone_id] <= 0:
            self.stones.pop(stone_id, None)
        inst.evolved_form = nxt
        self.refresh()
        self.save()
        return True, cur_form, nxt

    def gain(self, amount):
        before = self.form, self.level, self.skills, self.max_hp
        inst = self.instances[self.key]
        if self.level < 100:
            inst.xp_total = min(1_000_000, inst.xp_total + int(amount))
        self.total[self.key] = inst.xp_total
        self.refresh()
        if (not inst.shiny) and not gear.of(gear.both(inst), 'still', False) and self.level > before[1]:
            from vale.gameplay.evolution import resolve_level_form
            evolved = resolve_level_form(self.form, self.level)
            if evolved != self.form:
                inst.evolved_form = evolved
                self.refresh()
        self.save()
        return before

    def bait_count(self, bait_id: str) -> int:
        if bait_id == 'simple':
            return 999
        return max(0, int(self.baits.get(bait_id, 0)))

    def consume_bait(self, bait_id: str) -> bool:
        if bait_id == 'simple':
            return True
        cnt = self.bait_count(bait_id)
        if cnt <= 0:
            return False
        self.baits[bait_id] = cnt - 1
        self.save()
        return True

    def cycle_bait(self) -> tuple[str, str]:
        """Cycle through unlocked & available fishing baits (simple is always available)."""
        from vale.gameplay.fishing import BAIT_IDS, BAITS
        lv = max(1, int(self.fishing_lv))
        pool = [
            bid for bid in BAIT_IDS
            if bid == 'simple' or (self.bait_count(bid) > 0 and lv >= BAITS[bid]['min_lv'])
        ]
        cur = pool.index(self.selected_bait) if self.selected_bait in pool else -1
        nxt = pool[(cur + 1) % len(pool)]
        self.selected_bait = nxt
        self.save()
        qty_txt = '∞' if nxt == 'simple' else str(self.bait_count(nxt))
        return nxt, f"{BAITS[nxt]['name']} equipada ({qty_txt})"
