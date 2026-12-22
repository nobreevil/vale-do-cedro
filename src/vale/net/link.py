"""Conexão do jogo com o servidor, em segundo plano. Nunca trava a tela."""
from collections import deque
from queue import Empty, Full, Queue
import socket
import threading

from vale.net.protocol import MAX_REPLY, VERSION, decode, encode

PING = 4.
WAITS = (1.5, 3, 6, 10)     # espera antes de tentar de novo


class Link:
    """status: 'connecting', 'on', 'lost' (tentando de novo) ou 'closed' (não volta sozinho)."""

    def __init__(self, host, port, name, look, token):
        self.host, self.port = host, port
        self.hello = dict(t='hello', v=VERSION, name=name, look=look, token=token)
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
                    s.settimeout(20)
                    s.sendall(encode(self.hello))
                    refused = self._read(s)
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

    def _read(self, s):
        """Lê até a conexão cair. True quando o servidor recusou."""
        done = threading.Event()
        with s.makefile('rb') as lines:
            try:
                while line := lines.readline(MAX_REPLY):
                    msg = decode(line)
                    if msg is None:
                        return False
                    if msg['t'] == 'no':
                        self.why = str(msg.get('why', ''))[:120] or 'O servidor recusou a entrada.'
                        return True
                    if msg['t'] == 'welcome':
                        self.out = Queue(200)       # a saída da conexão anterior morre com ela
                        self.status, self.once = 'on', 'new'     # antes da caixa de entrada, que o jogo lê
                        threading.Thread(target=self._write, args=(s, done, self.out), daemon=True).start()
                    self.inbox.append(msg)
            finally:
                done.set()
        return False

    def _write(self, s, done, out):
        while not done.is_set() and not self.ended.is_set():
            try:
                msg = out.get(timeout=PING)
            except Empty:
                msg = dict(t='ping')
            try:
                s.sendall(encode(msg))
            except OSError:
                return
