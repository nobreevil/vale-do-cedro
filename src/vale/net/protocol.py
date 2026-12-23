"""Mensagens trocadas com o servidor: uma linha de JSON por mensagem.

Tudo o que chega pela rede passa por aqui antes de ser usado, dos dois lados.
"""
import json
from math import isfinite
import re
import unicodedata

VERSION = 14
PORT = 7531
MAX_LINE = 4096         # maior linha aceita de um jogador
MAX_SAVE = 1 << 18      # maior progresso aceito de um jogador
MAX_REPLY = 1 << 19     # maior linha aceita do servidor
NAME_MAX, TEXT_MAX = 14, 120
SKINS, SIZES = 23, 5        # skins e tamanhos de personagem
TINTS = (16, 14, 10, 8, 16, 16, 16, 16)     # cores de boné, cabelo, olhos, pele, cima, baixo, sapato e detalhe
PLAIN = (0, 2, *(0,) * 8)   # Kaio original, tamanho normal
MODES = ('', 'Ride', 'Fly', 'Surf')
WORD = re.compile(r'[a-z0-9_-]{0,24}')


def encode(msg):
    return json.dumps(msg, ensure_ascii=False, separators=(',', ':')).encode() + b'\n'


def decode(line):
    """Dicionário com o campo `t`, ou None para qualquer outra coisa."""
    try:
        msg = json.loads(line)
    except (ValueError, RecursionError):
        return None
    return msg if isinstance(msg, dict) and isinstance(msg.get('t'), str) else None


def number(v, low, high):
    return type(v) in (int, float) and isfinite(v) and low <= v <= high


def plain(text, limit):
    """Texto numa linha só, sem caracteres de controle ou invisíveis."""
    if not isinstance(text, str):
        return ''
    text = unicodedata.normalize('NFC', text[:limit * 4])
    text = ''.join(c if c.isprintable() else ' ' for c in text)
    return ' '.join(text.split())[:limit].strip()


def clean_name(text):
    """Nome de 2 a 14 letras, números, espaços, hífen ou sublinhado. '' se não servir."""
    name = plain(text, 60)
    good = 2 <= len(name) <= NAME_MAX and all(c.isalnum() or c in ' -_' for c in name)
    return name if good and any(c.isalpha() for c in name) else ''


def clean_look(raw):
    """Aparência: skin, tamanho e uma cor por parte (0 é a original). None se não servir."""
    if not isinstance(raw, (list, tuple)) or len(raw) != len(PLAIN) or not all(type(v) is int for v in raw):
        return None
    tops = (SKINS - 1, SIZES - 1, *TINTS)
    return tuple(raw) if all(0 <= v <= top for v, top in zip(raw, tops)) else None


def clean_text(text):
    return plain(text, TEXT_MAX)


def clean_state(raw):
    """O que os outros veem de um jogador. None se algum campo não fizer sentido.

    p posição, q parceiro, f e g direção de cada um, w e u andando, r sala,
    k espécie, l nível, s shiny, a parceiro de pé, h vida dele em %, m montaria,
    b forma Mega (rules.mega_mark), n nível do treinador.
    """
    if not isinstance(raw, dict):
        return None
    for key in 'pq':
        at = raw.get(key)
        if not (isinstance(at, list) and len(at) == 2 and all(number(v, -1e6, 1e6) for v in at)):
            return None
    if not all(type(raw.get(k)) is int and 0 <= raw[k] < 8 for k in 'fg'):
        return None
    if not all(isinstance(raw.get(k), str) and WORD.fullmatch(raw[k]) for k in 'rk'):
        return None
    if type(raw.get('l')) is not int or not 1 <= raw['l'] <= 100 or raw.get('m') not in MODES:
        return None
    if type(raw.get('h')) is not int or not 0 <= raw['h'] <= 100:
        return None
    if type(raw.get('b', 0)) is not int or not 0 <= raw.get('b', 0) <= 60:
        return None
    if type(raw.get('n', 1)) is not int or not 1 <= raw.get('n', 1) <= 999:
        return None
    return dict(n=raw.get('n', 1), b=raw.get('b', 0), h=raw['h'], p=[round(v, 1) for v in raw['p']], q=[round(v, 1) for v in raw['q']], f=raw['f'], g=raw['g'],
                r=raw['r'], k=raw['k'], l=raw['l'], m=raw['m'], **{k: int(bool(raw.get(k))) for k in 'wusa'})


def address(text, port=PORT):
    """'casa.exemplo:7531' em (host, porta), ou None."""
    text = (text or '').strip()
    host, _, tail = text.partition(':')
    if tail:
        if not tail.isascii() or not tail.isdigit() or not 0 < int(tail) < 65536:
            return None
        port = int(tail)
    return (host, port) if re.fullmatch(r'[A-Za-z0-9.-]{1,253}', host) else None


def clean_folk(rows, talk):
    """Forma de um aviso sobre os moradores, conferida no servidor e em quem recebe."""
    return (isinstance(rows, list) and len(rows) <= 60
            and all(isinstance(q, list) and len(q) == 5 and type(q[0]) is int and 0 <= q[0] < 60
                    and number(q[1], -1e6, 1e6) and number(q[2], -1e6, 1e6)
                    and type(q[3]) is int and 0 <= q[3] < 8 and number(q[4], 0, 60) for q in rows)
            and (talk is None or isinstance(talk, list) and len(talk) == 2 and number(talk[0], 0, 60)
                 and type(talk[1]) is int and 0 <= talk[1] < 10**6))
