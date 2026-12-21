"""Uma falha de escrita permite nova tentativa, mas uma leitura inválida bloqueia gravações."""
from pathlib import Path
from tempfile import TemporaryDirectory

import _bootstrap  # noqa: F401
from vale.gameplay.progress import Growth


with TemporaryDirectory() as folder:
    path = Path(folder) / "progresso.json"
    game = Growth.begin(path, "pikachu")
    original = path.read_bytes()

    # Bloqueia o arquivo temporário sem depender das permissões do usuário.
    tmp = path.with_suffix(".tmp")
    tmp.mkdir()
    game.delivered = True
    game.save()
    assert game.error
    assert path.read_bytes() == original

    tmp.rmdir()
    game.save()
    assert not game.error
    assert Growth(path).delivered

    path.write_bytes(b'{"version":')
    broken = Growth(path)
    assert broken.error
    broken.save()
    assert broken.error
    assert path.read_bytes() == b'{"version":'
