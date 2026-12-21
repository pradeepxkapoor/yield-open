from forge import *
from hall import *
from dynamics import *
from scipy.spatial import Voronoi
from functools import lru_cache

BOTTOM = 0.142
TOP = 1.374
NZ = 66
F0 = 320.0
WEDGE = 0.534
MAXW = 0.181
ECC = -0.003
WIDTH = 0.264
DEPTH = 0.169
HOLD = 0.57


def splitter(t):
    if t < 0:
        return TOP - 0.002 - 2.06 * t
    if t < 0.41:
        u = t / 0.41
        return TOP - 0.002 - 0.815 * (1.04 * u + 0.87 * u * u - 0.91 * u**3)
    return TOP - 0.002 - 0.815 + 0.42 * float(ease((t - 0.434) / 0.243))


@lru_cache(None)
def arrays():
    rg = np.random.default_rng(479)
    # Disordered longitudinal bundles, fine around the pith.
    q = rg.uniform([-WIDTH, -DEPTH], [WIDTH, DEPTH], (375, 2))
    q2 = rg.normal(0.0, [0.045, 0.21], (388, 2))
    q = np.vstack([q, q2[np.abs(q2[:, 1]) < DEPTH]])
    kept = []
    for p in q:
        if len(kept) == 0 or np.min(np.max(np.abs(np.array(kept) - p), axis=1)) > 0.004:
            kept.append(p)
    q = np.array(kept)
    multi = np.vstack(
        [
            q,
            q * [-1, 1] + [WIDTH * 2, 0],
            q * [-1, 1] - [WIDTH * 2, 0],
            q * [1, -1] + [0, 2 * DEPTH],
            q * [1, -1] - [0, 2 * DEPTH],
        ]
    )
    cells = Voronoi(multi)
    rings = []
    rad = []
    piv = []
    for i, p in enumerate(q):
        xy = cells.vertices[cells.regions[cells.point_region[i]]]
        if np.linalg.det(np.stack([xy[0] - p, xy[1] - p])) < 0:
            xy = xy[::-1].copy()
        rings.append(xy)
        a = np.linalg.norm(np.diff(np.vstack((xy, xy[:1])), axis=0), axis=1)
        rad.append(
            np.sqrt(
                abs(
                    np.sum(
                        xy[:, 0] * np.roll(xy[:, 1], -1)
                        - xy[:, 1] * np.roll(xy[:, 0], -1)
                    )
                    * 0.5
                )
                / pi
            )
        )
        piv.append(xy.mean(0))
    e = cells.ridge_points
    e = e[e.max(1) < len(q)]
    return np.array(piv), q, rings, np.array(rad), np.array(e, int)


