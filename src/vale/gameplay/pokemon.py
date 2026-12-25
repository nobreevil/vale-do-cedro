"""Individual Pokémon instance model with IVs, natures, shiny flag, XP and PC Box slot."""
from dataclasses import dataclass, field
from random import Random
from vale.catalog import get_catalog
from vale.gameplay import gear

MAX_PARTY = 6
NUM_BOXES = 4
BOX_CAPACITY = 20

STAT_KEYS = ('hp', 'atk', 'def', 'sp_atk', 'sp_def', 'speed')

# Classic natures in PT-BR: name -> (boost_stat, drop_stat) or None for neutral
NATURES = {
    'Dócil': None,
    'Firme': ('atk', 'sp_atk'),
    'Bravo': ('atk', 'speed'),
    'Audacioso': ('def', 'atk'),
    'Modesto': ('sp_atk', 'atk'),
    'Alegre': ('speed', 'sp_atk'),
    'Tímido': ('speed', 'atk'),
    'Calmo': ('sp_def', 'atk'),
    'Sereno': ('sp_def', 'sp_atk'),
    'Cauteloso': ('def', 'sp_atk'),
}
NATURE_NAMES = tuple(NATURES.keys())


def clean_name(raw) -> str | None:
    """Apelido de até 12 letras visíveis, ou None."""
    if not isinstance(raw, str):
        return None
    return ' '.join(''.join(c for c in raw if c.isprintable()).split())[:12].strip() or None


def line_for_species(species: str) -> str:
    return 'squirtle' if species in ('wartortle','blastoise') else species


def xp_for_level(level: int, start_level: int = 1) -> int:
    steps = max(0, int(level) - int(start_level))
    return sum(100 + 20 * i for i in range(steps))


def default_ivs(val: int = 15) -> dict[str, int]:
    return {k: int(val) for k in STAT_KEYS}


# Shiny: raro, forte e difícil de capturar. O jogo e o servidor usam estes números.
SHINY_WILD = 1 / 3000       # a cada selvagem que volta ao mapa, nunca ao abrir o jogo
SHINY_EGG = 1 / 1000
SHINY_POWER = 1.2           # vida e atributos de um indivíduo Shiny
SHINY_IV = 20               # menor IV


def roll_wild_traits(rng: Random | None = None, level_range: tuple[int, int] = (14, 18), shiny_chance: float = SHINY_WILD) -> dict:
    r = rng or Random()
    lo, hi = int(level_range[0]), int(level_range[1])
    level = r.randint(lo, hi) if hi >= lo else lo
    shiny = r.random() < shiny_chance
    iv_lo = SHINY_IV if shiny else 0
    ivs = {k: r.randint(iv_lo, 31) for k in STAT_KEYS}
    nature = r.choice(NATURE_NAMES)
    return {'level': level, 'ivs': ivs, 'nature': nature, 'shiny': shiny}


def _stage_for(level: int, forms: tuple) -> str:
    if level < 1:
        raise ValueError('Nível inválido')
    return next(name for minimum, name in reversed(forms) if minimum <= level)


