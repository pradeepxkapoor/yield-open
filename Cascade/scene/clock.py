"""The physical clock, geometry and launch poses shared by Blender and the Bullet bake.
Distances in metres. Right handed coordinates, positive Z points up.
"""

import numpy as np
from math import cos, sin, pi, exp, sqrt

MOUNT = {
    "rock": [
        [0.99433762, 0.09177282, -0.05357616, 2.23109674],
        [-0.1027805, 0.9586255, -0.26546809, -0.98587626],
        [0.02699672, 0.2694715, 0.96262985, 2.76881766],
        [0, 0, 0, 1],
    ],
    "rotor": [
        [-0.55497831, 0.09177282, 0.82678705, 2.23109674],
        [0.27392727, 0.9586255, 0.07746606, -0.98587626],
        [-0.78546983, 0.2694715, -0.55715543, 2.76881766],
        [0, 0, 0, 1],
    ],
    "ball": [
        [0.89589858, -0.43799016, -0.07436675, -7.53926134],
        [0.43648896, 0.89897978, -0.03623208, -2.2997067],
        [0.0827235, 0, 0.99657255, 3.53548527],
        [0, 0, 0, 1],
    ],
    "gears": [
        [
            [0.73596585, 0, 0.6770187, 3.94000006],
            [0, 1, 0, -1.75],
            [-0.6770187, 0, 0.73596585, 1.26199996],
            [0, 0, 0, 1],
        ],
        [
            [-0.80986243, 0, 0.58661979, 5.38899994],
            [0, 1, 0, -1.75],
            [-0.58661979, 0, -0.80986243, 1.26199996],
            [0, 0, 0, 1],
        ],
    ],
    "cables": [
        [
            [0.93617076, 0.02105379, 0.39303356, 2.08792019],
            [0.02105379, 0.99305552, -0.12964039, -2.53658342],
            [-0.3509146, 0.11574763, 1.04075778, 3.06453443],
            [0, 0, 0, 1],
        ],
        [
            [0.9305383, 0.0216573, 0.41170844, 2.18337655],
            [0.0216573, 0.99324751, -0.12836558, -2.54645038],
            [-0.36555368, 0.11397509, 1.04042292, 3.06712627],
            [0, 0, 0, 1],
        ],
    ],
}
RATE = np.array(
    [
        [1, 0],
        [16, 0.101],
        [32, 0.199],
        [49, 0.398],
        [63, 0.578],
        [75, 0.675],
        [82, 0.714],
        [99, 0.798],
        [112, 0.912],
        [140, 1.08],
        [156, 1.202],
        [182, 1.528],
        [210, 1.997],
        [235, 2.46],
        [252, 2.852],
        [270, 3.42],
        [292, 4.29],
        [312, 5.125],
    ]
)


# Monotone interpolation with continuous slope even in the hold on first contact.
def seconds(f):
    t, v = RATE.T
    i = min(len(t) - 2, max(0, np.searchsorted(t, f) - 1))
    h = t[i + 1] - t[i]
    u = (f - t[i]) / h
    slope = np.diff(v) / np.diff(t)
    a = slope[max(0, i - 1)]
    b = slope[i]
    c = slope[min(len(slope) - 1, i + 1)]
    return float(
        (1 - u) ** 2 * ((1 + 2 * u) * v[i] + u * h * 2 * a * b / (a + b))
        + u * u * ((3 - 2 * u) * v[i + 1] + (u - 1) * h * 2 * b * c / (b + c))
    )


def frame_at(t):
    return np.interp(t, TIME, np.arange(1, len(TIME) + 1))


TIME = np.array([seconds(f) for f in range(1, 313)])


def turn_y(th):
    c = cos(th)
    h = sin(th)
    return np.array([[c, 0, h], [0, 1, 0], [-h, 0, c]])


def turn_z(th):
    c = cos(th)
    h = sin(th)
    return np.array([[c, -h, 0], [h, c, 0], [0, 0, 1]])


def turn_x(th):
    c = cos(th)
    h = sin(th)
    return np.array([[1, 0, 0], [0, c, -h], [0, h, c]])


def smooth(a, b, t):
    u = min(1.0, max(0.0, (t - a) / (b - a)))
    return u * u * (3.0 - 2.0 * u)


def decay(t, start, rate, omega):
    u = max(0, t - start)
    return sin(omega * u) * exp(-rate * u)


def spin_at(t):
    return (
        1.376 * min(0.632, t)
        - 0.144 * min(0.632, t) ** 2
        + 0.127 * (1 - exp(-max(0, t - 0.632) * 9))
        - 0.227 * smooth(0.736, 1.543, t)
        + 0.106 * decay(t, 1.079, 4.29, 11.25)
    )


def mount_pose(t):
    p = np.array(MOUNT["rock"])[:3, 3].copy()
    d = max(0.0, t - seconds(32))
    # Free descent, sacrificial bed, then the centre breaks through to a second landing.
    fall = 4.905 * min(d, 0.878) ** 2
    bounce = 0.244 * decay(t, 1.077, 3.42, 15.03)
    settle = smooth(1.095, 2.24, t)
    p += np.array(
        [
            0.239 * d
            - 0.241 * max(0, d - 1.062)
            - 0.462 * smooth(0.748, 1.52, t)
            - 0.379 * settle,
            -0.28 * d
            + 0.28 * max(d - 1.43, 0)
            - 0.221 * smooth(0.78, 1.42, t)
            - 0.438 * settle,
            -fall + 0.043 * decay(t, 0.081, 13, 55) + bounce - 0.099 * settle,
        ]
    )
    tilt = (
        0.068 * smooth(0.147, 0.605, t)
        - 0.356 * smooth(0.665, 1.115, t)
        - 0.989 * smooth(1.11, 2.155, t)
        - 0.061 * decay(t, 2.155, 4.74, 20.1)
    )
    r = turn_z(0.103 * smooth(0.565, 1.623, t) - 0.126 * settle) @ turn_x(tilt)
    return (
        p,
        r @ np.array(MOUNT["rock"])[:3, :3],
        r @ np.array(MOUNT["rotor"])[:3, :3] @ turn_y(spin_at(t)),
    )


def wheel_piece(i, spoke=False):
    a = i * pi / 8
    return turn_y(-a) @ np.array([2.29 if spoke else 3.888, 0.0, 0.0]), turn_y(-a)


def carried(i, spoke, t):
    p, _, r = mount_pose(t)
    a, q = wheel_piece(i, spoke)
    return p + r @ a, r @ q


# The upper arc and its three ribs hold together to keep the wheel identifiable.
intact = {12, 13, 14, 15, 0}
breaktime = {
    1: 0.923,
    2: 0.851,
    3: 0.776,
    4: 0.662,
    5: 0.702,
    6: 0.737,
    7: 0.817,
    8: 0.889,
    9: 0.867,
    10: 0.897,
    11: 0.928,
}


def gearpose(index, t):
    m = np.array(MOUNT["gears"][index])
    return m[:3, 3], m[:3, :3] @ turn_y(
        spin_at(t) * (-2.5 if index == 0 else 2.5 * 44 / 28)
    )
