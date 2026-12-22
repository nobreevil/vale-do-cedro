"""Central filesystem paths for Vale do Cedro."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / 'data'
ASSETS_DIR = ROOT / 'assets'
MAPS_DIR = ASSETS_DIR / 'maps'
MAP_PROPS_DIR = MAPS_DIR / 'props'
PORTRAITS_DIR = ASSETS_DIR / 'portraits'
AUDIO_DIR = ASSETS_DIR / 'audio'
SPRITES_DIR = ASSETS_DIR / 'sprites'
POKEBALLS_DIR = ASSETS_DIR / 'pokeballs'
VFX_DIR = ASSETS_DIR / 'vfx'
HM_DIR = ASSETS_DIR / 'hm'
PREVIEWS_DIR = ROOT / 'previews'
REFERENCIAS_DIR = ROOT / 'referencias'


def data_path(name: str) -> Path:
    return DATA_DIR / name


def map_path(name: str) -> Path:
    return MAPS_DIR / name


def map_prop_path(name: str) -> Path:
    return MAP_PROPS_DIR / name


def portrait_path(name: str) -> Path:
    return PORTRAITS_DIR / name


def audio_path(key: str) -> Path:
    """Efeitos em WAV e temas longos em OGG."""
    ogg = AUDIO_DIR / f'{key}.ogg'
    return ogg if ogg.exists() else AUDIO_DIR / f'{key}.wav'


def sprite_dir(actor_id: str) -> Path:
    return SPRITES_DIR / actor_id


def pokeball_path(ball_id: str) -> Path:
    return POKEBALLS_DIR / f'{ball_id}.png'


def vfx_path(name: str) -> Path:
    return VFX_DIR / f'{name}.png'


def hm_path(name: str) -> Path:
    return HM_DIR / f'{name}.png'
