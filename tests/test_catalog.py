"""Verify centralized JSON catalog integrity and zero import-time display side effects."""
import _bootstrap  # noqa: F401
import os
import wave
import subprocess
import sys

from vale.catalog import get_catalog, validate_catalog
from vale.gameplay.progress import LINES
from vale.gameplay.skills import BOOKS
from vale.ui import interface as ux

summary = validate_catalog()
assert summary == {'types': 18, 'moves': 80, 'species': 152, 'actors': 2, 'items': 48, 'maps': 14}, summary

cat = get_catalog()

# Cada golpe tem seu próprio efeito. Um efeito pode atender várias espécies.
sounds = {key: move['sound'] for key, move in cat.moves.items()}
assert len(set(sounds.values())) == len(sounds), sounds
for key, name in sounds.items():
    if not name.startswith('skill_'):
        continue
    assert name == f'skill_{key}', key
    with wave.open(str(_bootstrap.ROOT / 'assets' / 'audio' / f'{name}.wav'), 'rb') as clip:
        assert (clip.getnchannels(), clip.getframerate(), clip.getsampwidth()) == (1, 44100, 2), key
        assert clip.getnframes() > cat.moves[key]['impact'] * clip.getframerate(), key
        assert any(clip.readframes(clip.getnframes())), key

assert [row[0] for row in ux.DEX.values()] == [*range(1,152),234]
assert set(BOOKS.keys()) == set(cat.species.keys())
assert set(LINES) == set(BOOKS) - {'wartortle'}
assert len(ux.TYPES) == 18
assert ux.ITEMS[:9] == ('Pokébola', 'Poção', 'Éter', 'Fruta', 'Moeda', 'Great Ball', 'Ultra Ball', 'Safari Ball', 'Master Ball')

# Fresh interpreter check: importing vale.catalog and vale.game must not open a display surface.
env = dict(os.environ, SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy', PYTHONPATH=str(_bootstrap.ROOT / 'src'))
check = subprocess.run(
    [
        sys.executable,
        '-c',
        'import pygame, vale.catalog, vale.game; assert pygame.display.get_surface() is None',
    ],
    env=env,
    capture_output=True,
    text=True,
)
assert check.returncode == 0, check.stderr

print('Catálogo centralizado e import sem efeitos colaterais OK:', summary)
