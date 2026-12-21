"""Slip-cast baluster with a curved, two-sided shell. Brittle cohesive joints."""

from forge import *
from hall import *
from dynamics import *
from scipy.spatial import Voronoi
from scipy.interpolate import CubicSpline
from functools import lru_cache
from scipy.spatial.distance import cdist
import time

profile = np.array(
    [
        [0.001, 0.042],
        [0.088, 0.042],
        [0.136, 0.029],
        [0.146, 0.011],
        [0.164, 0.01],
        [0.168, 0.018],
        [0.159, 0.071],
        [0.171, 0.102],
        [0.222, 0.16],
        [0.29, 0.26],
        [0.323, 0.382],
        [0.324, 0.492],
        [0.294, 0.612],
        [0.234, 0.682],
        [0.153, 0.745],
        [0.124, 0.807],
        [0.129, 0.913],
        [0.17, 0.971],
        [0.185, 0.984],
        [0.186, 0.993],
    ]
)
D = np.r_[0, np.cumsum(np.linalg.norm(np.diff(profile, axis=0), axis=1))]
L = D[-1]
W = TAU * 0.254
spl = CubicSpline(D, profile)
# rest frame of an obliquely dropped pot
R0 = rz(-0.34) @ ry(0.612) @ rz(0.73)
SPIN = V(0.241, 0.78, -1.1)
VEL = V(0.44, -0.055, -4.84)
G = 12.4


def surf(q, inner=0):
    flat = q.reshape(-1, 2)
    u = flat[:, 0]
    v = np.clip(flat[:, 1], 0, L)
    a = TAU * u / W
    ca = np.cos(a)
    sa = np.sin(a)
    rz = spl(v)
    radius = rz[:, 0]
    h = rz[:, 1]
    deriv = unit(spl(v, 1))
    # Fine, thrown undulations and an incised shoulder.
    fluting = np.clip((h - 0.09) * 9, 0, 1) * np.clip((0.823 - h) * 9, 0, 1)
    radius += 0.0029 * np.cos(a * 22) * fluting + 0.00027 * np.sin(
        h * 138.22 + 0.2 * np.sin(4 * a)
    )
    body = np.c_[ca * radius, sa * radius, h]
    n = unit(
        np.c_[ca * deriv[:, 1], sa * deriv[:, 1], -deriv[:, 0]]
        + (0.066 * np.sin(a * 22) * fluting)[:, None] * np.c_[-sa, ca, np.zeros_like(a)]
    )
    th = 0.0142 + 0.0039 * (1.0 - fluting) + 0.0005 * np.sin(5 * a)
    # Avoid folding the glaze over the narrow foot.
    th *= 1.0 - 0.73 * np.exp(-(((v - 0.17) / 0.044) ** 2))
    body -= n * (inner * th[:, None])
    if inner:
        n = -n
    uv = np.c_[u / W, h, flat[:, 1] / L]
    return (
        body.reshape((*q.shape[:-1], 3)),
        n.reshape((*q.shape[:-1], 3)),
        uv.reshape((*q.shape[:-1], 3)),
    )


def edgekey(x, y):
    return tuple(
        np.rint(
            [((x[0] + y[0]) * 0.5) % W, (x[1] + y[1]) * 0.5, np.linalg.norm(y - x)]
            * np.ones(3)
            * 1.0e6
        ).astype(int)
    )


