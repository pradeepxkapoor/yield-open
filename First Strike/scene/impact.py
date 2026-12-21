stage("06   |   Ball, rope and clevis")
normal = V((0.899, 0.438, 0)).normalized()
tangent = V((-normal.y, normal.x, 0))
B0 = V((-5.20, -1.16, 4.15))
radius = 1.29
strike = B0 + normal * radius
pend = obj("Ball and sling")
sphere("Mirror steel • pendulum", O, radius, chrome, pend, 144, 92)
for z, r, h, m in [
    (1.258, 0.392, 0.121, gun),
    (1.323, 0.385, 0.058, nickel),
    (1.374, 0.329, 0.066, gun),
    (1.41, 0.287, 0.045, oldgold),
]:
    cyl("Forged crown", (0, 0, z), r, h, m, 0.009, pend)
for i in range(8):
    a = TAU * i / 8
    bolt((0.302 * cos(a), 0.302 * sin(a), 1.402), 0.039, pend, gun, Z, 1)
tor("Forged eye", (0, 0, 1.574), 0.244, 0.079, gun, pend, Y, 72, 16)
for y in [-0.112, 0.112]:
    line(
        "Clevis",
        [(0.02, y, 1.57), (0.025, y, 1.798), (0, y, 1.927), (0, 0.22 * y, 2.034)],
        0.061,
        wire,
        pend,
        3,
    )
cyl("Cross pin", (0, 0, 1.641), 0.075, 0.444, brass, 0.009, pend, Y)
bolt((0, -0.215, 1.641), 0.103, pend, gun)
cyl("Pressed ferrule", (0, 0, 2.055), 0.127, 0.234, gun, 0.012, pend)
for z in [1.976, 2.115]:
    cyl("Ferrule rib", (0, 0, z), 0.132, 0.028, oldgold, 0.004, pend)
cable("Pendulum cable", (0, 0, 2.154), 6.846, 0.094, pend)
stage("07   |   Fractured casting and brake roller")
br = obj("Brake shoe", pt=(-3.114, -0.28, 2.803))
mount = obj("Fracture • top", parent=br)
# Lower casting and matching crown, shared fracture contour
seam = [
    (-0.533, 0.925),
    (-0.46, 0.867),
    (-0.314, 1.014),
    (-0.247, 1.01),
    (-0.17, 1.119),
    (-0.085, 1.079),
    (0.023, 1.048),
    (0.115, 1.117),
    (0.19, 1.055),
    (0.299, 1.129),
    (0.418, 1.061),
    (0.503, 1.178),
]
low = flatpoly(
    "Lower housing",
    [(-0.622, 0), (0.607, 0), (0.607, 0.151), (0.488, 0.37)]
    + seam[::-1]
    + [(-0.455, 0.683), (-0.507, 0.291), (-0.622, 0.203)],
    1.31,
    green,
    0.012,
    br,
)
high = flatpoly(
    "Sheared iron",
    seam
    + [(0.55, 1.68), (0.37, 1.882), (0.249, 1.941), (-0.367, 1.941), (-0.575, 1.734)],
    1.31,
    green,
    0.013,
    mount,
)
for ob in [low, high]:
    ob.data.materials.append(cut)
    for face in ob.data.polygons:
        if abs(face.normal.y) < 0.2 and 0.814 < face.center.z + ob.location.z < 1.19:
            face.material_index = 1
for x in [-0.422, 0.41]:
    for z, L, pa in ((0.511, 0.57, br), (1.48, 0.483, mount)):
        box("Casting rib", (x, -0.67, z), (0.079, 0.055, L), greenedge, 0.016, pa)
        box("Brass trim", (x, -0.703, z), (0.018, 0.016, L * 0.984), gold, 0.003, pa)
for z, width, m in [(0.046, 1.42, iron), (0.117, 1.365, green), (0.184, 1.29, oldgold)]:
    box("Foot", (0, 0, z), (width, 1.59, 0.108), m, 0.014, br)
for z, w, d, r, m in [
    (1.87, 1.207, 1.47, 0.139, gun),
    (1.938, 1.144, 1.41, 0.046, brass),
    (1.987, 0.961, 1.178, 0.092, green),
]:
    box("Bearing cap", (0, 0, z), (w, d, r), m, 0.016, mount)
for x in [-0.43, 0.43]:
    for y in (-0.45, 0.45):
        bolt((x, y, 2.031), 0.085, mount, nickel, Z, 2)
roller = obj("Brake roller", pt=(0, 0, 1.46), parent=mount)
for y, r, L, m in [
    (0.427, 0.562, 0.60, gun),
    (0.437, 0.606, 0.503, steel),
    (0.111, 0.526, 0.09, brass),
    (-0.722, 0.321, 0.163, oldgold),
    (-0.823, 0.268, 0.105, gun),
    (-0.909, 0.181, 0.091, steel),
    (-0.981, 0.132, 0.07, brass),
]:
    cyl("Brake disc", (0, y, 0), r, L, m, 0.012, roller, Y, 72)
