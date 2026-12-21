"""Instrumented three-point drop test. Multiscale mortar and gravel."""

from forge import *
from hall import *
from dynamics import *
from aggregate import Stone, bond_debris
from functools import lru_cache
import time

lo = V(-1.37, -0.365, 0.703)
hi = V(1.37, 0.365, 1.106)
G = 11.1
pos = V(0.075, -0.073, hi[-1] + 0.347)
vel = V(0.075, -0.089, -8.65)
rate = 360
duration = 0.79


@lru_cache(None)
def beam():
    rg = np.random.default_rng(8916)
    bulk = rg.uniform(lo, hi, (184, 3))
    fine = rg.uniform(lo, hi, (226, 3))
    fine[:, 0] = rg.uniform(-0.658, 0.73, len(fine))
    extra = rg.normal([0.069, -0.139, 1.021], [0.28, 0.18, 0.146], (390, 3))
    splint = rg.uniform([-0.622, -0.365, 0.703], [0.636, -0.335, 0.9], (74, 3))
    pts = np.vstack((bulk, fine, splint, extra))
    pts = pts[((pts > lo) & (pts < hi)).all(1)]
    return Stone(lo, hi, pts)


def solve(strength=420.0, mass=875.0, seed=469):
    stone = beam()
    co = stone.co
    rg = np.random.default_rng(seed)
    N = len(co)
    sub = 3
    dt = 1 / (rate * sub)
    sim = Bullet(dt, G, scale=4.0, iterations=17)
    pb = sim.p
    sim.body("cyl", [2.96, 0.222], [0, 0, -0.111], fr=0.74, re=0.51)
    for x in [-1.112, 1.112]:
        sim.body("box", [0.276, 0.872, 0.701], [x, 0, 0.3505], fr=0.9, re=0.39)
        sim.body("box", [0.493, 0.928, 0.119], [x, 0, 0.06], fr=0.78, re=0.37)
    ids = []
    masses = np.maximum(0.028, stone.vol * 2250)
    for i, c in enumerate(co):
        ids.append(
            sim.body(
                "mesh",
                (stone.hulls[i] - c) * 0.979,
                c,
                masses[i],
                fr=0.63,
                re=0.448,
                rolling=0.00076,
                ld=0.0027,
                ad=0.021,
                margin=0.00015,
            )
        )
    ids.append(
        sim.body(
            "cyl",
            [0.302, 0.69],
            pos,
            mass,
            vel=vel,
            fr=0.43,
            re=0.31,
            ad=0.013,
            ld=0.0001,
        )
    )
    active = []
    caps = []
    coords = []
    links = []
    xyz = []
    for i, j, area, x, y, z, nx, ny, nz in stone.seams:
        i, j = int(i), int(j)
        centre = V(x, y, z)
        cid = pb.createConstraint(
            ids[i],
            -1,
            ids[j],
            -1,
            pb.JOINT_FIXED,
            [0, 0, 0],
            ((centre - co[i]) * sim.scale).tolist(),
            ((centre - co[j]) * sim.scale).tolist(),
        )
        pb.changeConstraint(cid, maxForce=5100000, erp=0.36)
        pb.setCollisionFilterPair(ids[i], ids[j], -1, -1, 0)
        links.append(cid)
        coords.append([ids[i], ids[j]])
        caps.append(
            max(area, 0.00051)
            * strength
            * (0.72 + 0.31 * np.tanh(x * 3.2) + 0.21 * abs(x))
            * rg.lognormal(0.0, 0.42)
        )
        xyz.append(1 / (sim.scale * max(0.052, sqrt(area))))
    pairs = np.array(coords)
    caps = np.array(caps)
    xyz = np.asarray(xyz)
    active = np.arange(len(caps))
    edges = stone.seams
    failed = np.full(len(caps), 60.0)
    pose = [posearray(np.vstack([co, pos]))]
    hist = np.zeros(len(caps))
    print(
        "slab", N, "pieces", len(links), "joints", round(masses.sum()), "kg", flush=True
    )
    clock = time.monotonic()
    for k in range(int(rate * duration) * sub):
        sim.step()
        if len(active):
            f = np.array([pb.getConstraintState(links[i]) for i in active])
            tensile = (edges[active, 6:9] * f[:, :3]).sum(1)
            axial = abs(tensile)
            shear = np.sqrt(np.maximum((f[:, :3] ** 2).sum(1) - tensile**2, 0))
            tor = np.linalg.norm(f[:, 3:], axis=1) * xyz[active]
            load = (0.67 * axial + 0.81 * shear + 0.89 * tor) * dt / sim.scale
            hist[active] = np.maximum(hist[active] * 0.895, load) + 0.179 * load
            ratio = hist[active] / caps[active]
            gone = ratio > 1
            for j in active[gone]:
                failed[j] = (k + 1) * dt
                pb.removeConstraint(links[j])
                pb.setCollisionFilterPair(*pairs[j].tolist(), -1, -1, 1)
            active = active[~gone]
        if k % sub == sub - 1:
            pose.append(sim.data(ids))
        if k in (1, 3, 6, 10, 22, 56, 102, 165, 225, 300, 540, 848):
            print(
                "drop",
                k,
                len(active),
                "joints",
                "striker",
                np.round(pose[-1][-1, :3], 3),
                "slab z",
                np.round(np.percentile(pose[-1][:-1, 2], [1, 10, 50, 90, 99]), 3),
                "width",
                np.round(np.percentile(pose[-1][:-1, 1], [5, 95]), 3),
                "time",
                round(time.monotonic() - clock, 2),
                flush=True,
            )
    sim.release()
    np.save("cache/concrete_rigid.npy", np.array(pose, F))
    np.save("cache/concrete_edges.npy", failed)
    print(
        "Cohesion failure",
        np.round(np.percentile(failed, [0, 10, 30, 50, 65, 77, 85, 90, 95, 99]), 4),
        flush=True,
    )


