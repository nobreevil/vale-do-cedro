"""Repeatable field jobs, independent of badges, story and party composition."""

from dataclasses import dataclass, field
from math import isqrt

from vale.gameplay import career


@dataclass(frozen=True)
class Job:
    title: str
    habitat: str
    reward: int
    target: str = ""
    count: int = 3
    stops: tuple = ()
    cells: bool = False     # paradas em casas do Vale, e não na região antiga

    @property
    def goal(self):
        return len(self.stops) or self.count


JOBS = {
    "forest": Job("Stantler", "Bosque da Rota 1  •  Nv. 5–7", 75, "stantler"),
    "quarry": Job("Geodude", "Pedreira da gruta  •  Nv. 12–17", 120, "geodude"),
    "patrol": Job(
        "Ronda de Pallet",
        "Exploração  •  Sem combate",
        110,
        stops=(
            ("Ponte do lago", (685, 83)),
            ("Estrada leste da Rota 1", (2120, 472)),
            ("Volte à ponte do lago", (685, 83)),
        ),
    ),
}


def field_jobs():
    from vale.catalog import get_catalog

    for area in get_catalog().maps.values():
        for spec in area.get("extra_spawns", []):
            if "contract" in spec:
                lo, hi = spec["level_range"]
                name = spec["species"]
                yield spec["id"], Job(
                    name.capitalize(),
                    f"{spec['contract']}  •  Nv. {lo}–{hi}",
                    spec["reward"],
                    name,
                    spec.get("contract_count", 3),
                )


JOBS.update(field_jobs())
# Rondas da região nova. Cada parada fica na trilha, longe dos selvagens agressivos.
JOBS["ronda_floresta"] = Job("Ronda da Floresta", "Rota 2 e Floresta  •  Sem combate", 140, cells=True,
                             stops=(("Rota 2", (43, -25)), ("Floresta de Viridian", (30, -36)), ("Encostas da Rota 2", (13, -47))))
JOBS["ronda_rota3"] = Job("Ronda da Rota 3", "Pewter ao Sopé  •  Sem combate", 160, cells=True,
                          stops=(("Entrada da Rota 3", (40, -55.5)), ("Portal do Monte Lua", (54, -65.8)), ("Volte à entrada da Rota 3", (40, -55.5))))
JOBS["ronda_lua"] = Job("Ronda dos braseiros", "Trilha do Monte Lua  •  Sem combate", 200, cells=True,
                        stops=(("Primeira galeria", (80, -41.4)), ("Lago subterrâneo", (86.7, -53)), ("Salão da Lua", (82.3, -64))))
JOBS["ronda_rota4"] = Job("Ronda da Rota 4", "Monte Lua a Cerulean  •  Sem combate", 190, cells=True,
                          stops=(("Boca do Monte Lua", (-10, 65)), ("Curva da Rota 4", (-4, 68.8)), ("Entrada de Cerulean", (7.5, 67))))
JOBS["ronda_ponte"] = Job("Ronda da ponte", "Cerulean à Casa do Bill  •  Sem combate", 210, cells=True,
                          stops=(("Ponte Nugget", (52, 58.4)), ("Placa da Rota 25", (66, 61)), ("Porta do Bill", (71.4, 61.6))))
JOBS["ronda_sul"] = Job("Ronda das rotas do sul", "Rotas 5 e 6  •  Sem combate", 220, cells=True,
                        stops=(("Rota 5", (25, 88.5)), ("Portão de Saffron", (32, 95.5)), ("Rota 6", (28.4, 100))))
JOBS["ronda_porto"] = Job("Ronda do cais", "Porto de Vermilion  •  Sem combate", 230, cells=True,
                          stops=(("Praça do farol", (24, 117)), ("Cais dos guindastes", (32, 125.4)), ("Escada do S.S. Anne", (25, 136.2))))
JOBS["fishing"] = Job("Poliwag", "Pesca no lago  •  Nv. 7–12", 100, "poliwag", 2)


GEAR_CHANCE = .35      # Alfas e chefes podem deixar um item equipável


def hunt_xp(level):
    """Do 18 em diante o ganho cresce devagar, para os níveis altos serem uma jornada."""
    return 36 + 3 * max(0, min(level, 18) - 7) + max(0, level - 18) // 4


def worth(mine, level):
    """Caçar muito abaixo do próprio nível rende menos, para valer a pena procurar a próxima hunt."""
    return max(.3, 1 - .08 * max(0, mine - level - 4))