@lru_cache(None)
def pieces():
    rg = np.random.default_rng(862)
    # Irregular sparse upper shell, dense field of weak sites in the impact patch.
    q = rg.uniform(0, [W, L], (189, 2))
    patch = np.array([W * (1 - 0.73 / TAU), 0.245])
    den = rg.normal(patch, [0.19, 0.125], (123, 2))
    foot = rg.uniform([0, 0.058], [W, 0.29], (49, 2))
    neck = rg.uniform([0, L - 0.23], [W, L], (28, 2))
    q = np.concatenate(
        [q, foot, den[(den[:, 1] > 0.0) & (den[:, 1] < L)], neck], axis=0
    )
    q[:, 0] %= W
    tiled = np.vstack([q + [k * W, 0] for k in (0, 1, -1)])
    vv = Voronoi(np.vstack([tiled, tiled * [1, -1], tiled * [1, -1] + [0, L * 2]]))
    borders = []
    convex = []
    areas = []
    co = []
    joins = []
    edge = {}
    for i, c in enumerate(q):
        ring = vv.vertices[vv.regions[vv.point_region[i]]].copy()
        if np.linalg.det(np.stack([ring[0] - c, ring[1] - c])) < 0:
            ring = ring[::-1].copy()
        ring[:, 1] = np.clip(ring[:, 1], 0, L)
        a, b = surf(ring)[0], surf(ring, 1)[0]
        outer = surf(c)[0]
        inner = surf(c, 1)[0]
        area0 = (
            np.linalg.norm(np.cross(a - outer, np.roll(a, -1, 0) - outer), axis=1).sum()
            * 0.5
        )
        areas.append(area0)
        vs = np.vstack((a, b, outer, inner))
        convex.append(vs)
        co.append(vs.mean(0))
        borders.append(ring)
        for j, x in enumerate(ring):
            y = ring[(j + 1) % len(ring)]
            key = edgekey(x, y)
            if key in edge:
                k = edge[key]
                mid = surf(0.5 * (x + y))[0]
                joins.append(
                    [k, i, np.linalg.norm(a[j] - a[(j + 1) % len(ring)]), *mid]
                )
            else:
                edge[key] = i
    allpt = np.vstack(convex)
    loc = V(-0.221, 0.067, 0.00083 - (allpt @ R0.T)[:, 2].min())
    return q, borders, convex, np.array(co), np.array(areas), np.array(joins), loc


def build_shell(w, off):
    q, borders, convex, co, areas, joins, loc = pieces()
    for i, c in enumerate(q):
        # Subdivision on the common shell, so decorated faces fit before release.
        ring = borders[i]
        n = len(ring)
        edge = (
            ring[:, None]
            + (np.roll(ring, -1, 0) - ring)[:, None]
            * np.linspace(0, 1, 7, endpoint=False)[None, :, None]
        )
        edge = edge.reshape(-1, 2)
        n = len(edge)
        v = (edge[None] - c) * np.linspace(0.0001, 1, 7)[:, None, None] + c
        # Chip marks on shared boundaries. The same mapping is used by both sides.
        vv = v.reshape(-1, 2)
        a = TAU * vv[:, 0] / W
        b = vv[:, 1]
        taper = np.minimum(b, L - b).clip(0.0, 0.01) * 100
        vv[:, 0] += taper * (
            0.00141 * np.sin(a * 49 + 242 * b) + 0.00097 * np.sin(33 * a - 349 * b)
        )
        vv[:, 1] += taper * (
            0.00114 * np.sin(a * 44 - 215 * b) + 0.00109 * np.cos(a * 67 + 521 * b)
        )
        top, nt, uv = surf(v)
        low, nb, ink = surf(v, 1)
        idx = grid(len(v), n, True)
        w.mesh(top, idx, AZURE, off + i, nt, uv)
        w.mesh(low, idx[:, ::-1], WHITE, off + i, nb, ink)
        a1 = top[-1]
        b1 = low[-1]
        lip = np.minimum(edge[:, 1], L - edge[:, 1]) < 0.000002
        x = grid(3, n, True)
        cm = np.where(lip & np.roll(lip, -1), BRASS, BISQUE)
        attr = np.tile(np.repeat(cm, 2), 2)
        mid = 0.5 * (a1 + b1) + w.rng.normal(0, 0.00072, (n, 3))
        mid[lip] = 0.5 * (a1[lip] + b1[lip])
        w.mesh(np.vstack([a1, mid, b1]), x, attr, off + i)


