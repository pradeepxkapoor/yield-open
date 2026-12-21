"""A cast wheel, columns, glazing and overhead lines from the opening."""

stage("01   |   Pump room")


def handrail(p, a, b, h=1.02, step=1.5):
    a = V(a)
    b = V(b)
    l = (a - b).length
    for shift, r in ((0.51, 0.019), (h, 0.032)):
        pipe("Hand rail", a + Z * shift, b + Z * shift, r, rail, p, 12)
    n = math.ceil(l / step)
    for i in range(n + 1):
        c = a.lerp(b, i / n)
        pipe("Stanchion", c, c + Z * (h + 0.02), 0.028, rail, p, 12)
        cyl("Pocket", c + Z * 0.07, 0.061, 0.14, iron, 0, p, Z, 10)


def heavy(n, a, b, w, d, p=None):
    a = V(a)
    b = V(b)
    z = (b - a).normalized()
    t = z.to_track_quat("Z", "Y")
    box(n, (a + b) * 0.5, (w, 0.17 * d, (a - b).length), rust, 0, p, t)
    for j in [-1, 1]:
        box(
            "Flange",
            (a + b) * 0.5 + t @ X * (0.47 * w * j),
            (0.075 * w, d, (a - b).length),
            gun,
            0,
            p,
            t,
        )


def wall(pos, yaw, count):
    o = obj("Window gallery", pt=pos, rot=(0, 0, yaw))
    W = count * 5.2
    box("Footing", (0, 0.26, -1.29), (W, 0.56, 6.2), brick, 0, o)
    box("Lintels", (0, 0.26, 13.72), (W, 0.56, 3.2), brick, 0, o)
    for i in range(count):
        x = (i - (count - 1) / 2) * 5.2
        box("Bay pier", (x - 2.6, 0.26, 7), (1.52, 0.56, 10.5), brick, 0.02, o)
        box(
            "Splayed buttress",
            (x - 2.6, -0.09, 5.45),
            (0.83, 0.45, 17.4),
            brick,
            0.014,
            o,
        )
        for z in (1.61, 2.04, 10.22, 10.49, 12.52, 14.1):
            box("Springer", (x - 2.6, -0.17, z), (0.99, 0.58, 0.16), stone, 0.012, o)
        # Pitched radial glazing and masonry haunches
        for sd in (-1, 1):
            pp = [(0, 12.4), (sd * 1.85, 12.4)] + [
                (sd * 1.85 * cos(q * pi / 32), 10.30 + 1.85 * sin(q * pi / 32))
                for q in range(17)
            ]
            h = flatpoly("Arch haunch", pp, 0.55, brick, 0, o)
            h.location += V((x, 0.265, 0))
        for k in range(19):
            a = k * pi / 19 + 0.003
            b = (k + 1) * pi / 19 - 0.003
            h = flatpoly(
                "Arch brick",
                [
                    (rr * cos(aa), 10.30 + rr * sin(aa))
                    for aa, rr in [(a, 1.84), (a, 2.14), (b, 2.14), (b, 1.84)]
                ],
                0.16,
                stone if k == 9 else tile,
                0,
                o,
            )
            h.location += V((x, -0.07, 0))
        if (
            (abs(yaw) < 0.1 and i in (1, 5))
            or (yaw < 0 and i in (0, 3))
            or (yaw > 2 and i == 2)
        ):
            box("Sealed bay", (x, 0.312, 6.89), (3.83, 0.11, 10.7), brick, 0, o)
        for k in range(6):
            box(
                "Wired glass",
                (x, 0.426, 2.66 + k * 1.408),
                (3.82, 0.03, 1.46),
                random.choice(windows),
                0,
                o,
            )
        box("Skylight", (x, 0.445, 11.24), (3.82, 0.03, 1.99), windows[4], 0, o)
        for j in range(9):
            xx = j * 0.46 - 1.84
            box(
                "Iron mullion",
                (x + xx, 0.15, 6.085),
                (0.04 if j % 4 else 0.102, 0.15, 8.45),
                iron,
                0,
                o,
            )
        for k in range(13):
            box(
                "Glazing bar",
                (x, 0.138, 1.9 + 0.7 * k),
                (3.75, 0.093, 0.029 if k % 4 else 0.088),
                iron,
                0,
                o,
            )
        for j in range(1, 8):
            a = pi * j / 8
            pipe(
                "Fanlight",
                (x, 0.145, 10.3),
                (x + 1.83 * cos(a), 0.145, 10.3 + 1.83 * sin(a)),
                0.024,
                gun,
                o,
                8,
            )
        for r in (0.75, 1.8):
            line(
                "Fanlight arch",
                [
                    (x + r * cos(j * pi / 30), 0.14, 10.3 + r * sin(j * pi / 30))
                    for j in range(31)
                ],
                0.038,
                iron,
                o,
                1,
            )
        box("Sill", (x, -0.08, 1.86), (4.13, 0.83, 0.19), stone, 0.01, o)
    for z in (0.88, 8.18):
        box("Gallery", (0, -0.82, z - 0.14), (W, 1.58, 0.26), iron, 0, o)
        handrail(o, (-W / 2, -1.57, z), (W / 2, -1.57, z), 0.93, 2)
        for i in range(count):
            x = (i - count / 2) * 5.2
            beam("Diagonal", (x, -0.33, z - 1.8), (x, -1.57, z), 0.14, 0.18, rust, 0, o)
            cyl("Foundry shade", (x + 0.75, -1.16, z - 0.35), 0.225, 0.18, gun, 0, o)
            cyl("Frosted lamp", (x + 0.75, -1.16, z - 0.485), 0.151, 0.10, lamp, 0, o)
    for z in (12.9, 13.27, 13.78):
        pipe(
            "Steam main",
            (-W / 2, -0.55, z),
            (W / 2, -0.55, z),
            0.135,
            pipeM if z == 13.27 else rust,
            o,
        )

    return o


