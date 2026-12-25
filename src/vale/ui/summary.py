"""Ficha de um Pokémon: atributos, natureza, Boost (+1..+50), Dual Held (X/Y), Passiva, TMs e apelido."""
import pygame as pg
from vale.catalog import get_catalog
from vale.engine.spritesheet import gallery
from vale.gameplay import abilities, boost as boost_mod, evolution, gear, party, tms
from vale.gameplay.pokemon import NATURES, STAT_KEYS
from vale.ui import focus
from vale.ui.design import (BLUE, GOLD, INK, JADE, MUTED, PAPER, SOFT, button, caption, card, cast, fit, footer, heading, hot,
                            kind, label, number, rule, shade, sheet, slant, stage, tint)

STATS = dict(hp='Vida', atk='Ataque', **{'def': 'Defesa'}, sp_atk='Ataque esp.', sp_def='Defesa esp.', speed='Velocidade')
NAME = pg.Rect(36, 534, 184, 34)
ITEM = pg.Rect(226, 534, 184, 34)
ITEM_Y = pg.Rect(36, 574, 120, 34)
BOOST_BTN = pg.Rect(162, 574, 126, 34)
TM_BTN = pg.Rect(294, 574, 116, 34)
PICK = pg.Rect(250, 60, 600, 530)
PICK_CLOSE = pg.Rect(806, 68, 34, 32)
PICK_PREV, PICK_NEXT = pg.Rect(262, 546, 34, 32), pg.Rect(346, 546, 34, 32)
PER = 7
PREV, NEXT = pg.Rect(24, 280, 38, 60), pg.Rect(398, 280, 38, 60)
CLOSE = pg.Rect(1036, 24, 40, 36)
LIMIT = 12


class Summary:
    def __init__(self, uids, uid):
        self.uids = list(uids)
        self.i = self.uids.index(uid)
        self.text = None        # apelido em edição
        self.fresh = False      # ignora a letra da tecla que abriu a edição
        self.warn = ''
        self.pick = None        # linha na escolha do item, ou None
        self.pick_slot = 'x'    # 'x' (principal/combate) ou 'y' (utilitário)
        self.tm_pick = None     # linha na escolha de TM, ou None
        self.tm_slot = 0        # slot de golpe destino (0..9) ao ensinar TM

    @property
    def uid(self):
        return self.uids[self.i]


def show(g, uid=None, uids=None):
    uid = uid or g.progress.key
    g.bag = False
    g.summary = Summary(uids or party.roster(g), uid)
    g.audio('open')


def busy(g):
    """Motivo para não mexer no item/build agora, ou ''."""
    return 'Termine o combate antes de trocar o item.' if g.active or g.duel or g.attempt else ''


def equip(g, uid, item, slot: str = 'x'):
    """Equipa ou tira no slot 'x' ou 'y', ajustando a vida se o máximo mudar."""
    why = busy(g)
    ok, text = (False, why) if why else gear.equip_slot(g.progress, uid, item, slot)
    if ok:
        prof, hp, ready = party.stats(g, uid)
        if uid == g.progress.key:
            g.life = min(g.life, g.progress.max_hp)
        elif hp > prof.max_hp:
            g.reserve[uid] = (prof.max_hp, ready)
    g.audio('accept' if ok else 'dismiss')
    if text:
        g.msg(text)
    if g.summary:
        g.summary.warn = '' if ok else text
    return ok


def do_boost(g, uid):
    """Aplica +1 Boost na ficha, atualizando vida máxima na hora."""
    why = busy(g)
    ok, text = (False, why) if why else boost_mod.apply_boost(g.progress, uid)
    if ok:
        prof, hp, ready = party.stats(g, uid)
        if uid == g.progress.key:
            g.life = min(g.progress.max_hp, g.life + max(1, round(g.progress.max_hp * 0.012)))
    g.audio('won' if ok else 'dismiss')
    if text:
        g.msg(text)
    if g.summary:
        g.summary.warn = '' if ok else text
    return ok


def options(g):
    """Linhas da escolha de item: tirar o atual e os itens compatíveis da mochila."""
    q = g.summary
    slot = getattr(q, 'pick_slot', 'x')
    inst = g.progress.instance(q.uid)
    cur = inst.held_y if slot == 'y' else inst.held
    other = inst.held if slot == 'y' else inst.held_y
    pool = gear.owned(g.progress, slot='y' if slot == 'y' else None)
    return ([None] if cur else []) + [k for k, _ in pool if k != cur and k != other]


