"""Conexão cifrada (TLS) entre o jogo e o servidor.

Cada servidor cria a própria identidade, um certificado guardado com as contas. O
`seal` é o resumo dela. O jogo guarda o selo de cada endereço e estranha quando ele
muda. A prova da senha também inclui o selo, dos dois lados, então quem se puser no
meio do caminho não consegue se passar pelo servidor (ver accounts.py).
"""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import os
from pathlib import Path
import select
import ssl
import tempfile
import threading
import time

FILE = 'identidade.pem'


def make():
    """Chave e certificado novos, em PEM."""
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, 'Vale do Cedro')])
    now = datetime.now(timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
            .serial_number(x509.random_serial_number()).not_valid_before(now - timedelta(days=2))
            .not_valid_after(now + timedelta(days=36500)).sign(key, hashes.SHA256()))
    return key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                             serialization.NoEncryption()) + cert.public_bytes(serialization.Encoding.PEM)


def private(path, data):
    """Grava um arquivo que só o dono do servidor lê."""
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'wb') as f:
        f.write(data)


def seal_of(der):
    return sha256(der).hexdigest()


def identity(folder=None):
    """Contexto TLS do servidor e o selo dele. Sem pasta, a identidade dura só esta vez."""
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    with tempfile.TemporaryDirectory() as spare:
        path = Path(folder or spare) / FILE
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix('.tmp')
            private(tmp, make())
            tmp.replace(path)
        context.load_cert_chain(path)
        text = path.read_text(encoding='ascii')
    return context, seal_of(ssl.PEM_cert_to_DER_cert(text[text.index('-----BEGIN CERTIFICATE'):]))


class Wire:
    """Lado do jogo. Uma linha de execução lê e outra escreve, sem usar o TLS ao mesmo tempo."""

    def __init__(self, sock, limit):
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.minimum_version = ssl.TLSVersion.TLSv1_3
        context.check_hostname = False          # não há autoridade para endereços de casa: vale o selo
        context.verify_mode = ssl.CERT_NONE
        self.sock = context.wrap_socket(sock)
        self.seal = seal_of(self.sock.getpeercert(True))
        self.sock.setblocking(False)
        self.lock, self.limit, self.left = threading.Lock(), limit, b''

    def _try(self, act, end):
        """Repete a operação até dar certo. ConnectionError no fim do prazo."""
        while True:
            try:
                with self.lock:
                    return act()
            except ssl.SSLWantReadError:
                waits = [self.sock], []
            except (ssl.SSLWantWriteError, BlockingIOError):
                waits = [], [self.sock]
            room = end - time.monotonic()
            try:
                if room <= 0 or not any(select.select(*waits, [], room)):
                    raise ConnectionError('sem resposta')
            except ValueError:
                raise ConnectionError('fechada')

    def line(self, seconds=20):
        """A próxima linha, ou b'' quando a conexão termina."""
        end = time.monotonic() + seconds
        parts, size = [self.left], len(self.left)
        while b'\n' not in parts[-1]:
            data = self._try(lambda: self.sock.recv(65536), end)
            size += len(data)
            if not data or size > self.limit:
                return b''
            parts.append(data)
        line, _, self.left = b''.join(parts).partition(b'\n')
        return line + b'\n'

    def send(self, data, seconds=20):
        view, end = memoryview(data), time.monotonic() + seconds
        while view:
            view = view[self._try(lambda: self.sock.send(view), end):]