def cradle(w):
    for sign in [1, -1]:
        centre = X * 1.112 * sign
        for h, l, x, y, m, b in [
            (0.053, 0.106, 0.538, 0.928, IRON, 0.014),
            (0.108, 0.02, 0.482, 0.903, BRONZE, 0.003),
            (0.122, 0.033, 0.396, 0.868, BLACK, 0.005),
            (0.399, 0.546, 0.273, 0.852, DULL, 0.008),
            (0.667, 0.059, 0.314, 0.887, BLACK, 0.009),
            (0.691, 0.021, 0.269, 0.858, STEEL, 0.004),
        ]:
            w.box(centre + Z * h, (x, y, l), m, bev=b)
        for k in [-1, 1]:
            c = centre + k * 0.434 * Y
            w.box(c + 0.384 * Z, (0.217, 0.029, 0.371), BLACK, bev=0.009)
            w.box(
                c + 0.385 * Z + k * Y * 0.016, (0.181, 0.004, 0.326), ENAMEL, bev=0.004
            )
            for j in [-0.101, 0.104]:
                for h in [0.176, 0.604]:
                    q = c + k * 0.012 * Y + X * j + Z * h
                    w.cyl(q, 0.03, 0.013, BLACK, R=rx(pi / 2), s=32)
                    w.cyl(q + 0.013 * k * Y, 0.022, 0.024, STEEL, R=rx(pi / 2), s=6)
            a = c + Z * 0.4 + k * Y * 0.024
            w.cyl(a, 0.075, 0.031, BRONZE, R=rx(pi / 2), s=96, bevel=0.005)
            w.cyl(
                a + k * Y * 0.016, 0.059, 0.013, IRON, R=rx(pi / 2), s=72, bevel=0.003
            )
            w.cyl(a + k * Y * 0.023, 0.04, 0.013, STEEL, R=rx(pi / 2), s=6)
            w.cyl(a + k * Y * 0.031, 0.016, 0.006, RUBBER, R=rx(pi / 2), s=6)
            for z in [0.19, 0.579, 0.584]:
                w.box(c + Z * z, (0.257, 0.025, 0.006), BRASS)
            for j in [-1, 1]:
                q = centre + X * 0.207 * j
                for y in [-0.37, -0.18, 0.18, 0.37]:
                    w.cyl(q + Y * y + Z * 0.127, 0.033, 0.018, BLACK, s=16)
                    w.cyl(q + Y * y + Z * 0.143, 0.027, 0.024, STEEL, s=6)
        for jj in range(8):
            w.box(
                centre + Z * 0.673 + Y * 0.447 * -1 + X * (jj - 4) * 0.035,
                (0.006, 0.007, 0.029 if jj % 4 else 0.048),
                BRASS,
            )


