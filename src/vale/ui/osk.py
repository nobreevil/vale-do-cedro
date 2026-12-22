"""Teclado na tela, para escrever com o controle."""
import pygame as p

from vale.ui import focus

LAYERS = (('1234567890', 'qwertyuiop', 'asdfghjklç', 'zxcvbnm.-_'),
          ('!@#$%&*()?', 'QWERTYUIOP', 'ASDFGHJKLÇ', 'ZXCVBNM,:;'),
          ('áàâãäéèêëí', 'ìîïóòôõöúù', 'ûüñç\'"/\\+=', '<>[]{}|~^`'))
EXTRA = (('shift', 'Maiúsculas', 118), ('more', 'Acentos', 92), ('space', 'Espaço', 150), ('tab', 'Próximo', 92), ('back', 'Apagar', 84))
W, H = 600, 236
layer = 0


def on():
    return focus.pad and focus.field is not None


def rect():
    """Longe do campo que está sendo escrito."""
    y = 412 if focus.field.centery < 330 else 14
    return p.Rect(250, y, W, H)


def keys():
    """[(rect, ação, texto)]"""
    r, out = rect(), []
    for j, row in enumerate(LAYERS[layer]):
        for i, c in enumerate(row):
            out.append((p.Rect(r.x + 12 + 58 * i, r.y + 12 + 43 * j, 54, 39), 'type', c))
    x = r.x + 12
    for name, text, w in EXTRA:
        out.append((p.Rect(x, r.y + 186, w, 38), name, text))
        x += w + 10
    return out


def draw(s):
    from vale.ui.design import INK, MUTED, GOLD, PAPER, button, card, caption
    field = focus.field
    keep = focus.at
    focus.begin()
    focus.field = field
    card(s, *rect(), INK, 0, 248, GOLD)
    for r, name, text in keys():
        over = r == keep
        if name == 'type':
            card(s, *r, 'ffd877' if over else 'ffffff', 0, 255 if over else 26)
            from vale.ui.design import label
            label(s, *r.center, text, 20, INK if over else PAPER, title=True)
            focus.mark(r)
        else:
            lit = name == 'shift' and layer == 1 or name == 'more' and layer == 2
            button(s, Still(r.center if over else (-9, -9)), *r, text, lit or over)
    below = rect().bottom + 16 if rect().y < 300 else rect().y - 14
    card(s, 330, below - 13, 440, 26, INK, 0, 235)
    caption(s, 550, below, 'A    Escrever   •   X    Apagar   •   Menu    Pronto   •   B    Cancelar', 14, MUTED)


class Still:
    """Cursor de mentira para `button` acender só a tecla escolhida."""
    def __init__(self, at):
        self.cursor = p.Vector2(at)


def press(r, write, key):
    """Aperta a tecla em `r`."""
    global layer
    for q, name, text in keys():
        if q != r:
            continue
        if name in ('shift', 'more'):
            want = 1 if name == 'shift' else 2
            layer = 0 if layer == want else want
        elif name == 'type':
            write(text)
            if layer == 1:
                layer = 0
        elif name == 'space':
            write(' ')
        else:
            key(p.K_TAB if name == 'tab' else p.K_BACKSPACE)


def route(k, write, key):
    """Uma entrada do controle enquanto o teclado está aberto."""
    if k in focus.WAY:
        if focus.at not in [r for r, *_ in keys()]:
            focus.at = keys()[14][0]
        else:
            focus.step(k)
    elif k == p.K_RETURN:
        if focus.at in [r for r, *_ in keys()]:
            press(focus.at, write, key)
        else:
            focus.at = keys()[14][0]
    elif k == 'done':
        key(p.K_RETURN)
    elif k in ('erase', p.K_ESCAPE, p.K_TAB):
        key(p.K_BACKSPACE if k == 'erase' else k)
