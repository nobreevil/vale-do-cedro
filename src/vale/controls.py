"""Teclas trocáveis, setas, corrida e controle de videogame.

O jogo inteiro responde às teclas padrão. `Game.press` traduz a tecla física
para a padrão da ação, e o controle entrega direto as teclas padrão.
"""
import re
import pygame as p
from pygame import Vector2 as V

# ação: nome, tecla padrão
ACTIONS = {
    'up': ('Andar para cima', p.K_w), 'left': ('Andar para a esquerda', p.K_a),
    'down': ('Andar para baixo', p.K_s), 'right': ('Andar para a direita', p.K_d),
    'run': ('Correr (segurar)', p.K_LSHIFT), 'dodge': ('Esquivar', p.K_SPACE),
    'target': ('Alternar alvo', p.K_t), 'catch': ('Capturar', p.K_e),
    'auto': ('Auto-ataque', p.K_v), 'support': ('Golpe de suporte', p.K_g),
    'partner': ('Trocar parceiro', p.K_p), 'bag': ('Mochila', p.K_i),
    'ball': ('Trocar Pokébola', p.K_q), 'map': ('Mapa do Vale', p.K_m),
    'jobs': ('Contratos', p.K_l), 'goal': ('Objetivos', p.K_j),
    'explore': ('Exploração', p.K_x), 'list': ('Lista de batalha', p.K_b),
    'fish': ('Pescar', p.K_k), 'bait': ('Trocar isca', p.K_u),
    'follow': ('Chamar ou parar parceiro', p.K_f), 'hide': ('Ocultar interface', p.K_h),
    'alpha': ('Rastrear Alfa', p.K_n), 'center': ('Achar um Centro', p.K_c),
    'summary': ('Ficha do Pokémon', p.K_y), 'potion': ('Usar Poção', p.K_z),
    'mega': ('Mega Evolução', p.K_LCTRL),
    'synchro': ('Link Synchro', p.K_LALT),
    'duo': ('Modo Dupla / Ultimate', p.K_CAPSLOCK),
    'stealth': ('Furtividade (agachar)', p.K_RCTRL),
    'lure': ('Isca / Armadilha', p.K_RSHIFT),
    'track': ('Rastrear Pegadas', p.K_SLASH),
    'camp': ('Acampamento', p.K_SEMICOLON),
    'ranch': ('Rancho Vivo', p.K_QUOTE),
    'chat': ('Conversar (online)', p.K_o), 'people': ('Jogadores (online)', p.K_r),
}
DEFAULT = {name: k for name, (_, k) in ACTIONS.items()}
FIXED = {p.K_ESCAPE, p.K_RETURN, p.K_KP_ENTER, p.K_TAB, p.K_BACKSPACE, p.K_UP, p.K_DOWN, p.K_LEFT, p.K_RIGHT,
         *range(p.K_0, p.K_9 + 1), *range(p.K_F1, p.K_F12 + 1)}
NAMES = {p.K_SPACE: 'Espaço', p.K_LSHIFT: 'Shift', p.K_RSHIFT: 'Shift dir.', p.K_LCTRL: 'Ctrl',
         p.K_RCTRL: 'Ctrl dir.', p.K_LALT: 'Alt', p.K_RALT: 'Alt Gr', p.K_CAPSLOCK: 'Caps',
         p.K_DELETE: 'Delete', p.K_INSERT: 'Insert', p.K_HOME: 'Home', p.K_END: 'End',
         p.K_PAGEUP: 'Page Up', p.K_PAGEDOWN: 'Page Down'}
keys = dict(DEFAULT)
live = True         # falso nos menus, que usam sempre as teclas escritas neles


def load(saved):
    """Aplica as teclas salvas. Um arquivo inválido ou repetido volta ao padrão."""
    keys.update(DEFAULT)
    if isinstance(saved, dict):
        fresh = {a: k for a, k in saved.items() if a in DEFAULT and type(k) is int and k > 0 and k not in FIXED}
        for late in ('mega', 'synchro', 'duo', 'stealth', 'lure', 'track', 'camp', 'ranch', 'potion', 'chat', 'people'):
            # Arquivo anterior a este atalho: ele fica com a tecla que sobrou.
            if late not in fresh and DEFAULT[late] in fresh.values():
                fresh[late] = DEFAULT[next(a for a, k in fresh.items() if k == DEFAULT[late])]
        merged = DEFAULT | fresh
        if len(set(merged.values())) == len(merged):
            keys.update(merged)


def changed():
    return {a: k for a, k in keys.items() if k != DEFAULT[a]}


