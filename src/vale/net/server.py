"""Servidor do Vale: aceita conexões e entrega as mensagens ao World.

`python servidor.py` roda sozinho, sem tela. `Host` roda o mesmo servidor dentro
do jogo de quem escolhe abrir o mundo no próprio computador.
"""
import asyncio
from secrets import token_hex
import socket
import threading
import time

from vale.net.accounts import FOLDER, HEX, KEY, PASS_MAX, PASS_MIN, Accounts, Seat, proven
from vale.net.protocol import MAX_LINE, MAX_SAVE, PORT, VERSION, clean_look, clean_name, decode, encode
from vale.net.world import World

RATE = 12               # atualizações por segundo
HELLO, SILENCE = 8., 15.
FULL = 100              # jogadores
WAITING = 40            # conexões que ainda não se apresentaram
BURST = 90              # mensagens por segundo de um jogador
BACKLOG = 1 << 19       # bytes parados na saída antes de derrubar
CREATE = 10             # contas novas por hora de um mesmo endereço
KEEP = 10.              # intervalo entre as gravações no disco


class Refused(Exception):
    """Motivo para não deixar entrar, mostrado ao jogador."""


class Server:
    def __init__(self, host='0.0.0.0', port=PORT, world=None, log=None, folder=None):
        self.host, self.port = host, port
        self.world = world or World()
        self.log = log or (lambda text: None)
        self.accounts = self.world.friends.store = Accounts(folder)
        self.seats = {}         # conta -> (Player, writer, Seat)
        self.made = {}          # endereço -> horas das contas criadas
        self.waiting = 0
        self.writers = set()

    async def start(self):
        self.server = await asyncio.start_server(self.meet, self.host, self.port, limit=MAX_SAVE)
        self.port = self.server.sockets[0].getsockname()[1]
        self.clock = asyncio.create_task(self.run())

    async def stop(self):
        self.clock.cancel()
        self.server.close()
        self.keep()
        for w in list(self.writers):
            w.close()

    async def run(self):
        last = kept = time.monotonic()
        while True:
            await asyncio.sleep(1 / RATE)
            now = time.monotonic()
            self.world.tick(min(1., now - last))
            last = now
            if now - kept > KEEP:
                kept = now
                self.keep()

    def keep(self):
        """Grava quem mudou desde a última vez."""
        for _, _, seat in self.seats.values():
            seat.flush()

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
        me = key = None
        self.writers.add(writer)
        send = self.sender(writer)
        try:
            if self.waiting >= WAITING:
                return
            self.waiting += 1
            try:
                name, look, mark = await asyncio.wait_for(self.greet(reader, writer, send), HELLO)
            finally:
                self.waiting -= 1
            key = self.accounts.key(name)
            old = self.seats.pop(key, None)
            if old:             # a mesma pessoa voltou depois de cair, ou abriu outra janela
                self.world.leave(old[0])
                self.sender(old[1])(dict(t='no', why='Sua conta entrou por outra janela.'))
                old[1].close()
                old[2].flush()
                seat = old[2]
            else:
                seat = Seat(self.accounts, name)
            if mark is not None and seat.mark not in (None, mark[1]) and seat.mark[0] != mark[0]:
                raise Refused('Seu personagem entrou por outro lugar. Entre de novo.')
            me = self.world.join(name, look, send, mark=seat.mark, e=seat.epoch, me=None if mark else seat.data)
            me.seat = seat
            if mark:            # trocas que o jogo perdeu com a queda
                for epoch, give, get in seat.log:
                    if epoch > mark[2]:
                        send(dict(t='traded', e=epoch, give=give, get=get))
            else:
                seat.log = []
            self.seats[key] = me, writer, seat
            self.log(f'{name} entrou. Jogadores: {len(self.world.players)}')
            await self.listen(me, reader, seat)
        except Refused as e:
            send(dict(t='no', why=str(e)))
        except (asyncio.TimeoutError, ConnectionError, OSError, ValueError):
            pass                # silêncio, queda ou linha grande demais
        finally:
            if me:
                self.world.leave(me)
                if self.seats.get(key, (None,))[0] is me:
                    self.seats.pop(key)[2].flush()
                self.log(f'{me.name} saiu. Jogadores: {len(self.world.players)}')
            self.writers.discard(writer)
            writer.close()

    async def greet(self, reader, writer, send):
        """Confere quem está entrando. Devolve nome, aparência e, numa volta, a marca do progresso."""
        async def hear():
            line = await reader.readline()
            return decode(line) if len(line) <= MAX_LINE else None

        hello = await hear()
        if not hello or hello['t'] != 'hello':
            raise Refused('Conexão inválida.')
        if hello.get('v') != VERSION:
            raise Refused('Versão do jogo diferente da versão do servidor.')
        name, look, mine = clean_name(hello.get('name')), clean_look(hello.get('look')), hello.get('nonce')
        if not name:
            raise Refused('Escolha um nome de 2 a 14 letras ou números.')
        if look is None or not isinstance(mine, str) or not HEX.fullmatch(mine):
            raise Refused('Conexão inválida.')
        mark = hello.get('mark')
        if mark is not None and not (isinstance(mark, list) and len(mark) == 3 and isinstance(mark[0], str) and type(mark[2]) is int):
            raise Refused('Conexão inválida.')
        ip = (writer.get_extra_info('peername') or ('',))[0]
        if self.accounts.waiting((ip, name.casefold())):
            raise Refused('Muitas senhas erradas. Espere meio minuto.')
        account, theirs = self.accounts.find(name), token_hex(16)
        if hello.get('new') is True:
            if account:
                raise Refused('Esse nome já tem dono. Escolha outro.')
            now = time.monotonic()
            made = self.made[ip] = [at for at in self.made.get(ip, []) if now - at < 3600]
            if len(made) >= CREATE:
                raise Refused('Muitas contas criadas daqui. Tente mais tarde.')
            salt = token_hex(16)
            send(dict(t='salt', salt=salt, nonce=theirs))
            answer = await hear()
            stored = answer.get('stored') if answer and answer['t'] == 'make' else None
            if not isinstance(stored, str) or not KEY.fullmatch(stored):
                raise Refused('Conexão inválida.')
            if self.accounts.find(name):
                raise Refused('Esse nome já tem dono. Escolha outro.')
            try:
                self.accounts.create(name, salt, stored)
            except OSError:
                raise Refused('O servidor não conseguiu guardar a conta.')
            made.append(now)
        else:
            if not account:
                raise Refused('Não existe conta com esse nome aqui. Use Criar conta.')
            name = account['name']
            send(dict(t='salt', salt=account['salt'], nonce=theirs))
            answer = await hear()
            if not answer or answer['t'] != 'prove' or not proven(account['stored'], name, mine, theirs, answer.get('proof')):
                self.accounts.mistake((ip, name.casefold()))
                raise Refused('Senha incorreta.')
            self.accounts.right((ip, name.casefold()))
        if len(self.world.players) >= FULL and self.accounts.key(name) not in self.seats:
            raise Refused('O mundo está cheio. Tente mais tarde.')
        return name, look, mark

    async def listen(self, me, reader, seat):
        since, count, wrong, kept = time.monotonic(), 0, 0, -9.
        while me.id in self.world.players:
            line = await asyncio.wait_for(reader.readline(), SILENCE)
            if not line:
                return
            now = time.monotonic()
            if now - since > 1:
                since, count = now, 0
            count += 1
            msg = decode(line)
            if msg is not None and msg['t'] == 'save':
                wrong += now - kept < .5        # o jogo espera bem mais que isso
                kept = now
                mark = msg.get('mark')
                if not (isinstance(mark, list) and len(mark) == 2 and isinstance(mark[0], str) and HEX.fullmatch(mark[0]) and type(mark[1]) is int):
                    return
                why = seat.put(msg.get('data'), mark, msg.get('e'))
                if why is None:
                    continue            # o jogo ainda vai saber da troca e mandar outro
                me.send(dict(t='saved', n=mark[1], ok=int(not why), why=why))
                if why:
                    self.log(f'Progresso de {me.name} recusado: {why}')
            elif msg is None or len(line) > MAX_LINE or not self.world.receive(me, msg):
                wrong += 1
            if count > BURST or wrong > 20:
                return