def tm_options(g):
    """Lista de TMs na mochila compatíveis com este Pokémon, mais opção de restaurar se o slot tiver TM."""
    q = g.summary
    pr = g.progress
    inst = pr.instance(q.uid)
    form = pr.form_of(q.uid)
    out = []
    if str(q.tm_slot) in (inst.tms or {}):
        out.append(('restore', q.tm_slot))
    for tm in tms.TM_LIST:
        if pr.tm_count(tm.id) > 0 and tms.compatible(tm.id, form):
            out.append(('tm', tm.id))
    return out


def pick_row(i):
    return pg.Rect(251, 112 + 61 * i, 598, 60)


def pick_key(g, k):
    q, items = g.summary, options(g)
    if k in (pg.K_ESCAPE, pg.K_i, pg.K_u):
        q.pick = None
        g.audio('dismiss')
    elif k in (pg.K_UP, pg.K_DOWN, pg.K_LEFT, pg.K_RIGHT, pg.K_q, pg.K_e) and items:
        step = {pg.K_UP: -1, pg.K_DOWN: 1}.get(k, PER if k in (pg.K_RIGHT, pg.K_e) else -PER)
        q.pick = max(0, min(len(items) - 1, q.pick + step))
        g.audio('tick')
    elif k in (pg.K_RETURN, pg.K_KP_ENTER) and items:
        equip(g, q.uid, items[q.pick], q.pick_slot)
        q.pick = None


def pick_click(g, at):
    q, items = g.summary, options(g)
    if PICK_CLOSE.collidepoint(at) or not PICK.collidepoint(at):
        return pick_key(g, pg.K_ESCAPE)
    if len(items) > PER:
        for r, k in ((PICK_PREV, pg.K_q), (PICK_NEXT, pg.K_e)):
            if r.collidepoint(at):
                return pick_key(g, k)
    page = q.pick // PER
    for i in range(len(items[page * PER:(page + 1) * PER])):
        if pick_row(i).collidepoint(at):
            q.pick = page * PER + i
            return pick_key(g, pg.K_RETURN)


def tm_key(g, k):
    q = g.summary
    form = g.progress.form_of(q.uid)
    max_s = min(10, len(get_catalog().species[form]['learnset']))
    items = tm_options(g)
    if k in (pg.K_ESCAPE, pg.K_t):
        q.tm_pick = None
        g.audio('dismiss')
    elif k in (pg.K_LEFT, pg.K_RIGHT, pg.K_q, pg.K_e):
        q.tm_slot = (q.tm_slot + (1 if k in (pg.K_RIGHT, pg.K_e) else -1)) % max(1, max_s)
        q.tm_pick = 0
        g.audio('tick')
    elif k in (pg.K_UP, pg.K_DOWN) and items:
        q.tm_pick = max(0, min(len(items) - 1, q.tm_pick + (1 if k == pg.K_DOWN else -1)))
        g.audio('tick')
    elif k in (pg.K_RETURN, pg.K_KP_ENTER) and items:
        kind_t, val = items[q.tm_pick]
        if kind_t == 'restore':
            ok, msg = tms.restore_slot(g.progress, q.uid, val)
        else:
            ok, msg = tms.teach(g.progress, q.uid, q.tm_slot, val)
        g.audio('accept' if ok else 'dismiss')
        if msg:
            g.msg(msg)
        q.warn = '' if ok else msg
        if ok:
            q.tm_pick = None


def tm_click(g, at):
    q = g.summary
    if PICK_CLOSE.collidepoint(at) or not PICK.collidepoint(at):
        return tm_key(g, pg.K_ESCAPE)
    # Slot selector buttons at top of TM picker
    form = g.progress.form_of(q.uid)
    max_s = min(10, len(get_catalog().species[form]['learnset']))
    for i in range(max_s):
        if pg.Rect(266 + i * 56, 118, 50, 28).collidepoint(at):
            q.tm_slot = i
            q.tm_pick = 0
            g.audio('tick')
            return
    items = tm_options(g)
    for i in range(min(6, len(items))):
        if pg.Rect(251, 156 + 61 * i, 598, 60).collidepoint(at):
            q.tm_pick = i
            return tm_key(g, pg.K_RETURN)