tor("Annulus", (0, -0.887, 0), 0.224, 0.009, brass, roller)
for a in np.arange(0, TAU, TAU / 8):
    bolt(radial(0.266, -0.808, a), 0.031, roller, gun)
for z in [1.18, 1.65]:
    pipe("Stop collar", (-0.82, 0.717, z), (0.23, 0.717, z), 0.087, gun, mount)
# Glazing, retained in brass and rubber channels
stage("08   |   Plate glass")
guard = obj("Framed shield", pt=strike, rot=(0, 0, atan2(normal.y, normal.x)))
u0, u1, v0, v1 = -1.48, 1.60, -1.51, 1.395
headpieces = []
nearposts = []
for z in (v0 - 0.046, v1 + 0.046):
    first = len(col.objects)
    box("Brass channel", (0, 0.06, z), (0.126, 3.28, 0.10), brass, 0.011, guard)
    box(
        "Rubber glazing seal",
        (-0.021, 0.06, z + (0.053 if z < 0 else -0.053)),
        (0.068, 3.09, 0.027),
        black,
        0.004,
        guard,
    )
    for y in np.linspace(-1.46, 1.58, 12):
        bolt((-0.065, y, z), 0.028, guard, nickel, -X)
    if z > 0:
        headpieces = list(col.objects)[first:]
for y in (u0 - 0.047, u1 + 0.047):
    first = len(col.objects)
    box("Mullion", (0, y, -0.041), (0.141, 0.092, 3.219), oldgold, 0.017, guard)
    for z in np.linspace(-1.43, 1.34, 10):
        bolt((-0.072, y, z), 0.025, guard, nickel, -X)
    box(
        "Rivet strip",
        (-0.073, y + 0.018, -0.04),
        (0.013, 0.01, 3.066),
        gold,
        0.002,
        guard,
    )
    if y < 0:
        nearposts = list(col.objects)[first:]
    box("Post", (0, y, -2.169), (0.158, 0.173, 1.44), green, 0.012, guard)
    box("Foot", (0, y, -2.818), (0.542, 0.443, 0.162), gun, 0.019, guard)
    for j in [-1, 1]:
        bolt((j * 0.205, y, -2.736), 0.05, guard, brass, Z)


def hinge(group, pivot, name):
    h = obj(name, pt=pivot, parent=guard)
    for ob in group:
        ob.parent = h
        ob.location -= pivot
    return h


lintel = hinge(headpieces, V((0, u1, v1)), "Torn screen header")
mullion = hinge(nearposts, V((0, u0, v0)), "Splayed post")
pane = box(
    "Undamaged pane",
    (0, (u1 + u0) / 2, (v1 + v0) / 2),
    (0.026, u1 - u0, v1 - v0),
    glass,
    0.003,
    guard,
)


def timepath(t, keys):
    # Shape-preserving nonuniform Hermite curves, used for both camera and the high-speed ramp
    times = keys[:, 0]
    vals = keys[:, 1:]
    i = max(0, min(len(keys) - 2, np.searchsorted(times, t) - 1))
    dt = times[i + 1] - times[i]
    f = (t - times[i]) / dt
    D = np.diff(vals, axis=0) / np.diff(times)[:, None]

    def der(j):
        if j == 0:
            return D[0]
        if j == len(vals) - 1:
            return D[-1]
        a, b = D[j - 1], D[j]
        return np.where(a * b > 0, 2 * a * b / (a + b + 1e-15), 0.0)

    return (
        vals[i] * (1 - f) ** 2 * (1 + 2 * f)
        + vals[i + 1] * f * f * (3 - 2 * f)
        + dt * (der(i) * f * (1 - f) ** 2 - der(i + 1) * f * f * (1 - f))
    )


clock = np.array(
    [
        (0, -0.718),
        (0.42, -0.373),
        (0.96, -0.120),
        (1.37, -0.041),
        (1.79, -0.005),
        (2.0, 0.0),
        (2.50, 0.003),
        (2.85, 0.016),
        (3.64, 0.055),
        (4.14, 0.092),
        (4.97, 0.166),
        (5.66, 0.267),
        (6.45, 0.462),
        (7.34, 0.709),
        (8.1, 0.828),
        (9.5, 1.18),
    ]
)


def real(s):
    return float(timepath(s, clock)[0])


frames = np.arange(-1, N + 3)
stamps = np.array([real((f - 1) / FPS) for f in frames])


def at(t):
    return float(np.interp(t, stamps, frames))


def key(o, f, *props):
    for prop in props:
        o.keyframe_insert(prop, frame=float(f))


def switch(o, f, visible=True):
    a = o.scale.copy()
    o.scale = a * (0.00001 if visible else 1)
    key(o, f - 0.5, "scale")
    o.scale = a * (1 if visible else 0.00001)
    key(o, f - 0.46, "scale")


def ptguard(u, v, x=0):
    return strike + normal * x + tangent * u + Z * v


split = at(0.012)
switch(pane, split, False)
debris = []
cracks = []


