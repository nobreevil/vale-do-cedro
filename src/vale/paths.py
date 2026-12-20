"""Central filesystem paths for Vale do Cedro."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / 'data'
ASSETS_DIR = ROOT / 'assets'
MAPS_DIR = ASSETS_DIR / 'maps'
PORTRAITS_DIR = ASSETS_DIR / 'portraits'
AUDIO_DIR = ASSETS_DIR / 'audio'
PREVIEWS_DIR = ROOT / 'previews'
REFERENCIAS_DIR = ROOT / 'referencias'


def data_path(name: str) -> Path:
    return DATA_DIR / name


def map_path(name: str) -> Path:
    return MAPS_DIR / name


def portrait_path(name: str) -> Path:
    return PORTRAITS_DIR / name


def audio_path(key: str) -> Path:
    return AUDIO_DIR / f'{key}.wav'
