"""Contas do mundo online: senha e personagem de cada jogador, guardados no servidor.

A senha nunca sai do computador do jogador. Ele prova que a conhece respondendo a
um desafio novo a cada entrada (o método SCRAM), e o servidor guarda só o valor que
confere a prova. Quem copiar a pasta do servidor não consegue entrar com ela.
"""
from hashlib import scrypt, sha256
import hmac
import json
from pathlib import Path
import re
from secrets import token_hex
import time

from vale.catalog import get_catalog
from vale.net.ledger import excess, renew, sound, swap

HEX = re.compile(r'[0-9a-f]{32}')
KEY = re.compile(r'[0-9a-f]{64}')
PASS_MIN, PASS_MAX = 6, 64
TRIES, PAUSE = 5, 30.       # senhas erradas seguidas e a espera depois delas
FOLDER = 'mundo-online'


# ----- a prova da senha, igual dos dois lados -------------------------------
def client_key(password, salt):
    salted = scrypt(password.encode(), salt=bytes.fromhex(salt), n=2 ** 14, r=8, p=1, dklen=32)
    return hmac.digest(salted, b'Vale do Cedro', 'sha256')


def stored_key(key):
    return sha256(key).hexdigest()


def sign(stored, name, mine, theirs, seal=''):
    """`seal` é o selo da conexão (wire.py): uma prova só vale no servidor para o qual foi feita."""
    return hmac.digest(bytes.fromhex(stored), f'{name.casefold()}|{mine}|{theirs}|{seal}'.encode(), 'sha256')


def vouch(stored, name, mine, theirs, seal):
    """O servidor também prova que conhece a conta."""
    return sign(stored, 'servidor ' + name, mine, theirs, seal).hex()


def mix(a, b):
    return bytes(x ^ y for x, y in zip(a, b))


def prove(key, name, mine, theirs, seal=''):
    return mix(key, sign(stored_key(key), name, mine, theirs, seal)).hex()


def proven(stored, name, mine, theirs, proof, seal=''):
    if not isinstance(proof, str) or not KEY.fullmatch(proof):
        return False
    key = mix(bytes.fromhex(proof), sign(stored, name, mine, theirs, seal))
    return hmac.compare_digest(stored_key(key), stored)


# ----- arquivos do servidor ---------------------------------------------------
class Accounts:
    """Sem pasta, tudo fica só na memória (testes)."""

    def __init__(self, folder=None):
        self.folder = Path(folder) if folder else None
        self.memory = {}
        self.wrong = {}         # (endereço, nome) -> (erros, até quando esperar)
        self.failed = False     # o disco recusou a última gravação

    @staticmethod
    def key(name):
        return sha256(name.casefold().encode()).hexdigest()[:24]

    def read(self, key, kind):
        if self.folder is None:
            text = self.memory.get((key, kind))
        else:
            path = self.folder / f'{key}.{kind}.json'
            text = path.read_text(encoding='utf-8') if path.exists() else None
        return json.loads(text) if text else None

    def write(self, key, kind, data):
        text = json.dumps(data, ensure_ascii=False)
        if self.folder is None:
            self.memory[key, kind] = text
            return
        self.folder.mkdir(parents=True, exist_ok=True)
        path = self.folder / f'{key}.{kind}.json'
        tmp = path.with_suffix('.tmp')
        tmp.write_text(text, encoding='utf-8')
        tmp.replace(path)

    def find(self, name):
        return self.read(self.key(name), 'conta')

    def create(self, name, salt, stored):
        self.write(self.key(name), 'conta', dict(name=name, salt=salt, stored=stored, since=round(time.time())))

    def renew(self, name, password):
        """Senha nova, escolhida por quem cuida do servidor. Devolve False se a conta não existe."""
        old = self.find(name)
        if not old:
            return False
        salt = token_hex(16)
        self.write(self.key(name), 'conta', old | dict(salt=salt, stored=stored_key(client_key(password, salt))))
        return True

    # ----- senhas erradas
    def waiting(self, who):
        return self.wrong.get(who, (0, 0))[1] > time.monotonic()

    def mistake(self, who):
        now = time.monotonic()
        if len(self.wrong) > 5000:
            self.wrong = {k: v for k, v in self.wrong.items() if v[1] > now}
        n = self.wrong.get(who, (0, 0))[0] + 1
        self.wrong[who] = (0, now + PAUSE) if n >= TRIES else (n, 0)

    def right(self, who):
        self.wrong.pop(who, None)


class Seat:
    """O personagem de quem está no mundo. Vai para o disco aos poucos e na saída."""

    def __init__(self, accounts, name):
        self.accounts, self.key = accounts, accounts.key(name)
        raw = accounts.read(self.key, 'jogo') or {}
        self.data, self.mark, self.at = renew(raw.get('data')), raw.get('mark'), raw.get('at', time.time())
        self.first, self.since = self.data, self.at     # ponto de partida para conferir os ganhos
        self.epoch = raw.get('epoch', 0)        # quantas trocas este personagem já fez
        self.log = raw.get('log', [])           # trocas que o jogo ainda não confirmou: [número, deu, recebeu, aviso]
        self.dirty = False
        self.lucky = 0          # Shiny que este servidor viu a pessoa capturar
        self.thrown = {}        # Pokébolas lançadas desde o último progresso guardado

    def throw(self, ball):
        """Gasta uma Pokébola da mochila guardada. False se não há nenhuma."""
        slot = next(i for i, q in enumerate(get_catalog().items) if q['id'] == ball)
        used = self.thrown.get(ball, 0)
        if not self.data or self.data['pack'][slot] <= used:
            return False
        self.thrown[ball] = used + 1
        return True

    def trade(self, give, get, text=''):
        """Aplica uma troca. Um progresso de antes dela deixa de valer."""
        self.data, self.first = swap(self.data, give, get), swap(self.first, give, get)
        self.epoch += 1
        self.log.append([self.epoch, give, get, text])
        self.dirty = True

    def put(self, data, mark, epoch=0):
        """Aceita um progresso, ou devolve o motivo da recusa. None se ele é de antes da última troca."""
        if epoch != self.epoch:
            return None
        why = sound(data) or excess(self.first, data, time.time() - self.since, self.lucky)
        if why:
            return why
        if self.first is None:
            self.first, self.since = data, time.time()
        self.data, self.mark, self.at, self.dirty = data, mark, time.time(), True
        self.log, self.thrown = [], {}
        return ''

    def flush(self):
        if not self.dirty:
            return
        try:
            self.accounts.write(self.key, 'jogo', dict(mark=self.mark, at=round(self.at), epoch=self.epoch, log=self.log, data=self.data))
            self.dirty = self.accounts.failed = False
        except OSError:
            self.accounts.failed = True         # tenta de novo na próxima vez
