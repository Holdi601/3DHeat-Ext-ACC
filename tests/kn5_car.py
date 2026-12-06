"""A made-up car model: a body, a glass roof and four wheels under WHEEL_* nodes, as Assetto Corsa lays a car out."""

from __future__ import annotations

import numpy as np


def translate(x, y, z):
    m = np.eye(4)
    m[3, :3] = (x, y, z)
    return list(m.flatten())


def grid(x0, x1, z0, z1, y=0.0, n=4):
    xs = np.linspace(x0, x1, n)
    zs = np.linspace(z0, z1, n)
    pos = [(x, y, z) for z in zs for x in xs]
    tri = []
    for j in range(n - 1):
        for i in range(n - 1):
            a = j * n + i
            tri += [(a, a + 1, a + n), (a + 1, a + n + 1, a + n)]
    return pos, tri


def car_nodes(detail: int):
    wheels = []
    for name, (x, z) in (("WHEEL_LF", (0.8, 1.3)), ("WHEEL_RF", (-0.8, 1.3)), ("WHEEL_LR", (0.8, -1.2)), ("WHEEL_RR", (-0.8, -1.2))):
        tyre = grid(-0.1, 0.1, -0.33, 0.33, 0.0, 2)
        tyre_pos = [(p[0], p[2], 0.0) for p in tyre[0]]
        wheels.append(("dummy", name, translate(x, 0.33, z), [("mesh", f"TYRE_{name[-2:]}", tyre_pos, tyre[1], 0)]))
    body_pos, body_tri = grid(-0.9, 0.9, -2.0, 2.1, 0.6, detail)
    return [("mesh", "body", body_pos, body_tri, 0), *wheels]
