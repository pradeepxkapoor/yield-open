"""Drawn, thin-walled steel cylinder, loaded axially between the press platens."""

from forge import *
from hall import *
from dynamics import *

RADIUS = 0.328
BASE = 0.216
HEIGHT = 1.136
NT = 132
NZ = 76
RATE = 300
DURATION = 0.875


def stroke(t):
    if t < 0.0:
        return -0.017 + 1.12 * t
    if t <= 0.625:
        x = t / 0.625
        return -0.017 + 0.837 * (0.88 * x + 1.24 * x * x - 1.12 * x * x * x)
    return 0.820 - 0.319 * ease((t - 0.655) / 0.213)


def can():
    z = np.linspace(0.0, HEIGHT, NZ)
    u = np.arange(NT) * TAU / NT
    a, h = np.meshgrid(u, z)
    rg = np.random.default_rng(65)
    wall = np.full_like(h, RADIUS)
    # Shallow reinforcing beads on a rolled shell. Tiny stock imperfections destabilise the symmetric load.
    for t in (0.058, 0.089, HEIGHT - 0.089, HEIGHT - 0.058):
        wall += 0.0059 * np.exp(-(((h - t) / 0.0114) ** 2))
    for i in range(2, 10):
        wall += (
            0.00034
            * np.cos(i * a + (rg.uniform(0.1, 3.0)))
            * np.cos(h * rg.uniform(3.0, 17.0) + 0.3)
        )
    wall += 0.00016 * rg.standard_normal(h.shape)
    wall += 0.00079 * np.sin(a * 2.0 + 0.6) * np.sin(pi * h / HEIGHT)
    # Narrow tooling marks and a shallow initial out-of-round in the free, unstressed stock.
    wall -= (
        0.0033
        * np.exp(-(((h - 0.845) / 0.047) ** 2))
        * np.clip(0.2 + 0.58 * np.sin(a * 4 + 0.32) + 0.22 * np.cos(a * 3), 0.0, 1.0)
    )
    return np.stack((np.cos(a) * wall, np.sin(a) * wall, h + BASE), axis=-1).astype(F)


