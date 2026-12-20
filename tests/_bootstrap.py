"""Ensure src/, tests/, and tools/inspect/ are importable when running any test directly."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
for rel in ('src', 'tests', 'tools/inspect'):
    entry = str(ROOT / rel)
    if entry not in sys.path:
        sys.path.insert(0, entry)
