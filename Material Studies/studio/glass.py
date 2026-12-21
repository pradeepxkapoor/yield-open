"""Tempered disk: impact on a discretised plate, progressive bond damage, then rigid fragments."""

from forge import *
from hall import *
from scipy.sparse import coo_matrix
from functools import lru_cache
from pathlib import Path

ORIGIN = np.array([0.063, -0.08])
TH = 0.018
H = 1.0 + TH * 0.5
BALL_R = 0.092
SPEED = 5.38
G = 12.4
DENSITY = 2.48
MASS = 4 * pi / 3 * BALL_R**3 * 7.9
CONTACT = V(*ORIGIN, 1 + TH + BALL_R)


# Nested crack junctions, in radial and hoop directions. Surfaces share their boundary up to fracture.
@lru_cache(None)
def pattern():
    rg = np.random.default_rng(3192)
    N = 25
    base = np.arange(N) / N + rg.uniform(-0.32, 0.32, N) / N
    a = base * TAU
    vertices = [ORIGIN]
    rays = []
    circ = []
    polys = []
    rings = []
    radial = set()
    rv = np.array(
        [
            0.0,
            0.013,
            0.029,
            0.048,
            0.067,
            0.085,
            0.108,
            0.133,
            0.159,
            0.189,
            0.219,
            0.251,
            0.29,
            0.33,
            0.37,
            0.415,
            0.461,
            0.51,
            0.55,
            0.587,
            0.605,
        ]
    )
    rv /= rv[-1]
    for k, t in enumerate(rv[1:]):
        nr = len(a)
        d = np.stack((np.cos(a), np.sin(a)), 1)
        # Exit point of each ray on the undamaged polished edge.
        v = d @ ORIGIN
        end = np.sqrt(v * v + 0.605**2 - ORIGIN @ ORIGIN) - v
        gap = min(rv[k + 1] - rv[k], rv[min(k + 2, len(rv) - 1)] - rv[k + 1])
        jitter = rg.uniform(-0.397, 0.397, nr)
        rr = end * (t + jitter * gap)
        ring = np.arange(len(vertices), len(vertices) + nr, dtype=int)
        vertices.extend(ORIGIN + rr[:, None] * d)
        rings.append(ring)
        for i in range(nr):
            j = (i + 1) % nr
            circ.append((int(ring[i]), int(ring[j])))
        if k == 0:
            for i in range(nr):
                polys.append([0, ring[i], ring[(i + 1) % nr]])
                radial.add((0, ring[i]))
        else:
            inner = rings[-2]
            for i in range(len(inner)):
                j = (i + 1) % len(inner)
                p = inner[i]
                q = inner[j]
                u = ring[rel[i]]
                v = ring[rel[j]]
                radial.add((p, u))
                if (rel[j] - rel[i]) % nr == 1:
                    if rg.random() < 0.395:
                        if rg.random() < 0.5:
                            polys.extend([[p, u, v], [v, q, p]])
                        else:
                            polys.extend([[p, u, q], [q, u, v]])
                    else:
                        polys.append([p, u, v, q])
                else:
                    x = ring[rel[i] + 1]
                    if rg.random() < 0.42:
                        polys.extend([[p, u, x], [x, v, q], [p, x, q]])
                    elif rg.random() < 0.5:
                        polys.extend([[p, u, x, q], [q, x, v]])
                    else:
                        polys.extend([[p, u, x], [p, x, v, q]])
                    radial.add((p, x))
                    radial.add((q, x))
        if k == len(rv) - 2:
            break
        delta = (np.roll(a, -1) - a) % TAU
        a += rg.uniform(-0.238, 0.238, nr) * np.minimum(delta, np.roll(delta, 1))
        if k >= 3:
            delta = (np.roll(a, -1) - a) % TAU
            split = delta * rr > rg.uniform(0.024, 0.058, nr)
            new = []
            rel = []
            for i in range(nr):
                rel.append(len(new))
                new.append(a[i])
                if split[i]:
                    new.append(a[i] + delta[i] * rg.uniform(0.31, 0.69))
            a = np.array(new)
        else:
            rel = np.arange(nr)
    pt = np.array(vertices)
    bottom = pt.copy()
    rad = np.linalg.norm(pt - ORIGIN, axis=1)
    bottom += rg.normal(0, 0.00147, pt.shape) * np.clip(rad[:, None] * 11, 0.15, 1.0)
    bottom[rings[-1]] = pt[rings[-1]]
    centers = []
    areas = []
    edges = {}
    bonds = []
    side = []
    for n, poly in enumerate(polys):
        t = pt[poly]
        u = np.roll(t, -1, 0)
        area = np.sum(t[:, 0] * u[:, 1] - t[:, 1] * u[:, 0]) * 0.5
        if area < 0:
            poly.reverse()
        centers.append(t.mean(0))
        areas.append(abs(area))
        for i, j in zip(poly, poly[1:] + poly[:1]):
            e = tuple(sorted([i, j]))
            if e in edges:
                bonds.append((edges[e], n))
                side.append((*e, e in radial))
            else:
                edges[e] = n
    return (
        pt,
        bottom,
        polys,
        np.array(centers),
        np.array(areas),
        np.array(bonds),
        np.array(side),
    )


