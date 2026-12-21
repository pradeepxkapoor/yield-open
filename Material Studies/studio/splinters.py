"""Small fibre peel-out. Slender longitudinal trusses attached across the primary fracture."""

import warp as wp
import numpy as np
from wood import *


@wp.kernel
def peeling(
    x: wp.array(dtype=wp.vec3),
    last: wp.array(dtype=wp.vec3),
    top: wp.array(dtype=wp.vec3),
    foot: wp.array(dtype=wp.vec3),
    tan: wp.array(dtype=wp.vec3),
    section: wp.array(dtype=wp.vec4),
    broke: wp.array(dtype=wp.float32),
    steps: int,
    f: int,
    u: float,
    t: float,
    dt: float,
    tip: float,
):
    row = wp.tid()
    a = row * steps
    b = a + steps - 1
    count = int(top.shape[0] // 223)
    k = row + count * f
    base = wp.lerp(foot[k], foot[k + count], u)
    target = wp.lerp(top[k], top[k + count], u)
    tangent = wp.normalize(wp.lerp(tan[k], tan[k + count], u))
    props = section[row]
    len0 = props[0]
    size = len0 / float(steps - 1)
    strain = wp.length(target - base) / len0
    if strain > props[1] and broke[row] < 0.0:
        broke[row] = t
    pin = broke[row] < 0.0
    for j in range(1, steps):
        i = a + j
        v = x[i] - last[i]
        last[i] = x[i]
        s = wp.min(0.965, dt * 5.6 / wp.max(wp.length(v), 0.000001))
        x[i] = x[i] + s * v + wp.vec3(0.0, 0.0, -13.6 * dt * dt)
    x[a] = base
    if pin:
        x[b] = target
    for it in range(6):
        for j in range(1, steps):
            i = a + j
            d = x[i] - x[i - 1]
            dd = d * (1.0 - size / wp.max(wp.length(d), 0.00001))
            if j == 1:
                x[i] -= dd
                x[i] = wp.lerp(x[i], base + tangent * size, 0.43)
            elif j == steps - 1 and pin:
                x[i - 1] += dd
            else:
                x[i] -= dd * 0.5
                x[i - 1] += dd * 0.5
        for j in range(1, steps - 1):
            i = a + j
            lap = x[i - 1] + x[i + 1] - 2.0 * x[i]
            x[i] += lap * (0.17 * props[2])
        if not pin:
            x[b] += (2.0 * x[b - 1] - x[b - 2] - x[b]) * (0.153 * props[2])
        for j in range(1, steps):
            i = a + j
            p = x[i]
            dep = p[2] - tip - p[1] * 0.031
            side = wp.where(p[0] - 0.018 * p[1] + 0.003 < 0.0, -1.0, 1.0)
            if dep > 0.0 and wp.abs(p[1]) < 0.228:
                pen = (
                    wp.min(0.181, dep * 0.534)
                    + 0.001
                    - wp.abs(p[0] - 0.018 * p[1] + 0.003)
                )
                if pen > 0.0:
                    x[i] += wp.vec3(0.72 * side, 0.0, -0.32) * pen
            if i == b and pin:
                x[b] = target


@wp.kernel
def record(x: wp.array(dtype=wp.vec3), out: wp.array(dtype=wp.vec3), n: int, k: int):
    tid = wp.tid()
    out[k * n + tid] = x[tid]


def solve():
    wp.init()
    gpu = wp.get_device("cuda:0")
    pos = np.load("cache/wood_x.npy")
    xy, org, poly, rad, ed = arrays()
    kcnt = len(pos)
    rg = np.random.default_rng(2774)
    near = xy[ed]
    # A pair must be separated by an open crack at some point in its evolution.
    broken = np.load("cache/wood_cut.npy")
    enabled = np.where(
        ((near[:, 0, 0] - ECC) * (near[:, 1, 0] - ECC) < 0.0)
        & (np.sum(broken > 0, 1) > 4)
    )[0]
    print("Crossing bonds", len(enabled), flush=True)
    n = 1240
    N = 10
    weight = 1.0 + 4.0 * (near[enabled, :, 1].mean(1) < -0.107)
    chosen = rg.choice(enabled, n, p=weight / weight.sum())
    ij = ed[chosen].copy()
    inds = rg.random(n) > 0.5
    ij[inds] = ij[inds, ::-1]
    a, b = ij.T
    dz = rg.integers(3, 17, n)
    z0 = rg.integers(9, NZ - dz, n)
    z1 = z0 + dz
    up = rg.random(n) < 0.77
    bottom = np.where(up, z0, z1)
    end = np.where(up, z1, z0)
    foot = pos[:, a, bottom]
    tip = pos[:, b, end]
    tangent = pos[:, a, bottom + np.where(up, 1, -1)] - foot
    foot += rg.normal(0, [0.0037, 0.0041, 0.005], (n, 3))
    tip += rg.normal(0, [0.0028, 0.0027, 0.005], (n, 3))
    tangent = unit(tangent) + rg.normal(0, [0.047, 0.061, 0.018], (n, 3))
    rest = np.linalg.norm(tip[0] - foot[0], axis=1)
    shape = np.column_stack(
        [rest, rg.uniform(1.011, 1.142, n), rg.uniform(0.42, 1.27, n), np.zeros(n)]
    )
    start = (
        foot[0, :, None]
        + np.linspace(0, 1, N)[None, :, None] * (tip[0] - foot[0])[:, None]
    )

    def arr(v):
        return wp.array(
            np.ascontiguousarray(v, dtype=np.float32).reshape(-1, 3),
            dtype=wp.vec3,
            device=gpu,
        )

    x = arr(start)
    last = wp.clone(x)
    pp = arr(foot)
    tt = arr(tip)
    ta = arr(tangent)
    props = wp.array(shape.astype(F), dtype=wp.vec4, device=gpu)
    broke = wp.full(n, value=-1.0, dtype=wp.float32, device=gpu)
    cache = wp.empty(kcnt * n * N, dtype=wp.vec3, device=gpu)
    wp.launch(record, n * N, [x, cache, n * N, 0], device=gpu)
    sub = 5
    dt = 1.0 / (F0 * sub)
    for f in range(1, kcnt):
        for k in range(sub):
            u = (k + 1) / sub
            t = (f - 1 + u) / F0
            wp.launch(
                peeling,
                n,
                [x, last, tt, pp, ta, props, broke, N, f - 1, u, t, dt, splitter(t)],
                device=gpu,
            )
        wp.launch(record, n * N, [x, cache, n * N, f], device=gpu)
    out = cache.numpy().reshape(kcnt, n, N, 3)
    length = np.linalg.norm(np.diff(out, axis=2), axis=3).sum(axis=2)
    print(
        "Fibre strain limits",
        np.percentile(length / rest, [0, 1, 50, 99, 100]),
        "detached tips",
        np.sum(broke.numpy() >= 0),
        flush=True,
    )
    np.save("cache/wood_bridges.npy", out)


if __name__ == "__main__":
    solve()
