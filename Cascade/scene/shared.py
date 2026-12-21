"""Keyframe helpers and common hardware. Coordinate system in metres."""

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


def cable(n, pt, length, r, p, detail=True):
    ob = obj(n, pt=pt, parent=p)
    cyl(n + " core", Z * length / 2, r * 0.68, length, gun, p=ob, seg=20)
    turns = length / (r * 15)
    for i in range(6):
        phase = i * TAU / 6
        steps = int(turns * 25) + 1
        path = []
        for k in range(steps + 1):
            f = k / steps
            a = phase + TAU * turns * f
            path.append(V((0.68 * r * cos(a), 0.68 * r * sin(a), length * f)))
        line("Right lay", path, r * 0.33, wire, ob, 1)
        if detail:
            for j in [-1, 1]:
                line(
                    "Drawn steel",
                    [
                        (a.x * 1.48 - j * 0.16 * a.y, a.y * 1.48 + j * 0.16 * a.x, a.z)
                        for a in path
                    ],
                    r * 0.039,
                    nickel,
                    ob,
                    0,
                )
    return ob