def hydraulic(w, b):
    rig_base(w, 0.828, True, 0.162)
    for sgn in [-1, 1]:
        x = 0.719 * sgn
        c = V(x, 0.268, 0)
        for z, h, r, m in [
            (0.164, 0.276, 0.114, IRON),
            (0.259, 0.066, 0.126, BRONZE),
            (0.375, 0.146, 0.084, DULL),
            (1.331, 1.94, 0.063, STEEL),
            (1.832, 0.216, 0.096, BLACK),
            (1.94, 0.021, 0.101, PAINT),
            (2.118, 0.366, 0.107, IRON),
        ]:
            w.cyl(c + z * Z, r, h, m, s=96, bevel=0.007)
        for j in range(14):
            w.ring(c + (0.324 + j * 0.0075) * Z, 0.084, 0.0029, BLACK, s=48, tube=5)
        for y in [-0.162, 0.16]:
            p = c + Y * y
            w.cyl(p + Z * 0.233, 0.042, 0.174, BLACK, s=16)
            w.cyl(p + Z * 0.326, 0.031, 0.017, BRASS, s=6)
        w.rod(c + Z * 0.664, c + Z * 1.496, 0.067, BALL, s=90)
        # Braided supply lines from the moving head into the rack.
        a = np.linspace(0.0, 1.0, 38)
        for i in range(2):
            cable = c + np.column_stack(
                [
                    sgn * (0.16 * np.sin(pi * a) + 0.04 * i),
                    0.108 + 0.15 * a + 0.063 * i + 0 * a,
                    0.307 + a * 1.73 + 0.23 * np.sin(TAU * a),
                ]
            )
            w.wire(cable, 0.016 + i * 0.002, RUBBER, s=10)
    for side in (0, 1):
        rot0 = rx(pi) if side else E
        zaxis = rot0[:, 2]
        ctr = Z * BASE if side == 0 else O
        node = b if side else 0
        for z, h, r, m in [
            (-0.014, 0.028, 0.49, DULL),
            (-0.038, 0.024, 0.536, BLACK),
            (-0.057, 0.017, 0.547, BRONZE),
            (-0.102, 0.086, 0.548, IRON),
            (-0.132, 0.055, 0.553, BLACK),
        ]:
            w.cyl(ctr + z * zaxis, r, h, m, node, rot0, 192, bevel=0.0046)
        for z in (-0.024, -0.043, -0.081, -0.09, -0.099):
            w.ring(
                ctr + z * zaxis,
                0.548 if z < -0.05 else 0.535,
                0.0026,
                STEEL,
                node,
                rot0,
                192,
                6,
            )
        for r in [0.367, 0.405, 0.415, 0.439, 0.461, 0.47]:
            w.ring(ctr - 0.001 * zaxis, r, 0.0013, BLACK, node, rot0, 160, 5)
        drills(w, ctr - 0.023 * zaxis, rot0, 0.513, 32, 0.0124, node, 0, 1)
    w.tube(Z * 0.16, 0.557, 0.394, 0.114, IRON, b, s=152, bev=0.006)
    w.cyl(Z * 0.18, 0.517, 0.051, BLACK, b, s=152, bevel=0.011)
    w.ring(Z * 0.169, 0.557, 0.0051, BRASS, b, s=160)
    w.cyl(Z * 0.63, 0.283, 0.923, STEEL, b, s=156, bevel=0.037)
    w.cyl(Z * 0.312, 0.294, 0.12, BLACK, b, s=132, bevel=0.011)
    knurl(w, Z * 0.183, 0.557, 0.057, 130, DULL, b, th=0.0021, wid=0.0069)
    w.box([0, 0.218, 2.11], [1.75, 0.537, 0.248], BLACK, bev=0.032)
    w.box([0, 0.218, 2.14], [1.766, 0.548, 0.039], PAINT, bev=0.009)
    w.cyl([0, 0, 2.123], 0.356, 0.416, IRON, s=150, bevel=0.018)
    for i in range(5):
        w.ring(
            [0, 0, 1.924 + 0.024 * i], 0.351, 0.012, BRASS if i == 2 else BLACK, s=120
        )
    for side in (-1, 1):
        for a in [-0.464, 0.234, 1.231]:
            c = V(side * 1.603, a, 0.997)
            w.box(c, [0.074, 0.042, 1.44], BLACK, bev=0.006)
            w.box(
                c - side * X * 0.039, [0.011, 0.027, 1.419], WARM if side == 1 else COOL
            )


def refine(v, axis, wrap=False):
    a = np.moveaxis(v, axis, 0)
    n = len(a)
    out = np.empty((n * 2 if wrap else n * 2 - 1, *a.shape[1:]), dtype=a.dtype)
    m = np.roll(a, 1, 0)
    b = np.roll(a, -1, 0)
    out[::2] = (m + 6.0 * a + b) * 0.125
    if wrap:
        out[1::2] = (a + b) * 0.5
    else:
        out[1::2] = (a[:-1] + a[1:]) * 0.5
        out[0] = a[0]
        out[-1] = a[-1]
    return np.moveaxis(out, 0, axis)


def refine_shell(v):
    return refine(refine(v, 1, True), 0)


