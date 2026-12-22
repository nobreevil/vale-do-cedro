"""Conexão do jogo com o servidor, em segundo plano. Nunca trava a tela.

Entra na conta, traz o personagem e devolve o progresso ao servidor.
"""
from collections import deque
from queue import Empty, Full, Queue
from secrets import token_hex
import socket
import threading
import time

from vale.net.accounts import client_key, prove, stored_key, vouch
from vale.net.protocol import MAX_REPLY, VERSION, clean_name, decode, encode
from vale.net.wire import Wire

PING = 4.
SAVE = 2.                   # intervalo mínimo entre dois envios do progresso
WAITS = (1.5, 3, 6, 10)     # espera antes de tentar de novo


class Link:
    """status: 'connecting', 'on', 'lost' (tentando de novo) ou 'closed' (não volta sozinho)."""

    def __init__(self, host, port, name, look, password, new=False, seal=''):
        self.host, self.port = host, port
        self.hello = dict(t='hello', v=VERSION, name=name, look=look)
        self.password, self.new, self.keys = password, new, {}
        self.seal = seal            # identidade conhecida deste servidor, '' na primeira vez
        self.strange = False        # ela mudou
        self.fresh = None           # senha nova à espera do servidor
        self.sid = token_hex(16)    # marca o progresso desta partida
        self.base = None            # marca do progresso com que ela começou
        self.epoch = 0             # trocas entre jogadores já aplicadas neste jogo
        self.progress = None        # personagem que veio do servidor, None se ainda não existe
        self.box, self.n, self.kept = None, 0, 0    # último progresso, seu número e o último guardado
        self.birth = None           # o nascimento do personagem, que o servidor confere antes do resto
        self.denied = ''            # por que o servidor recusou o progresso
        self.sent_n, self.sent_at = 0, -9.
        self.status, self.why = 'connecting', ''
        self.inbox, self.out = deque(maxlen=4000), Queue(200)
        self.sock = None
        self.ended = threading.Event()
        self.once = False           # já entrou alguma vez
        threading.Thread(target=self._run, daemon=True).start()

    def send(self, msg):
        if self.status == 'on':
            try:
                self.out.put_nowait(msg)
            except Full:
                pass                # a próxima posição substitui esta

    def save(self, data):
        """Progresso a guardar no servidor. Só o mais recente importa."""
        self.n += 1
        self.box = self.n, encode(dict(t='save', mark=[self.sid, self.n], e=self.epoch, data=data))
        if self.progress is None and self.birth is None:
            self.birth = self.box

    def renew(self, old, new):
        """Pede a troca da senha. A resposta chega como 'renewed' na caixa de entrada."""
        def work():
            salt = next(iter(self.keys))
            fresh = token_hex(16)
            self.fresh = new, fresh, client_key(new, fresh)
            self.send(dict(t='password', salt=fresh, stored=stored_key(self.fresh[2]),
                           proof=prove(client_key(old, salt), clean_name(self.hello['name']), self.nonce, self.theirs, self.seal)))
        threading.Thread(target=work, daemon=True).start()      # as contas da senha levam um instante

    def flush(self, seconds=3.):
        """Espera o servidor confirmar o último progresso, na saída do jogo."""
        self.sent_at = -9.
        end = time.monotonic() + seconds
        while self.kept < self.n and self.status == 'on' and time.monotonic() < end:
            time.sleep(.01)
        return self.kept >= self.n

    def take(self):
        while self.inbox:
            yield self.inbox.popleft()

    def close(self):
        self.ended.set()
        self.status = 'closed'
        if self.sock:
            try:
                self.sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

    def _run(self):
        tries = 0
        while not self.ended.is_set():
            refused = False
            try:
                with socket.create_connection((self.host, self.port), 6) as s:
                    self.sock = s
                    s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                    s.settimeout(8)
                    wire = Wire(s, MAX_REPLY)
                    self.sock = wire.sock
                    with wire.sock:
                        if self.seal and wire.seal != self.seal:
                            self.strange = refused = True
                            self.why = 'A identidade deste servidor mudou. Se você confia nele, tente de novo.'
                        else:
                            self.seal = wire.seal
                            wire.send(encode(self._hello()))
                            refused = self._read(wire)
            except (OSError, UnicodeError):
                pass
            if self.ended.is_set():
                return
            if refused:
                self.status = 'closed'
                return
            if not self.once:
                self.status, self.why = 'closed', 'O servidor não respondeu. Confira o endereço.'
                return
            self.status = 'lost'
            self.ended.wait(WAITS[min(tries, len(WAITS) - 1)])
            tries = 0 if self.once == 'new' else tries + 1
            self.once = True

    def _hello(self):
        self.nonce = token_hex(16)
        back = dict(mark=[self.sid, self.base, self.epoch]) if self.once else {}
        return self.hello | dict(nonce=self.nonce, new=self.new and not self.once) | back

    def _answer(self, msg):
        """Resposta ao desafio do servidor. A senha fica aqui."""
        salt, self.theirs = str(msg.get('salt')), str(msg.get('nonce'))
        key = self.keys.get(salt) or client_key(self.password, salt)
        self.keys = {salt: key}
        if self.new and not self.once:
            return dict(t='make', stored=stored_key(key))
        return dict(t='prove', proof=prove(key, clean_name(self.hello['name']), self.nonce, self.theirs, self.seal))

    def _genuine(self, msg):
        """O servidor provou que conhece a conta?"""
        key = next(iter(self.keys.values()), None)
        return key is not None and msg.pop('proof', None) == vouch(stored_key(key), clean_name(self.hello['name']), self.nonce, self.theirs, self.seal)

    def _read(self, wire):
        """Lê até a conexão cair. True quando o servidor recusou."""
        done = threading.Event()
        try:
            while line := wire.line():
                msg = decode(line)
                if msg is None:
                    return False
                if msg['t'] == 'no':
                    self.why = str(msg.get('why', ''))[:120] or 'O servidor recusou a entrada.'
                    return True
                if msg['t'] == 'salt':
                    try:
                        wire.send(encode(self._answer(msg)))
                    except ValueError:
                        return False
                    continue
                if msg['t'] == 'saved':
                    self.kept = max(self.kept, msg.get('n') if type(msg.get('n')) is int else 0)
                    self.denied = '' if msg.get('ok') else str(msg.get('why', ''))[:120]
                if msg['t'] == 'renewed' and msg.get('ok') and self.fresh:
                    self.password, salt, key = self.fresh       # a volta de uma queda já usa a senha nova
                    self.keys, self.fresh = {salt: key}, None
                if msg['t'] == 'welcome':
                    if not self._genuine(msg):
                        self.why = 'Este servidor não provou que guarda a sua conta.'
                        return True
                    if not self.once:
                        self.progress, self.base = msg.pop('me', None), msg.get('mark')
                        self.epoch = msg.get('e') if type(msg.get('e')) is int else 0
                        self.hello['name'] = clean_name(msg.get('name')) or self.hello['name']
                    self.sent_n = self.kept
                    self.out = Queue(200)       # a saída da conexão anterior morre com ela
                    self.status, self.once = 'on', 'new'     # antes da caixa de entrada, que o jogo lê
                    threading.Thread(target=self._write, args=(wire, done, self.out), daemon=True).start()
                self.inbox.append(msg)
        finally:
            done.set()
        return False

    def _write(self, wire, done, out):
        spoke = time.monotonic()
        while not done.is_set() and not self.ended.is_set():
            now, line = time.monotonic(), None
            box = self.birth if self.birth and self.kept < self.birth[0] else self.box
            if box and box[0] > self.sent_n and now - self.sent_at >= SAVE:
                self.sent_n, line = box
                self.sent_at = now
            else:
                try:
                    line = encode(out.get(timeout=.1))
                except Empty:
                    if now - spoke > PING:
                        line = encode(dict(t='ping'))
            if line is None:
                continue
            spoke = now
            try:
                wire.send(line)
            except OSError:
                return