hall = wall((1.56, 8.24, -8.043), 0.031, 7)
hall.scale = (0.82, 0.82, 0.82)
box("Clerestory", (0, 0.34, 18.42), (37, 0.48, 8.7), brick, 0, hall)
for j in range(-3, 4):
    x = j * 5.2 + 2.24
    box("Post", (x, -0.77, 7), (0.42, 0.62, 16), green, 0.048, hall)
    cyl("Bright riser", (x - 0.38, -1.43, 7), 0.187, 16, steel, 0, hall, Z, 40)
    for z in (4.72, 7.53, 9.38, 11.4, 13.3):
        cyl("Union", (x - 0.38, -1.43, z), 0.25, 0.24, brass, 0.014, hall, Z, 36)
        cyl("Pipe band", (x - 0.38, -1.43, z - 0.15), 0.197, 0.053, gun, 0, hall, Z, 36)
    cyl("Service pipe", (x + 0.5, -0.96, 7), 0.075, 16, pipeM, 0, hall, Z, 24)
# Only reflections can see this window bank. It casts the recognisable grid in the crystal.
mirror = wall((-1.0, -11.87, -7.263), pi, 6)
for o in mirror.children_recursive:
    o.visible_camera = False
    o.visible_shadow = False
    o.visible_diffuse = False
    o.visible_transmission = False
stage("02   |   Pump drive")
WR = 4.25
wheel = obj("Pump wheel", pt=(0.35, 2.42, 0.068))
wheel.scale = (1.084,) * 3


def wh(n, r1, r2, y, w, m, b=0.008):
    return ring(n, (0, y, 0), r1, r2, w, m, b, wheel, Y, 224)


wh("Cast felloe", 3.55, 4.092, 0, 0.756, green, 0.048)
wh("Rolled steel tyre", 4.07, WR, 0, 0.836, steel, 0.018)
wh("Turned lip", 4.118, 4.24, -0.427, 0.024, nickel, 0.004)
wh("Flange", 3.98, 4.122, -0.423, 0.111, gun, 0.014)
wh("Gold leaf edge", 3.925, 3.963, -0.382, 0.009, gold, 0.004)
wh("Gold leaf hairline", 3.888, 3.90, -0.382, 0.009, oldgold, 0.002)
wh("Cast lip", 3.537, 3.613, -0.375, 0.112, greenedge, 0.019)
wh("Inside brass liner", 3.52, 3.561, 0, 0.743, gun)
for y in [-0.361, -0.298, 0.284, 0.365]:
    wh("Lathe crease", 4.248, 4.252, y, 0.006, gun, 0.001)


def radial(r, y, a):
    return V((r * cos(a), y, r * sin(a)))