def bind(action, k):
    """Troca a tecla. Se outra ação já a usa, as duas trocam entre si."""
    if k in FIXED or k <= 0:
        return False
    other = next((a for a, old in keys.items() if old == k), None)
    if other:
        keys[other] = keys[action]
    keys[action] = k
    return True


def translate(k):
    """Tecla padrão equivalente, ou None se a tecla não faz mais nada."""
    for action, mine in keys.items():
        if mine == k:
            return None if action == 'run' else DEFAULT[action]
    return None if k in DEFAULT.values() else k


def name(k):
    if k in NAMES:
        return NAMES[k]
    text = p.key.name(k)
    return text.upper() if len(text) == 1 else text.capitalize()


def of(action):
    return name(keys[action])


def walking():
    """Rótulo das quatro teclas de andar."""
    four = [of(a) for a in ('up', 'left', 'down', 'right')]
    return ''.join(four) if all(len(t) == 1 for t in four) else 'Setas'


TOKEN = re.compile(r"(^|[•/.]\s+|[Aa]perte |[Uu]se |[Cc]om |, |e |\()(Espaço|[A-Z])(?=\s{2,}| \(|[.,:)]|$| para| perto| na )")


def localize(text):
    """Reescreve as teclas citadas numa frase quando o jogador as trocou."""
    if not live or len(text) < 3 or keys == DEFAULT:
        return text

    def swap(m):
        k = p.K_SPACE if m[2] == 'Espaço' else ord(m[2].lower())
        action = next((a for a, d in DEFAULT.items() if d == k), None)
        return m[1] + (of(action) if action else m[2])
    return TOKEN.sub(swap, text)


def axis(pressed):
    """Direção do teclado, com as teclas escolhidas ou as setas."""
    def on(action, arrow):
        return bool(pressed[keys[action]] or pressed[arrow])
    return V(on('right', p.K_RIGHT) - on('left', p.K_LEFT), on('down', p.K_DOWN) - on('up', p.K_UP))


def sprint(pressed, pad=None, always=False):
    held = bool(pressed[keys['run']]) or bool(pad and pad.run)
    return held != bool(always)


CLICK = 'click'
ERASE, DONE = 'erase', 'done'     # X e Menu dentro dos menus
PAD_HELP = [
    ('Alavanca esquerda', 'Andar e navegar'), ('LT', 'Correr (segurar)'),
    ('A', 'Interagir e confirmar'), ('B', 'Esquivar e voltar'),
    ('Nos menus', 'Direcional escolhe, LB e RB mudam a página, Y muda a aba'),
    ('X, Y, RB e RT', 'Golpes 1 a 4'), ('LB + X, Y, RB e RT', 'Golpes 5 a 8'),
    ('Direcional cima', 'Alternar alvo'), ('Direcional direita', 'Capturar'),
    ('Direcional baixo', 'Mochila'), ('Direcional esquerda', 'Trocar parceiro'),
    ('LB + direcional', 'Exploração, contratos, suporte, objetivo'), ('Apertar a alavanca esquerda', 'Mega Evolução'),
    ('View e Menu', 'Mapa e pausa (LB + View abre a Pokédex)'),
    ('Alavanca direita', 'Mover o cursor (apertar clica)'),
    ('Ao escrever', 'Um teclado aparece na tela. X apaga e Menu termina'),
]


