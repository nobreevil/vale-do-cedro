"""Poké Mart modal (Comprar / Vender itens & Pedras Elementais) with synced rects."""
import pygame as p
from pygame import Vector2 as V
from vale.catalog import get_catalog
from vale.gameplay import economy, evolution
from vale.gameplay.capture import shell
from vale.ui import interface as ux

PX, PY, PW, PH = 210, 56, 680, 548
CLOSE = p.Rect(834, 74, 42, 38)
TAB_BUY = p.Rect(236, 126, 306, 38)
TAB_SELL = p.Rect(558, 126, 306, 38)
PAGE_PREV = p.Rect(746, 174, 34, 24)
PAGE_NEXT = p.Rect(830, 174, 34, 24)
ROWS_PER_PAGE = 6


class PokeMart:
    def __init__(self, game):
        self.g = game
        self.tab = 0   # 0 = Comprar, 1 = Vender (itens + pedras)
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
        for idx, price in economy.SELL_ITEMS:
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
        return self._sell_entries()

    @staticmethod
    def row_rect(vis: int) -> p.Rect:
        return p.Rect(236, 206 + vis * 54, 628, 48)

    @staticmethod
    def action_rect(vis: int) -> p.Rect:
        return p.Rect(730, 214 + vis * 54, 122, 32)

    def _max_page(self) -> int:
        return max(0, (len(self._entries()) - 1) // ROWS_PER_PAGE)

    def key(self, k):
        if k in (p.K_ESCAPE, p.K_m):
            self.closed = True
            self.g.audio('dismiss')
        elif k == p.K_TAB:
            self.tab = 1 - self.tab
            self.page = 0
            self.g.audio('page')
        elif k in (p.K_LEFT, p.K_a) and self.page > 0:
            self.page -= 1
            self.g.audio('page')
        elif k in (p.K_RIGHT, p.K_d) and self.page < self._max_page():
            self.page += 1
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
        if TAB_BUY.collidepoint(q):
            self.tab = 0
            self.page = 0
            self.msg = ''
            self.g.audio('page')
            return
        if TAB_SELL.collidepoint(q):
            self.tab = 1
            self.page = 0
            self.msg = ''
            self.g.audio('page')
            return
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
                if entry[0] == 'buy':
                    ok, msg = economy.buy_item(self.g.progress, entry[1], 1)
                elif entry[0] == 'bait':
                    from vale.gameplay import fishing
                    ok, msg = fishing.buy_bait(self.g.progress, entry[1], 1)
                elif entry[0] == 'item':
                    ok, msg = economy.sell_item(self.g.progress, entry[1], 1)
                else:
                    ok, msg = economy.sell_stone(self.g.progress, entry[1], 1)
                self._tell(msg, ok)
                return

    def draw(self, s, icon_fn, cursor=V()):
        pr = self.g.progress
        cat = get_catalog()
        ux.shade(s, 145)
        ux.sheet(s, PX, PY, PW, PH)
        ux.heading(s, PX + 26, PY + 18, 'Poké Mart', 'sparkles')
        # Live coin balance pill
        ux.card(s, 588, 76, 224, 34, ux.SLATE, 10, 255, ux.GOLD)
        icon_fn(610, 93, 8)
        ux.label(s, 632, 93, f'{economy.coins(pr)} moedas', 15, ux.GOLD, 'midleft', True)
        ux.button(s, self.g, CLOSE.x, CLOSE.y, CLOSE.w, CLOSE.h, '×')

        for ti, rect, txt in ((0, TAB_BUY, 'Comprar'), (1, TAB_SELL, 'Vender (Itens e Pedras)')):
            sel = ti == self.tab
            hov = rect.collidepoint(cursor)
            ux.card(s, rect.x, rect.y, rect.w, rect.h, ux.JADE if sel else (ux.EDGE if hov else ux.SLATE), 10)
            ux.label(s, rect.centerx, rect.centery, txt, 15, ux.INK if sel else ux.PAPER, title=sel)

        entries = self._entries()
        mp = self._max_page()
        ux.label(
            s,
            242,
            186,
            'Clique em um item para comprar' if self.tab == 0 else 'Venda itens extras ou Pedras Elementais raras',
            12,
            ux.MUTED,
            'midleft',
        )
        if mp > 0:
            ux.button(s, self.g, PAGE_PREV.x, PAGE_PREV.y, PAGE_PREV.w, PAGE_PREV.h, '<')
            ux.label(s, 805, 186, f'{self.page + 1}/{mp + 1}', 13, ux.GOLD)
            ux.button(s, self.g, PAGE_NEXT.x, PAGE_NEXT.y, PAGE_NEXT.w, PAGE_NEXT.h, '>')

        bal = economy.coins(pr)
        slice_e = entries[self.page * ROWS_PER_PAGE : (self.page + 1) * ROWS_PER_PAGE]
        for vis, entry in enumerate(slice_e):
            r = self.row_rect(vis)
            ar = self.action_rect(vis)
            hov = r.collidepoint(cursor)
            ux.card(s, r.x, r.y, r.w, r.h, ux.SLATE if hov else ux.BASE, 10)
            kind = entry[0]
            if kind == 'buy':
                idx, price, desc = entry[1], entry[2], entry[3]
                name = cat.item_names[idx]
                qty = pr.pack[idx]
                it_cat = cat.items[idx].get('category')
                if it_cat == 'ball':
                    im = p.transform.smoothscale(shell(0, cat.items[idx]['id']), (30, 30))
                    s.blit(im, im.get_rect(center=(r.x + 26, r.centery)))
                else:
                    icon_fn(r.x + 26, r.centery, cat.item_icons[idx])
                ux.label(s, r.x + 54, r.centery - 8, name, 15, ux.PAPER, 'midleft', True)
                ux.label(s, r.x + 54, r.centery + 10, f'{desc}   •   Na mochila: {qty}', 11, ux.MUTED, 'midleft')
                can_afford = bal >= price
                ux.card(s, ar.x, ar.y, ar.w, ar.h, ux.JADE if (can_afford and ar.collidepoint(cursor)) else (ux.EDGE if can_afford else ux.INK), 9)
                ux.label(s, ar.centerx, ar.centery, f'{price} m', 13, ux.INK if (can_afford and ar.collidepoint(cursor)) else (ux.GOLD if can_afford else ux.MUTED), title=True)
            elif kind == 'bait':
                from vale.gameplay import fishing
                bid, price, desc = entry[1], entry[2], entry[3]
                cfg = fishing.BAITS[bid]
                qty = pr.bait_count(bid)
                ic = fishing.bait_icon(bid, 30)
                s.blit(ic, ic.get_rect(center=(r.x + 26, r.centery)))
                ux.label(s, r.x + 54, r.centery - 8, cfg['name'], 15, cfg['color'], 'midleft', True)
                req = f"  •  Req. Pesca Nv.{cfg['min_lv']}" if cfg['min_lv'] > 1 else ''
                ux.label(s, r.x + 54, r.centery + 10, f'{desc}{req}   •   Na mochila: {qty}', 11, ux.MUTED, 'midleft')
                can_afford = bal >= price
                ux.card(s, ar.x, ar.y, ar.w, ar.h, ux.JADE if (can_afford and ar.collidepoint(cursor)) else (ux.EDGE if can_afford else ux.INK), 9)
                ux.label(s, ar.centerx, ar.centery, f'{price} m', 13, ux.INK if (can_afford and ar.collidepoint(cursor)) else (ux.GOLD if can_afford else ux.MUTED), title=True)
            elif kind == 'item':
                idx, price = entry[1], entry[2]
                name = cat.item_names[idx]
                qty = pr.pack[idx]
                it_cat = cat.items[idx].get('category')
                if it_cat == 'ball':
                    im = p.transform.smoothscale(shell(0, cat.items[idx]['id']), (30, 30))
                    s.blit(im, im.get_rect(center=(r.x + 26, r.centery)))
                else:
                    icon_fn(r.x + 26, r.centery, cat.item_icons[idx])
                ux.label(s, r.x + 54, r.centery - 8, name, 15, ux.PAPER, 'midleft', True)
                ux.label(s, r.x + 54, r.centery + 10, f'Na mochila: {qty}', 11, ux.MUTED, 'midleft')
                can_sell = qty > 0
                ux.card(s, ar.x, ar.y, ar.w, ar.h, ux.GOLD if (can_sell and ar.collidepoint(cursor)) else (ux.EDGE if can_sell else ux.INK), 9)
                ux.label(s, ar.centerx, ar.centery, f'+{price} m', 13, ux.INK if (can_sell and ar.collidepoint(cursor)) else (ux.JADE if can_sell else ux.MUTED), title=True)
            else:
                sid, price = entry[1], entry[2]
                cfg = evolution.STONES[sid]
                qty = pr.stone_count(sid)
                ic = evolution.stone_icon(sid, 30)
                s.blit(ic, ic.get_rect(center=(r.x + 26, r.centery)))
                ux.label(s, r.x + 54, r.centery - 8, cfg['name'], 15, cfg['accent'], 'midleft', True)
                ux.label(s, r.x + 54, r.centery + 10, f'Pedra rara   •   Na mochila: {qty}', 11, ux.MUTED, 'midleft')
                ux.card(s, ar.x, ar.y, ar.w, ar.h, ux.GOLD if ar.collidepoint(cursor) else ux.EDGE, 9)
                ux.label(s, ar.centerx, ar.centery, f'+{price} m', 13, ux.INK if ar.collidepoint(cursor) else ux.GOLD, title=True)

        now = self._now()
        foot_msg = self.msg if now < self.msg_until and self.msg else 'Tab   Alternar aba     •     M / Esc   Fechar'
        ux.label(s, 550, 566, foot_msg, 13, ux.JADE if (now < self.msg_until and self.msg) else ux.MUTED)
