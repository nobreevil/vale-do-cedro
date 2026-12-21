"""Check the arrow anchors, all eight walk cycles and camera study paths."""

import sys
from pathlib import Path
from math import tau
from test_clinic import Motion, RIGS, p

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools/demos"))
from directions import route, Ward

if __name__ == "__main__":
    for direction in range(8):
        m = Motion(RIGS["trainer"], direction)
        m.walking = True
        poses = set()
        for j in range(16):
            m.phase = (j + 0.1) * tau / 16
            frame = m.pose(0)[0]
            bounds = frame.get_bounding_rect()
            assert 78 == bounds.bottom and 0 < bounds.left < bounds.right < 80
            poses.add(p.image.tobytes(frame, "RGBA"))
        assert len(poses) >= 10, (direction, len(poses))
    board = Ward(2).im
    arrow = p.Color("#ffe9ac")
    for j in range(2):
        y = 296 + j * 13
        assert board.get_at((434, y)) == arrow
        assert board.get_at((434 + (1 - 2 * j) * 5, y - 4)) == arrow
        assert board.get_at((434 - (1 - 2 * j) * 5, y - 4)) != arrow
    for k in range(2, 5):
        frames = [a[0][0] for _, a in route(k, 60)]
        moving = [
            i
            for i, (a, b) in enumerate(zip(frames, frames[1:]))
            if a.distance_to(b) > 0.0001
        ]
        assert moving == list(range(min(moving), max(moving) + 1))
