"""Frame cues for picture and sound. Pure Python, frames start at one."""

from math import pi, sin, cos, exp, sqrt

CUES = (
    (1, "Loaded drive"),
    (22, "Edge failure"),
    (39, "First strands"),
    (68, "Ply lifts"),
    (91, "Fasteners let go"),
    (113, "Hanging on"),
    (122, "Final cord"),
    (135, "Whip"),
    (152, "Over the rim"),
    (168, "Runout"),
)


def smooth(a, b, f):
    v = min(1.0, max(0.0, (f - a) / (b - a)))
    return v * v * (3.0 - 2.0 * v)


def onset(y):
    """Fracture front delayed across the belt, from near to far."""
    return 22.0 + 82.0 * (y + 0.038 * sin(15 * y) + 0.011 * sin(43 * y))


def failure(j, count):
    u = j / (count - 1)
    last = round((count - 1) * 0.384)
    if j == last:
        return 122.0
    if j == last - 1:
        return 115.0
    if j == last + 2:
        return 117.0
    if j == 0:
        return 39.0
    stagger = (0.0, 7.0, 49.0, 2.0, 29.0, 9.0, 3.0, 35.0, 1.0, 18.0, 5.0)[j % 11]
    return min(
        114.7,
        max(39.0, 39.0 + 72.0 * u + (1.0 - 0.84 * u) * stagger + 1.69 * sin(j * 2.21)),
    )


def latch_time(j):
    return [61.0, 90.0, 104.0][j]


def clip_numbers(n):
    return [0, max(1, int(n * 0.32)), int(n * 0.66)]