def plate_damage(plot=False):
    pt, bot, polys, c, area, bonds, side = pattern()
    n = len(c)
    r = np.linalg.norm(c - ORIGIN, axis=1)
    rg = np.random.default_rng(83)
    mm = area * DENSITY * TH
    # Lumped plate discretisation with a compressive ring support and spherical contact.
    a, b = bonds.T
    vi, vj, split = side.T
    le = np.linalg.norm(pt[vi] - pt[vj], axis=1)
    dist = np.linalg.norm(c[a] - c[b], axis=1)
    cwave = 229.0
    stiff = DENSITY * TH * cwave**2 * np.clip(le / dist, 0.09, 4.0)
    rr = (r[a] + r[b]) * 0.5
    # Locked-in surface strain is released by an advancing fracture.
    radial = unit(c[b] + c[a] - 2 * ORIGIN)
    ang = np.abs((radial * unit(c[a] - c[b])).sum(1))
    pre = 0.0038
    crit = (
        (0.0031 + 0.0083 * ang)
        * rg.uniform(0.55, 1.29, len(a))
        * np.clip((rr + 0.035) * 7, 0.21, 1.0)
    )
    crit *= np.where(split == 1, 0.65, 1.0)
    damage = np.zeros(len(a))
    failed = np.zeros(len(a), bool)
    z = np.zeros(n)
    v = np.zeros(n)
    ball = 0.0
    vb = -SPEED
    dt = min(
        2.3e-6,
        0.37 * sqrt((mm / (np.bincount(a, stiff, n) + np.bincount(b, stiff, n))).min()),
    )
    times = np.full(len(a), 1.0)
    peak = np.zeros(n)
    wst = np.zeros(n)
    ring = np.linalg.norm(c, axis=1) > 0.557
    dent = np.where(
        r < BALL_R, BALL_R - np.sqrt(np.maximum(BALL_R * BALL_R - r * r, 0)), 10.0
    )
    g0 = (c[a] + c[b]) / 2
    W = coo_matrix(
        (
            np.ones(2 * len(a)),
            (np.r_[a, b], np.r_[np.arange(len(a)), np.arange(len(a))]),
        ),
        shape=(n, len(a)),
    ).tocsr()
    amp = np.zeros(n)
    loss = np.zeros(len(a))
    niter = int(0.0068 / dt)
    for i in range(niter):
        t = i * dt
        # Local tensile stress, rate-dependent damping, dissipative damage, stress concentration.
        bend = z[b] - z[a]
        dv = v[b] - v[a]
        strain = np.abs(bend) / dist
        sf = np.abs(dv) * 0.00071
        energy = (strain + sf + 0.38 * pre * np.minimum(2.0, amp[a] + amp[b])) / (
            crit + 0.00004
        )
        damage += np.maximum(0.0, energy - 0.88) ** 1.27 * (dt / 0.000098)
        new = (damage >= 1) & ~failed
        if np.any(new):
            times[new] = t
            failed |= new
            loss[new] = 0.5 * stiff[new] * bend[new] ** 2
            amp = W @ failed.astype(float)
        force = (1.0 - np.minimum(0.996, damage * 0.975)) * (
            stiff * (bend + dv * 0.0000029)
        )
        force[failed] = 0.0
        f = np.bincount(a, force, n) - np.bincount(b, force, n)
        press = np.maximum(0.0, z - (ball + dent))
        fz = mm * np.maximum(0.0, press * 6.4e9 + (v - vb) * 96200.0) * (press > 0.0)
        f -= fz
        f += np.maximum(0.0, -z / 0.000025 - v) * mm * ring * 21000
        vb += dt * (fz.sum() / MASS - G)
        ball += vb * dt
        v += dt * (f / mm - G - 22 * v)
        z += dt * v
        wst = np.maximum(wst, np.abs(v))
        peak = np.maximum(peak, press)
        if i % 950 == 0 and plot:
            print(
                "time",
                round(t, 5),
                "bonds",
                failed.sum(),
                len(a),
                "failed, speeds",
                np.round([v.min(), v.max(), vb], 3),
                flush=True,
            )
        if not np.isfinite(z).all():
            raise ValueError("unstable plate")
    # Propagation through residual tensile preload, on shared edges. Principal cracks move faster.
    from scipy.sparse.csgraph import dijkstra

    transit = dist / (430.0 - 224.0 * ang) * rg.uniform(0.61, 1.45, len(a))
    source = n
    hit = (peak > 0.0) & (r < 0.028)
    if not hit.any() or not failed.any():
        raise ValueError("Insufficient strain to trigger fragmentation")
    rows = np.r_[a, b, np.full(hit.sum(), n)]
    cols = np.r_[b, a, np.where(hit)[0]]
    delays = np.r_[transit, transit, 0.65 * r[hit] / SPEED * 0.068]
    travel = dijkstra(
        coo_matrix((delays, (rows, cols)), shape=(n + 1, n + 1)).tocsr(), indices=n
    )[:n]
    times = np.minimum(
        times,
        np.minimum(travel[a], travel[b])
        + transit * (0.36 + ang * rg.uniform(0.3, 5.0, len(a))),
    )
    activate = np.full(n, 1.0)
    np.minimum.at(activate, a, times)
    np.minimum.at(activate, b, times)
    elastic = W @ loss
    impulse = np.sqrt((pre * cwave) ** 2 + np.maximum(2.0 * elastic / mm, 0.0))
    speed = np.minimum(7.0, impulse)
    vxy = (
        unit(c - ORIGIN)
        * np.minimum(
            3.64, 0.37 * speed + 0.41 * np.exp(-r * 6.2) + 0.085 + 0.42 * np.abs(v)
        )[:, None]
    )
    vxy += rg.normal(0, 1, (n, 2)) * (0.041 + 0.054 * speed[:, None])
    vz = np.clip(v * 0.78, -7.2, 4.8) + rg.normal(size=n) * (0.059 + 0.15 * speed)
    vz -= np.maximum(0.0, 1.0 - r / 0.49) * 0.39
    vel = np.column_stack((vxy, vz))
    av = rg.normal(0.0, 1.0, (n, 3)) * (
        5.8 + 0.61 * speed[:, None] + 1.9 * np.abs(vz[:, None])
    )
    av += np.column_stack((-vel[:, 1], vel[:, 0], np.zeros(n))) * 6.8
    av[:, 2] *= 0.61
    print(
        "disk",
        len(polys),
        "area",
        area.sum(),
        "dt",
        dt,
        "contact",
        hit.sum(),
        "bonds broken",
        failed.sum(),
        "of",
        len(times),
        "onset",
        np.percentile(activate, [0, 15, 50, 95, 100]),
        "vel",
        np.percentile(vz, [0, 10, 50, 90, 100]),
        "ball",
        ball,
        vb,
        "peak",
        wst.max(),
        flush=True,
    )
    np.savez(
        "cache/plate.npz",
        velocity=vel,
        omega=av,
        start=activate,
        energy=elastic,
        vb=vb,
        ball=ball,
        failtimes=times,
    )
    return vel, av, activate, elastic, vb


