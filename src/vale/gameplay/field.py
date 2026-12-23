"""Field actions belong to an individual form, independent of combat slots."""

import json
import pygame as pg
from pygame import Vector2 as V
from vale.paths import data_path
from vale.world import areas, east, village, vale
from vale.gameplay import flow
from vale.gameplay.combat import fade

ACTIONS = json.loads(data_path("field_actions.json").read_text(encoding="utf8"))
for info in ACTIONS.values():
    info["species"] = frozenset(info["species"].split())
SPEED = {"Ride": 240, "Fly": 285, "Surf": 180}
# Land and water endpoints, in pairs on opposite banks of the Salto.
BANKS = [
    (east.ORIGIN + V(x, y), east.ORIGIN + V(a, b))
    for x, y, a, b in [(520, 699, 637, 705), (965, 707, 794, 737)]
]
NODES = {
    "silva": ("Cut", V(370, 600)),
    "pedra": ("Break", V(930, 655)),
    "cristal": ("Break", east.CAVE + V(401, 345)),
}


BANKS.extend((vale.point(x,y),vale.point(a,y)) for x,y,a in [(25,10,27),(38,10,36),(27,22,29),(37,22,35),(48.3,55.8,50.6),(56.2,55.8,54)])
NODES.update(vale_cut=("Cut",vale.point(39,12)),vale_rock=("Break",vale.point(15,-47)))

def water(q):
    if vale.here(q):return vale.world().material(q)==3 and vale.area(q) is not areas.FORNO    # lá é lava
    x, y = q - east.ORIGIN
    if not 564 <= y <= 962:
        return False
    edges = [
        (564, 700, 835),
        (630, 725, 810),
        (686, 628, 715),
        (725, 638, 809),
        (777, 717, 788),
        (840, 710, 828),
        (923, 713, 820),
        (963, 735, 836),
    ]
    for (a, l, r), (b, m, n) in zip(edges, edges[1:]):
        if a <= y <= b:
            f = (y - a) / (b - a)
            return l + (m - l) * f <= x <= r + (n - r) * f
    return False


def options(sid):
    return [key for key, info in ACTIONS.items() if sid in info["species"]]


def mount_speed(mode, sid):
    """Return per-species movement speed for Ride/Fly/Surf, falling back to SPEED[mode]."""
    info = ACTIONS.get(mode, {})
    return float(info.get("speeds", {}).get(sid, SPEED[mode]))


def action_cooldown(key, sid):
    """Return per-species cooldown (e.g. Teleport psychic tier), falling back to base cooldown."""
    info = ACTIONS[key]
    return float(info.get("cooldowns", {}).get(sid, info["cooldown"]))


