"""Poké Mart modal (Comprar / Vender itens & Pedras Elementais) with synced rects."""
import pygame as p
from vale.engine.stage import shrink
from pygame import Vector2 as V
from vale.catalog import get_catalog
from vale.gameplay import economy, evolution
from vale.gameplay.capture import shell
from vale.ui import interface as ux

PX, PY, PW, PH = 210, 56, 680, 548
CLOSE = p.Rect(850, 62, 34, 32)
TAB_BUY = p.Rect(372, 60, 82, 42)
TAB_GEAR = p.Rect(458, 60, 82, 42)
TAB_SELL = p.Rect(544, 60, 82, 42)
TAB_TMS = p.Rect(630, 60, 66, 42)
TABS = (TAB_BUY, TAB_GEAR, TAB_SELL, TAB_TMS)     # na ordem da tela
NAMES = ('Comprar', 'Equipar', 'Vender', 'TMs')
ORDER = (0, 2, 1, 3)                              # 0 comprar, 1 vender, 2 equipar, 3 TMs
PAGE_PREV = p.Rect(778, 562, 34, 30)
PAGE_NEXT = p.Rect(846, 562, 34, 30)
ROWS_PER_PAGE = 6


class PokeMart:
    def __init__(self, game):
        self.g = game
        self.tab = 0   # 0 = Comprar, 1 = Vender (itens + pedras), 2 = Equipar, 3 = TMs
        self.row = 0   # linha escolhida pelo teclado
        self.page = 0
        self.msg = ''
        self.msg_until = 0.0
        self.closed = False

    def _now(self) -> float:
        return self.g.clock if getattr(self.g, 'area', None) else self.g.t

    def _tell(self, txt: str, ok: bool = True):
        self.msg = txt
        self.msg_until = self._now() + 2.4
        self.g.audio('tick' if ok else 'dismiss')

    def _sell_entries(self):
        pr = self.g.progress
        out = []
        held = {idx for idx, _, _ in economy.SHOP_GEAR}
        for idx, price in economy.SELL_ITEMS:
            if idx in held and not pr.pack[idx]:
                continue
            out.append(('item', idx, price))
        for sid in evolution.STONE_IDS:
            if pr.stone_count(sid) > 0:
                out.append(('stone', sid, economy.STONE_SELL_PRICE))
        return out

    def _entries(self):
        if self.tab == 0:
            from vale.gameplay import fishing
            out = [('buy', idx, price, desc) for idx, price, desc in economy.SHOP_BUY]
            for bid in ('special', 'supreme'):
                cfg = fishing.BAITS[bid]
                out.append(('bait', bid, cfg['price'], cfg['desc']))
            return out
        if self.tab == 2:
            return [('buy', idx, price, desc) for idx, price, desc in economy.SHOP_GEAR]
        if self.tab == 3:
            from vale.gameplay import tms
            return [('tm', tm.id, tm.price, tm.desc) for tm in tms.TM_LIST]
        return self._sell_entries()

    @staticmethod
    def row_rect(vis: int) -> p.Rect:
        return p.Rect(211, 104 + vis * 75, 678, 74)

    @staticmethod
    def action_rect(vis: int) -> p.Rect:
        return p.Rect(752, 122 + vis * 75, 122, 38)

    def _max_page(self) -> int:
        return max(0, (len(self._entries()) - 1) // ROWS_PER_PAGE)

    def key(self, k):
        if k in (p.K_ESCAPE, p.K_m):
            self.closed = True
            self.g.audio('dismiss')
        elif k == p.K_TAB:
            self.go(ORDER[(ORDER.index(self.tab) + 1) % len(ORDER)])
        elif k in (p.K_UP, p.K_w, p.K_DOWN, p.K_s):
            self.row = max(0, min(self._shown() - 1, self.row + (1 if k in (p.K_DOWN, p.K_s) else -1)))
            self.g.audio('tick')
        elif k in (p.K_RETURN, p.K_KP_ENTER) and self._shown():
            self.trade(self.row)
        elif k in (p.K_LEFT, p.K_a) and self.page > 0:
            self.page -= 1
            self.row = 0
            self.g.audio('page')
        elif k in (p.K_RIGHT, p.K_d) and self.page < self._max_page():
            self.page += 1
            self.row = 0
            self.g.audio('page')
        return True

    def click(self, q, button=1):
        if button == 3:
            self.closed = True
            self.g.audio('dismiss')
            return
        if button != 1:
            return
        q = V(q)
        if CLOSE.collidepoint(q) or not p.Rect(PX, PY, PW, PH).collidepoint(q):
            self.closed = True
            self.g.audio('dismiss')
            return
        for r, i in zip(TABS, ORDER):
            if r.collidepoint(q):
                return self.go(i)
        mp = self._max_page()
        if PAGE_PREV.collidepoint(q) and self.page > 0:
            self.page -= 1
            self.g.audio('page')
            return
        if PAGE_NEXT.collidepoint(q) and self.page < mp:
            self.page += 1
            self.g.audio('page')
            return
        entries = self._entries()[self.page * ROWS_PER_PAGE : (self.page + 1) * ROWS_PER_PAGE]
        for vis, entry in enumerate(entries):
            if self.action_rect(vis).collidepoint(q) or self.row_rect(vis).collidepoint(q):
                self.row = vis
                self.trade(vis)
                return

    def _shown(self):
        return len(self._entries()[self.page * ROWS_PER_PAGE:(self.page + 1) * ROWS_PER_PAGE])

    def go(self, tab):
        self.tab, self.page, self.row, self.msg = tab, 0, 0, ''
        self.g.audio('page')

    def trade(self, vis):
        """Compra ou vende uma unidade do item da linha."""
        entry = self._entries()[self.page * ROWS_PER_PAGE + vis]
        if entry[0] == 'buy':
            ok, msg = economy.buy_item(self.g.progress, entry[1], 1)
        elif entry[0] == 'bait':
            from vale.gameplay import fishing
            ok, msg = fishing.buy_bait(self.g.progress, entry[1], 1)
        elif entry[0] == 'tm':
            from vale.gameplay import tms
            ok, msg = tms.buy_tm(self.g.progress, entry[1], 1)
        elif entry[0] == 'item':
            ok, msg = economy.sell_item(self.g.progress, entry[1], 1)
        else:
            ok, msg = economy.sell_stone(self.g.progress, entry[1], 1)
        self._tell(msg, ok)
        self.page = min(self.page, self._max_page())
        self.row = min(self.row, max(0, self._shown() - 1))

    def _describe(self, entry):
        """Arte, nome, descrição, quantidade, preço e se a troca é possível."""
        from vale.gameplay import fishing, tms
        pr, cat = self.g.progress, get_catalog()
        kind, key, price = entry[:3]
        rich = economy.coins(pr) >= price
        if kind in ('buy', 'item'):
            item = cat.items[key]
            im = shrink(shell(0, item['id']), (40, 40)) if item.get('category') == 'ball' else ux.item_art(cat.item_icons[key], 44)
            qty = pr.pack[key]
            return im, cat.item_names[key], entry[3] if kind == 'buy' else item['description'], qty, price, rich if kind == 'buy' else qty > 0
        if kind == 'bait':
            cfg = fishing.BAITS[key]
            need = f". Pede pesca nível {cfg['min_lv']}" if cfg['min_lv'] > 1 else ''
            return fishing.bait_icon(key, 44), cfg['name'], entry[3] + need, pr.bait_count(key), price, rich
        if kind == 'tm':
            tm = tms.TMS[key]
            return tms.tm_icon(tm.element, 42), f'{tm.code} {tm.name}', tm.desc, pr.tm_count(key), price, rich
        return evolution.stone_icon(key, 44), evolution.STONES[key]['name'], 'Pedra rara de evolução', pr.stone_count(key), price, True

    def draw(self, s, icon_fn, cursor=V()):
        ux.shade(s)
        ux.sheet(s, PX, PY, PW, PH)
        ux.heading(s, PX + 16, PY + 4, 'Poké Mart', 'bag')
        for i, rect, txt in zip(ORDER, TABS, NAMES):
            ux.tab(s, rect, txt, i == self.tab, rect.collidepoint(cursor))
        ux.label(s, CLOSE.x - 14, 79, f'{economy.coins(self.g.progress)} moedas', 16, ux.GOLD, 'midright', True)
        ux.button(s, self.g, *CLOSE, '×')
        ux.rule(s, PX + 1, 102, PW - 2)
        entries = self._entries()
        for vis, entry in enumerate(entries[self.page * ROWS_PER_PAGE:(self.page + 1) * ROWS_PER_PAGE]):
            r, act = self.row_rect(vis), self.action_rect(vis)
            im, name, desc, qty, price, ok = self._describe(entry)
            over = r.collidepoint(cursor)
            ux.hot(s, r, vis == self.row, over)
            ux.card(s, r.x + 16, r.y + 11, 52, 52, '000000', 0, 120, ux.HAIR)
            s.blit(im, im.get_rect(center=(r.x + 42, r.y + 37)))
            ux.label(s, r.x + 86, r.y + 26, name, 18, ux.PAPER, 'midleft', True)
            desc = desc.replace(' • ', ', ')
            ux.label(s, r.x + 86, r.y + 49, desc, ux.fit(desc, 350, 14, False), ux.SOFT, 'midleft')
            ux.label(s, act.x - 20, r.centery, f'Você tem {qty}', 14, ux.MUTED, 'midright')
            text = f'{price} moedas' if self.tab != 1 else f'+{price} moedas'
            if ok:
                ux.button(s, self.g, *act, text, over or vis == self.row)
            else:
                ux.label(s, *act.center, text, 15, ux.MUTED)
            ux.rule(s, r.x + 16, r.bottom, r.w - 32)
        last = self._max_page()
        if last:
            ux.button(s, self.g, *PAGE_PREV, '<')
            ux.label(s, 829, 577, f'{self.page + 1}/{last + 1}', 14, ux.SOFT)
            ux.button(s, self.g, *PAGE_NEXT, '>')
        if self.msg and self._now() < self.msg_until:
            ux.label(s, 228, 577, self.msg, 16, ux.GOLD, 'midleft', True)
        else:
            ux.caption(s, 228, 577, 'Enter    ' + ('Vender' if self.tab == 1 else 'Comprar') + '   •   Tab    Trocar aba   •   Esc    Fechar', 14, ux.MUTED, 'midleft')