for i in range(8):
    a = TAU * i / 8
    stem = obj("Rib", rot=(0, -a, 0), parent=wheel)
    half = [
        (0.49, 0.495),
        (0.84, 0.489),
        (1.14, 0.346),
        (1.47, 0.278),
        (2.91, 0.207),
        (3.18, 0.223),
        (3.33, 0.278),
        (3.48, 0.455),
        (3.605, 0.617),
    ]

    def side(r):
        return [(x, z * r) for x, z in half] + [(x, -z * r) for x, z in reversed(half)]

    flatpoly("Spoke casting", side(1), 0.491, green, 0.039, stem)
    sp = flatpoly("Raised boss", side(0.85), 0.066, greenedge, 0.022, stem)
    sp.location.y = -0.25
    sp = flatpoly("Deep green inset", side(0.714), 0.024, green, 0.007, stem)
    sp.location.y = -0.281
    for j in [-1, 1]:
        for q, d in ((0.742, 0.012), (0.56, 0.004)):
            line(
                "Hand lining",
                [(x, -0.296, j * z * q) for x, z in half],
                d,
                gold,
                stem,
                2,
            )
    box("Rim shoe", (3.564, 0, 0), (0.22, 0.665, 0.919), green, 0.047, stem)
    for j in (-0.345, 0.345):
        bolt((3.56, -0.34, j), 0.066, stem, brass, -Y, 2)
    for a1, a2, m in [(0, 0.028, oldgold), (0.029, 0.043, iron)]:
        box(
            "Joint face",
            (3.803, -0.393, 0),
            (0.39, 0.042, 0.076),
            m,
            0.009,
            stem,
            rot=(0, 0, 0),
        ).location.z = (a1 + a2) * 0.5
    for j in [-1, 1]:
        bolt((3.762, -0.378, 0.138 * j), 0.059, stem, nickel)
for i in range(56):
    a = TAU * (i + 0.48) / 56
    bolt(
        radial(4.041, -0.484, a), 0.048, wheel, oldgold if i % 7 == 0 else nickel, -Y, 1
    )
for i in range(72):
    a = TAU * i / 72
    box(
        "Pitch line",
        radial(3.696, -0.383, a),
        (0.115 if i % 3 == 0 else 0.059, 0.01, 0.018),
        gold,
        0.003,
        wheel,
        (0, -a, 0),
    )
for r, y, L, m, b in [
    (1.04, 0, 0.70, greenedge, 0.045),
    (0.989, -0.31, 0.24, oldgold, 0.022),
    (0.853, -0.44, 0.152, gun, 0.014),
    (0.765, -0.56, 0.199, brass, 0.022),
    (0.702, -0.676, 0.1, nickel, 0.009),
    (0.671, -0.785, 0.15, oldgold, 0.014),
    (0.58, -0.90, 0.144, brass, 0.014),
    (0.501, -1.08, 0.33, steel, 0.016),
    (0.498, 0.83, 1.22, steel, 0.024),
]:
    cyl("Turned hub", (0, y, 0), r, L, m, b, wheel, Y, 128)
for r, y, m in [
    (0.968, -0.43, gold),
    (0.876, -0.43, gun),
    (0.664, -0.86, gold),
    (0.598, -0.862, iron),
    (0.54, -0.965, gold),
]:
    tor("Turning groove", (0, y, 0), r, 0.012, m, wheel, Y, 96, 8)
for i in range(16):
    a = TAU * (i + 0.5) / 16
    bolt(radial(0.926, -0.431, a), 0.075, wheel, nickel, -Y, 2)
    if i % 2 == 0:
        bolt(radial(0.623, -0.86, a), 0.046, wheel, brass)


for f in range(1, N + 1, 2):
    wheel.rotation_euler.y = 0.097 + cfg["wheel_speed"] * (
        0.015 * (f + 179) + 0.135 * sin((f + 179) * 0.069)
    )
    key(wheel, f, "rotation_euler")
for i, (x, y) in enumerate(
    [(-4.27, 2.5), (-3.12, 1.12), (3.88, 2.57), (5.017, 1.34), (4.461, 1.68)]
):
    r = [0.16, 0.12, 0.198, 0.164, 0.104][i]
    pipe(
        "Pipe stack",
        (x, y, -6.4),
        (x, y, 6.4),
        r,
        green if i in (0, 2) else pipeM,
        None,
        48,
    )
    for j in range(-2, 3):
        union("Riser union", (x, y, j * 1.78 + 0.314 * i), Z, r)
box("Mill floor", (0, 0, -5.86), (36, 26, 0.45), deck)