class Field:
    def __init__(self, g):
        self.g = g
        self.menu = self.aim = False
        self.mode = self.casting = self.node = None
        self.ready = {}
        self.flash_until = self.blind_until = 0
        self.blind_target = None
        self.since = 0
        self.exiting = False
        self.origin = V()
        self.dest = V()
        self.start_pet = V()
        self.applied = False

    @property
    def busy(self):
        return self.mode or self.casting

    @property
    def age(self):
        return self.g.t - self.since

    @property
    def duration(self):
        return {
            "Teleport": 1.16,
            "Blink": 0.46,
            "Fly": 1.05,
            "Surf": 1.2,
            "Ride": 0.68,
            "Blind": 0.56,
        }.get(self.casting, 0.94)

    @property
    def phase(self):
        return min(1, self.age / self.duration) if self.casting else 1

    @property
    def elevation(self):
        """Vertical offset in pixels shared by the renderer and world snapshots."""
        from math import pi, sin
        if (self.mode or self.casting) != "Fly":
            return 0
        factor = fade(self.phase, 0, 1)
        if self.exiting:
            factor = 1 - factor
        return factor * (64 + 5 * sin(self.g.t * 2 * pi * 2.05 - 0.4))

    def free(self, q):
        from vale.game import walkable

        return (
            walkable(q)
            and not village.threshold(q)
            and all(
                key in self.g.progress.cleared or q.distance_to(pt) > 32
                for key, (_, pt) in NODES.items()
            )
        )

    def allowed(self, q):
        if self.mode == "Surf":
            return water(q)
        if self.mode == "Fly":
            if vale.here(q):return vale.cell(q) in vale.world().tiles and not vale.area(q)
            return 95 < q.x < 2830 and 305 < q.y < 935
        return self.free(q) and not east.roofed(q) and q.y > 100

    def error(self, key):
        g = self.g
        info = ACTIONS[key]
        if not g.life:
            return "Cure seu parceiro no Centro."
        if g.progress.form not in info["species"]:
            return "Incompatível com esta espécie."
        if g.progress.level < info["level"]:
            return f"Nível {info['level']} necessário."
        wait = self.ready.get(key, 0) - g.t
        if wait > 0:
            return f"Recarga de {wait:.1f} s"
        engaged = g.active and g.hp and not g.caught
        if key == "Blind":
            if not engaged or g.herd.selected:
                return "Entre em combate contra um alvo."
            if g.pet.distance_to(g.foe) > 250:
                return "Aproxime o parceiro do alvo."
        elif engaged or g.counter or flow.loaded(g) or g.auto_shots:
            return "Saia do combate primeiro."
        if key in SPEED and (east.roofed(g.pos) or key == "Fly" and east.inside(g.pos) or g.pos.y <= 100):
            return "Use ao ar livre na trilha."
        if key == "Fly" and not vale.here(g.pos) and not 305 < g.pos.y < 935:
            return "Procure a clareira na trilha."
        if key == "Teleport" and not (g.progress.delivered or g.progress.journal.finished or g.progress.journal.level >= 5):
            return "Kaio Nv. 5, um contrato ou a entrega de Lia."
        return ""

    def begin(self, key, target=None):
        g = self.g
        if (
            self.busy
            or g.area
            or g.attempt
            or g.swapping
            or g.growing is not None
            or g.paused
            or g.whiteout_age is not None
        ):
            return
        self.menu = self.aim = False
        problem = self.error(key)
        if problem:
            g.msg(problem)
            return
        self.exiting = False
        self.node = None
        dest = g.pos.copy()
        if key == "Surf":
            bank, dest = min(BANKS, key=lambda pair: g.pos.distance_to(pair[0]))
            if g.pos.distance_to(bank) > 90:
                g.msg(ACTIONS[key]["hint"])
                return
        elif key == "Fly" and not vale.here(g.pos) and not 95 < g.pos.x < 2830:
            g.msg("Procure o centro da trilha.")
            return
        elif key == "Teleport":
            dest = vale.door(vale.nearest(g.pos)[1]) if vale.here(g.pos) else V(693, -298)
        elif key == "Blink":
            if target is None:
                self.aim = True
                return
            dest = V(target)
            if not (
                20 <= dest.distance_to(g.pos) <= 190
                and self.free(dest)
                and east.inside(dest) == east.inside(g.pos)
                and (dest.y < 101) == (g.pos.y < 101)
            ):
                g.msg("Destino inválido. Escolha chão livre na mesma área.")
                return
        elif key in ("Cut", "Break"):
            for id, (kind, q) in NODES.items():
                if (
                    kind == key
                    and id not in g.progress.cleared
                    and q.distance_to(g.pos) <= 123
                    and q.distance_to(g.pet) <= 240
                ):
                    self.node = id
                    g.companion.look(q - g.pet)
                    break
            if not self.node:
                g.msg(ACTIONS[key]["hint"])
                return
        elif key == "Blind":
            self.blind_target = g.wild
        self.start(key, dest)

    def start(self, key, dest):
        g = self.g
        self.casting = key
        self.since = g.t
        self.applied = False
        self.origin = g.pos.copy()
        self.start_pet = g.pet.copy()
        self.dest = dest.copy()
        g.goal = None
        g.hero.walking = g.companion.walking = False
        if key in SPEED:
            if key == "Surf":       # both face the water, or the bank on the way back
                g.hero.facing = round(V(1, 0).angle_to(dest - g.pos) / 45) % 8
            g.companion.facing = g.hero.facing
        g.audio("land" if self.exiting else ACTIONS[key]["sound"])

    def dismount(self):
        g = self.g
        if self.casting:
            return
        dest = g.pos.copy()
        if self.mode == "Surf":
            dest, shore = min(BANKS, key=lambda pair: g.pos.distance_to(pair[1]))
            if g.pos.distance_to(shore) > 110:
                g.msg("Aproxime-se de uma boia para desembarcar.")
                return
        if not self.free(dest):
            g.msg("Pouse em terreno livre.")
            return
        self.exiting = True
        self.start(self.mode, dest)
        self.start_pet = self.companion_spot(dest)

    def consume_blind(self):
        g = self.g
        if self.blind_target is g.wild and g.t < self.blind_until:
            self.blind_until = 0
            g.popup(g.pet - V(0, 88), "ERROU!", "c4a1ff", 22)
            g.audio("m_aqua_tail")
            return True
        return False

    def companion_spot(self, dest):
        for v in (V(-85, 15), V(85, 15), V(0, 80), V(0, -72), V()):
            if self.free(dest + v) and east.inside(dest + v) == east.inside(dest):
                return dest + v
        return dest.copy()

    def place(self):
        g = self.g
        g.pos = self.dest.copy()
        g.footsteps.clear()
        g.pet = self.companion_spot(g.pos)
        g._cam_pos = g._cam_target()
        g.target_locked = False
        if g.spawns.selected:
            g.spawns.release(g)

    def step(self, dt, d):
        g = self.g
        key = self.casting
        if not key and self.mode:
            speed = mount_speed(self.mode, g.progress.form)
            steps = max(1, int(speed * dt / 4) + 1)
            for _ in range(steps):
                g.companion.move(
                    g.pos, d, dt * speed / g.companion.rig.speed / steps, self.allowed
                )
            g.pet = g.pos.copy()
            g.hero.facing = g.companion.facing
            g.companion.react(dt)
            return True
        if not key:
            return False
        u = self.phase
        if key in SPEED:
            g.pos = self.origin.lerp(self.dest, fade(u, 0.15, 0.86))
            g.pet = g.pos.copy()
        if not self.applied and u >= 0.5:
            self.applied = True
            if key in ("Blink", "Teleport"):
                self.place()
                g.audio("release")
            if key == "Flash":
                self.flash_until = g.t + 30
            if key == "Blind":
                self.blind_until = g.t + 5
            if self.node:
                g.progress.cleared.add(self.node)
                item = 3 if key == "Cut" else 4
                g.progress.pack[item] += 1
                g.progress.save()
                g.msg("+1 Fruta" if key == "Cut" else "+1 Moeda")
                g.audio("catch")
        if u >= 1:
            self.casting = None
            self.ready[key] = g.t + action_cooldown(key, g.progress.form)
            if key in SPEED:
                if self.exiting:
                    self.mode = None
                    self.place()
                else:
                    self.mode = key
            self.exiting = False
        return key != "Blind"

    def key(self, k):
        g = self.g
        if g.paused or g.area or g.bag or g.dex is not None:
            return False
        if self.busy:
            if k == pg.K_x and self.mode:
                self.dismount()
            return k not in (pg.K_ESCAPE, pg.K_h, pg.K_F8)
        if k == pg.K_x:
            if (
                g.attempt
                or g.swapping
                or g.growing is not None
                or g.whiteout_age is not None
            ):
                return True
            g.hidden = False
            self.menu = not (self.menu or self.aim)
            self.aim = False
            g.audio("open" if self.menu else "dismiss")
            return True
        if self.menu or self.aim:
            if k == pg.K_ESCAPE:
                self.menu = self.aim = False
            elif self.menu and pg.K_1 <= k <= pg.K_9:
                self.begin(tuple(ACTIONS)[k - pg.K_1])
            return True
        return False

    def click(self, q, button):
        if self.busy:
            if self.mode and button == 1 and pg.Rect(462, 80, 176, 32).collidepoint(q):
                self.dismount()
            return True
        if (
            not (
                self.g.bag
                or self.g.area
                or self.menu
                or self.aim
                or self.g.hidden
            )
            and button == 1
            and pg.Rect(486, 556, 128, 24).collidepoint(q)
        ):
            self.key(pg.K_x)
            return True
        if self.aim:
            if button == 1:
                self.begin("Blink", q / self.g.zoom + self.g.cam)
            else:
                self.aim = False
            return True
        if self.menu:
            for i, key in enumerate(ACTIONS):
                if button == 1 and row(i).collidepoint(q):
                    self.begin(key)
                    return True
            self.menu = False
            return True
        return False


def row(i):
    return pg.Rect(241, 110 + 50 * i, 618, 49)
