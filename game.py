"""Thin launcher for Vale do Cedro."""
from pathlib import Path
import sys

_SRC = str(Path(__file__).resolve().parent / 'src')
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

from vale.game import Game, main  # noqa: E402,F401

if __name__ == '__main__':
    import argparse
    import re
    options = argparse.ArgumentParser(description='Vale do Cedro')
    options.add_argument('--perfil', default='', help='outro progresso no mesmo computador, por exemplo --perfil 2')
    profile = options.parse_args().perfil
    if not re.fullmatch(r'[A-Za-z0-9_]{0,20}', profile):
        options.error('use só letras e números no perfil')
    main(profile=profile)