def key(g, k):
    q = g.summary
    if q.pick is not None:
        return pick_key(g, k)
    if q.tm_pick is not None:
        return tm_key(g, k)
    if q.text is not None:
        if k == pg.K_ESCAPE:
            q.text = None
            g.audio('dismiss')
        elif k == pg.K_BACKSPACE:
            q.text = q.text[:-1]
        elif k in (pg.K_RETURN, pg.K_KP_ENTER):
            confirm(g)
        return
    if k in (pg.K_ESCAPE, pg.K_y):
        g.summary = None
        g.audio('dismiss')
    elif k in (pg.K_LEFT, pg.K_UP, pg.K_RIGHT, pg.K_DOWN) and len(q.uids) > 1:
        q.i = (q.i + (1 if k in (pg.K_RIGHT, pg.K_DOWN) else -1)) % len(q.uids)
        q.warn = ''
        g.audio('page')
    elif k in (pg.K_n, pg.K_RETURN, pg.K_KP_ENTER):
        q.text = g.progress.instance(q.uid).nickname or ''
        q.fresh, q.warn = True, ''
        g.audio('tick')
    elif k == pg.K_i:
        q.warn = busy(g)
        q.pick_slot = 'x'
        q.pick = None if q.warn else 0
        g.audio('dismiss' if q.warn else 'open')
    elif k == pg.K_u:
        q.warn = busy(g)
        q.pick_slot = 'y'
        q.pick = None if q.warn else 0
        g.audio('dismiss' if q.warn else 'open')
    elif k == pg.K_b:
        do_boost(g, q.uid)
    elif k == pg.K_t:
        q.warn = busy(g)
        q.tm_slot = 0
        q.tm_pick = None if q.warn else 0
        g.audio('dismiss' if q.warn else 'open')


def type_text(g, text):
    """Letras digitadas, com acentos, vindas do sistema."""
    q = g.summary
    if q.text is None or q.fresh:
        return
    q.text = (q.text + ''.join(c for c in text if c.isprintable()))[:LIMIT]


def confirm(g):
    q = g.summary
    ok, q.warn = g.progress.rename(q.uid, q.text)
    if ok:
        q.text = None
    g.audio('accept' if ok else 'dismiss')


def click(g, at):
    q = g.summary
    if q.pick is not None:
        return pick_click(g, at)
    if q.tm_pick is not None:
        return tm_click(g, at)
    if q.text is not None:
        if NAME.collidepoint(at):
            return confirm(g)
        q.text = None
    if CLOSE.collidepoint(at):
        return key(g, pg.K_ESCAPE)
    for r, k in (
        (NAME, pg.K_n),
        (ITEM, pg.K_i),
        (ITEM_Y, pg.K_u),
        (BOOST_BTN, pg.K_b),
        (TM_BTN, pg.K_t),
        (PREV, pg.K_LEFT),
        (NEXT, pg.K_RIGHT),
    ):
        if r.collidepoint(at):
            return key(g, k)


def nature_text(nature):
    mod = NATURES[nature]
    return f'{nature}: +10% {STATS[mod[0]]}, -10% {STATS[mod[1]]}' if mod else f'{nature}: sem alteração'