class Host:
    """O servidor numa linha de execução própria, dentro do jogo."""

    def __init__(self, host='0.0.0.0', port=PORT, world=None, folder=None):
        self.server, self.error = Server(host, port, world, folder=folder), ''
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


async def serve(host, port, folder):
    server = Server(host, port, log=lambda text: print(time.strftime('%H:%M:%S'), text, flush=True), folder=folder)
    await server.start()
    print(f'Vale do Cedro no ar. Porta {server.port}. Na mesma rede, entre em {local_address()}:{server.port}', flush=True)
    print(f'Contas e personagens em {folder}. Faça cópias dessa pasta. Ctrl+C encerra.', flush=True)
    try:
        await asyncio.Event().wait()
    finally:
        await server.stop()


def renew(folder, name):
    """Quem cuida do servidor escolhe uma senha nova para quem esqueceu a sua."""
    from getpass import getpass
    accounts = Accounts(folder)
    if not accounts.find(name):
        raise SystemExit(f'Não existe conta com o nome {name} em {folder}')
    password = getpass('Senha nova: ')
    if not PASS_MIN <= len(password) <= PASS_MAX:
        raise SystemExit(f'A senha precisa de {PASS_MIN} a {PASS_MAX} caracteres.')
    if password != getpass('Repita: '):
        raise SystemExit('As duas senhas são diferentes.')
    accounts.renew(name, password)
    print(f'Senha de {name} trocada.')


def main(argv=None):
    import argparse
    from vale.paths import ROOT
    q = argparse.ArgumentParser(description='Servidor do Vale do Cedro')
    q.add_argument('--host', default='0.0.0.0', help='endereço de escuta (127.0.0.1 aceita só este computador)')
    q.add_argument('--porta', type=int, default=PORT)
    q.add_argument('--pasta', default=str(ROOT / FOLDER), help='onde ficam as contas e os personagens')
    q.add_argument('--nova-senha', metavar='NOME', help='troca a senha de uma conta e termina')
    a = q.parse_args(argv)
    if a.nova_senha:
        return renew(a.pasta, a.nova_senha)
    try:
        asyncio.run(serve(a.host, a.porta, a.pasta))
    except KeyboardInterrupt:
        print('Servidor encerrado.')
    except OSError as e:
        raise SystemExit(f'Não foi possível abrir a porta {a.porta}: {e.strerror}')