def pressure_head(w, node):
    # Worn replaceable centre tool, a shallow shoulder with a broad black shank.
    D = 0.226
    h = MAXW / WEDGE
    w0 = 0.00245
    prof = np.array(
        [
            [-w0, 0],
            [w0, 0],
            [MAXW, h],
            [MAXW, 0.878],
            [MAXW - 0.024, 0.898],
            [-MAXW + 0.024, 0.898],
            [-MAXW, 0.878],
            [-MAXW, h],
        ]
    )
    for side in (-1, 1):
        y = side * D
        p = np.column_stack(
            [
                prof[:, 0] + ECC + y * 0.018,
                np.full(len(prof), y),
                prof[:, 1] + 0.031 * y,
            ]
        )
        ix = np.array([[0, j, j + 1] for j in range(1, len(p) - 1)])
        w.mesh(p, ix, IRON, node)
        for it in (-1, 1):
            w.rod(
                [it * 0.112, y, 0.792],
                [it * 0.112, y + side * 0.008, 0.792],
                0.018,
                DULL,
                node,
                s=6,
            )
            w.rod(
                [it * 0.112, y + side * 0.008, 0.792],
                [it * 0.112, y + side * 0.009, 0.792],
                0.009,
                RUBBER,
                node,
                s=6,
            )
            w.rod(
                [it * 0.112, y, 0.59],
                [it * 0.112, y + side * 0.009, 0.59],
                0.018,
                BRONZE,
                node,
                s=6,
            )
        for it in (-1, 1):
            xx = it * 0.169
            w.box(
                [xx + ECC, y + side * 0.001, 0.671],
                [0.009, 0.003, 0.331],
                STEEL,
                node,
                bev=0.002,
            )
        w.box(
            [ECC, y + side * 0.002, 0.688], [0.31, 0.004, 0.106], BLACK, node, bev=0.001
        )
        w.box(
            [ECC, y + side * 0.004, 0.683],
            [0.225, 0.005, 0.019],
            PAINT,
            node,
            bev=0.001,
        )
        w.box([ECC, y + side * 0.004, 0.653], [0.225, 0.004, 0.002], BRASS, node)
    for i, (a, bb) in enumerate(zip(prof, np.roll(prof, -1, 0))):
        poly = []
        for uv, y in [(a, -D), (bb, -D), (bb, D), (a, D)]:
            poly.append([uv[0] + ECC + y * 0.018, y, uv[1] + 0.031 * y])
        w.mesh(poly, [[0, 1, 2], [2, 3, 0]], STEEL if i in (0, 1, 7) else DULL, node)
    for sign in [-1, 1]:
        # Ground edges, visible on the broad lateral faces.
        for z in (0.012, 0.021, 0.044, 0.128, 0.330):
            u = V(sign * (w0 + (MAXW - w0) * z / h + 0.0003) + ECC, 0, z)
            w.rod(
                u - D * V(0.018, 1, 0.031),
                u + D * V(0.018, 1, 0.031),
                0.00085,
                BRONZE if z == 0.128 else BALL,
                node,
                s=6,
            )
        for z in (0.398, 0.684):
            w.box(
                [sign * (MAXW + 0.001) + ECC, 0, z], [0.004, 0.402, 0.028], BLACK, node
            )
    for z, h, r, m in [
        (0.912, 0.074, 0.30, BLACK),
        (0.952, 0.027, 0.281, BRASS),
        (0.992, 0.079, 0.266, IRON),
        (1.39, 0.751, 0.176, STEEL),
    ]:
        w.cyl(Z * z, r, h, m, node, s=96, bevel=0.008)
    drills(w, V(0, 0, 0.876), rx(pi), 0.261, 14, 0.019, node, detail=0)


def pedestal(w):
    rig_base(w, 0.776, True, height=0.135)
    w.box([0, 0, 0.142], (0.692, 0.533, 0.051), IRON, bev=0.013)
    for i in [-1, 1]:
        x = 0.304 * i
        y = 0.208 * i
        w.box([x, 0, 0.228], (0.079, 0.48, 0.15), BLACK, bev=0.007)
        w.box([0, y, 0.229], (0.54, 0.078, 0.147), IRON, bev=0.008)
        w.box([x, 0, 0.266], (0.082, 0.48, 0.014), BRONZE, bev=0.002)
        w.box([0, y, 0.266], (0.539, 0.08, 0.014), BRONZE, bev=0.002)
        for j in [-1, 0, 1]:
            w.rod(
                [0.199 * j, 0.241 * i, 0.209],
                [0.199 * j, 0.266 * i, 0.209],
                0.022,
                STEEL,
                s=6,
            )
            w.rod(
                [0.199 * j, 0.264 * i, 0.209],
                [0.199 * j, 0.268 * i, 0.209],
                0.010,
                RUBBER,
                s=6,
            )
        for z, h, r, m in [
            (0.232, 0.195, 0.109, BLACK),
            (0.323, 0.014, 0.104, BRASS),
            (1.286, 2.0, 0.044, STEEL),
            (0.503, 0.083, 0.068, IRON),
            (0.46, 0.02, 0.068, DULL),
            (2.066, 0.19, 0.091, IRON),
        ]:
            w.cyl([0.486 * i, 0.38, z], r, h, m, s=48, bevel=0.006)
        for k in range(16):
            w.ring(
                [0.486 * i, 0.38, 1.511 + 0.018 * k], 0.045, 0.006, IRON, s=40, tube=5
            )
    w.box([0, 0.38, 2.211], (1.211, 0.16, 0.172), BLACK, bev=0.016)
    w.box([0, 0.38, 2.197], (1.221, 0.165, 0.025), PAINT, bev=0.002)