def draw(g, s):
    from vale.ui.interface import TYPES, art_of
    q = g.summary
    q.fresh = False
    pr, hp, _ = party.stats(g, q.uid)
    inst = g.progress.instance(q.uid)
    entry = get_catalog().species[pr.form]
    element = entry['types'][0]
    stage(s, element)
    number(s, 6, -34, f"{entry['dex_number']:03}", element)
    art = gallery(pr.form, 1, 320, 320)
    if inst.shiny:
        from vale.engine.shiny import recolor_shiny
        art = recolor_shiny(art, pr.form)
    if inst.boost > 0:
        boost_mod.draw_boost_aura(s, pg.Vector2(230, 466), 210, inst.boost, pg.time.get_ticks() / 1000.0)
    cast(s, art, midbottom=(230, 476))
    if len(q.uids) > 1:
        button(s, g, *PREV, '<')
        button(s, g, *NEXT, '>')
    where = ('Em campo' if q.uid == g.progress.key else f'Na equipe, F{g.progress.party_uids.index(q.uid) + 1}'
             if q.uid in g.progress.party_uids else f'No PC, Box {inst.box + 1}')
    label(s, 36, 496, where, 20, PAPER, 'midleft', True, True)
    text = f'Origem: {inst.captured_at}'
    label(s, 36, 517, text, fit(text, 370, 14, False), SOFT, 'midleft')
    # Identidade + Boost badge + Variante Anômala
    from vale.gameplay import anomalies
    an = anomalies.get_anomaly(getattr(inst, 'variant', None))
    title = anomalies.display_title(pr.name(), inst.variant) if (an and not inst.nickname) else pr.name()
    r = label(s, 588, 48, title, fit(title, 290, 48, True, 28, True), an.color if an else (GOLD if inst.shiny else PAPER), 'midleft', True, True)
    lv_r = label(s, r.right + 14, 53, f'Nv. {pr.level}', 24, GOLD, 'midleft', True, True)
    if inst.boost > 0:
        _, b_hex, _ = boost_mod.aura_tier(inst.boost)
        label(s, lv_r.right + 12, 53, f'+{inst.boost}', 22, b_hex, 'midleft', True, True)
    button(s, g, *CLOSE, '×')
    x = 580
    shown_types = an.types if an is not None else entry['types']
    for t in shown_types:
        kind(s, x, 90, t, 70)
        x += 76
    an_note = f'Anômalo ({an.passive_name})     ' if an is not None else ''
    note = an_note + ('Shiny, 20% mais forte     ' if inst.shiny else '') + (entry['name'] + '     ' if inst.nickname else '') + f'Potencial {inst.iv_pct}%'
    label(s, x + 8, 90, note, fit(note, 1052 - (x + 8), 17, False), an.color if an else SOFT, 'midleft', False, True)
    for x, name, value, k, c in ((572, 'Vida', f'{hp} / {pr.max_hp}', hp / pr.max_hp, tint(hp / pr.max_hp)),
                                 (824, 'Experiência', f'{pr.xp} / {pr.need}', pr.xp / max(1, pr.need), BLUE)):
        label(s, x, 122, name, 16, SOFT, 'midleft', False, True)
        label(s, x + 226, 122, value, 17, PAPER, 'midright', True, True)
        slant(s, x - 4, 134, 230, 9, k, c)
    # Atributos
    block, mod = inst.stat_block(pr.level, pr.form), NATURES[inst.nature]
    block['hp'] = pr.max_hp
    top = max(60, max(block.values()))
    for i, name in enumerate(STAT_KEYS):
        y = 166 + 24 * i
        x = 560 - 5 * i
        tone = JADE if mod and mod[0] == name else 'ff9a86' if mod and mod[1] == name else PAPER
        label(s, x, y, STATS[name], 18, tone, 'midleft', False, True)
        label(s, x + 148, y, block[name], 20, tone, 'midright', True, True)
        slant(s, x + 164, y - 4, 250, 9, block[name] / top, mix_bar(element))
        iv = inst.ivs.get(name, 15)
        label(s, 1052, y, f'IV {iv}', 15, GOLD if iv >= 28 else MUTED, 'midright', False, True)
    # Natureza + Dual Held X/Y
    label(s, 528, 310, nature_text(inst.nature), 15, SOFT, 'midleft', False, True)
    if inst.held or inst.held_y:
        parts = []
        if inst.held:
            parts.append('X: ' + gear.name(inst.held))
        if inst.held_y:
            parts.append('Y: ' + gear.name(inst.held_y))
        gear_txt = '  •  '.join(parts)
        label(s, 1052, 310, gear_txt, fit(gear_txt, 290, 15, True), GOLD, 'midright', True, True)
    # Passiva (Ability) + Evolução
    ab = abilities.ability_of(pr.form)
    ab_txt = f'Passiva: {ab.name} — {ab.desc}'
    label(s, 524, 331, ab_txt, fit(ab_txt, 528, 15, False), JADE, 'midleft', False, True)
    hint = 'Pokémon Shiny não evoluem.' if inst.shiny else evolution.evolution_hint(pr.form).split(' • ')[0].rstrip('.') + '.'
    label(s, 520, 351, hint, 14, SOFT, 'midleft', False, True)
    from vale.gameplay import camp as camp_mod
    m_traits = camp_mod.unlocked_traits(inst)
    if m_traits:
        mt_txt = 'Memória: ' + ' • '.join(tr.name for tr in m_traits[:3])
        label(s, 1052, 351, mt_txt, fit(mt_txt, 320, 14, True), m_traits[0].color, 'midright', True, True)
    # Golpes (com TMs ensinadas)
    book = tms.effective_book(inst, pr.form)
    label(s, 516, 378, 'Golpes', 22, PAPER, 'midleft', True, True)
    tm_cnt = len(inst.tms or {})
    learned_txt = f'{sum(k.level <= pr.level for k in book)} de {len(book)} aprendidos' + (f'  •  {tm_cnt}/2 TMs' if tm_cnt else '')
    label(s, 1052, 378, learned_txt, 15, SOFT, 'midright', False, True)
    for i, skill in enumerate(book[:10]):
        x, y = 508 - 9 * (i // 2) + 276 * (i % 2), 396 + 40 * (i // 2)
        is_tm = str(i) in (inst.tms or {})
        ready = skill.level <= pr.level or is_tm
        icon = art_of(skill, 34)
        if not ready:
            icon = pg.transform.grayscale(icon)
            icon.set_alpha(110)
        s.blit(icon, (x, y))
        nm = ('[TM] ' if is_tm else '') + skill.name
        label(s, x + 44, y + 10, nm, 17 if is_tm else 18, GOLD if is_tm else (PAPER if ready else MUTED), 'midleft', True, True)
        sort = TYPES.get(skill.move.element, ('',))[0]
        wait = f'{skill.cooldown * inst.tempo():.1f} s'.replace('.', ',')
        note = f'Aprende no nível {skill.level}' if not ready else f'{sort}, dano {skill.move.power}, {wait}' if skill.move.power > 0 else f'{sort}, {wait}'
        label(s, x + 44, y + 26, note, 14, SOFT if ready else MUTED, 'midleft', False, True)
    # Rodapé + Botões de Build
    pairs = [('Esc', 'Voltar')]
    if len(q.uids) > 1:
        pairs.insert(0, ('< >', f'Trocar, {q.i + 1} de {len(q.uids)}'))
    if q.text is None:
        footer(s, pairs)
        button(s, g, *NAME, 'N    Apelido' if inst.nickname else 'N    Dar apelido', True)
        button(s, g, *ITEM, 'I    Item X' if inst.held else 'I    Equipar X')
        button(s, g, *ITEM_Y, 'U   Slot Y')
        b_lbl = f'B  Boost +{inst.boost + 1}' if inst.boost < boost_mod.MAX_BOOST else 'B  Boost MÁX'
        button(s, g, *BOOST_BTN, b_lbl)
        button(s, g, *TM_BTN, 'T   TMs')
    else:
        footer(s, [('Enter', 'Confirmar'), ('Esc', 'Cancelar')])
        card(s, *NAME, INK, 0, 245, GOLD)
        focus.typing(NAME)
        caret = '|' if pg.time.get_ticks() // 450 % 2 else ' '
        label(s, NAME.x + 14, NAME.centery, (q.text or 'Apelido') + caret, 18, PAPER if q.text else MUTED, 'midleft', True)
        label(s, NAME.right - 12, NAME.centery, f'{len(q.text)}/{LIMIT}', 13, MUTED, 'midright')
    if q.warn:
        tip = q.warn
    elif q.text is not None:
        tip = 'Vazio volta ao nome da espécie.'
    elif BOOST_BTN.collidepoint(g.cursor) and inst.boost < boost_mod.MAX_BOOST:
        sid, s_need, c_need = boost_mod.next_cost(pr.form, inst.boost)
        tip = f"Boost +{inst.boost + 1}: {s_need}× {evolution.STONES[sid]['name']} e {c_need} moedas"
    else:
        tip = ''
    if tip:
        label(s, 36, 622, tip, 15, 'ff9a86' if q.warn else GOLD, 'midleft')
    if q.pick is not None:
        picker(g, s)
    elif q.tm_pick is not None:
        tm_picker(g, s)


def picker(g, s):
    from vale.ui.gear_icons import icon
    q, items = g.summary, options(g)
    slot = getattr(q, 'pick_slot', 'x')
    inst = g.progress.instance(q.uid)
    cur = inst.held_y if slot == 'y' else inst.held
    shade(s, 160)
    sheet(s, *PICK)
    title_hdr = ('Slot Y (utilidade) — ' if slot == 'y' else 'Item para ') + g.progress.name(q.uid)
    heading(s, 264, 66, title_hdr, 'bag')
    button(s, g, *PICK_CLOSE, '×')
    rule(s, 251, 111, 598)
    page, pages = q.pick // PER, max(1, -(-len(items) // PER))
    for i, k in enumerate(items[page * PER:(page + 1) * PER]):
        r = pick_row(i)
        hot(s, r, page * PER + i == q.pick, r.collidepoint(g.cursor))
        if k:
            im = icon(k, 44)
            s.blit(im, im.get_rect(center=(r.x + 40, r.centery)))
            label(s, r.right - 16, r.centery, f'×{g.progress.pack[gear.slots()[k]]}', 15, SOFT, 'midright')
        title = gear.name(k) if k else 'Tirar ' + gear.name(cur)
        text = gear.about(k) if k else 'O item volta para a mochila.'
        label(s, r.x + 76, r.y + 20, title, 17, PAPER, 'midleft', True)
        label(s, r.x + 76, r.y + 42, text, fit(text, 450, 14, False), SOFT, 'midleft')
        rule(s, r.x + 16, r.bottom, r.w - 32)
    if not items:
        msg_empty = 'Nenhum item utilitário (Slot Y) na mochila.' if slot == 'y' else 'Nenhum item equipável na mochila.'
        label(s, 550, 280, msg_empty, 18, SOFT)
        label(s, 550, 308, 'O Poké Mart vende todos, na aba Equipar.', 15, MUTED)
    if pages > 1:
        button(s, g, *PICK_PREV, '<')
        label(s, 321, 562, f'{page + 1}/{pages}', 14, SOFT)
        button(s, g, *PICK_NEXT, '>')
    caption(s, 834, 562, 'Enter    Equipar   •   Esc    Voltar', 14, MUTED, 'midright')


def tm_picker(g, s):
    q = g.summary
    pr = g.progress
    form = pr.form_of(q.uid)
    inst = pr.instance(q.uid)
    max_s = min(10, len(get_catalog().species[form]['learnset']))
    items = tm_options(g)
    shade(s, 160)
    sheet(s, *PICK)
    heading(s, 264, 66, f'Ensinar TM — {pr.name(q.uid)}', 'bag')
    button(s, g, *PICK_CLOSE, '×')
    rule(s, 251, 111, 598)
    for i in range(max_s):
        sr = pg.Rect(266 + i * 56, 118, 50, 28)
        sel = i == q.tm_slot
        has_tm = str(i) in (inst.tms or {})
        card(s, *sr, GOLD if sel else (JADE if has_tm else INK), 6, 235, GOLD if sel else None)
        label(s, sr.centerx, sr.centery, f'S{i + 1}', 13, INK if sel else PAPER, title=True)
    for i, (kind_t, val) in enumerate(items[:6]):
        r = pg.Rect(251, 156 + 61 * i, 598, 60)
        hot(s, r, i == q.tm_pick, r.collidepoint(g.cursor))
        if kind_t == 'restore':
            label(s, r.x + 24, r.y + 20, f'Restaurar golpe original do Slot {val + 1}', 17, GOLD, 'midleft', True)
            label(s, r.x + 24, r.y + 42, 'Remove a TM ensinada e devolve o golpe natural da espécie.', 14, SOFT, 'midleft')
        else:
            tm = tms.TMS[val]
            im = tms.tm_icon(tm.element, 40)
            s.blit(im, im.get_rect(center=(r.x + 40, r.centery)))
            label(s, r.right - 16, r.centery, f'×{pr.tm_count(val)}', 15, SOFT, 'midright')
            label(s, r.x + 76, r.y + 20, f'{tm.code} {tm.name}', 17, PAPER, 'midleft', True)
            label(s, r.x + 76, r.y + 42, tm.desc, fit(tm.desc, 450, 14, False), SOFT, 'midleft')
        rule(s, r.x + 16, r.bottom, r.w - 32)
    if not items:
        label(s, 550, 310, 'Nenhuma TM compatível na mochila.', 18, SOFT)
        label(s, 550, 338, 'O Poké Mart vende 12 TMs na aba TMs.', 15, MUTED)
    caption(s, 834, 562, '← →  Slot   •   Enter  Ensinar   •   Esc  Voltar', 14, MUTED, 'midright')


def mix_bar(element):
    from vale.ui.design import hue, mix
    return mix(hue(element), 'ffffff', .22)
