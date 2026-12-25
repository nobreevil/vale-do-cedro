"""Painéis fixos do campo: mochila rápida e registro com a conversa.

Ficam sempre à vista, como em um MMO. O título recolhe cada um, e a escolha fica nas configurações.
O registro só ocupa o campo quando há novidade: depois de um tempo sem nada, sobra o título.
"""
import re

import pygame as pg

from vale import controls
from vale.ui.design import (GOLD, HAIR, INK, JADE, MUTED, PAPER, SOFT, C, box, caption, card, chip, clip, dot, fit, label, width)
from vale.engine.stage import shrink

HEAD = 24

# ----- mochila rápida --------------------------------------------------------
BAG = pg.Rect(936, 372, 150, HEAD + 4 * 36 + 6)
COLS = 4


def cell(i):
    return pg.Rect(BAG.x + 4 + 36 * (i % COLS), BAG.y + HEAD + 2 + 36 * (i // COLS), 34, 34)


def head(r):
    return pg.Rect(r.x, r.y, r.w, HEAD)


def shown(g, name):
    return bool(g.settings.data[f'panel_{name}'])


def ready(g):
    """Os painéis aparecem no jogo, e não nos roteiros antigos."""
    return bool(g.tactical and not g.legacy)


def bag_rect(g):
    return BAG if shown(g, 'bag') else head(BAG)


def slots(g):
    """(tipo, chave, quantidade, escolhido, nome, o que o clique faz) de cada casa."""
    from vale.gameplay import economy, evolution, gear
    from vale.gameplay.capture import BALL_IDS, BALL_NAMES
    from vale.gameplay.fishing import BAITS
    from vale.ui import interface as ux

    pr = g.progress
    out = [('ball', b, pr.ball_count(b), b == getattr(pr, 'selected_ball', 'pokeball'), BALL_NAMES[b], 'Usar nas capturas') for b in BALL_IDS]
    out += [('item', i, pr.pack[i], i == economy.BERRY_IDX and bool(getattr(g, 'berry_buff', False)), ux.ITEMS[i], 'Usar agora')
            for i in (economy.POTION_IDX, economy.ETHER_IDX, economy.BERRY_IDX)]
    out += [('bait', b, None if b == 'simple' else pr.bait_count(b), b == getattr(pr, 'selected_bait', 'simple'), q['name'], 'Usar na pesca')
            for b, q in BAITS.items()]
    out = out[:12] + [None] * (12 - len(out))
    more = [('stone', k, pr.stone_count(k), False, evolution.STONES[k]['name'], 'Abrir as pedras') for k in evolution.STONE_IDS if pr.stone_count(k)]
    more += [('gear', k, n, False, gear.name(k), 'Abrir para equipar') for k, n in gear.owned(pr)]
    return out + more[:4]


def picture(kind, key):
    from vale.gameplay import evolution, fishing, gear
    from vale.gameplay.capture import shell
    from vale.ui import interface as ux
    if kind == 'ball':
        return shrink(shell(0, key), (22, 22))
    if kind == 'bait':
        return fishing.bait_icon(key, 26)
    if kind == 'stone':
        return evolution.stone_icon(key, 26)
    return ux.item_art(ux.ICONS[gear.slots()[key] if kind == 'gear' else key], 26)


def bag(g, s):
    from vale.gameplay import economy
    from vale.ui.design import CYAN, glass
    r = bag_rect(g)
    top = head(BAG)
    open_ = shown(g, 'bag')
    glass(s, *r, 178, CYAN if open_ else None)
    if top.collidepoint(g.cursor):
        card(s, *top, CYAN, 0, 28)
    label(s, r.x + 8, r.y + 12, ('v ' if open_ else '> ') + 'Mochila', 12, PAPER if open_ else SOFT, 'midleft', True)
    label(s, r.right - 8, r.y + 12, f'{economy.coins(g.progress):,}'.replace(',', '.'), 12, GOLD, 'midright', True)
    if not open_:
        return
    tip = None
    have = slots(g)
    for i in range(16):
        q = cell(i)
        card(s, *q, '060d17', 0, 140, (130, 210, 255, 42))
        if i >= len(have) or have[i] is None:
            continue
        kind, key, n, on, name, act = have[i]
        im = picture(kind, key)
        if n == 0:
            im = im.copy()
            im.set_alpha(80)
        s.blit(im, im.get_rect(center=(q.centerx, q.centery - 2)))
        if n:
            label(s, q.right - 2, q.bottom - 7, n if n < 1000 else '999+', 11, PAPER, 'midright', True)
        over = q.collidepoint(g.cursor)
        if on or over:
            pg.draw.rect(s, C(GOLD if on else CYAN), q, 2 if on else 1)
        if over:
            tip = q, name, act if n or n is None else 'Você não tem'
    if tip:
        q, name, act = tip
        w = max(width(name, 14, True), width(act, 12)) + 22
        glass(s, BAG.x - w - 6, q.y - 4, w, 40, 232, CYAN)
        label(s, BAG.x - w + 5, q.y + 9, name, 14, PAPER, 'midleft', True)
        label(s, BAG.x - w + 5, q.y + 26, act, 12, SOFT, 'midleft')


def bag_click(g, q, button):
    from vale.gameplay import economy
    from vale.gameplay.fishing import BAITS
    if button != 1:
        return
    if head(BAG).collidepoint(q):
        toggle(g, 'bag')
        return
    i = next((i for i in range(16) if cell(i).collidepoint(q)), None)
    have = slots(g)
    if i is None or i >= len(have) or have[i] is None:
        return
    kind, key, n, _, name, _ = have[i]
    pr = g.progress
    if kind in ('stone', 'gear'):
        g.action(pg.K_i)
        g.bag_tab = 1 if kind == 'stone' else 2
    elif kind == 'item':
        ok, info = economy.use_item(g, key)
        if info:
            g.msg(info)
        if not ok:
            g.audio('dismiss')
    elif kind == 'bait' and not n and n is not None:
        g.audio('dismiss')
        g.msg(f'Você não tem {name}')
    elif kind == 'bait' and pr.fishing_lv < BAITS[key]['min_lv']:
        g.audio('dismiss')
        g.msg(f"{name} pede pesca nível {BAITS[key]['min_lv']}")
    elif kind == 'bait':
        pr.selected_bait = key
        pr.save()
        g.audio('tick')
        g.msg(f'{name} escolhida')
    else:
        pr.select_ball(key)
        g.audio('tick')
        g.msg(f'{name} escolhida ({pr.ball_count(key)})')


def toggle(g, name):
    g.settings.toggle(f'panel_{name}')
    g.audio('open' if shown(g, name) else 'dismiss')


# ----- registro e conversa ---------------------------------------------------
LOG = pg.Rect(14, 444, 326, 102)
ROW, ROWS = 15, 5
KEEP = 80
NEWS = 9.               # segundos à vista depois de uma novidade
PEEK = 20.              # ou depois de abrir pelo título
# Avisos que contam algo da jornada. Dicas e recusas ficam só no rodapé.
WORTH = re.compile(r'Loot|entrou na equipe|foi para|escapou|resistiu|voltou|desmai|perde|Objetivo|nsígnia|\bovo|nasceu|evolu|ontrato.*(?:conclu|aceito|pronto)|receb|ganh|moedas|registro|ompr|end[ei]|aprend|\bXP\b')
INKS = dict(note=SOFT, fall='ffb0a6', catch=JADE, loot=GOLD, up='ffe680')


class Journal:
    """O que aconteceu na jornada, em linhas curtas. Não é gravado."""
    def __init__(self):
        self.lines = []             # [texto, tipo, repetições]
        self.tab = 0                # 0 conversa, 1 registro (só no mundo online)
        self.read = 0               # mensagens da conversa já vistas
        self.stay = NEWS            # segundos até encolher
        self.size = 1.              # 1 aberto, 0 só o título
        self.heard = 0              # mensagens da conversa que já abriram o painel

    def tell(self, text):
        """Aviso do rodapé que também entra no registro."""
        if WORTH.search(str(text)) and not re.match(r'\S{1,9}\s{4}', str(text)):      # tecla e ação é dica
            self.add(text)

    def add(self, text, kind='note'):
        text = re.sub(r'\s*•\s*', ' • ', re.sub(r'\s{2,}(?!•)', '  ', str(text))).strip()
        if not text:
            return
        if kind == 'note' and text.startswith('Loot'):
            kind, text = 'loot', text[4:].lstrip(': ').capitalize()
        if kind == 'note' and re.search('entrou na equipe|foi para Box|capturad', text) and 'não podem' not in text:
            kind = 'catch'
        self.stay = max(self.stay, NEWS)
        if self.lines and self.lines[-1][:2] == [text, kind]:
            self.lines[-1][2] += 1
            return
        self.lines = (self.lines + [[text, kind, 1]])[-KEEP:]


def tick(g, dt):
    """Conta o tempo sem novidade e abre ou encolhe o registro aos poucos."""
    j = g.journal
    j.stay = max(0., j.stay - dt)
    if g.net and g.net.chat.count > j.heard:
        j.heard = g.net.chat.count
        if j.tab == 0:              # na outra aba, só o ponto de não lidas
            j.stay = max(j.stay, NEWS)
    if ready(g) and shown(g, 'log') and log_rect(g).collidepoint(g.cursor):
        j.stay = max(j.stay, 1.)    # o mouse em cima segura o painel aberto
    j.size = min(1., j.size + dt / .16) if j.stay else max(0., j.size - dt / .3)


def height(g):
    """Altura do registro aberto: só as linhas que existem, até cinco."""
    rows = len(g.net.chat.rows() if g.net and current(g) == 0 else g.journal.lines)
    return LOG.h - ROW * (ROWS - max(1, min(ROWS, rows)))


def log_rect(g):
    size = g.journal.size if shown(g, 'log') else 0
    if size:
        h = round(HEAD + (height(g) - HEAD) * size * size * (3 - 2 * size))
        return pg.Rect(LOG.x, LOG.bottom - h, LOG.w, h)
    return pg.Rect(LOG.x, LOG.bottom - HEAD, LOG.w if g.net else 78, HEAD)


def tabs(g):
    """Abas do painel. Sozinho só existe o registro."""
    r = log_rect(g)
    if not g.net:
        return [(1, 'Registro', pg.Rect(r.x, r.y, 78, HEAD))]
    return [(0, 'Conversa', pg.Rect(r.x, r.y, 82, HEAD)), (1, 'Registro', pg.Rect(r.x + 82, r.y, 78, HEAD))]


def current(g):
    return g.journal.tab if g.net else 1


def log(g, s):
    from vale.ui.design import CYAN, glass
    r = log_rect(g)
    open_ = r.h > HEAD
    glass(s, *r, 158 if open_ else 172, CYAN if open_ else None)
    now = current(g)
    chat = g.net.chat if g.net else None
    if chat and open_ and now == 0:
        g.journal.read = chat.count
    for i, name, q in tabs(g):
        over, on = q.collidepoint(g.cursor), i == now and open_
        if over:
            card(s, *q, CYAN, 0, 26)
        label(s, q.x + 10, q.centery, name, 12, PAPER if on or over else MUTED, 'midleft', True)
        if on:
            s.fill(C(CYAN), (q.x + 8, q.bottom - 2, q.w - 16, 2))
        if i == 0 and chat and chat.count > g.journal.read:
            dot(s, CYAN, q.right - 7, q.centery, 3)
    if chat:
        net = g.net
        text = (f'{net.count} no Vale' if net.count > 1 else 'Só você no Vale') if net.on else 'Reconectando' if net.link.status != 'closed' else 'Fora do mundo online'
        label(s, r.right - 22, r.y + 12, text, 12, MUTED if net.on else 'ffb39c', 'midright')
        dot(s, '8fdc98' if net.on else 'e8564a', r.right - 11, r.y + 12, 4)
    if r.h < height(g):               # abrindo ou encolhendo: as linhas esperam
        return
    y = r.y + HEAD + 3
    if now == 0:
        rows = chat.rows()[-ROWS:]
        for i, row in enumerate(rows):
            chat.line(s, r.x + 10, y + ROW * i, row)
        if not rows:
            caption(s, r.x + 10, y + 10, f"{controls.of('chat')}    Conversar", 14, SOFT, 'midleft')
        return
    rows = g.journal.lines[-ROWS:]
    for i, (text, kind, n) in enumerate(rows):
        text += f'  ×{n}' if n > 1 else ''
        size = fit(text, r.w - 20, 14, False)
        label(s, r.x + 10, y + ROW * i + 9, clip(text, r.w - 20, size), size, INKS[kind], 'midleft')
    if not rows:
        label(s, r.x + 10, y + 9, 'O que acontecer na jornada aparece aqui', 14, MUTED, 'midleft')


def log_click(g, q, button):
    if button != 1:
        return
    for i, _, r in tabs(g):
        if r.collidepoint(q):
            if log_rect(g).h > HEAD and i == current(g):
                toggle(g, 'log')
            else:
                g.journal.tab = i
                g.journal.stay = PEEK
                g.settings.set('panel_log', True)
                g.audio('tick')
            return
    if head(log_rect(g)).collidepoint(q):
        toggle(g, 'log')
    elif g.net and current(g) == 0:
        g.talk()


# ----- conjunto --------------------------------------------------------------
def rects(g):
    if not ready(g):
        return []
    return [bag_rect(g), log_rect(g)]


def draw(g, s):
    if ready(g):
        bag(g, s)
        if not (g.net and g.net.chat.typing):
            log(g, s)


def click(g, q, button):
    """True quando o clique caiu em um painel, para não atingir o campo atrás dele."""
    if not ready(g):
        return False
    if bag_rect(g).collidepoint(q):
        bag_click(g, q, button)
    elif log_rect(g).collidepoint(q):
        log_click(g, q, button)
    else:
        return False
    return True
