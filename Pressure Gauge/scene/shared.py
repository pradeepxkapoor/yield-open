"""Keyframe helpers and common hardware. Coordinate system in decimetres."""

for frame, label in CUES:
    s.timeline_markers.new(label, frame=frame)


def key(o, f, *fields):
    for field in fields:
        o.keyframe_insert(data_path=field, frame=float(f))


def ease(a, b, f):
    t = max(0.0, min(1.0, (f - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


def smoothpath(knots, f):
    data = np.asarray(knots, float)
    t = data[:, 0]
    a = data[:, 1:]
    i = max(0, min(len(t) - 2, np.searchsorted(t, f) - 1))
    j, k = max(0, i - 1), min(len(t) - 1, i + 2)
    dt = t[i + 1] - t[i]
    u = min(1, max(0, (f - t[i]) / dt))
    m = dt * (a[i + 1] - a[j]) / (t[i + 1] - t[j])
    b = dt * (a[k] - a[i]) / (t[k] - t[i])
    return (1 - u) ** 2 * ((1 + 2 * u) * a[i] + u * m) + u * u * (
        (3 - 2 * u) * a[i + 1] + (u - 1) * b
    )


def screw(n, loc, r, p=None, metal=None, axis=-Y, ang=None):
    v = V(axis).normalized()
    q = Z.rotation_difference(v) @ Quaternion(Z, U(0.17, pi) if ang is None else ang)
    center = V(loc)
    cyl(n + " seat", center, 0.99 * r, 0.2 * r, gun, 0.049 * r, p, v, 36)
    cyl(
        n,
        center + v * 0.19 * r,
        0.85 * r,
        0.47 * r,
        metal or brass,
        0.108 * r,
        p,
        v,
        40,
    )
    box(
        n + " driver slot",
        center + v * 0.429 * r,
        (r * 1.4, r * 0.14, r * 0.015),
        black,
        0.006 * r,
        p,
        q,
    )
    box(
        n + " slot edge",
        center + v * 0.44 * r + q @ Y * r * 0.077,
        (r * 1.34, r * 0.018, r * 0.01),
        nickel,
        0.0,
        p,
        q,
    )


def rounded_pipe(n, points, r, m, p=None):
    path = line(n, points, r, m, p, 5)
    path.data.bevel_resolution = 10
    return path


def union(n, c, v, r, p=None, m=None):
    v = V(v).normalized()
    root = obj(n, pt=V(c), rot=Z.rotation_difference(v), parent=p)
    for d, rr, len_, mt, segments in [
        (-1.0, 1.23, 0.23, brass, 66),
        (-0.67, 1.14, 0.49, pipeM, 64),
        (-0.41, 1.36, 0.11, gun, 64),
        (0.04, 1.68, 0.85, m or brass, 6),
        (0.51, 1.34, 0.128, oldgold, 64),
        (0.65, 1.21, 0.19, brass, 64),
        (0.86, 1.03, 0.38, gun, 64),
    ]:
        cyl("Coupling", Z * d * r, r * rr, r * len_, mt, r * 0.034, root, Z, segments)
    for j in range(4):
        tor(
            "Thread",
            Z * (0.786 + j * 0.073) * r,
            1.055 * r,
            0.017 * r,
            nickel,
            root,
            Z,
            48,
            6,
        )
    return root


def annular(n, center, ri, ro, start, end, y, m, parent, steps=96):
    verts = []
    for i in range(steps + 1):
        a = start + (end - start) * i / steps
        for r in (ri, ro):
            verts.append((center[0] + r * cos(a), y, center[1] + r * sin(a)))
    return make(
        n,
        verts,
        [(i, i + 1, i + 3, i + 2) for i in range(0, steps * 2, 2)],
        m,
        p=parent,
    )


def reveal(o, start, end=9999):
    size = o.scale.copy()
    for f, w in [(start - 0.1, 0.0), (start, 1.0), (end, 1.0), (end + 0.1, 0.0)]:
        if f > N + 1:
            continue
        o.scale = size * w
        key(o, f, "scale")


def background_motes(amount):
    ember = material("Dust in sidelight", "efb666", 0.151, 0.427, 2.6)
    d = sphere("Dust seed", (0, 0, -86), 1.0, ember, seg=6, lat=3)
    for j in range(amount):
        a = V((U(-5.0, 6.0), U(-2.4, 2.3), U(-3.0, 3.4)))
        mote = obj("Airborne lint", d.data, pt=a)
        k = U(0.0007, 0.0052)
        mote.scale = (k, k, 0.83 * k)
        key(mote, 1, "location")
        mote.location += V((U(-0.36, 0.79), U(-0.26, 0.26), U(0.17, 1.16)))
        key(mote, N, "location")