def hammer(w, b):
    c = pos
    w.lathe(
        c,
        [
            (0, -0.345),
            (0.231, -0.345),
            (0.269, -0.34),
            (0.292, -0.324),
            (0.303, -0.305),
            (0.304, -0.261),
            (0.304, 0.283),
            (0.302, 0.309),
            (0.277, 0.332),
            (0.264, 0.339),
            (0, 0.339),
        ],
        DULL,
        b,
        s=176,
    )
    for h, l, r, m in [
        (-0.265, 0.073, 0.305, STEEL),
        (-0.226, 0.005, 0.3049, BRASS),
        (-0.215, 0.006, 0.3049, BRASS),
        (-0.184, 0.029, 0.305, IRON),
        (0.016, 0.318, 0.3065, PAINT),
        (0.218, 0.057, 0.309, BLACK),
        (0.268, 0.018, 0.307, BRASS),
        (0.287, 0.02, 0.307, STEEL),
    ]:
        w.cyl(c + Z * h, r, l, m, b, s=164, bevel=0.0025)
    for i in range(38):
        R = rz(i * TAU / 38)
        w.box(
            c + R[:, 0] * 0.3065 + 0.016 * Z,
            (0.003, 0.015 if i % 4 else 0.027, 0.29),
            IRON,
            b,
            R,
            bev=0.0007,
            seg=1,
        )
        for z in [-0.125, 0.148]:
            w.cyl(
                c + R[:, 0] * 0.31 + z * Z, 0.007, 0.006, STEEL, b, orient(R[:, 0]), s=8
            )
    w.tube(c + Z * 0.346, 0.232, 0.115, 0.022, IRON, b, s=120)
    drills(w, c + Z * 0.36, E, 0.186, 12, 0.022, b)
    w.cyl(c + Z * 0.367, 0.111, 0.062, BLACK, b, s=92, bevel=0.009)
    w.cyl(c + Z * 0.398, 0.067, 0.01, STEEL, b, s=72, bevel=0.003)
    w.cyl(c + Z * 0.403, 0.04, 0.003, RUBBER, b, s=6)
    w.tube(c + Z * 0.402, 0.098, 0.092, 0.005, BRASS, b, s=88)
    for z in [-0.301, -0.299, -0.295, -0.289, -0.275, -0.263, -0.239, 0.234, 0.242]:
        w.ring(c + Z * z, 0.305, 0.00128, BLACK, b, s=148, tube=5)