def schedule(
    ob, t, vel, spin, grav=9.81, floor=-3.52, drag=0.23, life=100.0, mode="burst"
):
    ob.rotation_mode = "QUATERNION"
    debris.append((ob, t, V(vel), V(spin), grav, floor, drag, life, mode))


def shard(P, k):
    l = len(P)
    vs = [ptguard(u, v, x) for x in (-0.013, 0.013) for u, v in P]
    faces = [tuple(reversed(range(l))), tuple(range(l, 2 * l))] + [
        (i, (i + 1) % l, (i + 1) % l + l, i + l) for i in range(l)
    ]
    ob = centered("Pane • %03d" % k, vs, faces, glass, 0.00074)
    uv = np.mean(P, axis=0)
    u, v = uv
    r = math.hypot(u, v)
    switch(ob, split, True)
    # Chips held by the channel stay attached on the outside.
    outside = min(u - u0, u1 - u, v - v0, v1 - v)
    if outside < 0.12 and (r > 1.63 or R() < 0.45):
        return
    speed = (1.22 + 4.14 * exp(-r * r * 1.34)) * U(0.72, 1.4)
    speedx = U(0.74, 1.93) * speed
    radial = (tangent * u + Z * v).normalized()
    vel = (
        normal * speedx
        + radial * speed * U(0.69, 1.51)
        + Z * U(0.29, 2.0)
        - Y * U(1.16, 4.3)
    )
    if r > 0.99 and R() < 0.43:
        vel -= normal * speedx * U(1.1, 1.96)
    if r < 0.94:
        vel += normal * (11.8 - r * 5 - vel.dot(normal)) + radial * 2.8
    t = 0.012 + r * 0.0068 + U(0, 0.0061)
    spin = V((U(-1, 1), U(-1, 1), U(-1, 1))).normalized() * U(3, 20) / (r + 0.485)
    floor = 1.26 if vel.x < 1.5 or vel.y < -3.8 else -3.38
    schedule(ob, t, vel, spin, 9.81, floor, U(0.36, 1.26), mode="glass")


def seamline(points, start, end, width):
    n = line(
        "Running fissure", points, width, random.choice([nickel, glint, steel]), None, 0
    )
    n.data.bevel_factor_end = 0.0
    n.data.keyframe_insert("bevel_factor_end", frame=at(start))
    n.data.bevel_factor_end = 1.0
    n.data.keyframe_insert("bevel_factor_end", frame=at(end))
    switch(n, split, False)
    cracks.append(n)


if not lite:
    ng = max(12, min(72, int(cfg["glass_rays"])))
    edge = [atan2(z, y) % TAU for y in [u0, u1] for z in [v0, v1]]
    A = sorted(
        edge
        + [
            a
            for a in [(i + U(-0.29, 0.29)) * TAU / ng for i in range(ng)]
            if min(abs(a - j) for j in edge) > 0.072
        ]
    )

    def uvmax(a):
        return min(
            (u1 if cos(a) > 0 else u0) / (cos(a) + 1e-10),
            (v1 if sin(a) > 0 else v0) / (sin(a) + 1e-10),
        )

    P = []
    idx = 0
    for a in A:
        arr = [(0.0, 0.0)]
        maxr = uvmax(a)
        for j, r in enumerate(
            [
                0.052,
                0.093,
                0.15,
                0.229,
                0.322,
                0.45,
                0.596,
                0.78,
                0.96,
                1.145,
                1.32,
                1.48,
            ]
        ):
            dr = min(0.058, 0.265 * r)
            rr = r + U(-dr, dr)
            b = a + U(-0.029, 0.029)
            if rr > maxr - 0.057:
                continue
            if rr < uvmax(b) - 0.052:
                arr.append((rr * cos(b), rr * sin(b)))
        arr.append((maxr * cos(a), maxr * sin(a)))
        P.append(arr)
    for i, pp in enumerate(P):
        qq = P[(i + 1) % len(P)]
        seamline(
            [ptguard(u, v, -0.013) for u, v in pp],
            U(0.0, 0.0014),
            U(0.004, 0.0101),
            U(0.0012, 0.0041),
        )
        for k in range(1, max(len(pp), len(qq))):
            a = pp[min(k - 1, len(pp) - 1)]
            b = pp[min(k, len(pp) - 1)]
            c = qq[min(k, len(qq) - 1)]
            d = qq[min(k - 1, len(qq) - 1)]
            faces = list(dict.fromkeys([a, b, c, d]))
            if k % 2 == 0 or R() < 0.38:
                seamline(
                    [ptguard(*b, -0.013), ptguard(*c, -0.013)],
                    0.0014 + 0.00044 * k,
                    0.004 + 0.00055 * k,
                    0.00184,
                )
            if len(faces) == 4 and R() < 0.59:
                if R() < 0.5:
                    faces = faces[1:] + faces[:1]
                shard(faces[:3], idx)
                idx += 1
                faces = [faces[0], faces[2], faces[3]]
            shard(faces, idx)
            idx += 1
else:
    pane.animation_data_clear()
    pane.scale = V((1, 1, 1))