def solve(force=13.0, seed=193):
    q, borders, convex, co, areas, joins, loc = pieces()
    rg = np.random.default_rng(seed)
    n = len(q)
    rate = 480
    sub = 3
    dt = 1 / (sub * rate)
    sim = Bullet(dt, G, scale=6.0, iterations=24)
    p = sim.p
    sim.body("cyl", [2.96, 0.24], [0, 0, -0.12], fr=0.44, re=0.78)
    ids = []
    centers = co @ R0.T + loc
    masses = np.maximum(areas * 0.014 * 2400, 0.0075)
    origin = np.average(centers, weights=masses, axis=0)
    for i, v in enumerate(convex):
        pts = (v - co[i]) @ R0.T
        vel = VEL + np.cross(SPIN, centers[i] - origin)
        j = sim.body(
            "mesh",
            pts * 0.962,
            centers[i],
            masses[i],
            vel=vel,
            om=SPIN,
            fr=0.42,
            re=0.64,
            ld=0.004,
            ad=0.012,
            rolling=0.00048,
            margin=0.00018,
        )
        ids.append(j)
    # Faces share a brittle joint. Connected hulls ignore each other until it releases.
    ids = np.array(ids)
    constraints = []
    strength = []
    for edge in joins:
        i, j = map(int, edge[:2])
        middle = edge[3:] @ R0.T + loc
        a = middle - centers[i]
        b = middle - centers[j]
        cid = p.createConstraint(
            int(ids[i]),
            -1,
            int(ids[j]),
            -1,
            p.JOINT_FIXED,
            [0, 0, 0],
            (a * sim.scale).tolist(),
            (b * sim.scale).tolist(),
        )
        p.changeConstraint(cid, maxForce=280000, erp=0.21)
        p.setCollisionFilterPair(int(ids[i]), int(ids[j]), -1, -1, 0)
        constraints.append(cid)
        cap = max(edge[2], 0.006) * force * rg.lognormal(0, 0.39) * 0.28
        strength.append(cap)
    strength = np.array(strength)
    active = set(range(len(constraints)))
    n0 = len(active)
    pose = [posearray(centers)]
    failed = np.full(n0, 15.0)
    forcehist = np.zeros(n0)
    last = time.monotonic()
    # Hull overlaps on the turned heel are initially suppressed for two-hop neighbours.
    near = cdist(centers, centers)
    pairs = np.column_stack(np.where(np.triu(near < 0.183, k=1)))
    for i, j in pairs:
        p.setCollisionFilterPair(int(ids[i]), int(ids[j]), -1, -1, 0)
    for kk in range(263 * sub):
        sim.step()
        broken = []
        for k in active:
            val = p.getConstraintState(constraints[k])
            x, y, z, tx, ty, tz = val
            F0 = sqrt(x * x + y * y + z * z)
            T0 = sqrt(tx * tx + ty * ty + tz * tz) / max(joins[k, 2] * sim.scale, 0.11)
            stress = (F0 * 0.48 + T0) * dt / sim.scale
            forcehist[k] = max(forcehist[k] * 0.952, stress) + 0.081 * stress
            if forcehist[k] > strength[k]:
                broken.append(k)
        for k in broken:
            failed[k] = (kk + 1) * dt
            p.removeConstraint(constraints[k])
            active.remove(k)
            if kk > 10:
                i, j = map(int, joins[k, :2])
                p.setCollisionFilterPair(int(ids[i]), int(ids[j]), -1, -1, 1)
        if kk == 10:
            bonded = {tuple(sorted(joins[k, :2].astype(int))) for k in active}
            for i, j in pairs:
                if (i, j) not in bonded:
                    p.setCollisionFilterPair(int(ids[i]), int(ids[j]), -1, -1, 1)
        if kk % sub == sub - 1:
            pose.append(sim.data(ids))
        if kk in (2, 8, 17, 47, 98, 179, 299, 449, 623, 788):
            print(
                "vase step",
                kk,
                "cohesive links",
                len(active),
                "/",
                n0,
                "height",
                np.round(np.percentile(pose[-1][:, 2], [0, 25, 50, 90, 100]), 4),
                "x",
                np.round(np.percentile(pose[-1][:, 0], [5, 95]), 3),
                "elapsed",
                round(time.monotonic() - last, 2),
                flush=True,
            )
    sim.release()
    np.save("cache/ceramic_rigid.npy", np.array(pose, F))
    np.save("cache/ceramic_edges.npy", failed)
    print(
        "Break times",
        np.percentile(failed, [0, 10, 30, 60, 85, 95, 100]),
        "pieces",
        n,
        "mass",
        masses.sum(),
        flush=True,
    )


