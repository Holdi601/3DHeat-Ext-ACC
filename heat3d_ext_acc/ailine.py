"""
A track's racing line as Assetto Corsa Competizione keeps it in the install:
`AC2/Content/Cache/<track>/fastlane.ai`, one plain file a track.

The layout is the first game's AI line with wider numbers (version 8): a
header of four int32 (version, point count, two zeros), then per point its
position (three float64, metres, Y up), the distance along the line (float64)
and an id (int32) - 36 bytes; then the point count again and per point 20
float32: speed, throttle, brake and lateral g (zero in these files), the
curve's radius, the room to the left and to the right of the line, a second
left/right pair, the camber, the direction, the ground's normal (x, y, z), the
segment's length, the forward vector (x, y, z), a tag and the grade. A
spatial lookup grid follows, which is not needed here.

The first game's version 7 (float32 positions, 18 values a point) is read
too. Left is the side `normal x forward` points to (checked on the files: in
corners the line keeps less room on the inside).
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

EXTRA_V8 = ("speed", "gas", "brake", "latG", "radius", "sideLeft", "sideRight", "sideLeft2", "sideRight2", "camber",
            "direction", "normalX", "normalY", "normalZ", "length", "forwardX", "forwardY", "forwardZ", "tag", "grade")
EXTRA_V7 = ("speed", "gas", "brake", "latG", "radius", "sideLeft", "sideRight", "camber", "direction",
            "normalX", "normalY", "normalZ", "length", "forwardX", "forwardY", "forwardZ", "tag", "grade")


class Unreadable(ValueError):
    pass


@dataclass
class Line:
    version: int
    positions: np.ndarray  # (n, 3) metres
    distance: np.ndarray  # (n,)
    extra: dict[str, np.ndarray] = field(default_factory=dict)

    @property
    def length(self) -> float:
        """Around the lap: the last point's distance plus the step back to the first."""
        if len(self.distance) < 2:
            return 0.0
        return float(self.distance[-1] + np.linalg.norm(self.positions[0] - self.positions[-1]))

    def frames(self) -> tuple[np.ndarray, np.ndarray]:
        """Per point the ground's normal and the unit vector to the left."""
        p = self.positions
        if all(k in self.extra for k in ("forwardX", "normalX")):
            fwd = np.c_[self.extra["forwardX"], self.extra["forwardY"], self.extra["forwardZ"]]
            up = np.c_[self.extra["normalX"], self.extra["normalY"], self.extra["normalZ"]]
        else:
            fwd = np.roll(p, -1, axis=0) - np.roll(p, 1, axis=0)
            up = np.tile([0.0, 1.0, 0.0], (len(p), 1))
        bad = np.linalg.norm(up, axis=1) < 0.5
        up[bad] = (0.0, 1.0, 0.0)
        left = np.cross(up, fwd)
        n = np.linalg.norm(left, axis=1, keepdims=True)
        left = np.divide(left, n, out=np.zeros_like(left), where=n > 1e-9)
        return up / np.linalg.norm(up, axis=1, keepdims=True), left

    def edges(self, pair: int = 1) -> tuple[np.ndarray, np.ndarray] | None:
        """The track's left and right edges from the room either side of the line (pair 1 or 2)."""
        kl, kr = ("sideLeft", "sideRight") if pair == 1 else ("sideLeft2", "sideRight2")
        if kl not in self.extra:
            return None
        _up, left = self.frames()
        return (self.positions + left * self.extra[kl][:, None], self.positions - left * self.extra[kr][:, None])


def read(path: str | Path) -> Line:
    return parse(Path(path).read_bytes())


def parse(data: bytes) -> Line:
    if len(data) < 16:
        raise Unreadable("too short for an AI line")
    version, count = struct.unpack_from("<2i", data, 0)
    if version >= 8:
        point, names, wide = 36, EXTRA_V8, True
    else:
        point, names, wide = 20, EXTRA_V7, False
    if not 1 < count < 10_000_000 or 16 + count * point > len(data):
        raise Unreadable(f"{count} points do not fit the file")
    rec = np.frombuffer(data, dtype=np.uint8, count=count * point, offset=16).reshape(count, point)
    if wide:
        positions = rec[:, :24].copy().view("<f8").astype(np.float64)
        distance = rec[:, 24:32].copy().view("<f8")[:, 0].astype(np.float64)
    else:
        positions = rec[:, :12].copy().view("<f4").astype(np.float64)
        distance = rec[:, 12:16].copy().view("<f4")[:, 0].astype(np.float64)
    if not np.all(np.isfinite(positions)) or np.abs(positions).max() > 1e6:
        raise Unreadable("positions that are not track coordinates")
    extra: dict[str, np.ndarray] = {}
    at = 16 + count * point
    if at + 4 <= len(data):
        n = struct.unpack_from("<i", data, at)[0]
        k = len(names)
        if n == count and at + 4 + n * 4 * k <= len(data):
            table = np.frombuffer(data, dtype="<f4", count=n * k, offset=at + 4).reshape(n, k).astype(np.float64)
            extra = {name: table[:, i] for i, name in enumerate(names)}
    return Line(version, positions, distance, extra)
