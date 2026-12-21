"""CUDA thin-shell projection. Membrane strain, plastic bending hinges, finite self-contact."""

from steel import can, stroke, HEIGHT, BASE, NT, NZ, RATE, RADIUS
import numpy as np
import time
import warp as wp


@wp.kernel
def advect(
    p: wp.array(dtype=wp.vec3),
    last: wp.array(dtype=wp.vec3),
    ref: wp.array(dtype=wp.vec3),
    h: float,
    nt: int,
    nz: int,
    dt: float,
):
    i = wp.tid()
    k = i // nt
    x = p[i]
    v = x - last[i]
    last[i] = x
    if k == 0:
        p[i] = ref[i]
    else:
        speed = wp.length(v)
        dv = wp.min(0.997, 8.8 * dt / wp.max(speed, 0.0000001))
        if k == nz - 1:
            p[i] = wp.vec3(
                ref[i][0], ref[i][1], wp.min(x[2] + dv * v[2] - 9.81 * dt * dt, h)
            )
        else:
            p[i] = x + dv * v + wp.vec3(0.0, 0.0, -9.81 * dt * dt)


@wp.func
def along(x: wp.vec3, y: wp.vec3, rest: float):
    d = y - x
    return d * (1.0 - rest / wp.max(0.000001, wp.length(d)))


@wp.kernel
def membrane(
    x: wp.array(dtype=wp.vec3),
    y: wp.array(dtype=wp.vec3),
    rest: wp.array2d(dtype=float),
    ref: wp.array(dtype=wp.vec3),
    h: float,
    g: float,
    nt: int,
    nz: int,
):
    i = wp.tid()
    j = i % nt
    k = i // nt
    p = x[i]
    if k == 0:
        y[i] = ref[i]
        return
    l = i - 1
    r = i + 1
    if j == 0:
        l = i + nt - 1
    if j == nt - 1:
        r = i - nt + 1
    f = along(p, x[l], rest[i, 0]) + along(p, x[r], rest[i, 1])
    f += along(p, x[i - nt], rest[i, 2])
    shear = along(p, x[l - nt], rest[i, 4]) + along(p, x[r - nt], rest[i, 5])
    if k < nz - 1:
        f += along(p, x[i + nt], rest[i, 3])
        shear += along(p, x[l + nt], rest[i, 6]) + along(p, x[r + nt], rest[i, 7])
    q = p + 0.261 * f + 0.139 * shear
    if k == nz - 1:
        rc = ref[i]
        q = wp.vec3(rc[0], rc[1], wp.min(q[2], h))
    else:
        q[2] = wp.clamp(q[2], g + 0.004, h - 0.005)
    y[i] = q


@wp.kernel
def hinges(
    x: wp.array(dtype=wp.vec3),
    pref: wp.array(dtype=wp.vec2),
    bend: wp.array(dtype=wp.vec2),
    residual: wp.array(dtype=wp.vec2),
    normal: wp.array(dtype=wp.vec3),
    strain: wp.array(dtype=float),
    rest: wp.array2d(dtype=float),
    nt: int,
    nz: int,
    relax: float,
    limit: float,
):
    i = wp.tid()
    j = i % nt
    k = i // nt
    if k == 0 or k == nz - 1:
        residual[i] = wp.vec2(0.0)
        normal[i] = wp.vec3(0.0)
        return
    l = i - 1
    r = i + 1
    if j == 0:
        l = i + nt - 1
    if j == nt - 1:
        r = i - nt + 1
    p = x[i]
    dx = x[r] - x[l]
    dz = x[i + nt] - x[i - nt]
    n = wp.normalize(wp.cross(dx, dz))
    a = rest[i, 0]
    b = rest[i, 2]
    # Signed, dimensionless changes of curvature in the material frame.
    c = wp.vec2(
        wp.dot(x[r] + x[l] - 2.0 * p, n) / a,
        wp.dot(x[i + nt] + x[i - nt] - 2.0 * p, n) / b,
    )
    elastic = c - bend[i]
    dev = wp.length(elastic)
    if dev > limit and relax > 0.0:
        bend[i] = bend[i] + elastic * (1.0 - limit / dev) * relax
        strain[i] = wp.max(strain[i], wp.length(bend[i] - pref[i]))
    residual[i] = wp.vec2(elastic[0] * a, elastic[1] * b)
    normal[i] = n


@wp.kernel
def curveproj(
    p: wp.array(dtype=wp.vec3),
    res: wp.array(dtype=wp.vec2),
    n: wp.array(dtype=wp.vec3),
    nt: int,
    nz: int,
    weight: float,
):
    i = wp.tid()
    j = i % nt
    k = i // nt
    if k == 0 or k == nz - 1:
        return
    l = i - 1
    r = i + 1
    if j == 0:
        l = i + nt - 1
    if j == nt - 1:
        r = i - nt + 1
    dp = (res[i][0] + res[i][1]) * 2.0 * n[i]
    dp -= (
        res[l][0] * n[l]
        + res[r][0] * n[r]
        + res[i + nt][1] * n[i + nt]
        + res[i - nt][1] * n[i - nt]
    )
    p[i] += dp * weight