class Ceramic(World):
    frames = 240
    cuts = [0, 47, 96, 170]

    def __init__(self, look=False):
        super().__init__(866)
        stage(self, 1)
        riglight(self, [0, 0, 0.56], 0.95, 1.16, 0.87)
        self.area(
            [-0.65, -1.19, 0.43], [0, 0, 0.36], 0.55, 0.74, 3.8, (0.98, 0.846, 0.65)
        )
        self.grade = [1.014, 1.0, 1.027]
        self.haze = 0.035
        self.env = 0.27
        self.bounce = 0.146
        q, borders, convex, co, areas, joins, loc = pieces()
        self.loc = loc
        self.c = co
        self.co = co @ R0.T + loc
        self.origin = np.average(self.co, weights=areas, axis=0)
        self.off = len(self.nodes)
        self.nodes.extend([mat(R0, loc) for _ in q])
        self.shell = slice(self.off, self.off + len(q))
        build_shell(self, self.off)
        self.rigid = None
        if not look:
            self.rigid = np.load("cache/ceramic_rigid.npy", mmap_mode="r")
            times = np.load("cache/ceramic_edges.npy")
            live = np.where(times < 0.5)[0]
            rg = self.rng
            if len(live):
                k = rg.choice(
                    live,
                    min(6500, len(live) * 9),
                    replace=True,
                    p=np.sqrt(joins[live, 2]) / np.sqrt(joins[live, 2]).sum(),
                )
                birth = times[k]
                index = joins[k, 0].astype(int)
                idx = np.round(birth * 480).astype(int)
                rpos = self.rigid[idx, index]
                orient = Rotation.from_quat(rpos[:, 3:]).as_matrix() @ R0
                starts = (
                    np.einsum("nij,nj->ni", orient, joins[k, 3:] - co[index])
                    + rpos[:, :3]
                )
                starts[:, 2] = np.maximum(starts[:, 2], 0.002)
                v0 = (
                    self.rigid[idx + 1, index, :3] - self.rigid[idx, index, :3]
                ) * 480.0
                v0[:, 2] = np.where(
                    starts[:, 2] < 0.078, np.abs(v0[:, 2]) * 0.45, v0[:, 2]
                )
                vel = (
                    v0 * 0.68
                    + rg.normal(size=starts.shape) * [1.1, 1.1, 1.23]
                    + [0, 0, 0.25]
                )
                self.chips = Flecks(
                    self,
                    starts,
                    vel,
                    0.00054 + 0.0058 * rg.random(len(k)) ** 3.8,
                    birth,
                    rg.choice([BISQUE, WHITE, AZURE], len(k), p=[0.65, 0.29, 0.06]),
                    742,
                    66.0,
                    g=G,
                    drag=1.77,
                )
        self.finalize()

    def update(self, t):
        self.t = t
        if t < 0.0 or self.rigid is None:
            m = Rotation.from_rotvec(t * SPIN).as_matrix()
            self.nodes[self.shell] = mat(
                m @ R0,
                self.origin
                + m @ (self.loc - self.origin)
                + t * VEL
                - Z * 0.5 * G * t * t,
            )
        else:
            p, r = poseat(self.rigid, t * 480.0)
            self.nodes[self.shell] = compose(r @ R0, p, self.c)
        if hasattr(self, "chips"):
            self.chips.at(self, t)
        return False

    def camera(self, f):
        if f < 47:
            u = f / 47
            t = -0.104 + 0.093 * u
            a = orbit(
                V(0.036 - 0.014 * u, 0.01, 0.578 - t * 3.75),
                0.076 + 0.521 * u,
                0.129 + 0.238 * u,
                2.85 - 0.63 * u,
                40.0 - 3.1 * u,
                0.034,
                focus=V(0.027, -0.16, 0.47 - t * 4.3),
                roll=-0.024 - 0.089 * u,
                ex=1.04,
            )
        elif f < 96:
            u = (f - 47) / 49
            t = -0.011 + 0.038 * (0.91 * u + 0.09 * u**2)
            a = cam(
                [0.336 - 0.416 * u, -1.004 + 0.047 * u, 0.103 + 0.056 * u],
                [-0.104 + 0.019 * u, -0.006, 0.102 + 0.004 * u],
                59 - 11.0 * u,
                0.0108,
                focus=V(-0.107, 0.018 - 0.068 * u, 0.067 + 0.045 * u),
                roll=-0.056 + 0.037 * u,
                ex=1.12,
            )
        elif f < 170:
            u = (f - 96) / 74
            t = 0.027 + 0.183 * (0.69 * u + 0.31 * u * u)
            a = orbit(
                V(0.067 + 0.067 * u, 0.013, 0.447 - 0.264 * u),
                0.65 - 0.889 * u,
                0.24 + 0.176 * u,
                2.23 + 0.483 * u,
                38.0 + 1.67 * u,
                0.026,
                focus=V(0.139, -0.10, 0.384 - 0.18 * u),
                roll=-0.082 + 0.128 * u,
                ex=0.954,
            )
        else:
            u = (f - 170) / 70
            t = 0.21 + 0.333 * (0.61 * u + 0.39 * u**2)
            a = orbit(
                V(0.141 + 0.064 * u, -0.005, 0.193 - 0.12 * u),
                -0.657 - 0.591 * u,
                1.293 - 0.463 * u,
                2.63 + 0.81 * u,
                39.5,
                0.026,
                roll=0.13 + 0.154 * u,
                ex=0.87,
            )
        return a, t


if __name__ == "__main__":
    solve()
