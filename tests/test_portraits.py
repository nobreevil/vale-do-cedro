"""Unit tests for the Kanto 151 circular and square framed portrait atlases."""
import _bootstrap  # noqa: F401
from vale.catalog import get_catalog
from vale.engine.portraits import get_portrait
from vale.gameplay import party


def test_all_kanto_151():
    cat = get_catalog()
    kanto = [sid for sid, sp in cat.species.items() if 1 <= int(sp.get('dex_number', 0)) <= 151]
    assert len(kanto) == 151
    for sid in kanto:
        circ = get_portrait(sid, 'circle', 48)
        sq = get_portrait(sid, 'square', 48)
        assert circ is not None and circ.get_size() == (48, 48)
        assert sq is not None and sq.get_size() == (48, 48)
        # Ensure non-empty artwork
        assert circ.get_bounding_rect().width >= 36
        assert sq.get_bounding_rect().width >= 40


def test_non_kanto_fallback():
    assert get_portrait('stantler', 'circle', 48) is None
    fb = party.portrait('stantler', 'circle', 48)
    assert max(fb.get_size()) == 48
    assert fb.get_bounding_rect().width > 0


if __name__ == '__main__':
    test_all_kanto_151()
    test_non_kanto_fallback()
    print('Portraits Kanto 151 OK (circular + square + fallback Stantler)')
