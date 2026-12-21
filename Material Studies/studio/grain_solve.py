"""CUDA position-based fibre rods and damageable cross grain shear links."""

import warp as wp
import numpy as np
import time
from wood import arrays, splitter, BOTTOM, TOP, NZ, WEDGE, ECC, MAXW, F0


@wp.kernel
def predict(
    x: wp.array(dtype=wp.vec3),
    old: wp.array(dtype=wp.vec3),
    r: wp.array(dtype=wp.vec3),
    dt: float,
    nz: int,
):
    i = wp.tid()
    xi = x[i]
    diff = xi - old[i]
    old[i] = xi
    if i % nz < 5:
        x[i] = r[i]
    else:
        speed = wp.length(diff)
        drag = wp.min(0.9905, 6.6 * dt / wp.max(speed, 0.00000001))
        zeta = 1.0 - float(i % nz) / float(nz)
        pull = (r[i] - xi) * (66.0 + 276.0 * zeta * zeta)
        x[i] = xi + drag * diff + (pull + wp.vec3(0.0, 0.0, -11.8)) * dt * dt


@wp.kernel
def bonds(
    x: wp.array(dtype=wp.vec3),
    ref: wp.array(dtype=wp.vec3),
    ab: wp.array(dtype=wp.vec2i),
    strength: wp.array(dtype=float),
    damage: wp.array(dtype=float),
    broke: wp.array(dtype=float),
    t: float,
    nz: int,
):
    e = wp.tid()
    if damage[e] < 1.0:
        u = ab[e][0]
        v = ab[e][1]
        d = x[u] - x[v]
        d0 = ref[u] - ref[v]
        rr = wp.max(wp.length(d0), 0.005)
        tensile = (wp.length(d) - rr) / rr
        shear = wp.abs(d[2]) / rr
        stress = wp.max(tensile, 0.0) + 0.34 * shear
        target = strength[e]
        if stress > target:
            strain = wp.max(0.0, stress / target - 1.0)
            damage[e] += 0.17 * strain + 0.046 * strain * strain
            if damage[e] >= 1.0:
                broke[e] = t
                damage[e] = 1.0


@wp.kernel
def project(
    x: wp.array(dtype=wp.vec3),
    tmp: wp.array(dtype=wp.vec3),
    ref: wp.array(dtype=wp.vec3),
    rel: wp.array2d(dtype=int),
    adj: wp.array2d(dtype=int),
    fail: wp.array(dtype=float),
    rad: wp.array(dtype=float),
    stiff: wp.array(dtype=float),
    nz: int,
    cnt: int,
    tip: float,
    angle: float,
    mx: float,
    ecc: float,
    dz: float,
):
    i = wp.tid()
    k = i % nz
    line = i // nz
    if k < 5:
        tmp[i] = ref[i]
        return
    pos = x[i]
    p = pos
    # Longitudinal stretching and curvature. Two-scale bending preserves the long grain.
    zz = wp.vec3(0.0, 0.0, dz)
    d = x[i - 1] - pos
    ln = wp.length(d)
    p += d * (1.0 - dz / wp.max(ln, 0.00001)) * 0.374
    if k + 1 < nz:
        d = x[i + 1] - pos
        p += d * (1.0 - dz / wp.max(wp.length(d), 0.00001)) * 0.374
        lap = (x[i - 1] + x[i + 1]) * 0.5 - pos
        tangent = wp.normalize(x[i + 1] - x[i - 1])
        bend = lap - tangent * wp.dot(tangent, lap)
        p += bend * stiff[line] * 0.213
        if k + 3 < nz and k >= 3:
            wide = (x[i - 3] + x[i + 3]) * 0.5 - pos
            p += (wide - tangent * wp.dot(tangent, wide)) * 0.062 * stiff[line]
    if k == nz - 1:
        d2 = pos - 2.0 * x[i - 1] + x[i - 2]
        p -= d2 * (0.065 * stiff[line])
    delta = wp.vec3(0.0)
    weight = float(0.0)
    for j in range(cnt):
        other = rel[line, j]
        if other < 0:
            break
        e = adj[line, j] * nz + k
        oi = other * nz + k
        D = x[oi] - pos
        q = ref[oi] - ref[i]
        ln = wp.max(wp.length(D), 0.00001)
        rest = wp.max(wp.length(q), 0.001)
        # Cross-grain compression survives loss of tension.
        if ln < rest:
            delta += D * (1.0 - rest / ln) * 0.88
            weight += 1.0
        if fail[e] < 1.0:
            cohesion = 1.0 - fail[e]
            if ln >= rest:
                delta += D * (1.0 - rest / ln) * 0.83 * cohesion
            delta += (
                wp.vec3((D[0] - q[0]) * 0.047, (D[1] - q[1]) * 0.047, D[2] * 0.15)
                * cohesion
            )
            weight += 0.85 * cohesion
    p += delta * (0.304 / wp.max(3.0, weight))
    # Non-penetration against the two bevels of a driven steel wedge.
    y = p[1]
    mouth = tip + 0.031 * y + 0.0044 * wp.sin(14.0 * y)
    cut = ecc + 0.018 * y
    if p[2] >= mouth - 0.002 and wp.abs(y) < 0.23:
        side = wp.where(p[0] - cut >= 0.0, 1.0, -1.0)
        h = p[2] - mouth
        width = wp.min(mx, wp.max(0.0, h * angle)) + 0.002
        clearance = wp.min(rad[line] * 0.84, wp.max(0.0001, h * 0.33 + 0.0006))
        pen = width + clearance - wp.abs(p[0] - cut)
        if pen > 0.0:
            a = wp.where(h * angle < mx, angle, 0.0)
            nh = wp.normalize(wp.vec3(side, -0.018 * side, -a))
            p += 0.83 * pen * nh / wp.sqrt(1.0 + a * a)
    p[2] = wp.max(p[2], 0.178)
    tmp[i] = p


