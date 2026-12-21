"""Cross Pallet on foot, enter the new buildings and verify one-time deliveries."""

from test_clinic import Game, Growth, Path, TemporaryDirectory, V, p, walk
from vale.world import shore, pallet
from vale.game import walkable


def run(path):
    g = Game(Growth.begin(path, "pikachu"), tactical=True)
    g.audio = lambda _: None
    pallet.start(g)

    def go(x, y):
        for _ in range(1300):
            d = V(x, y) - g.pos
            if d.length() < 4:
                break
            g.step(1 / 30, d)
        else:
            raise AssertionError((g.pos, x, y))
        assert g.pos.distance_to(g.pet) < 170, (g.pos, g.pet)

    def visit(key):
        x, y, *_ = shore.PLACES[key]
        go(x, y + 49)
        g.keydown(p.K_RETURN)
        assert g.room == key, (key, g.room, g.pos)
        walk(g, 19, V(0, -1))
        g.keydown(p.K_RETURN)
        assert g.room_note
        g.draw()
        g.keydown(p.K_ESCAPE)
        assert not g.room

    start = g.balls
    go(-4520, -345)
    for key in ["mill", "baker", "school", "archive"]:
        visit(key)
    go(-1580, -345)
    go(-1580, 190)
    for key in ["guild", "wharf", "net", "beacon"]:
        visit(key)
    assert g.balls == start
    assert not {"pallet_óleo", "pallet_farinha"}.intersection(g.progress.cleared)
    # Existing saves can still redeem each outstanding parcel once.
    g.progress.cleared.add("pallet_óleo")
    visit("beacon")
    assert Growth(path).pack[0] == start + 3
    visit("beacon")
    assert g.balls == start + 3
    go(-4520, 192)
    for x, end in shore.DOCKS:
        go(x, 367)
        go(x, end - 9)
        g.draw()
        assert not walkable(V(x, end + 10))
        go(x, 365)
    go(-770, -353)
    go(178, -353)
    visit("inn")
    go(182, -356)
    go(1180, -357)
    visit("tailor")
    assert Growth(path).pack[0] == start + 3


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        run(Path(folder) / "coast.json")

    # Compare the moving surf with the static collision strip under the player.
    for x, end in shore.DOCKS:
        cam = V(x - 550, 364)
        sea = p.Surface((1100, 660))
        frames = []
        for t in (0.0, 1.25, 2.5):
            sea.fill("black")
            shore.waves(sea, cam, t)
            deck = sea.subsurface((506, 56, 88, end - 420))
            assert not p.surfarray.array_red(deck).any()
            frames.append(p.image.tobytes(sea, "RGB"))
        assert len(set(frames)) == 3
