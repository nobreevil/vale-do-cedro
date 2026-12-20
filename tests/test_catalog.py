"""Verify centralized JSON catalog integrity and zero import-time display side effects."""
import _bootstrap  # noqa: F401
import os
import subprocess
import sys

from vale.catalog import get_catalog, validate_catalog
from vale.gameplay.progress import LINES
from vale.gameplay.skills import BOOKS
from vale.ui import interface as ux

summary = validate_catalog()
assert summary == {'types': 18, 'moves': 25, 'species': 6, 'actors': 2, 'items': 5, 'maps': 5}, summary

cat = get_catalog()
assert list(ux.DEX.keys()) == ['squirtle', 'wartortle', 'blastoise', 'stantler', 'bulbasaur', 'geodude']
assert set(BOOKS.keys()) == set(cat.species.keys())
assert set(LINES.keys()) == {'stantler', 'squirtle', 'blastoise', 'bulbasaur', 'geodude'}
assert len(ux.TYPES) == 18
assert ux.ITEMS == ('Pokébola', 'Poção', 'Éter', 'Fruta', 'Moeda')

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