@wp.kernel
def copyout(
    x: wp.array(dtype=wp.vec3), out: wp.array(dtype=wp.vec3), step: int, n: int
):
    i = wp.tid()
    out[step * n + i] = x[i]


def solve():
    wp.init()
    gpu = wp.get_device("cuda:0")
    print("Fibre dynamics on", gpu, flush=True)
    q, rg0, rings, radius, edges = arrays()
    n = len(q)
    cnt = len(edges)
    zz = np.linspace(BOTTOM, TOP, NZ)
    x = np.zeros((n, NZ, 3), np.float32)
    x[:, :, :2] = q[:, None, :]
    x[:, :, 2] = zz
    links = (
        np.array(
            [
                edges[:, 0, None] * NZ + np.arange(NZ),
                edges[:, 1, None] * NZ + np.arange(NZ),
            ]
        )
        .transpose(1, 2, 0)
        .reshape(-1, 2)
    )
    rng = np.random.default_rng(849)
    centers = q[edges].mean(1)
    knots = np.exp(-((zz - 0.936) ** 2 / 0.009))
    weather = rng.uniform(0.67, 1.34, (cnt, 1)) * rng.uniform(0.94, 1.05, (cnt, NZ))
    strength = (
        0.022 + 0.197 * np.clip(np.abs(centers[:, 0:1] - 0.004) * 9.4, 0.0, 1.0) ** 1.42
    ) * weather
    strength *= 1.0 - 0.51 * knots[None, :]
    strength *= np.where(
        (q[edges[:, 0], 0] * q[edges[:, 1], 0])[:, None] < 0.0, 0.46, 1.0
    )
    strength[:, 0:7] = 1.0e4
    maxn = np.bincount(edges.ravel()).max()
    neighbors = np.full((n, maxn), -1, np.int32)
    adj = np.zeros_like(neighbors)
    k = np.zeros(n, np.int32)
    for i, (u, v) in enumerate(edges):
        neighbors[u, k[u]] = v
        neighbors[v, k[v]] = u
        adj[u, k[u]] = i
        adj[v, k[v]] = i
        k[u] += 1
        k[v] += 1
    ar = lambda x, d=wp.float32: wp.array(np.ascontiguousarray(x), dtype=d, device=gpu)
    pos = ar(x.reshape(-1, 3), wp.vec3)
    old = wp.clone(pos)
    temp = wp.clone(pos)
    ref = wp.clone(pos)
    rel = ar(neighbors, wp.int32)
    edgeidx = ar(adj, wp.int32)
    pairs = ar(links.astype(np.int32), wp.vec2i)
    cap = ar(strength.astype(np.float32).reshape(-1))
    damage = wp.zeros(cnt * NZ, dtype=wp.float32, device=gpu)
    broke = wp.zeros_like(damage)
    rad = ar(radius.astype(np.float32))
    stiff = ar(
        (rng.uniform(0.69, 1.15, n) * np.clip(radius / 0.008, 0.34, 1.1)).astype(
            np.float32
        )
    )
    npts = n * NZ
    sub = 8
    nk = 223
    dt = 1.0 / (sub * F0)
    poses = wp.empty(npts * nk, dtype=wp.vec3, device=gpu)
    print(
        "Wood",
        n,
        "strands",
        npts,
        "mass points",
        cnt * NZ,
        "bonds",
        maxn,
        "max neighbours",
        flush=True,
    )

    def advance(t):
        wp.launch(predict, npts, [pos, old, ref, dt, NZ], device=gpu)
        wp.launch(
            bonds, len(links), [pos, ref, pairs, cap, damage, broke, t, NZ], device=gpu
        )
        tip = splitter(t)
        args = [
            ref,
            rel,
            edgeidx,
            damage,
            rad,
            stiff,
            NZ,
            int(maxn),
            tip,
            WEDGE,
            MAXW,
            ECC,
            (TOP - BOTTOM) / (NZ - 1),
        ]
        for it in range(6):
            wp.launch(project, npts, [pos, temp, *args], device=gpu)
            wp.launch(project, npts, [temp, pos, *args], device=gpu)

    t0 = time.monotonic()
    for i in range(nk):
        if i > 0:
            for j in range(sub):
                advance(((i - 1) * sub + j + 1) * dt)
        wp.launch(copyout, npts, [pos, poses, i, npts], device=gpu)
        if i in (25, 50, 100, 160, 222):
            p = pos.numpy().reshape(n, NZ, 3)
            print(
                i,
                "tip",
                round(splitter(i / F0), 4),
                "failed",
                np.sum(broke.numpy() > 0.0),
                "limits",
                p.min((0, 1)),
                p.max((0, 1)),
                "top",
                np.percentile(p[:, -1, 0], [0, 20, 50, 80, 100]),
                "elapsed",
                time.monotonic() - t0,
                flush=True,
            )
    xyz = poses.numpy().reshape(nk, n, NZ, 3)
    cut = broke.numpy().reshape(cnt, NZ)
    assert np.isfinite(xyz).all()
    np.save("cache/wood_x.npy", xyz)
    np.save("cache/wood_cut.npy", cut)


if __name__ == "__main__":
    solve()
