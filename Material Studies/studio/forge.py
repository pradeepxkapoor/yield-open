"""Mesh and camera tools for YIELD. World is Z up. All lengths in shot space."""

import numpy as np
from scipy.spatial.transform import Rotation
import math, os, time
from math import pi, sin, cos, sqrt, radians, atan2

F = np.float32
I = np.uint32
V = lambda *x: np.array(x, dtype=float)
TAU = 2 * pi
X, Y, Z = np.eye(3)
O = np.zeros(3)
E = np.eye(3)


def unit(v):
    return np.array(v) / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1.0e-14)


def rot(axis, angle):
    return Rotation.from_rotvec(unit(axis) * angle).as_matrix()


def rz(a):
    return np.array([[cos(a), -sin(a), 0], [sin(a), cos(a), 0], [0, 0, 1]])


def rx(a):
    return np.array([[1, 0, 0], [0, cos(a), -sin(a)], [0, sin(a), cos(a)]])


def ry(a):
    return np.array([[cos(a), 0, sin(a)], [0, 1, 0], [-sin(a), 0, cos(a)]])


def orient(direction, up=Z):
    z = unit(direction)
    x = np.cross(up, z)
    if x @ x < 1e-10:
        x = np.cross(Y, z)
    x = unit(x)
    return np.stack([x, np.cross(z, x), z], axis=1)


def mat(R=E, t=O):
    return np.column_stack((R, t)).astype(F)


def pivot(R, p, loc=None):
    return mat(R, (p if loc is None else loc) - R @ np.asarray(p))


def lerp(a, b, t):
    return np.asarray(a) * (1 - t) + np.asarray(b) * t


