"""Run every test*.py inside tests/ in an isolated headless subprocess."""
import os
from pathlib import Path
import subprocess
import sys
import time

TESTS_DIR = Path(__file__).resolve().parent
ROOT = TESTS_DIR.parent


def main() -> int:
    files = sorted(TESTS_DIR.glob('test*.py'))
    env = dict(os.environ)
    env.setdefault('SDL_VIDEODRIVER', 'dummy')
    env.setdefault('SDL_AUDIODRIVER', 'dummy')

    failed = []
    t0 = time.monotonic()
    for test_file in files:
        start = time.monotonic()
        proc = subprocess.run(
            [sys.executable, str(test_file)],
            cwd=str(ROOT),
            env=env,
            capture_output=True,
            text=True,
        )
        elapsed = time.monotonic() - start
        rel = test_file.relative_to(ROOT)
        if proc.returncode == 0:
            print(f'PASS  {rel} ({elapsed:.2f}s)')
        else:
            print(f'FAIL  {rel} ({elapsed:.2f}s)')
            if proc.stdout.strip():
                print('  stdout:', proc.stdout.strip().splitlines()[-1])
            if proc.stderr.strip():
                for line in proc.stderr.strip().splitlines()[-8:]:
                    print('  stderr:', line)
            failed.append(str(rel))

    total = time.monotonic() - t0
    print(f'\n{len(files) - len(failed)}/{len(files)} passed in {total:.2f}s')
    return 1 if failed else 0


if __name__ == '__main__':
    raise SystemExit(main())