def woodgrain(x, y, z):
    # The growth axis wanders around two knots. The map is continuous across bundle interfaces.
    k = np.exp(
        -(
            (x - 0.074) ** 2 / 0.004
            + (y + 0.132) ** 2 / 0.003
            + (z - 0.879) ** 2 / 0.024
        )
    )
    k2 = np.exp(
        -((x + 0.091) ** 2 / 0.004 + (y + 0.064) ** 2 / 0.024 + (z - 1.17) ** 2 / 0.022)
    )
    a = (
        x
        + (
            0.005 * np.sin(36 * y + 5 * z)
            + 0.0021 * np.sin(z * 10 + 71 * y)
            + 0.0011 * np.sin(121 * y + 17 * z)
        )
        * np.maximum(0, 1 - (x / WIDTH) ** 4)
        + 0.014 * k
        - 0.013 * k2
    )
    b = y + (
        0.0038 * np.sin(33 * x + 4 * z) + 0.0011 * np.sin(77 * x + 9 * z)
    ) * np.maximum(0, 1 - (y / DEPTH) ** 4)
    return np.stack((a, b, z + x * 0), axis=-1)


def build_stock(w, off):
    c, q, polys, radius, edges = arrays()
    rg = w.rng
    h = np.linspace(BOTTOM, TOP, NZ)
    # The face of each interlocking fibre is a deformed prism. Growth lines are shared in the rest frame.
    for i, ring in enumerate(polys):
        n = len(ring)
        z = h[:, None]
        gridp = woodgrain(ring[None, :, 0], ring[None, :, 1], z)
        ids = np.arange(NZ) * 1 + i * NZ + off
        sides = grid(NZ, n, True)
        outX = np.abs(ring[:, 0]) > WIDTH - 0.00001
        outY = np.abs(ring[:, 1]) > DEPTH - 0.00001
        ext = (outX & np.roll(outX, -1)) | (outY & np.roll(outY, -1))
        region = np.where(ext, ASH, CUT)
        w.mesh(gridp, sides, np.tile(np.repeat(region, 2), NZ - 1), np.repeat(ids, n))
        caps = np.array([[0, j, j + 1] for j in range(1, n - 1)])
        w.mesh(gridp[-1], caps, ASH, ids[-1])
        w.mesh(gridp[0], caps[:, ::-1], ASH, ids[0])
        # Narrow secondary slivers on the inner walls. Tapered ribbons have staggered free ends.
        if abs(c[i, 0]) > 0.149:
            continue
        for j in range(rg.integers(2, 7)):
            num = int(rg.integers(6, 24))
            end = int(rg.integers(27, NZ))
            start = end - num
            corner = ring[rg.integers(0, n)]
            if abs(corner[1]) > 0.162:
                continue
            anchor = woodgrain(
                corner[0] + h[start:end] * 0, corner[1] + h[start:end] * 0, h[start:end]
            )
            u = np.linspace(0, 1, num)[:, None]
            width = rg.uniform(0.00043, 0.0026) * np.sin(0.22 + u * 2.9) ** 0.85
            a = rg.random() * TAU
            ac = V(cos(a), sin(a), 0)
            rip = anchor + u**2.3 * rg.uniform(0.003, 0.023) * ac
            pts = np.stack(
                (rip - width * ac, rip + width * ac, rip + width * np.cross(ac, Z)),
                axis=1,
            )
            w.mesh(pts, grid(num, 3, True), CUT, np.repeat(ids[start:end], 3))


def xyz0():
    q = arrays()[0]
    xyz = np.empty((len(q), NZ, 3))
    xyz[:, :, :2] = q[:, None, :]
    xyz[:, :, 2] = np.linspace(BOTTOM, TOP, NZ)
    return xyz


def zrotate(axis):
    # Minimal rotation of the rest section onto the instantaneous grain tangent.
    n = axis.reshape(-1, 3)
    xx = n[:, 0]
    yy = n[:, 1]
    zz = n[:, 2]
    f = 1.0 / np.maximum(1.0 + zz, 1.0e-6)
    R = np.zeros((len(n), 3, 3))
    R[:, 0, 0] = 1.0 - xx * xx * f
    R[:, 1, 1] = 1.0 - yy * yy * f
    R[:, 0, 1] = R[:, 1, 0] = -xx * yy * f
    R[:, 0, 2] = xx
    R[:, 1, 2] = yy
    R[:, 2, 0] = -xx
    R[:, 2, 1] = -yy
    R[:, 2, 2] = zz
    return R