class Steel(World):
    frames = 216
    cuts = [0, 49, 107, 163]

    def __init__(self, look=False):
        super().__init__(1324)
        stage(self, 3)
        self.press = self.node()
        hydraulic(self, self.press)
        self.env = 0.28
        self.bounce = 0.152
        self.haze = 0.04
        self.grade = [1.01, 1, 0.989]
        self.contrast = 1.034
        self.area(
            [-1.24, -0.886, 1.01], Z * 0.79, 0.534, 1.71, 9.32, (0.834, 0.927, 1.0)
        )
        self.area(
            [1.45, 0.314, 1.26], Z * 0.78, 0.292, 1.84, 18.62, (1.0, 0.561, 0.218)
        )
        self.area(
            [0.696, -1.133, 1.43], Z * 0.664, 0.165, 1.55, 6.53, (0.64, 0.802, 1.0)
        )
        self.area(
            [-0.757, 0.986, 1.06], Z * 0.61, 0.74, 1.536, 15.11, (0.686, 0.843, 1.0)
        )
        self.area(
            [0.08, -1.38, 0.377], Z * 0.707, 0.034, 1.21, 5.83, (1.0, 0.844, 0.548)
        )
        self.center = self.node()
        self.cuff = self.node()
        self.lower = self.node()
        self.cache = None if look else np.load("cache/steel_x.npy", mmap_mode="r")
        self.orig = can()
        s = refine_shell(self.orig)
        f = grid(*s.shape[:2], True)
        self.skin = self.mesh(s, f, ALLOY, 0, gridnorm(s, True), s)
        for b, sign in [(self.cuff, -1), (self.lower, 1)]:
            self.tube(
                O, RADIUS + 0.004, RADIUS - 0.009, 0.012, STEEL, b, s=256, bev=0.0021
            )
            self.ring(0.006 * Z * sign, RADIUS + 0.003, 0.0032, BALL, b, s=192)
            self.cyl(O, RADIUS - 0.005, 0.004, DULL, b, s=200)
            for r in [0.116, 0.224, 0.297]:
                self.ring(0.002 * Z * sign, r, 0.0032, STEEL, b, s=170)
        self.finalize()

    def update(self, t):
        self.t = t
        tip = BASE + HEIGHT - stroke(t)
        self.nodes[self.press] = mat(E, Z * (tip + 0.006))
        self.nodes[self.lower] = mat(E, Z * BASE)
        if self.cache is not None and t > 0.0:
            k = np.clip(t * RATE, 0, len(self.cache) - 1.001)
            j = int(k)
            p = lerp(self.cache[j], self.cache[j + 1], F(k - j))
            q = refine_shell(p)
            v = q[:, :, :3]
            a = q[:, :, 3]
            n = gridnorm(v, True)
            self.vert[self.skin, :3] = v.reshape(-1, 3)
            self.vert[self.skin, 4:7] = n.reshape(-1, 3)
            self.vert[self.skin, 11] = a.ravel()
            z = v[-1, :, 2].mean()
        else:
            z = BASE + HEIGHT
        self.nodes[self.cuff] = mat(E, Z * z)
        return True

    def camera(self, f):
        if f < 49:
            u = f / 49
            t = -0.177 + 0.235 * u
            a = orbit(
                [0, 0, 0.884 - 0.143 * u],
                0.671 - 0.36 * u,
                0.053 + 0.059 * u,
                3.19 - 0.362 * u,
                39.0 - 4.6 * u,
                0.025,
                focus=V(0, -0.184, 0.862),
                roll=0.036 - 0.077 * u,
                ex=0.884,
            )
        elif f < 107:
            u = (f - 49) / 58
            t = 0.058 + 0.209 * (0.77 * u + 0.23 * u**2)
            a = orbit(
                V(-0.027, -0.127, 1.044 - 0.41 * u),
                -0.41 + 0.664 * u,
                0.108 - 0.179 * u,
                1.731 + 0.083 * u,
                54.0 - 5.32 * u,
                0.018,
                focus=V(0.014, -0.311, 0.942 - 0.332 * u),
                roll=-0.036 + 0.103 * u,
                ex=0.87,
            )
        elif f < 163:
            u = (f - 107) / 56
            t = 0.267 + 0.26 * u
            a = orbit(
                V(0.018, -0.047, 0.594 - 0.152 * u),
                0.835 - 0.556 * u,
                -0.043 + 0.264 * u,
                1.97 - 0.157 * u,
                38.0 + 3.77 * u,
                0.025,
                focus=[0.093, -0.239, 0.444],
                roll=-0.05 - 0.018 * u,
                ex=0.874,
            )
        else:
            u = (f - 163) / 53
            t = 0.527 + 0.35 * u
            a = orbit(
                [0, 0, 0.391 + 0.012 * u],
                0.203 - 0.724 * u,
                0.161 + 0.075 * u,
                1.749 + 0.46 * u,
                47.0 - 6.47 * u,
                0.021,
                focus=[0, -0.246, 0.375],
                roll=0.036 - 0.05 * u,
                ex=0.926,
            )
        return a, t