@dataclass
class PokemonInstance:
    uid: str
    line: str
    xp_total: int = 0
    ivs: dict[str, int] = field(default_factory=default_ivs)
    nature: str = 'Dócil'
    shiny: bool = False
    box: int | None = None
    nickname: str | None = None
    captured_at: str = 'Pallet • Trilha'
    start_level: int | None = None
    evolved_form: str | None = None
    held: str | None = None         # item equipado (Slot X / principal), ver gear.py
    held_y: str | None = None       # item utilitário (Slot Y), ver gear.py
    boost: int = 0                  # Máquina de Boost (+0 a +50), ver boost.py
    tms: dict[str, str] = field(default_factory=dict)   # slot_str -> move_id, ver tms.py
    memories: dict[str, int] = field(default_factory=dict)  # Memória de Batalha, ver camp.py
    variant: str | None = None      # Variante Anômala do Vale, ver anomalies.py

    @property
    def iv_avg(self) -> int:
        return round(sum(self.ivs.get(k, 0) for k in STAT_KEYS) / len(STAT_KEYS))

    @property
    def iv_pct(self) -> int:
        return round(sum(self.ivs.get(k, 0) for k in STAT_KEYS) * 100 / (31 * len(STAT_KEYS)))

    def compute(self, lines_map: dict) -> tuple[int, int, int, str, set[int], int]:
        line_cfg = lines_map[self.line]
        xp = max(0, int(self.xp_total))
        level = self.start_level or line_cfg.start
        need = 100
        while xp >= need:
            xp -= need
            level += 1
            need += 20
        if self.evolved_form:
            form = self.evolved_form
        elif self.shiny:
            # Shiny Pokémon do not evolve; preserve their captured/base form
            form = line_cfg.forms[0][1]
        else:
            form = _stage_for(level, line_cfg.forms)
        skills = {0, 1, 2, 3} | {slot for min_lv, slot in line_cfg.lessons if min_lv <= level}
        return level, xp, need, form, skills, self.vitality(level)

    @staticmethod
    def top_hp(level: int) -> int:
        return 66 + min(36, level) + 6 * (level >= 16) + 12 * (level >= 36) + min(180, 6 * max(0, level - 36))

    def vitality(self, level: int) -> int:
        """Vida máxima deste indivíduo. O IV 15 é neutro: cada ponto vale 0,5%."""
        from vale.gameplay import boost as boost_mod, anomalies
        an = anomalies.get_anomaly(self.variant)
        an_hp = an.hp_mult if an is not None else 1.0
        return round(self.top_hp(level) * (1 + .005 * (int(self.ivs.get('hp', 15)) - 15))
                     * gear.of(gear.both(self), 'hp') * boost_mod.hp_mult(self.boost)
                     * (SHINY_POWER if self.shiny else 1) * an_hp)

    def tempo(self) -> float:
        """Multiplica as recargas. O IV 15 é neutro: cada ponto de Velocidade vale 0,5% e a natureza, 5%.

        A velocidade da espécie fica de fora, porque o ritmo dela já está nas recargas dos golpes.
        """
        from vale.gameplay import boost as boost_mod
        mod = NATURES.get(self.nature) or ('', '')
        reflex = 0.92 if int(self.memories.get('perfect_dodges', 0)) >= 2 else 1.0
        return ((1 - .005 * (int(self.ivs.get('speed', 15)) - 15)) * (.95 if mod[0] == 'speed' else 1.05 if mod[1] == 'speed' else 1)
                * gear.of(gear.both(self), 'haste') * boost_mod.tempo_mult(self.boost) * reflex)

    def stat_block(self, level: int, form: str) -> dict[str, int]:
        from vale.gameplay import boost as boost_mod
        base = get_catalog().body(form)['base_stats']
        mod = NATURES.get(self.nature)
        shiny_mult = SHINY_POWER if self.shiny else 1.0
        b_mult = boost_mod.stat_mult(self.boost)
        out = {}
        for k in STAT_KEYS:
            iv = int(self.ivs.get(k, 15))
            if k == 'hp':
                val = int(((2 * base[k] + iv) * level) / 100) + level + 10
            else:
                val = int(((2 * base[k] + iv) * level) / 100) + 5
                if mod:
                    if mod[0] == k:
                        val = int(round(val * 1.1))
                    elif mod[1] == k:
                        val = int(round(val * 0.9))
            out[k] = max(1, int(round(val * shiny_mult * b_mult)))
        return out

    def to_dict(self) -> dict:
        data = {
            'uid': self.uid,
            'line': self.line,
            'xp_total': int(self.xp_total),
            'ivs': {k: int(self.ivs.get(k, 15)) for k in STAT_KEYS},
            'nature': self.nature,
            'shiny': bool(self.shiny),
            'box': self.box,
            'nickname': self.nickname,
            'captured_at': self.captured_at,
            'start_level': self.start_level,
        }
        if self.evolved_form:
            data['evolved_form'] = self.evolved_form
        if self.held:
            data['held'] = self.held
        if self.held_y:
            data['held_y'] = self.held_y
        if self.boost > 0:
            data['boost'] = int(self.boost)
        if self.tms:
            data['tms'] = dict(self.tms)
        if self.memories:
            data['memories'] = {k: int(v) for k, v in self.memories.items() if int(v) > 0}
        if self.variant:
            data['variant'] = self.variant
        return data

    @classmethod
    def from_dict(cls, data: dict) -> 'PokemonInstance':
        from vale.gameplay import boost as boost_mod, tms as tms_mod, anomalies
        raw_ivs = data.get('ivs') or {}
        ivs = {k: max(0, min(31, int(raw_ivs.get(k, 15)))) for k in STAT_KEYS}
        nature = data.get('nature', 'Dócil')
        if nature not in NATURES:
            nature = 'Dócil'
        box = data.get('box')
        if box is not None:
            box = int(box)
            if not 0 <= box < NUM_BOXES:
                box = 0
        evolved = data.get('evolved_form')
        if evolved is not None and evolved not in get_catalog().species:
            evolved = None
        held = data.get('held') if data.get('held') in gear.slots() else None
        raw_hy = data.get('held_y')
        held_y = raw_hy if (raw_hy in gear.slots() and gear.slot_of(raw_hy) == 'y' and raw_hy != held) else None
        raw_tms = data.get('tms')
        clean_tms = {}
        if isinstance(raw_tms, dict):
            for sk, mv in raw_tms.items():
                if isinstance(sk, str) and sk.isdigit() and 0 <= int(sk) < 10 and mv in tms_mod.TM_BY_MOVE:
                    clean_tms[sk] = mv
                    if len(clean_tms) >= tms_mod.MAX_CUSTOM_SLOTS:
                        break
        raw_mem = data.get('memories')
        clean_mem = {}
        if isinstance(raw_mem, dict):
            for mk, mv in raw_mem.items():
                if isinstance(mk, str) and isinstance(mv, int) and mv > 0:
                    clean_mem[mk] = min(9999, mv)
        raw_var = data.get('variant')
        variant = raw_var if (isinstance(raw_var, str) and raw_var in anomalies.ANOMALY_BY_ID) else None
        return cls(
            uid=str(data['uid']),
            start_level=max(1, min(100, int(data['start_level']))) if data.get('start_level') else None,
            line=str(data['line']),
            xp_total=max(0, min(1_000_000, int(data.get('xp_total', 0)))),
            ivs=ivs,
            nature=nature,
            shiny=bool(data.get('shiny', False)),
            box=box,
            nickname=clean_name(data.get('nickname')),
            captured_at=str(data.get('captured_at', 'Pallet • Trilha')),
            evolved_form=evolved,
            held=held,
            held_y=held_y,
            boost=boost_mod.clamp_boost(data.get('boost', 0)),
            tms=clean_tms,
            memories=clean_mem,
            variant=variant,
        )
