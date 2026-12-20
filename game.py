"""Thin launcher for Vale do Cedro."""
from pathlib import Path
import sys

_SRC = str(Path(__file__).resolve().parent / 'src')
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

from vale.game import Game, main  # noqa: E402,F401

if __name__ == '__main__':
    main()
