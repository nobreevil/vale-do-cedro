"""PC exploration integration: inputs, travel, contextual gates, effects, saves."""

import _bootstrap
from test_clinic import *
from vale.gameplay.field import ACTIONS, BANKS, NODES, action_cooldown, mount_speed, options, row, water
from vale.gameplay.party import roster


def profile(sid, lv=25, path=None):
    pr = Growth(path)
    pr.key, _ = pr.add_captured(sid, lv)
    pr.refresh()
    assert pr.form == sid
    g = arena(pr, tactical=True)
    g.wait = 100
    g.auto_attack = False
    g.pos = V(650, 473)
    g.pet = V(740, 480)
    g._cam_pos = g._cam_target()
    return g


def use(g, key):
    g.keydown(p.K_x)
    assert g.field.menu
    g.draw()
    g.click(V(row(list(ACTIONS).index(key)).center), 1)
    assert g.field.casting == key, (key, g.note)
    walk(g, 8)
    g.draw()
    walk(g, 12)
    g.draw()
    walk(g, 34)


if __name__ == "__main__":
    for key, info in ACTIONS.items():
        assert info["species"] <= set(RIGS)
    for sid, key in [("squirtle", "Surf"), ("pidgey", "Fly"), ("pikachu", "Ride")]:
        assert key not in options(sid)
    for mode in ("Ride", "Fly", "Surf"):
        assert set(ACTIONS[mode]["species"]) <= set(ACTIONS[mode]["speeds"])
    assert set(ACTIONS["Teleport"]["species"]) <= set(ACTIONS["Teleport"]["cooldowns"])
    assert mount_speed("Ride", "rapidash") == 260 > mount_speed("Ride", "snorlax") == 120
    assert mount_speed("Fly", "dragonite") == 300 > mount_speed("Fly", "golbat") == 200
    assert mount_speed("Surf", "gyarados") == 250 > mount_speed("Surf", "cloyster") == 180
    assert action_cooldown("Teleport", "mewtwo") == 15 < action_cooldown("Teleport", "alakazam") == 30 < action_cooldown("Teleport", "abra") == 60
    assert "Surf" in options("blastoise") and "Fly" in options("pidgeot")
    assert profile("pidgeotto", 17).field.error("Fly")
    for sid, key in [("stantler", "Ride"), ("pidgeotto", "Fly"), ("wartortle", "Surf")]:
        g = profile(sid)
        if key == "Surf":
            g.pos = BANKS[0][0].copy()
            g.pet = g.pos - V(64, 0)
        use(g, key)
        assert g.field.mode == key
        g.keydown(p.K_1)
        g.keydown(p.K_p)
        assert not g.swapping and not g.active
        for facing in range(8):
            g.companion.facing = g.hero.facing = facing
            g.draw()
        start = g.pos.copy()
        if key == "Surf":
            assert water(start)
            walk(g, 5, V(0, 1))
            walk(g, 30, V(1, 0))
            assert water(g.pos) and g.pos.distance_to(start) > 125
        elif key == "Fly":
            walk(g, 26, V(1, 0))
            assert not walkable(g.pos)
            g.keydown(p.K_x)
            assert g.field.mode == "Fly" and not g.field.casting
            walk(g, 26, V(-1, 0))
        else:
            walk(g, 12, V(0, 1))
            assert g.pos.distance_to(start) > 85
        g.keydown(p.K_x)
        walk(g, 40)
        assert not g.field.busy and walkable(g.pos) and walkable(g.pet), (
            key,
            g.pos,
            g.note,
        )
        if key == "Surf":
            assert g.pos == BANKS[1][0]
    with TemporaryDirectory() as tmp:
        for sid, key in [("charmander", "Cut"), ("geodude", "Break")]:
            path = Path(tmp) / sid
            g = profile(sid, 12, path)
            id = next(k for k, (name, pt) in NODES.items() if name == key)
            pt = NODES[id][1]
            g.pos = pt - V(110, 0)
            g.pet = pt - V(73, 0)
            assert not g.field.free(pt)
            use(g, key)
            assert g.field.free(pt) and id in Growth(path).cleared
            before = list(g.progress.pack)
            walk(g, 200)
            g.field.begin(key)
            assert not g.field.busy and before == g.progress.pack
    g = profile("alakazam")
    assert g.field.error("Teleport")
    g.progress.delivered = True
    use(g, "Teleport")
    assert g.pos == V(693, -298) and g.field.error("Teleport")
    assert 29.0 <= g.field.ready["Teleport"] - g.t <= 30.5
    g = profile("abra")
    g.field.begin("Blink", g.pos + V(400, 0))
    assert not g.field.busy
    q = g.pos + V(90, 0)
    g.keydown(p.K_x)
    g.keydown(p.K_8)
    g.click(q - g.cam, 1)
    walk(g, 20)
    assert g.pos == q
    g = profile("pikachu")
    use(g, "Flash")
    assert g.field.flash_until > g.t
    g = profile("pidgeotto")
    g.active = True
    g.next = 100
    assert g.field.error("Fly")
    g.foe = g.pet + V(110, 0)
    use(g, "Blind")
    old = g.life
    g.counter = True
    g.pulse = g.t
    g.foe_jab = g.t + 99     # a cegueira vale para o golpe, não para o ataque básico
    walk(g, 40)
    assert not g.field.blind_until and g.life == old
    # Render all mounting species through the live field path, including both diagonals.
    from vale.engine.field_fx import mount

    for key in ("Ride", "Surf", "Fly"):
        for sid in sorted(ACTIONS[key]["species"]):
            g = profile(sid, 25 if sid == "wartortle" else 40)
            if key == "Surf":
                g.pos = BANKS[0][0].copy()
            g.pet = g.pos + V(64, 0)
            g.field.begin(key)
            walk(g, 40)
            assert g.field.mode == key, (key, sid)
            for face in range(8):
                g.hero.facing = g.companion.facing = face
                for phase in (0, 0.2, 0.45):
                    g.t = 10 + phase
                    g.companion.phase = phase * 8
                    g.companion.walking = True
                    _, img, _, _ = mount(g, g.ui, g.pos - g.cam, g.hero.pose(g.t)[0])
                    rect = img.get_bounding_rect()
                    assert rect and img.get_rect().inflate(-2, -2).contains(rect), (
                        sid,
                        face,
                        rect,
                    )
