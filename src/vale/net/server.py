"""Servidor do Vale: aceita conexões e entrega as mensagens ao World.

`python servidor.py` roda sozinho, sem tela. `Host` roda o mesmo servidor dentro
do jogo de quem escolhe abrir o mundo no próprio computador.
"""
import asyncio
import socket
import threading
import time

from vale.net.protocol import (LOOKS, MAX_LINE, PORT, TOKEN, VERSION, clean_name, decode, encode)
from vale.net.world import World

RATE = 12               # atualizações por segundo
HELLO, SILENCE = 8., 15.
FULL = 100              # jogadores
WAITING = 40            # conexões que ainda não se apresentaram
BURST = 90              # mensagens por segundo de um jogador
BACKLOG = 1 << 18       # bytes parados na saída antes de derrubar


class Server:
    def __init__(self, host='0.0.0.0', port=PORT, world=None, log=None):
        self.host, self.port = host, port
        self.world = world or World()
        self.log = log or (lambda text: None)
        self.tokens = {}        # chave do jogador -> (Player, writer)
        self.waiting = 0
        self.writers = set()

    async def start(self):
        self.server = await asyncio.start_server(self.meet, self.host, self.port, limit=MAX_LINE)
        self.port = self.server.sockets[0].getsockname()[1]
        self.clock = asyncio.create_task(self.run())

    async def stop(self):
        self.clock.cancel()
        self.server.close()
        for w in list(self.writers):
            w.close()

    async def run(self):
        last = time.monotonic()
        while True:
            await asyncio.sleep(1 / RATE)
            now = time.monotonic()
            self.world.tick(min(1., now - last))
            last = now

    def sender(self, writer):
        def send(msg):
            if writer.is_closing():
                return
            if writer.transport.get_write_buffer_size() > BACKLOG:
                writer.transport.abort()
                return
            writer.write(encode(msg))
        return send

    async def meet(self, reader, writer):
        """Uma conexão, do aperto de mão à saída."""
        me = token = None
        self.writers.add(writer)
        send = self.sender(writer)
        try:
            if self.waiting >= WAITING:
                return
            self.waiting += 1
            try:
                hello = decode(await asyncio.wait_for(reader.readline(), HELLO))
            finally:
                self.waiting -= 1
            why, name, look, token = self.check(hello)
            if why:
                send(dict(t='no', why=why))
                return
            old = self.tokens.pop(token, None)
            if old:             # a mesma pessoa voltou depois de cair, ou abriu outra janela
                self.world.leave(old[0])
                self.sender(old[1])(dict(t='no', why='Você entrou por outra janela.'))
                old[1].close()
            me = self.world.join(name, look, send)
            self.tokens[token] = me, writer
            self.log(f'{name} entrou. Jogadores: {len(self.world.players)}')
            await self.listen(me, reader)
        except (asyncio.TimeoutError, ConnectionError, OSError, ValueError):
            pass                # silêncio, queda ou linha grande demais
        finally:
            if me:
                self.world.leave(me)
                if self.tokens.get(token, (None,))[0] is me:
                    del self.tokens[token]
                self.log(f'{me.name} saiu. Jogadores: {len(self.world.players)}')
            self.writers.discard(writer)
            writer.close()

    def check(self, hello):
        """(motivo da recusa, nome, roupa, chave)"""
        bad = lambda why: (why, '', 0, '')
        if not hello or hello['t'] != 'hello':
            return bad('Conexão inválida.')
        if hello.get('v') != VERSION:
            return bad('Versão do jogo diferente da versão do servidor.')
        name, look, token = clean_name(hello.get('name')), hello.get('look'), hello.get('token')
        if not name:
            return bad('Escolha um nome de 2 a 14 letras ou números.')
        if type(look) is not int or not 0 <= look < LOOKS or not isinstance(token, str) or not TOKEN.fullmatch(token):
            return bad('Conexão inválida.')
        owner = self.world.named(name)
        if owner and self.tokens.get(token, (None,))[0] is not owner:
            return bad('Esse nome já está em uso. Escolha outro.')
        if len(self.world.players) >= FULL and token not in self.tokens:
            return bad('O mundo está cheio. Tente mais tarde.')
        return '', name, look, token

    async def listen(self, me, reader):
        since, count, wrong = time.monotonic(), 0, 0
        while me.id in self.world.players:
            line = await asyncio.wait_for(reader.readline(), SILENCE)
            if not line:
                return
            now = time.monotonic()
            if now - since > 1:
                since, count = now, 0
            count += 1
            msg = decode(line)
            if msg is None or not self.world.receive(me, msg):
                wrong += 1
            if count > BURST or wrong > 20:
                return


class Host:
    """O servidor numa linha de execução própria, dentro do jogo."""

    def __init__(self, host='0.0.0.0', port=PORT, world=None):
        self.server, self.error = Server(host, port, world), ''
        self.ready = threading.Event()
        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()
        self.ready.wait(5)

    @property
    def port(self):
        return self.server.port

    def _run(self):
        asyncio.set_event_loop(self.loop)
        try:
            self.loop.run_until_complete(self.server.start())
        except OSError:
            self.error = 'Já existe um mundo aberto neste computador.'
            self.ready.set()
            return
        self.ready.set()
        self.loop.run_forever()
        self.loop.run_until_complete(self.server.stop())
        self.loop.run_until_complete(asyncio.sleep(.05))
        self.loop.close()

    def stop(self):
        if self.thread.is_alive() and not self.error:
            self.loop.call_soon_threadsafe(self.loop.stop)
            self.thread.join(3)


def local_address():
    """Endereço deste computador na rede de casa. Não envia nada."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(('10.255.255.255', 1))
            return s.getsockname()[0]
        except OSError:
            return '127.0.0.1'


async def serve(host, port):
    server = Server(host, port, log=lambda text: print(time.strftime('%H:%M:%S'), text, flush=True))
    await server.start()
    print(f'Vale do Cedro no ar. Porta {server.port}. Na mesma rede, entre em {local_address()}:{server.port}', flush=True)
    print('Ctrl+C encerra.', flush=True)
    await asyncio.Event().wait()


def main(argv=None):
    import argparse
    q = argparse.ArgumentParser(description='Servidor do Vale do Cedro')
    q.add_argument('--host', default='0.0.0.0', help='endereço de escuta (127.0.0.1 aceita só este computador)')
    q.add_argument('--porta', type=int, default=PORT)
    a = q.parse_args(argv)
    try:
        asyncio.run(serve(a.host, a.porta))
    except KeyboardInterrupt:
        print('Servidor encerrado.')
    except OSError as e:
        raise SystemExit(f'Não foi possível abrir a porta {a.porta}: {e.strerror}')