if __name__ == "__main__":
    plate_damage(True)
from dynamics import Bullet, compose, posearray, poseat, Flecks


def solve():
    v, om, birth, energy, vb = plate_damage()
    pt, bot, polys, c, area, bonds, side = pattern()
    centers = np.c_[c, np.full(len(c), H)]
    rate = 600
    sub = 3
    dt = 1 / (rate * sub)
    sim = Bullet(dt, G, scale=9, iterations=8)
    sim.body("cyl", [2.969, 0.18], [0, 0, -0.09], fr=0.49, re=0.70)
    sim.body("cyl", [0.91, 0.16], [0, 0, 0.08], fr=0.43, re=0.63)
    sim.body("cyl", [0.43, 0.03], [0, 0, 0.175], fr=0.61, re=0.33)
    for j in range(60):
        d = rz(j * TAU / 60)
        sim.body(
            "box", [0.126, 0.069, 0.087], d[:, 0] * 0.623 + 0.956 * Z, R=d, re=0.40
        )
    for a in [pi * 0.035, pi * 0.49, pi * 0.96]:
        sim.body("cyl", [0.068, 0.82], [0.64 * cos(a), 0.64 * sin(a), 0.554], re=0.71)
    ball = sim.body(
        "ball", BALL_R, CONTACT, MASS * 90, vel=Z * vb, fr=0.13, re=0.77, ld=0.003
    )
    n = len(c)
    ids = []
    st = np.rint(birth / dt).astype(int)
    for i, poly in enumerate(polys):
        vs = np.r_[
            np.c_[pt[poly], np.full(len(poly), TH * 0.5)],
            np.c_[bot[poly], np.full(len(poly), -TH * 0.5)],
        ]
        vs = (vs - V(*c[i], 0)) * [0.961, 0.961, 0.975]
        j = sim.body(
            "mesh",
            vs,
            centers[i],
            max(0.00033, area[i] * TH * DENSITY * 90),
            fr=0.29,
            re=0.73,
            ld=0.018,
            ad=0.042,
            rolling=0.00043,
            margin=0.00004,
        )
        ids.append(j)
        sim.p.setCollisionFilterGroupMask(j, -1, 0, 0)
    cache = [posearray(np.vstack([centers, CONTACT]))]
    ids = np.array(ids)
    start = time.monotonic()
    for it in range(281 * sub):
        if it <= st.max():
            for j in np.where(st == it)[0]:
                sim.move(int(ids[j]), centers[j])
                sim.p.setCollisionFilterGroupMask(int(ids[j]), -1, 1, 1)
                sim.speed(int(ids[j]), v[j], om[j])
        sim.step()
        if it % sub == sub - 1:
            cache.append(sim.data([*ids, ball]))
        if it % 120 == 119:
            print(
                "disk",
                it,
                "elapsed",
                time.monotonic() - start,
                "ball",
                cache[-1][-1, :3],
                "debris",
                np.percentile(cache[-1][:-1, 2], [0, 5, 50, 95, 100]),
                flush=True,
            )
    sim.release()
    cache = np.array(cache, F)
    print(
        "disk end",
        cache.shape,
        np.min(cache[:, :, 2]),
        np.max(cache[:, :, 2]),
        flush=True,
    )
    np.save("cache/glass_rigid.npy", cache)


