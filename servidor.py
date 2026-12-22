"""Abre o mundo online do Vale do Cedro. Não precisa de tela nem de pygame."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / 'src'))

from vale.net.server import main  # noqa: E402

if __name__ == '__main__':
    main()