class Concrete(World):
    frames = 240
    cuts = [0, 43, 103, 169]

    def __init__(self, look=False):
        super().__init__(1355)
        stage(self, 4, 1.24)
        riglight(self, [0, 0, 0.86], 1.13, 1.42, 1.0)
        self.area(
            [-0.54, -2.15, 1.56], [0, 0, 0.93], 1.3, 0.81, 3.4, (0.979, 0.868, 0.773)
        )
        self.ambient = [0.355, 0.408, 0.495]
        self.haze = 0.051
        self.grade = [1.026, 1.0, 0.966]
        self.bounce = 0.139
        stone = beam()
        self.co = np.vstack([stone.co, pos])
        self.off = len(self.nodes)
        self.nodes.extend(mat() for _ in range(len(self.co)))
        self.sl = slice(self.off, self.off + len(self.co))
        cradle(self)
        hammer(self, self.off + len(stone.co))
        stone.build(self, self.off, int(os.getenv("CHIPS", 4)), 0.0055, 0.0091)
        self.rigid = None
        self.flow = None
        if not look:
            self.rigid = np.load("cache/concrete_rigid.npy", mmap_mode="r")
            times = np.load("cache/concrete_edges.npy")
            rg = self.rng
            c, v, birth, k = bond_debris(
                self.rigid, times, stone.seams, stone.co, rate, rg, 21842
            )
            c += rg.normal(size=c.shape) * 0.014
            c[:, 2] = np.maximum(c[:, 2], 0.018)
            radial = c.copy() - V(0.069, -0.06, 0.861)
            radial[:, 2] *= 0.56
            # Spall at the boundary accelerates outwards. Include a distribution of grains.
            r = 0.0006 + 0.0133 * rg.random(len(c)) ** 5.56
            rv = unit(radial + rg.normal(size=c.shape) * [0.078, 0.237, 0.084])
            rv[:, 1] *= 1.74
            motion = rg.uniform(0.016, 1.0, (len(c), 1)) ** 2.24
            v = v * 0.52 + (
                rg.normal(size=c.shape) * [2.11, 2.08, 2.84] + rv * 2.28 + Z * 1.36
            ) * (0.31 + motion) * (0.84 + np.exp(-122 * r[:, None]) * 0.3)
            surf = c[:, 2] < 0.103
            v[surf, 2] = abs(v[surf, 2]) * 0.63
            self.chips = Flecks(
                self,
                c,
                v,
                r,
                birth,
                rg.choice(
                    [CORE, CONC, BRICK, BISQUE], len(k), p=[0.453, 0.377, 0.139, 0.031]
                ),
                seed=1836,
                spin=67.0,
                elong=(1.11, 0.852, 0.715),
                ground=0.001,
                g=G,
                drag=1.86,
                bounce=0.325,
                stone=True,
            )
            if Path("cache/concrete_fog.npy").exists() and not os.getenv("NODUST"):
                from vapour import Plume

                self.flow = Plume("concrete", self)
        self.finalize()

    def update(self, t):
        self.t = t
        if t < 0 or self.rigid is None:
            self.nodes[self.sl] = mat()
            self.nodes[self.sl.stop - 1] = mat(
                E, min(t, 0) * vel - 0.5 * G * Z * min(t, 0) ** 2
            )
        else:
            p, r = poseat(self.rigid, t * rate)
            self.nodes[self.sl] = compose(r, p, self.co)
        if hasattr(self, "chips"):
            self.chips.at(self, t)
        if self.flow is not None and not hasattr(self, "sample_volume"):
            self.flow.at(t)
        return False

    def camera(self, f):
        if f < 43:
            u = f / 43
            t = -0.127 + 0.118 * (0.828 * u + 0.172 * u * u)
            a = orbit(
                V(0.036, 0.009, 1.231 - 0.249 * u),
                -0.459 + 0.528 * u,
                0.29 - 0.222 * u,
                3.65 - 0.407 * u,
                37.3 - 1.86 * u,
                0.039,
                focus=V(0.02, -0.24, 1.08),
                roll=0.042 - 0.065 * u,
                ex=1.04,
            )
        elif f < 103:
            u = (f - 43) / 60
            t = -0.009 + 0.056 * (u * 0.61 + u * u * 0.39)
            a = orbit(
                V(0.068 + 0.041 * u, -0.24, 1.004 - 0.182 * u),
                0.25 - 0.47 * u,
                0.137 - 0.187 * u,
                1.723 + 0.275 * u,
                68.0 - 19.0 * u,
                0.015,
                focus=V(0.038, -0.338, 0.986 - 0.163 * u),
                roll=-0.081 + 0.082 * u,
                ex=1.16,
            )
        elif f < 169:
            u = (f - 103) / 66
            t = 0.047 + 0.165 * (u * 0.76 + u * u * 0.24)
            a = orbit(
                V(0.002, 0.016, 0.699 - 0.354 * u),
                -0.782 + 0.71 * u,
                0.159 + 0.267 * u,
                3.11 + 0.92 * u,
                31.8 - 2.31 * u,
                0.029,
                focus=V(0.12, -0.161, 0.713 - 0.361 * u),
                roll=0.095 - 0.105 * u,
                ex=0.956,
            )
        else:
            u = (f - 169) / 71
            t = 0.212 + 0.56 * (u * 0.678 + u * u * 0.322)
            a = orbit(
                V(0.098 + 0.123 * u, -0.09, 0.497 - 0.181 * u),
                0.245 + 0.789 * u,
                0.171 + 0.568 * u,
                3.43 + 0.969 * u,
                35.55 + 0.985 * u,
                0.019,
                focus=V(0.144, -0.27, 0.478),
                roll=-0.055 + 0.085 * u,
                ex=0.968,
            )
        return a, t


if __name__ == "__main__":
    import sys

    solve(*[float(a) for a in sys.argv[1:]])