@dataclass
class Journal:
    active: str = ""
    counts: dict = field(default_factory=dict)
    finished: int = 0
    xp: int = 0
    vocation: str = ""
    craft: str = ""
    practice: dict = field(default_factory=dict)      # prática por ofício, ver career.py

    @classmethod
    def load(cls, raw):
        if not isinstance(raw, dict):
            return cls()

        def natural(value):
            return value if type(value) is int and value >= 0 else 0

        def pick(value, table):
            return value if any(value == q.key for q in table) else ""

        done = raw.get("practice") if isinstance(raw.get("practice"), dict) else {}
        counts = raw.get("counts")
        active = raw.get("active")
        return cls(
            active if isinstance(active, str) and active in JOBS else "",
            (
                {
                    key: min(job.goal, natural(counts.get(key)))
                    for key, job in JOBS.items()
                }
                if isinstance(counts, dict)
                else {}
            ),
            natural(raw.get("finished")),
            natural(raw.get("xp")),
            pick(raw.get("vocation"), career.VOCATIONS),
            pick(raw.get("craft"), career.CRAFTS),
            {q.key: min(career.STEPS[-1], natural(done.get(q.key))) for q in career.CRAFTS if natural(done.get(q.key))},
        )

    @property
    def level(self):
        # Same curve as a level-one partner, independently of swaps.
        return 1 + (isqrt(81 + 4 * self.xp // 10) - 9) // 2

    def record(self, species, count=1):
        job = JOBS.get(self.active)
        if not job or job.target != species:
            return False
        old = self.counts.get(self.active, 0)
        self.counts[self.active] = min(job.goal, old + count)
        return old != self.counts[self.active]

    def next_stop(self):
        job = JOBS.get(self.active)
        i = self.counts.get(self.active, 0)
        if job and i < len(job.stops):
            return job.stops[i]

    def select(self, key):
        if key not in JOBS:
            return 0
        job = JOBS[key]
        if self.counts.get(key, 0) == job.goal:
            self.counts[key] = 0
            if self.active == key:
                self.active = ""
            self.finished += 1
            return job.reward
        self.active = "" if key == self.active else key
        return 0


def patrol(g):
    journal = g.progress.journal
    stop = journal.next_stop()
    from vale.world import vale
    if stop and JOBS[journal.active].cells:
        if not vale.here(g.pos):
            return
        stop = (stop[0], vale.point(*stop[1]))
    elif stop and vale.here(g.pos):
        stop = (stop[0],vale.point(50 if journal.counts.get('patrol',0)==1 else 31,16))
    if not stop or g.pos.distance_to(stop[1]) > 85:
        return
    if journal.record(""):
        g.progress.save()
        nxt = journal.next_stop()
        g.msg(
            "Ronda   •   " + nxt[0]
            if nxt
            else "Ronda concluída   •   L para receber a recompensa"
        )
        g.audio("tick")


def encounter(g):
    # Releasing a defeated target restores g.foe to the primary forest encounter.
    species, level, _, _, shiny, _ = g.target_info()
    sp = g.spawns.selected
    return (
        species,
        level,
        shiny,
        bool(getattr(sp, "is_boss", False) or getattr(sp, "titan", False)),
        getattr(sp, "boss_stone", None),
        g.foe.copy(),
    )


def victory(g, target, count=1, share=1., helped=True):
    """`share` e `helped` são do grupo online: parte da experiência e se lutou ou só acompanhou."""
    if g.legacy:
        g.earn(60 * count)
        return
    species, level = target[0], target[1]
    if g.duel:
        # Pokémon de treinador rende experiência, sem saque nem contrato.
        g.earn(round(hunt_xp(level) * 1.5))
        return
    site = target[5] if len(target) > 5 else g.foe
    foe_shiny = bool(target[2]) if len(target) > 2 else False
    is_boss = bool(target[3]) if len(target) > 3 else False
    boss_stone = target[4] if len(target) > 4 else None
    journal = g.progress.journal
    changed = journal.record(species, count)
    from vale.gameplay import boss, capture, economy, evolution, gear
    from pygame import Vector2 as V

    chain = int(getattr(g, "catch_chain", 0))
    cb = capture.chain_bonuses(chain)
    xp_gain = round(hunt_xp(level) * count * cb["xp_mult"] * (2.0 if is_boss else 1.0) * share * worth(g.progress.level, level))
    xp_gain = round(xp_gain * career.skill(journal, 'criador'))
    g.earn(xp_gain)
    if helped:
        career.learn(g, 'criador', count)
        from vale.gameplay import stories
        stories.victory(g, species, count)
    if helped and hasattr(g, "loot"):
        for _ in range(max(1, int(count))):
            drop = economy.roll_loot(site, level, g.t, shiny=foe_shiny, rng=g.roll)
            if is_boss:
                drop.coins *= 3
                drop.items.append((economy.POTION_IDX, 1))
                drop.items.append((economy.POKEBALL_IDX, 1))
                if g.roll.random() < GEAR_CHANCE:
                    drop.items.append((g.roll.choice([i for k, i in gear.slots().items() if not gear.of(k, 'mega', None)]), 1))
                if not g.net and (found := boss.mega_drop(species, g.roll)):
                    drop.items.append((gear.slots()[found], 1))
                    g.popup(site + V(0, -128), f'{gear.name(found)}!', 'ffe9a6', 22, 2.)
            g.loot.append(drop)
    dropped = None
    for _ in range(max(1, int(count)) if helped else 0):
        st = None
        if is_boss:
            st = boss.boss_stone_drop(boss_stone, shiny=foe_shiny, rng=g.roll)
        if st is None:
            st = evolution.roll_stone_drop(
                species, shiny=foe_shiny, rng=g.roll, bonus_chance=cb["stone_bonus"]
            )
        if st:
            g.progress.add_stone(st, 1)
            dropped = st
    if dropped:
        cfg = evolution.STONES[dropped]
        g.audio("won")
        g.popup(site + V(0, -104), f"+1 {cfg['name']}!", cfg["color"], 19, 1.8)
        g.msg(f"Drop raro!   +1 {cfg['name']}!")
    elif is_boss:
        g.audio("won")
        g.msg(
            f"{'Chefe' if g.net and boss_stone is None else 'Alfa'} {species.capitalize()} derrotado!   +{xp_gain} XP   •   Loot triplicado!"
        )
    elif changed:
        n = journal.counts[journal.active]
        total = JOBS[journal.active].goal
        g.msg(
            f"{species.capitalize()}   {n}/{total}"
            + ("   •   L para receber a recompensa" if n == total else "")
        )