class Wood(World):
    frames = 240
    cuts = [0, 48, 106, 183]

    def __init__(self, look=False):
        super().__init__(53)
        stage(self, 2)
        pedestal(self)
        self.wedge = self.node()
        pressure_head(self, self.wedge)
        self.env = 0.32
        self.haze = 0.069
        self.fogcol = [0.053, 0.058, 0.061]
        self.area(
            [-1.264, 0.036, 2.413], [0, 0, 1.0], 0.65, 1.48, 9.42, (1, 0.877, 0.694)
        )
        self.area(
            [0.82, 1.52, 1.68], [0, 0, 0.94], 0.533, 1.13, 22.2, (1, 0.632, 0.318)
        )
        self.area(
            [-0.86, 1.76, 1.19], [0, 0, 0.72], 0.64, 1.52, 10.92, (0.509, 0.758, 1.0)
        )
        self.area(
            [0.88, -1.65, 0.85], [0, 0, 0.7], 0.962, 1.03, 3.48, (0.97, 0.93, 0.83)
        )
        self.bounce = 0.121
        self.grade = [1.0, 1.0, 1.026]
        self.contrast = 1.085
        self.ref = xyz0().astype(F)
        off = len(self.nodes)
        self.rods = slice(off, off + self.ref.shape[0] * NZ)
        self.nodes.extend([mat()] * self.ref.shape[0] * NZ)
        build_stock(self, off)
        self.cache = None
        if not look:
            self.cache = np.load("cache/wood_x.npy", mmap_mode="r")
            btime = np.load("cache/wood_cut.npy")
            q, org, rings, radius, edges = arrays()
            where = np.argwhere(btime > 0.0)
            if len(where):
                rg = self.rng
                weight = 0.035 + 1.82 * np.exp(-btime[tuple(where.T)] * 11.2)
                impact = where[
                    rg.choice(len(where), 14710, replace=True, p=weight / weight.sum())
                ]
                e, z = impact.T
                ab = edges[e]
                t = btime[e, z]
                frame = np.maximum(1, np.floor(t * F0).astype(int))
                sel = ab[:, 0]
                sel2 = ab[:, 1]
                p = (self.cache[frame, sel, z] + self.cache[frame, sel2, z]) * 0.5
                v = (
                    (self.cache[frame, sel, z] - self.cache[frame - 1, sel, z])
                    + (self.cache[frame, sel2, z] - self.cache[frame - 1, sel2, z])
                ) * (F0 * 0.5)
                n = len(p)
                j = 1676
                p = p + rg.normal(0, [0.003, 0.003, 0.009], (n, 3))
                dir0 = unit(np.c_[p[:, 0], p[:, 1] * 0.47, np.full(n, 0.003)])
                v = (
                    v * 0.51
                    + dir0 * rg.uniform(0.36, 2.0, (n, 1))
                    + rg.normal(0, [0.992, 0.92, 1.03], (n, 3))
                    + Z * 0.51
                )
                size = 0.00039 + rg.random(n) ** 3.42 * 0.00311
                self.flakes = Flecks(
                    self,
                    p[j:],
                    v[j:],
                    size[j:],
                    t[j:],
                    CUT,
                    993,
                    45.0,
                    elong=(1.7, 0.68, 0.49),
                    ground=0.132,
                    drag=1.65,
                )
                self.slivers = Flecks(
                    self,
                    p[:j],
                    v[:j],
                    size[:j] * 1.23,
                    t[:j],
                    ASH,
                    76,
                    19.0,
                    elong=(13.5, 0.83, 0.91),
                    ground=0.132,
                    drag=1.94,
                )
            if os.path.exists("cache/wood_bridges.npy"):
                self.links = np.load("cache/wood_bridges.npy", mmap_mode="r")
                length = np.linalg.norm(np.diff(self.links, axis=2), axis=3).sum(axis=2)
                self.links = self.links[:, np.max(length / length[:1], axis=0) < 1.43]
                n, k = self.links.shape[1:3]
                print("Resolved splinters", n, flush=True)
                b = len(self.nodes)
                self.thread = slice(b, b + n * k)
                self.nodes.extend([mat() for _ in range(n * k)])
                u = rg.uniform(0, TAU, (n, 1, 1))
                a = np.arange(3) * TAU / 3 + u
                radius = (0.00019 + 0.00163 * rg.random((n, 1, 1)) ** 1.7) * (
                    1.0 - 0.93 * np.linspace(0, 1, k)[None, :, None] ** 1.4
                )
                p = np.stack(
                    (radius * np.cos(a), radius * np.sin(a), radius * a * 0.0), -1
                )
                tr = grid(k, 3, True)[None] + np.arange(n)[:, None, None] * k * 3
                self.mesh(
                    p,
                    tr,
                    CUT,
                    np.repeat(b + np.arange(n * k), 3),
                    uv=self.links[0, :, :, None, :] + p,
                )
        self.finalize()

    def update(self, t):
        self.t = t
        self.nodes[self.wedge] = mat(E, splitter(t) * Z)
        if self.cache is not None and t > 0:
            pos = min(t * F0, len(self.cache) - 1.00001)
            k = int(pos)
            c = lerp(self.cache[k], self.cache[k + 1], pos - k)
            R = zrotate(unit(np.gradient(c, axis=1)))
            self.nodes[self.rods] = compose(
                R, c.reshape(-1, 3), self.ref.reshape(-1, 3)
            )
        else:
            self.nodes[self.rods] = self.base[self.rods]
        if hasattr(self, "links"):
            f = np.clip(t * F0, 0, len(self.links) - 1.0001)
            k = int(f)
            p = lerp(self.links[k], self.links[k + 1], f - k)
            self.nodes[self.thread] = compose(
                zrotate(unit(np.gradient(p, axis=1))), p.reshape(-1, 3)
            )
        if hasattr(self, "flakes"):
            self.flakes.at(self, t)
            self.slivers.at(self, t)
        return False

    def camera(self, f):
        if f < 48:
            u = f / 48.0
            t = -0.135 + 0.1357 * u
            a = orbit(
                V(0, 0, 1.434 - 0.16 * u),
                1.006 - 0.48 * u,
                0.354 - 0.108 * u,
                1.55 - 0.29 * u,
                44.0 + 4.0 * u,
                0.016,
                focus=V(0.056, -0.066, 1.39),
                roll=0.032 + 0.044 * u,
                ex=1.02,
            )
        elif f < 106:
            u = (f - 48) / 58.0
            t = 0.0007 + 0.1293 * (0.445 * u + 0.555 * u * u)
            a = cam(
                [-0.184 + 0.32 * u, -0.91 - 0.33 * u, 1.393 - 0.326 * u],
                [0, -0.068, 1.34 - 0.278 * u],
                61.0 - 8.0 * u,
                0.013,
                focus=V(0.012, -0.159, 1.32 - 0.33 * u),
                roll=-0.084 + 0.113 * u,
                ex=1.14,
            )
        elif f < 183:
            u = (f - 106) / 77.0
            t = 0.13 + 0.279 * (0.77 * u + 0.23 * u**2)
            a = orbit(
                V(0.012, 0, 0.93 - 0.152 * u),
                -0.43 + 0.958 * u,
                0.024 + 0.266 * u,
                2.13 + 0.65 * u,
                39.0 - 6.0 * u,
                0.022,
                focus=V(0.124, -0.098, 0.793),
                roll=-0.079 + 0.073 * u,
                ex=1.218,
            )
        else:
            u = (f - 183) / 57.0
            t = 0.409 + 0.274 * u
            a = cam(
                [0.827 - 1.256 * u, -1.205 + 0.181 * u, 1.139 + 0.149 * u],
                [0, -0.137, 0.650 + 0.122 * u],
                43.0 + 13.0 * u,
                0.018,
                focus=V(-0.008, -0.116, 0.719 + 0.054 * u),
                roll=0.07 - 0.014 * u,
                ex=1.081,
            )
        return a, t
