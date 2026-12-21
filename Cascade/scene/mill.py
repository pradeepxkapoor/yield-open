stage("02   |   The engine hall")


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
            (abs(yaw) < 0.1 and i in (2, 4, 5))
            or (yaw < 0 and i in (1, 3, 5))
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


wall((0, 11, 0), 0, 6)
wall((-15.6, -4.6, 0), pi / 2, 6)
wall((15.6, -4.6, 0), -pi / 2, 6)
wall((0, -20.2, 0), pi, 6)
box("Basement deck", (0, -4, -3.78), (35, 35, 0.35), deck)
for i in range(-3, 4):
    y = 3.6 + i * 4.57
    for side in (-1, 1):
        x = side * (14.96 if side < 0 and -9 < y < -0.5 else 12.8)
        heavy("Riveted column", (x, y, -3.55), (x, y, 15.4), 0.61, 0.53)
        for z in (3.05, 10.98, 13):
            box("Girder seat", (x, y, z), (0.82, 0.7, 0.31), rust, 0.024)
        heavy("Rafter", (x, y, 14.8), (0, y, 17.8), 0.36, 0.38)
        beam("Knee brace", (x, y, 10.9), (x * 0.70, y, 14.3), 0.24, 0.26, rust)
        for k in range(5):
            a = side * 12.8 * k / 5
            b = side * 12.8 * (k + 1) / 5
            for v in (a, b):
                beam(
                    "Fink",
                    (v, y, 14.15),
                    ((a + b) * 0.5, y, 17.45 - k * 0.55),
                    0.12,
                    0.16,
                    iron,
                )
    heavy("Tie", (-13, y, 14.15), (13, y, 14.15), 0.35, 0.36)
for side in [-1, 1]:
    heavy("Crane rail", (side * 12.54, -19, 12.5), (side * 12.54, 11, 12.5), 0.52, 0.7)
    for j in range(12):
        x = side * (j * 1.18 + 0.59)
        z = 17.8 - abs(x) * 3 / 12.8
        box(
            "Roof",
            (x, -4.55, z + 0.14),
            (1.24, 31.7, 0.1),
            windows[1] if j in (1, 2, 7) else rust,
            0,
            rot=(0, side * 0.2302, 0),
        )
        box("Roof batten", (x, -4.55, z), (0.09, 31.7, 0.12), iron)
stage("03   |   Traveller, pit and catwalks")
for y in (-3.7, -2.5):
    box("Bridge crane", (0, y, 11.93), (26, 0.48, 0.84), rust, 0.03)
    for z in (11.49, 12.36):
        box("Edge flange", (0, y, z), (26, 0.755, 0.118), rail, 0.015)
    for x in range(-12, 13):
        box("Web plate", (x, y - 0.25, 11.92), (0.14, 0.09, 0.8), gun)
        for z in [11.66, 12.18]:
            bolt((x, y - 0.3, z), 0.048, None, iron, -Y, 0)
    handrail(None, (-12.8, y, 12.45), (12.8, y, 12.45))
anchor = V((5.25, -3.54, 11.12))
box("Travelling hoist", (5.25, -3.09, 11.43), (2.05, 2.73, 0.63), rail, 0.04)
for x in (4.65, 5.25, 5.85):
    cyl("Block pulley", (x, -3.47, 11.19), 0.38, 0.21, gun, 0.016, None, Y)
    cyl("Pulley cap", (x, -3.612, 11.19), 0.153, 0.086, brass, 0.012, None, Y)
# pit floor and service landings
for y in range(-11, 5):
    for x in range(-6, 7):
        if -2 <= x <= 3 and -5 <= y <= 3:
            continue
        box("Plate", (x * 1.78, 1.5 * y, 1.16), (1.768, 1.493, 0.135), deck, 0.009)
        if abs(x) < 5 and -5 <= y <= 2:
            for i in [-1, 1]:
                for j in [-1, 1]:
                    cyl(
                        "Countersunk rivet",
                        (1.78 * x + i * 0.77, 1.5 * y + j * 0.643, 1.229),
                        0.038,
                        0.015,
                        gun,
                        0,
                        None,
                        Z,
                        10,
                    )
for x in (-4.48, 6.27):
    box("Lip", (x, -0.1, 1.175), (0.14, 10.35, 0.24), iron, 0.012)
    box("Warning strip", (x, -0.1, 1.298), (0.09, 10.35, 0.009), rail)
before_gallery = len(col.objects)
for x in (7.73,):
    for y in (3.7, 8):
        heavy("Gallery pier", (x, y, -3.55), (x, y, 8.5), 0.42, 0.47)
    slab_start = len(col.objects)
    box("Upper gallery", (x, 5.5, 6.31), (3.42, 6.4, 0.21), gun, 0.02)
    handrail(None, (x - 1.63, 2.5, 6.43), (x - 1.63, 8.5, 6.43))
    handrail(None, (x + 1.63, 2.5, 6.43), (x + 1.63, 8.5, 6.43))
    runner_start = len(col.objects)
    for i in range(10, 25):
        box(
            "Stair tread",
            (x, -4.05 + i * 0.268, 1.383 + i * 0.21),
            (1.68, 0.289, 0.081),
            gun,
            0.013,
        )
    for j in (-0.78, 0.78):
        beam(
            "Stringer",
            (x + j, -4.24, 1.105),
            (x + j, 2.56, 6.432),
            0.16,
            0.226,
            iron,
            0.012,
        )
        handrail(None, (x + j, -4.1, 1.35), (x + j, 2.53, 6.55), 1.04)
gallery_members = list(col.objects)[before_gallery:slab_start]
bridging = list(col.objects)[slab_start:runner_start]
runout = list(col.objects)[runner_start:]
for y in (6.3, 7.31, 8.2):
    for z in [2.31, 2.89, 3.48]:
        pipe("Service pipes", (-13, y, z), (13, y, z), 0.2, pipeM if z == 2.89 else gun)
        for x in range(-11, 14, 4):
            cyl("Ring flange", (x, y, z), 0.283, 0.155, iron, 0.012, None, X)