def ease(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def nlens(f):
    return 2 * math.degrees(math.atan(18 / f))


def cam(
    eye, look, mm, iris=0.0, focus=None, roll=0.0, ex=1.0, bloom=1.0, vig=1.0, flare=0.0
):
    eye = np.array(eye)
    look = np.array(look)
    d = unit(look - eye)
    r = unit(np.cross(d, Z))
    u = np.cross(r, d)
    if focus is None:
        fd = np.linalg.norm(look - eye)
    elif np.ndim(focus) > 0:
        fd = np.dot(np.array(focus) - eye, d)
    else:
        fd = focus
    return np.array(
        [
            [*eye, 18 / mm],
            [*d, iris],
            [*(r * cos(roll) + u * sin(roll)), fd],
            [*(u * cos(roll) - r * sin(roll)), ex],
            [bloom, vig, flare, 0],
        ],
        dtype=F,
    )


def orbit(look, az, alt, dist, mm, *a, **kw):
    return cam(
        np.array(look) + dist * V(sin(az) * cos(alt), -cos(az) * cos(alt), sin(alt)),
        look,
        mm,
        *a,
        **kw,
    )


# Material identifiers are shared with metal.slang
(
    FLOOR,
    BLACK,
    STEEL,
    BRASS,
    IRON,
    PAINT,
    RUBBER,
    GLASS,
    CHIP,
    AZURE,
    WHITE,
    BISQUE,
    ASH,
    CUT,
    CONC,
    CORE,
    BALL,
    ALLOY,
    BRONZE,
    ENAMEL,
    OXIDE,
    CABLE,
    DULL,
    RED,
    DEEP,
    BOARD,
    TILE,
    GRID,
    BRICK,
    MARBLE,
) = range(30)
WARM, COOL, STRIP, LAMP, WHITEHOT, STREAK, DAY, GLIMMER = range(30, 38)


def grid(u, v, wrap=False):
    a = np.arange((u - 1) * (v if wrap else v - 1), dtype=I).reshape(u - 1, -1)
    if wrap:
        b = np.roll(a, -1, 1)
    else:
        a += np.arange(u - 1, dtype=I)[:, None]
        b = a + 1
    return np.stack([a, b, a + v, b, b + v, a + v], -1).reshape(-1, 3)


def smoothnorm(p, faces):
    a, b, c = p[faces].transpose(1, 0, 2)
    cr = np.cross(b - a, c - a)
    return unit(
        np.array(
            [
                np.bincount(
                    faces.ravel(), weights=np.repeat(cr[:, i], 3), minlength=len(p)
                )
                for i in range(3)
            ]
        ).T
    )


def gridnorm(p, wrap=False):
    d1 = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    d2 = np.roll(p, -1, 1) - np.roll(p, 1, 1)
    d1[0] = p[1] - p[0]
    d1[-1] = p[-1] - p[-2]
    if not wrap:
        d2[:, 0] = p[:, 1] - p[:, 0]
        d2[:, -1] = p[:, -1] - p[:, -2]
    return unit(np.cross(d2, d1))


_cube_p = (
    np.array([[(-1, 1)[i >> j & 1] for j in range(3)] for i in range(8)], dtype=float)
    * 0.5
)
_cube_f = np.array(
    [
        [0, 2, 3],
        [0, 3, 1],
        [4, 5, 7],
        [4, 7, 6],
        [0, 1, 5],
        [0, 5, 4],
        [2, 6, 7],
        [2, 7, 3],
        [0, 4, 6],
        [0, 6, 2],
        [1, 3, 7],
        [1, 7, 5],
    ],
    dtype=I,
)
from functools import lru_cache


@lru_cache(1024)
def bevelcube(x, y, z, b, seg):
    size = np.array([x, y, z])
    b = min(b, min(size) * 0.499)
    a = np.linspace(0, 1, seg + 1)
    coord = [np.r_[-l / 2 + b * a, l / 2 - b * a[::-1]] for l in size]
    pts = []
    tri = []
    norm = []
    for side in range(3):
        for sign in [-1, 1]:
            x = (side + 1) % 3
            y = (side + 2) % 3
            if sign < 0:
                x, y = y, x
            u, v = np.meshgrid(coord[x], coord[y])
            p = np.zeros((u.size, 3))
            p[:, x] = u.ravel()
            p[:, y] = v.ravel()
            p[:, side] = sign * size[side] * 0.5
            q = np.clip(p, -size * 0.5 + b, size * 0.5 - b)
            n = unit(p - q)
            tri.append(grid(*u.shape) + len(pts) * u.size)
            pts.append(q + n * b)
            norm.append(n)
    return np.vstack(pts), np.vstack(tri), np.vstack(norm)


@lru_cache(512)
def cir(n):
    a = np.arange(n) * TAU / n
    return np.stack((np.cos(a), np.sin(a), a * 0), 1)


@lru_cache(256)
def cylf(n):
    k = np.arange(n, dtype=I)
    j = (k + 1) % n
    return np.stack(
        [
            k,
            j,
            k + n,
            j,
            j + n,
            k + n,
            k,
            k * 0 + n * 2,
            j,
            k + n,
            j + n,
            k * 0 + n * 2 + 1,
        ],
        1,
    ).reshape(-1, 3)


class World:
    def __init__(self, seed=315):
        self.raw = []
        self.count = 0
        self.ntri = 0
        self.nodes = [mat()]
        self.rng = np.random.default_rng(seed)
        self.lights = []
        self.haze = 0.08
        self.env = 0.45
        self.atmo = 0.0
        self.bounce = 0.14
        self.grade = [1.0, 1.0, 1.0]
        self.noise = 1.0
        self.ambient = [0.34, 0.44, 0.59]
        self.fogcol = [0.13, 0.16, 0.21]
        self.kind = 0
        self.media = None
        self.heat = 0

    def node(self, M=None):
        self.nodes.append(mat() if M is None else M)
        return len(self.nodes) - 1

    def mesh(self, p, f, m, b=0, n=None, uv=None, par=0, attr=None):
        p = np.asarray(p, F).reshape(-1, 3)
        f = np.asarray(f, I).reshape(-1, 3)
        if not len(f):
            return
        start = self.count
        self.count += len(p)
        self.ntri += len(f)
        buf = np.empty((len(p), 12), F)
        buf[:, :3] = p
        buf[:, 3] = b
        buf[:, 4:7] = 0 if n is None else np.asarray(n).reshape(-1, 3)
        buf[:, 7] = par
        buf[:, 8:11] = p if uv is None else np.asarray(uv).reshape(-1, 3)
        buf[:, 11] = 0 if attr is None else attr
        mf = np.empty((len(f), 4), I)
        mf[:, :3] = f + start
        mf[:, 3] = m
        self.raw.append((buf, mf))
        return slice(start, self.count)

    def finalize(self):
        self.vert = np.concatenate([x[0] for x in self.raw])
        self.tri = np.concatenate([x[1] for x in self.raw])
        self.raw.clear()
        self.nodes = np.array(self.nodes, F)
        self.base = self.nodes.copy()
        print(
            "Built",
            len(self.nodes),
            "links",
            len(self.vert),
            "vertices",
            len(self.tri),
            "triangles",
            flush=True,
        )
        assert np.isfinite(self.vert).all() and self.tri[:, :3].max() < len(self.vert)
        return self

    def box(self, c, size, m, b=0, R=E, bev=0, seg=2, par=0, local=False):
        if bev > 0:
            p, f, n = bevelcube(*size, bev, seg)
            n = n @ R.T
        else:
            p, f, n = _cube_p * size, _cube_f, None
        return self.mesh(p @ R.T + c, f, m, b, n, p if local else None, par)

    def rod(self, a, end, r, m, b=0, s=12, bevel=0, par=0):
        v = np.array(end) - a
        h = np.linalg.norm(v)
        if h > 1.0e-7:
            return self.cyl(np.array(a) + 0.5 * v, r, h, m, b, orient(v), s, bevel, par)

    def beam(self, a, end, w, d, m, b=0, up=Z, bev=0, par=0):
        v = np.array(end) - a
        return self.box(
            np.array(a) + 0.5 * v,
            (w, d, np.linalg.norm(v)),
            m,
            b,
            orient(v, up),
            bev,
            1,
            par,
            True,
        )

    def cyl(self, c, r, h, m, b=0, R=E, s=64, bevel=0, par=0):
        if bevel:
            q = min(bevel, r * 0.49, h * 0.49)
            pro = [
                (0, -h / 2),
                (r - q, -h / 2),
                (r - 0.293 * q, -h / 2 + 0.293 * q),
                (r, -h / 2 + q),
                (r, h / 2 - q),
                (r - 0.293 * q, h / 2 - 0.293 * q),
                (r - q, h / 2),
                (0, h / 2),
            ]
            return self.lathe(c, pro, m, b, R, s, True, par)
        ring = cir(s) * r
        p = np.vstack((ring - Z * h / 2, ring + Z * h / 2, -Z * h / 2, Z * h / 2))
        return self.mesh(p @ R.T + c, cylf(s), m, b, par=par)

    def lathe(self, c, profile, m, b=0, R=E, s=96, smooth=True, par=0):
        prof = np.array(profile)
        ring = cir(s)
        d = np.diff(prof, axis=0)
        p = prof[:, None, 0:1] * ring + prof[:, None, 1:2] * Z
        n = None
        if smooth:
            v = unit(d)
            mid = unit(v[1:] + v[:-1])
            d = np.vstack([v[:1], mid, v[-1:]])
            n = (d[:, None, 1:2] * ring - d[:, None, 0:1] * Z) @ R.T
        return self.mesh(p @ R.T + c, grid(len(prof), s, True), m, b, n, p, par)

    def ring(self, c, r, t, m, b=0, R=E, s=96, tube=10, par=0):
        a = np.linspace(0, TAU, tube + 1)
        return self.lathe(
            c, np.array([r + t * np.cos(a), t * np.sin(a)]).T, m, b, R, s, True, par
        )

    def tube(self, c, r, ri, h, m, b=0, R=E, s=96, bev=0.002, par=0):
        v = min(bev, 0.48 * (r - ri), 0.48 * h)
        z = h * 0.5
        p = [
            (ri, -z + v),
            (ri + v, -z),
            (r - v, -z),
            (r, -z + v),
            (r, z - v),
            (r - v, z),
            (ri + v, z),
            (ri, z - v),
            (ri, -z + v),
        ]
        if v == 0:
            p = [(ri, -z), (r, -z), (r, z), (ri, z), (ri, -z)]
        if v:
            p2 = []
            for k, (a, d) in enumerate(zip(p[:-1], p[1:])):
                p2.append(a)
                if k % 2 == 1:
                    p2.extend([lerp(a, d, 0.03), lerp(a, d, 0.97)])
            p = p2 + [p[-1]]
        return self.lathe(c, p, m, b, R, s, v > 0, par)

    def sphere(self, c, r, m, b=0, s=48, R=E, par=0):
        a = np.linspace(-pi / 2, pi / 2, s // 2 + 1)
        n = np.cos(a)[:, None, None] * cir(s) + np.sin(a)[:, None, None] * Z
        return self.mesh(
            n * r @ R.T + c, grid(len(a), s, True), m, b, n @ R.T, n * r, par
        )

    def wire(self, path, r, m, b=0, s=7, par=0):
        p = np.asarray(path)
        t = unit(np.gradient(p, axis=0))
        u = unit(np.cross(t, np.eye(3)[np.argmin(abs(t).max(0))]))
        v = np.cross(t, u)
        k = cir(s)
        n = u[:, None] * k[None, :, 0:1] + v[:, None] * k[None, :, 1:2]
        return self.mesh(
            p[:, None] + n * np.array(r).reshape(-1, 1, 1),
            grid(len(p), s, True),
            m,
            b,
            n,
            par=par,
        )

    def area(self, pos, aim, w, h, power, color=(1, 0.85, 0.65), up=Z, hidden=False):
        d = unit(np.array(pos) - aim)
        u = np.cross(d, up)
        if u @ u < 0.00001:
            u = X
        u = unit(u)
        v = np.cross(d, u)
        self.lights.append(
            np.array(
                [
                    [*pos, power],
                    [*(u * w * 0.5), w],
                    [*(v * h * 0.5), h],
                    [*color, 1.0 if hidden else 0.0],
                ],
                F,
            )
        )

    def motes(self, center, span, num, rad, m=WHITE, b=0):
        rng = self.rng
        c = (rng.random((num, 3)) - 0.5) * np.array(span) + center
        r = (rad * (0.12 + rng.power(0.65, (num, 1, 1)))) * rng.uniform(
            0.7, 1.2, (num, 1, 3)
        )
        p = c[:, None] + r * np.array(
            [[-1, -1, -1], [1, 1, -1], [-1, 1, 1], [1, -1, 1]]
        )
        f = np.arange(num)[:, None, None] * 4 + np.array(
            [[0, 1, 2], [0, 3, 1], [0, 2, 3], [1, 3, 2]]
        )
        return self.mesh(p, f, m, b)