@wp.kernel
def contact(
    grid: wp.uint64,
    x: wp.array(dtype=wp.vec3),
    dst: wp.array(dtype=wp.vec3),
    nt: int,
    nz: int,
    th: float,
):
    i = wp.tid()
    p = x[i]
    j = i % nt
    k = i // nt
    dp = wp.vec3(0.0)
    for a in wp.hash_grid_query(grid, p, th):
        rel = wp.abs(a % nt - j)
        if wp.abs(a // nt - k) <= 2 and (rel < 3 or rel >= nt - 2):
            continue
        d = p - x[a]
        dd = wp.length(d)
        if dd < th and dd > 0.000001:
            dp += d * ((th / dd - 1.0) * 0.325)
    dst[i] = wp.where(k > 0 and k < nz - 1, p + dp, p)


@wp.kernel
def save(
    x: wp.array(dtype=wp.vec3),
    strain: wp.array(dtype=float),
    cache: wp.array(dtype=wp.vec4),
    k: int,
    n: int,
):
    i = wp.tid()
    z = x[i]
    cache[k * n + i] = wp.vec4(z[0], z[1], z[2], strain[i])


@wp.kernel
def flow(
    pos: wp.array(dtype=wp.vec3),
    rest: wp.array2d(dtype=float),
    original: wp.array2d(dtype=float),
    nt: int,
    nz: int,
):
    i = wp.tid()
    j = i % nt
    k = i // nt
    # Permanent membrane strain develops around plastic folds. The reference metric evolves only after yielding.
    for a in range(8):
        dx = int(0)
        dy = int(0)
        if a == 0 or a == 4 or a == 6:
            dx = -1
        if a == 1 or a == 5 or a == 7:
            dx = 1
        if a == 2 or a == 4 or a == 5:
            dy = -1
        if a == 3 or a == 6 or a == 7:
            dy = 1
        if k + dy < nz and k + dy >= 0:
            other = (k + dy) * nt + ((j + dx + nt) % nt)
            l = wp.length(pos[i] - pos[other])
            dl = l - rest[i, a]
            t = original[i, a] * 0.008
            if wp.abs(dl) > t:
                goal = rest[i, a] + 0.017 * (dl - wp.clamp(dl, -t, t))
                rest[i, a] = wp.clamp(
                    goal, 0.914 * original[i, a], 1.076 * original[i, a]
                )


def solve():
    wp.init()
    gpu = wp.get_device("cuda:0")
    xyz = can()
    X = [
        np.roll(xyz, (dy, dx), (0, 1))
        for dy, dx in [
            (0, 1),
            (0, -1),
            (1, 0),
            (-1, 0),
            (1, 1),
            (1, -1),
            (-1, 1),
            (-1, -1),
        ]
    ]
    e = np.stack([np.linalg.norm(q - xyz, axis=-1) for q in X], axis=2)
    normal = np.cross(X[1] - X[0], X[3] - X[2])
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    initial = np.stack(
        [((X[i] + X[i + 1] - 2 * xyz) * normal).sum(2) / e[:, :, i] for i in [0, 2]],
        axis=2,
    )
    rest = wp.array(e.reshape(-1, 8), dtype=wp.float32, device=gpu)
    measure = wp.clone(rest)
    n = NT * NZ
    pos = wp.array(xyz.reshape(-1, 3), dtype=wp.vec3, device=gpu)
    ref = wp.clone(pos)
    prev = wp.clone(pos)
    tmp = wp.clone(pos)
    norm = wp.clone(pos)
    c0 = wp.array(initial.reshape(-1, 2), dtype=wp.vec2, device=gpu)
    plastic = wp.clone(c0)
    res = wp.clone(c0)
    strain = wp.zeros(n, dtype=wp.float32, device=gpu)
    grid = wp.HashGrid(74, 74, 96, device=gpu)
    nk = 270
    sub = 8
    dt = 1.0 / (RATE * sub)
    out = wp.empty(n * nk, dtype=wp.vec4, device=gpu)

    def launch(k, args):
        wp.launch(k, n, args, device=gpu)

    def advance(t):
        top = BASE + HEIGHT - float(stroke(t))
        launch(advect, [pos, prev, ref, top, NT, NZ, dt])
        for i in range(8):
            launch(membrane, [pos, tmp, rest, ref, top, BASE, NT, NZ])
            launch(membrane, [tmp, pos, rest, ref, top, BASE, NT, NZ])
            launch(
                hinges,
                [
                    pos,
                    c0,
                    plastic,
                    res,
                    norm,
                    strain,
                    rest,
                    NT,
                    NZ,
                    0.083 if i == 0 else 0.0,
                    0.062,
                ],
            )
            launch(curveproj, [pos, res, norm, NT, NZ, 0.038])
            if i == 1 or i == 5:
                grid.build(pos, 0.026)
                launch(contact, [grid.id, pos, tmp, NT, NZ, 0.018])
                launch(membrane, [tmp, pos, rest, ref, top, BASE, NT, NZ])
        launch(flow, [pos, rest, measure, NT, NZ])

    start = time.monotonic()
    for k in range(nk):
        if k > 0:
            for j in range(sub):
                advance(((k - 1) * sub + j + 1) * dt)
        launch(save, [pos, strain, out, k, n])
        if k % 45 == 0 or k == nk - 1:
            a = pos.numpy().reshape(NZ, NT, 3)
            print(
                k,
                "loaded height",
                np.round(a[-1, :, 2].mean() - BASE, 4),
                "bounds",
                np.round(np.max(abs(a[:, :, :2]), (0, 1)), 4),
                "plastic",
                np.round(np.percentile(strain.numpy(), [10, 50, 90, 100]), 4),
                "lengths",
                np.round(
                    np.percentile(
                        np.linalg.norm(np.diff(a, axis=0), axis=2) / e[1:, :, 2],
                        [1, 10, 50, 90, 99],
                    ),
                    3,
                ),
                "elapsed",
                round(time.monotonic() - start, 2),
                flush=True,
            )
    result = out.numpy().reshape(nk, NZ, NT, 4)
    if not np.all(np.isfinite(result)):
        raise ValueError("invalid shell")
    np.save("cache/steel_x.npy", result)


if __name__ == "__main__":
    solve()
