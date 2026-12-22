"""Ordem no Vale: bloqueios, denúncias e os comandos de quem cuida do servidor.

Os comandos são escritos na conversa, começando com uma barra. Só valem para as contas
marcadas com `python servidor.py --admin NOME` e para quem abriu o mundo no próprio jogo.
"""
from collections import deque
import json
import time

from vale.engine.sky import NEXT
from vale.net.protocol import TEXT_MAX, clean_name, clean_text

WHY = ('Ofensas ou ameaças', 'Mensagens repetidas', 'Nome impróprio', 'Trapaça', 'Outro motivo')
REPORTS, SPAN = 3, 600.     # denúncias por pessoa neste tempo
LINES = 8                   # falas públicas guardadas junto com uma denúncia
HELP = ('/avisar TEXTO', '/expulsar NOME', '/silenciar NOME MINUTOS', '/banir NOME DIAS', '/desbanir NOME', '/denuncias', '/hora 21',
        '/clima ' + ' | '.join(NEXT), '/evento chefe | invasao', '/desfazercla SIGLA')
FOREVER = 36500


def date(at):
    return time.strftime('%d/%m/%Y', time.localtime(at))


class Orders:
    def __init__(self, world):
        self.world = world
        self.heard = deque(maxlen=300)      # falas públicas recentes: (nome, texto)
        self.sent = {}                      # nome -> instantes das denúncias
        self.reports = []                   # sem pasta, ficam só na memória
        self.quiet = {}                     # nome em minúsculas -> até quando não pode falar

    @property
    def store(self):
        return self.world.friends.store

    # ----- fala ---------------------------------------------------------------------
    def hello(self, me):
        account = self.store.find(me.name) if self.store else None
        until = (account or {}).get('mute', 0)
        if until > time.time():
            self.quiet[me.name.casefold()] = until

    def silenced(self, me):
        until = self.quiet.get(me.name.casefold(), 0)
        if until <= time.time():
            return False
        self.note(me, f'Você não pode falar por mais {max(1, round((until - time.time()) / 60))} min.')
        return True

    def note(self, me, text):
        me.send(dict(t='note', text=text))
        return True

    # ----- denúncias ------------------------------------------------------------------
    def report(self, me, name, msg):
        why = msg.get('why')
        if type(why) is not int or not 0 <= why < len(WHY):
            return False
        name = self.world.friends.real(name)
        if not name or name == me.name:
            return self.note(me, 'Não existe jogador com esse nome aqui.')
        t = self.world.t
        mine = self.sent[me.name] = [at for at in self.sent.get(me.name, []) if t - at < SPAN]
        if len(mine) >= REPORTS:
            return self.note(me, 'Você já enviou várias denúncias. Espere alguns minutos.')
        mine.append(t)
        row = {'quando': time.strftime('%Y-%m-%d %H:%M'), 'de': me.name, 'sobre': name, 'motivo': WHY[why],
               'falas': [text for who, text in self.heard if who == name][-LINES:]}
        self.reports.append(row)
        if self.store and self.store.folder:
            try:
                with open(self.store.folder / 'denuncias.jsonl', 'a', encoding='utf-8') as f:
                    f.write(json.dumps(row, ensure_ascii=False) + '\n')
            except OSError:
                self.store.failed = True
        for p in self.world.players.values():
            if p.admin:
                self.note(p, f'Denúncia de {me.name} sobre {name}: {WHY[why]}. Use /denuncias.')
        return self.note(me, f'Denúncia sobre {name} enviada a quem cuida do servidor.')

    def last(self, many=5):
        if self.store and self.store.folder and (self.store.folder / 'denuncias.jsonl').exists():
            with open(self.store.folder / 'denuncias.jsonl', encoding='utf-8') as f:
                return [json.loads(line) for line in deque(f, many)]
        return self.reports[-many:]

    # ----- comandos ---------------------------------------------------------------------
    def run(self, me, text):
        """Um comando escrito na conversa. Devolve sempre True: nada disso vai para os outros."""
        word, _, rest = text[1:].partition(' ')
        if not me.admin:
            return self.note(me, 'Comandos são só para quem cuida do servidor.')
        call = getattr(self, 'do_' + word.casefold().replace('ú', 'u'), None)
        if call is None:
            return self.note(me, 'Comando desconhecido. Use /ajuda.')
        why = call(me, rest.strip())
        return self.note(me, why) if why else True

    @staticmethod
    def split(rest, usual):
        """'Nome Composto 30' em ('Nome Composto', 30)."""
        name, _, tail = rest.rpartition(' ')
        return (name, int(tail)) if name and tail.isascii() and tail.isdigit() else (rest, usual)

    def someone(self, name):
        """O nome como está na conta, ou '' se não existe."""
        name = clean_name(name)
        return self.world.friends.real(name) if name else ''

    def mark(self, name, **values):
        """Anota algo na conta, mesmo com a pessoa fora do mundo."""
        account = self.store.find(name) if self.store else None
        if account:
            self.store.write(self.store.key(name), 'conta', account | values)
        return bool(account)

    def boss(self, name):
        p = self.world.named(name)
        return bool(p and p.admin or (self.store.find(name) or {}).get('admin') if self.store else p and p.admin)

    def do_ajuda(self, me, rest):
        for text in HELP:
            self.note(me, text)

    def do_avisar(self, me, rest):
        text = clean_text(rest)
        if not text:
            return 'Escreva o aviso depois do comando.'
        self.world.tell(dict(t='note', text=f'Aviso do servidor: {text}'[:TEXT_MAX], loud=1))

    def do_expulsar(self, me, rest):
        p = self.world.named(clean_name(rest)) if clean_name(rest) else None
        if not p:
            return 'Essa pessoa não está no Vale agora.'
        if p is me or self.boss(p.name):
            return 'Esse comando não vale para quem cuida do servidor.'
        self.world.expel(p, 'Você foi retirado do mundo por quem cuida do servidor.')
        return f'{p.name} saiu do mundo.'

    def do_silenciar(self, me, rest):
        name, minutes = self.split(rest, 10)
        name = self.someone(name)
        if not name or self.boss(name):
            return 'Não encontrei esse jogador.' if not name else 'Esse comando não vale para quem cuida do servidor.'
        until = time.time() + 60 * min(minutes, 60 * 24 * 30)
        self.quiet[name.casefold()] = until
        self.mark(name, mute=round(until))
        p = self.world.named(name)
        if p and minutes:
            self.silenced(p)
        return f'{name} fica {minutes} min sem falar.' if minutes else f'{name} pode falar de novo.'

    def do_banir(self, me, rest):
        name, days = self.split(rest, FOREVER)
        name = self.someone(name)
        if not name or self.boss(name):
            return 'Não encontrei esse jogador.' if not name else 'Esse comando não vale para quem cuida do servidor.'
        days = max(1, min(FOREVER, days))
        until = time.time() + 86400 * days
        if not self.mark(name, ban=round(until)):
            return 'O servidor não guarda contas agora.'
        self.world.feats.erase(name)
        p = self.world.named(name)
        if p:
            self.world.expel(p, barred(until))
        return f'{name} não entra mais.' if days == FOREVER else f'{name} não entra até {date(until)}.'

    def do_desbanir(self, me, rest):
        name = self.someone(rest)
        return f'{name} pode entrar de novo.' if name and self.mark(name, ban=0) else 'Não encontrei esse jogador.'

    def do_evento(self, me, rest):
        kind = {'chefe': 'boss', 'invasao': 'swarm', 'invasão': 'swarm'}.get(rest.casefold())
        if not kind:
            return 'Use /evento chefe ou /evento invasao.'
        return 'Evento marcado.' if self.world.events.call(kind) else 'Já há um evento em curso.'

    def do_desfazercla(self, me, rest):
        clan = self.world.clans.erase(rest)
        return f"O clã {clan['name']} foi desfeito." if clan else 'Não encontrei um clã com essa sigla.'

    def do_denuncias(self, me, rest):
        rows = self.last()
        for q in rows:
            said = f' Disse: "{q["falas"][-1]}"' if q['falas'] else ''
            self.note(me, f"{q['quando'][5:]}, {q['de']} sobre {q['sobre']}: {q['motivo']}.{said}")
        return '' if rows else 'Nenhuma denúncia.'

    def do_hora(self, me, rest):
        if not rest.isascii() or not rest.isdigit() or int(rest) > 23:
            return 'Use um número de 0 a 23.'
        self.world.hour = float(rest)
        self.world.clock = 1e9
        return f'Agora são {int(rest)}h no Vale.'

    def do_clima(self, me, rest):
        sky = next((q for q in NEXT if q.casefold() == rest.casefold()), None)
        if not sky:
            return 'Climas: ' + ', '.join(NEXT)
        self.world.sky, self.world.turn, self.world.clock = sky, self.world.t + 120, 1e9
        return f'{sky} no Vale.'


def barred(until):
    return 'Sua conta foi suspensa neste servidor.' if until - time.time() > 86400 * 3650 else f'Sua conta está suspensa até {date(until)}.'