class Pad:
    """Controle no padrão Xbox. Funciona com qualquer modelo que o SDL reconheça."""
    DEAD = .24

    def __init__(self):
        self.pads, self.held, self.axes = {}, set(), {}
        self.module = None
        self.stick = (0, 0)
        try:
            from pygame._sdl2 import controller
            controller.init()
            self.module = controller
            for i in range(controller.get_count()):
                self.open(i)
        except (ImportError, p.error):
            pass

    def open(self, index):
        try:
            if self.module and self.module.is_controller(index):
                pad = self.module.Controller(index)
                self.pads[pad.as_joystick().get_instance_id()] = pad
        except p.error:
            pass

    @property
    def run(self):
        return self.axes.get(p.CONTROLLER_AXIS_TRIGGERLEFT, 0) > .4

    @property
    def shift(self):
        return p.CONTROLLER_BUTTON_LEFTSHOULDER in self.held

    def pair(self, x, y):
        v = V(self.axes.get(x, 0), self.axes.get(y, 0))
        return v if v.length() > self.DEAD else V()

    def move(self):
        return self.pair(p.CONTROLLER_AXIS_LEFTX, p.CONTROLLER_AXIS_LEFTY)

    def cursor(self, dt):
        v = self.pair(p.CONTROLLER_AXIS_RIGHTX, p.CONTROLLER_AXIS_RIGHTY)
        return v * v.length() * 950 * dt

    def event(self, e, menu=False):
        """Teclas padrão geradas pelo evento. `menu` usa direções no lugar de atalhos."""
        if e.type == p.CONTROLLERDEVICEADDED:
            self.open(e.device_index)
        elif e.type == p.CONTROLLERDEVICEREMOVED:
            self.pads.pop(e.instance_id, None)
            self.held.clear()
            self.axes.clear()
            self.stick = (0, 0)
        elif e.type == p.CONTROLLERBUTTONUP:
            self.held.discard(e.button)
        elif e.type == p.CONTROLLERBUTTONDOWN:
            self.held.add(e.button)
            return self.button(e.button, menu)
        elif e.type == p.CONTROLLERAXISMOTION:
            before = self.axes.get(e.axis, 0)
            self.axes[e.axis] = max(-1, e.value / 32767)
            if e.axis == p.CONTROLLER_AXIS_TRIGGERRIGHT and before <= .4 < self.axes[e.axis] and not menu:
                return [p.K_8 if self.shift else p.K_4]
            if e.axis in (p.CONTROLLER_AXIS_LEFTX, p.CONTROLLER_AXIS_LEFTY):
                x, y = (self.axes.get(a, 0) for a in (p.CONTROLLER_AXIS_LEFTX, p.CONTROLLER_AXIS_LEFTY))
                now = ((x > .6) - (x < -.6), 0) if abs(x) > abs(y) else (0, (y > .6) - (y < -.6))
                fresh = now != self.stick and any(now)
                self.stick = now
                if menu and fresh:
                    return [{(1, 0): p.K_RIGHT, (-1, 0): p.K_LEFT, (0, 1): p.K_DOWN, (0, -1): p.K_UP}[now]]
        return []

    def button(self, b, menu):
        arrows = {p.CONTROLLER_BUTTON_DPAD_UP: p.K_UP, p.CONTROLLER_BUTTON_DPAD_DOWN: p.K_DOWN,
                  p.CONTROLLER_BUTTON_DPAD_LEFT: p.K_LEFT, p.CONTROLLER_BUTTON_DPAD_RIGHT: p.K_RIGHT}
        plain = {p.CONTROLLER_BUTTON_DPAD_UP: p.K_t, p.CONTROLLER_BUTTON_DPAD_DOWN: p.K_i,
                 p.CONTROLLER_BUTTON_DPAD_LEFT: p.K_p, p.CONTROLLER_BUTTON_DPAD_RIGHT: p.K_e}
        second = {p.CONTROLLER_BUTTON_DPAD_UP: p.K_x, p.CONTROLLER_BUTTON_DPAD_DOWN: p.K_g,
                  p.CONTROLLER_BUTTON_DPAD_LEFT: p.K_j, p.CONTROLLER_BUTTON_DPAD_RIGHT: p.K_l}
        if b in arrows:
            return [(arrows if menu else second if self.shift else plain)[b]]
        if menu and b in (p.CONTROLLER_BUTTON_LEFTSHOULDER, p.CONTROLLER_BUTTON_RIGHTSHOULDER):
            return [p.K_q if b == p.CONTROLLER_BUTTON_LEFTSHOULDER else p.K_e]
        moves = (p.CONTROLLER_BUTTON_X, p.CONTROLLER_BUTTON_Y, p.CONTROLLER_BUTTON_RIGHTSHOULDER)
        if b == p.CONTROLLER_BUTTON_BACK and self.shift:
            return [p.K_TAB]
        if menu and b == p.CONTROLLER_BUTTON_Y:
            return [p.K_TAB]
        if menu and b == p.CONTROLLER_BUTTON_X:
            return [ERASE]
        if menu and b == p.CONTROLLER_BUTTON_START:
            return [DONE]
        if b in moves and not menu:
            return [p.K_1 + moves.index(b) + 4 * self.shift]
        if b == p.CONTROLLER_BUTTON_LEFTSTICK:
            return [] if menu else [p.K_LCTRL]
        return {p.CONTROLLER_BUTTON_A: [p.K_RETURN],
                p.CONTROLLER_BUTTON_B: [p.K_ESCAPE if menu else p.K_SPACE],
                p.CONTROLLER_BUTTON_START: [p.K_ESCAPE], p.CONTROLLER_BUTTON_BACK: [p.K_m],
                p.CONTROLLER_BUTTON_RIGHTSTICK: [CLICK]}.get(b, [])