class Glass(World):
    frames = 264
    cuts = [0, 55, 130, 198]

    def __init__(self, look=False):
        super().__init__()
        stage(self)
        glass_support(self)
        riglight(self, [0, 0, 1.03], 1.06)
        self.env = 0.265
        self.haze = 0.042
        self.lights[3][0, 0] = -0.997
        self.lights[3][0, 3] = 5.3
        self.lights[3][1, :3] *= 0.413
        self.lights[3][1, 3] *= 0.413
        self.area(V(-0.46, -1.74, 0.7), Z * 0.74, 1.0, 0.117, 3.4, (0.41, 0.66, 0.8))
        pt, bot, polys, c, area, bonds, side = pattern()
        self.centers = np.c_[c, np.full(len(c), H)]
        self.area0 = area
        self.c = c
        dat = np.load("cache/plate.npz")
        self.vel = dat["velocity"]
        self.om = dat["omega"]
        self.vb = dat["vb"]
        self.start = dat["start"]
        self.cache = (
            np.load("cache/glass_rigid.npy", mmap_mode="r") if not look else None
        )
        n = len(c)
        off = len(self.nodes)
        self.piece = slice(off, off + n)
        self.side = slice(off + n, off + n * 2)
        self.nodes.extend([mat() for _ in range(n * 2)])
        self.ball = self.node()
        self.sphere(O, BALL_R, BALL, self.ball, s=220)
        # Lateral median surfaces and polished caps at coincident coordinates before fracture.
        for i, poly in enumerate(polys):
            nn = len(poly)
            top = np.c_[pt[poly], np.full(nn, H + TH * 0.5)]
            low = np.c_[bot[poly], np.full(nn, H - TH * 0.5)]
            face = (
                np.array([[0, 1, 2], [0, 2, 3]]) if nn == 4 else np.array([[0, 1, 2]])
            )
            self.mesh(
                np.vstack((top, low)),
                np.vstack((face, nn + face[:, ::-1])),
                GLASS,
                off + i,
            )
            mid = 0.5 * (top + low)
            warp = self.rng.normal(0.0, 0.000382, (nn, 3)) * np.array([1.0, 1.0, 2.0])
            ring = np.arange(nn)
            nxt = np.roll(ring, -1)
            # River marks on the new crack faces
            sf = np.stack([ring, nxt, nxt + nn, ring, nxt + nn, ring + nn], 1).reshape(
                -1, 3
            )
            walls = np.vstack([low, mid + warp, top])
            self.mesh(walls, np.vstack((sf, sf + nn)), CHIP, off + n + i)
        self.rim = self.node()
        self.tube(Z * H, 0.605, 0.6041, TH, GLASS, self.rim, s=320, bev=0.00039)
        rg = self.rng
        num = 12750
        radial = np.linalg.norm(c - ORIGIN, axis=1)
        wt = area**0.27 * (
            0.33 + 0.67 * np.exp(-radial * 7) + np.sqrt(dat["energy"]) * 19.0
        )
        ids = rg.choice(n, num, p=wt / wt.sum())
        origin = self.centers[ids] + rg.normal(0, [0.005, 0.005, 0.0041], (num, 3))
        vel = (
            self.vel[ids] * 0.56
            + rg.normal(0, [0.76, 0.76, 0.93], (num, 3))
            * (0.4 + np.exp(-radial[ids, None] * 7.8))
            + 0.31 * Z
        )
        size = 0.00033 + 0.00332 * rg.random(num) ** 4.3
        self.debris = Flecks(
            self,
            origin,
            vel,
            size,
            self.start[ids] + rg.random(num) * 0.0033,
            CHIP,
            134,
            75.0,
            ground=np.where(radial[ids] > 0.534, 0.155, 0.185),
            g=G,
            drag=0.8,
        )
        self.finalize()

    def update(self, t):
        self.t = t
        age = np.maximum(0.0, t - self.start)
        if self.cache is not None:
            p, r = poseat(self.cache, t * 600.0)
            q = p[-1]
            p = p[:-1]
            r = r[:-1]
        else:
            p = self.centers + self.vel * age[:, None] - 0.5 * G * age[:, None] ** 2 * Z
            r = Rotation.from_rotvec(age[:, None] * self.om).as_matrix()
            q = CONTACT + Z * (self.vb * t - 0.5 * G * t * t)
        active = age > 0
        if t < 0.006:
            p[~active] = self.centers[~active]
            r[~active] = E
        if t < 0.0:
            q = CONTACT + Z * (-SPEED * t - 0.5 * G * t * t)
        self.nodes[self.ball] = mat(E, q)
        seam = 1.0 - 0.015 * ease(age / 0.00048)
        R = r * seam[:, None, None]
        cap = compose(R, p, self.centers)
        self.nodes[self.piece] = cap
        self.nodes[self.side] = cap
        self.nodes[self.side][~active] = 0.0
        self.nodes[self.rim] = mat() if t < 0.00264 else np.zeros((3, 4))
        self.debris.at(self, t)
        return False

    def camera(self, f):
        if f < 55:
            u = f / 55
            t = -0.0505 * (1.0 - u) + 0.000048 * u
            z = CONTACT[2] - t * SPEED - 0.5 * G * t * t
            tgt = V(0.043, -0.078, 1.09 + 0.733 * (z - CONTACT[2]))
            eye = V(0.469 - 0.516 * u, -1.39 + 0.47 * u, 1.54 - 0.322 * u)
            a = cam(
                eye,
                tgt,
                57 + 10 * u,
                0.021 + 0.003 * u,
                focus=V(0.061, -0.122, z - 0.067 * u),
                roll=-0.044 + 0.047 * u,
                ex=1.13,
                bloom=0.92,
            )
        elif f < 130:
            u = (f - 55) / 75.0
            t = 0.000048 + 0.00361 * u + 0.0205 * u**6
            az = -0.54 + 0.69 * u
            a = orbit(
                V(0.04, -0.055, 1.009 - 0.021 * u),
                az,
                1.105 + 0.193 * u,
                1.05 + 1.34 * ease(u * 0.95),
                45.5,
                0.016,
                roll=0.012 - 0.105 * u,
                ex=1.28,
                bloom=0.85,
            )
        elif f < 198:
            u = (f - 130) / 68.0
            t = 0.02416 + 0.108 * u
            a = cam(
                [-0.698 + 0.99 * u, -1.62 + 0.24 * sin(u * pi), 0.754 - 0.29 * u],
                [0.028, -0.04, 0.931 - 0.499 * u],
                40 + 0.5 * u,
                0.023,
                focus=V(0.05, -0.155, 0.884 - 0.496 * u),
                roll=-0.119 + 0.118 * u,
                ex=1.74,
                bloom=1.24,
            )
        else:
            u = (f - 198) / 66.0
            t = 0.13216 + 0.314 * (0.408 * u + 0.592 * u * u)
            a = cam(
                [0.394 + 0.294 * u, -1.014 - 0.101 * u, 0.284 + 0.088 * u],
                [0.054 - 0.043 * u, -0.086, 0.325 - 0.075 * u],
                58 - 6.5 * u,
                0.016 + 0.003 * u,
                focus=V(0.08, -0.136 - 0.086 * ease(u), 0.297),
                roll=0.034 - 0.048 * u,
                ex=1.49,
                bloom=1.1,
            )
        return a, t
