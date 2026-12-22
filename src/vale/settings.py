"""Persistent player settings (audio, effects, display) for Vale do Cedro.

Settings(None) keeps everything in memory (used by tests); main() passes
ROOT/'configuracoes.json' so choices survive between sessions.
"""
from pathlib import Path
import json
from vale import controls

DEFAULTS = {
    'music': 0.7,        # forest ambience / background loops
    'sfx': 0.85,         # moves, UI chimes, capture, clinic
    'effects': True,     # camera shake, hitstop and lighting FX
    'auto_attack': True, # PXG-style auto-attack when a battle starts
    'fullscreen': False,
    'show_fps': False,
    'crisp': True,       # quadro em 1650 x 990; desligado, 1100 x 660
    'panel_battle': True, # painéis fixos do campo, abertos ou só o título
    'panel_bag': True,
    'panel_log': True,
    'always_run': False, # corre sem segurar a tecla; segurar passa a andar
}

# Shared live volume table read by combat.play() and lighting.mix_forest().
VOLUME = {'music': DEFAULTS['music'], 'sfx': DEFAULTS['sfx']}


# Roupas da primeira versão do mundo online, guardadas como um número só.
OLD = {1: (0, 2, 5, 0, 0, 0, 5, 5, 0, 3), 2: (0, 2, 11, 0, 0, 0, 11, 11, 0, 13), 3: (0, 2, 9, 0, 0, 0, 9, 9, 0, 6),
       4: (0, 2, 15, 0, 0, 0, 15, 15, 0, 2), 5: (0, 2, 13, 0, 0, 0, 13, 13, 0, 7)}


def _seals(raw):
    """Identidade conhecida de cada servidor (net/wire.py), pelo endereço."""
    raw = raw if isinstance(raw, dict) else {}
    good = [(k, v) for k, v in raw.items() if isinstance(k, str) and len(k) < 300 and isinstance(v, str) and len(v) == 64]
    return dict(good[-40:])


def _identity(raw):
    """Nome, aparência e servidor do jogador no mundo online. A senha nunca é guardada."""
    from vale.net.protocol import PLAIN, clean_look, clean_name
    raw = raw if isinstance(raw, dict) else {}
    server, look = raw.get('server'), raw.get('look')
    return dict(name=clean_name(raw.get('name')), server=server[:80] if isinstance(server, str) else '',
                look=list(clean_look(OLD.get(look) if type(look) is int else look) or PLAIN),
                account=raw.get('account') is True,     # já entrou numa conta por aqui
                seals=_seals(raw.get('seals')), muted=[n for q in (raw.get('muted') if isinstance(raw.get('muted'), list) else [])[-200:] if (n := clean_name(q))])


def _clamp01(v):
    return max(0.0, min(1.0, round(float(v), 2)))


class Settings:
    def __init__(self, path=None):
        self.path = Path(path) if path else None
        self.data = dict(DEFAULTS)
        raw = {}
        if self.path and self.path.exists():
            try:
                raw = json.loads(self.path.read_text(encoding='utf-8'))
                raw = raw if isinstance(raw, dict) else {}
                for k, default in DEFAULTS.items():
                    v = raw.get(k)
                    if isinstance(default, bool):
                        if isinstance(v, bool):
                            self.data[k] = v
                    elif isinstance(v, (int, float)) and not isinstance(v, bool):
                        self.data[k] = _clamp01(v)
            except (OSError, ValueError, TypeError):
                pass
        self.net = _identity(raw.get('net') if isinstance(raw, dict) else None)
        controls.load(raw.get('keys') if isinstance(raw, dict) else None)
        self.apply_volume()

    def __getattr__(self, name):
        data = self.__dict__.get('data')
        if data is not None and name in data:
            return data[name]
        raise AttributeError(name)

    def set(self, key, value):
        if key not in DEFAULTS:
            raise KeyError(key)
        self.data[key] = _clamp01(value) if isinstance(DEFAULTS[key], float) else bool(value)
        self.apply_volume()
        self.save()

    def identify(self, **values):
        self.net = _identity(self.net | values)
        self.save()

    def toggle(self, key):
        self.set(key, not self.data[key])

    def nudge(self, key, step):
        self.set(key, self.data[key] + step)

    def apply_volume(self):
        VOLUME['music'] = self.data['music']
        VOLUME['sfx'] = self.data['sfx']

    def save(self):
        if not self.path:
            return
        try:
            self.path.write_text(json.dumps(self.data | {'keys': controls.changed(), 'net': self.net}, indent=1), encoding='utf-8')
        except OSError:
            pass
