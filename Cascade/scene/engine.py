stage("04   |   The green wheel")
C = V((1.75, 0, 4.25))
WR = 4.25
rock = obj("Trunnion • constrained fall", pt=C)
# Each section shares a fracture with its neighbour. Radial offsets are
# identical across the successive turned layers so the gold stripes line up.
wheel = obj("Central ironwork")
rim = {i: obj("Segment %02d" % i) for i in range(16)}
ribs = {i: obj("Rib %02d" % i) for i in range(0, 16, 2)}
seeds = random.Random(22731)
joint = [seeds.uniform(-0.029, 0.029) for i in range(16)]


def split(a, r):
    a %= 16
    return (
        joint[a]
        + 0.0095 * sin(36.4 * r + a * 35.05)
        + 0.005 * sin(61.41 * r - a * 0.713)
        + 0.009 * sin(r * 12.73 - a * 3.415)
    )


def wh(n, r1, r2, y, w, m, b=0.008):
    for i, holder in rim.items():
        vs = []
        fs = []
        dark = []
        silk = []
        J = 2 if r2 - r1 < 0.073 else 9 if r2 - r1 < 0.237 else 19
        step = 17
        for l in range(J + 1):
            r = r1 + (r2 - r1) * l / J
            A = -pi / 16 + split(i, r)
            B = pi / 16 + split(i + 1, r)
            for j in range(step + 1):
                u = j / step
                a = (
                    (2 * u - 1) * pi / 16
                    + (A + pi / 16) * (1.0 - u) ** 2
                    + (B - pi / 16) * u * u
                )
                for side in (-1, 1):
                    vs.append((r * cos(a) - 3.888, y + w * 0.5 * side, r * sin(a)))
                if not j or not l:
                    continue
                k = len(vs) - 2
                d = (step + 1) * 2
                fs.extend(
                    [(k - d - 2, k - 2, k, k - d), (k - d - 1, k - d + 1, k + 1, k - 1)]
                )
                if j == 1:
                    dark.append(len(fs))
                    fs.append((k - d - 2, k - d - 1, k - 1, k - 2))
                if j == step:
                    dark.append(len(fs))
                    fs.append((k - d, k, k + 1, k - d + 1))
                if l == 1:
                    silk.append(len(fs))
                    fs.append((k - d - 2, k - d, k - d + 1, k - d - 1))
                if l == J:
                    silk.append(len(fs))
                    fs.append((k - 2, k - 1, k + 1, k))
        o = make(n, vs, fs, m, min(b, w * 0.307), p=holder)
        o.data.materials.append(cut)
        for j in silk:
            o.data.polygons[j].use_smooth = True
        for j in dark:
            o.data.polygons[j].material_index = 1
        if b > 0.004:
            weighted = o.modifiers.new("Crisp flats", "WEIGHTED_NORMAL")
            weighted.keep_sharp = True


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
    stem = obj("Rib centre", pt=(-2.29, 0, 0), parent=ribs[2 * i])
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
for count in [56, 72]:
    for i in range(count):
        a = TAU * (i + (0.48 if count == 56 else 0)) / count
        j = int(round(a * 16 / TAU))
        local_a = a - j * TAU / 16
        if count == 56:
            bolt(
                radial(4.041, -0.484, local_a) - X * 3.888,
                0.048,
                rim[j % 16],
                oldgold if i % 7 == 0 else nickel,
                -Y,
                1,
            )
        else:
            box(
                "Pitch line",
                radial(3.696, -0.383, local_a) - X * 3.888,
                (0.115 if i % 3 == 0 else 0.059, 0.01, 0.018),
                gold,
                0.003,
                rim[j % 16],
                (0, -local_a, 0),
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
# Non-rotating bearing carried by the wire rope
box("Bearing block", (0, -1.38, 0), (0.89, 0.42, 0.834), green, 0.066, rock)
for x in [-0.412, 0.412]:
    box("Corner band", (x, -1.39, 0), (0.064, 0.44, 0.791), oldgold, 0.011, rock)
box("Bearing cap", (0, -1.626, 0), (0.836, 0.095, 0.733), brass, 0.027, rock)
cyl("Shaft end", (0, -1.725, 0), 0.247, 0.145, gun, 0.014, wheel, Y, 64)
cyl("Pin", (0, -1.813, 0), 0.174, 0.077, nickel, 0.012, wheel, Y, 64)
ring("Pin ring", (0, -1.854, 0), 0.120, 0.14, 0.009, oldgold, 0.002, wheel)
for x in [-0.322, 0.322]:
    for z in [-0.277, 0.277]:
        bolt((x, -1.676, z), 0.059, rock, gun, -Y, 2)
# Turner's witness circles on the shaft end and an eccentric centre bore.
brushed = aged("Spun nickel", "625944", "a8a598", 0.862, 0.326, 51, 0.00016)
slotdark = material("Stamp ink", "181511", 0.61, 0.434)
cyl("Faced bearing", (0, -1.85163, 0), 0.119, 0.00167, brushed, 0.00041, wheel, Y, 128)
for r in [
    0.023,
    0.031,
    0.032,
    0.069,
    0.078,
    0.096,
    0.112,
    0.148,
    0.151,
    0.156,
    0.23,
    0.234,
]:
    y = -1.85239 if r < 0.12 else (-1.85142 if r < 0.168 else -1.79739)
    tor(
        "Lathe groove",
        (0, y, 0),
        r,
        0.00052 if r < 0.11 else 0.00086,
        gun if r < 0.154 else steel,
        wheel,
        Y,
        112,
        6,
    )
cyl("Socket mouth", (0, -1.85244, 0), 0.024, 0.001, gun, 0.0003, wheel, Y, 64)
cyl("Bore", (0, -1.85307, 0), 0.016, 0.00041, slotdark, 0, wheel, Y, 6)
for j in range(8):
    t = j * TAU / 8
    p = (0.13 * cos(t), -1.85868, 0.13 * sin(t))
    cyl("Punch marks", p, 0.0036, 0.00076, gun, 0.00026, wheel, Y, 12)
for j in (1, 2, 4, 5, 6, 8, 9, 10, 11):
    a = j * TAU / 12
    p = V((cos(a), 0, sin(a)))
    pipe(
        "Index",
        0.094 * p - 1.85288 * Y,
        0.109 * p - 1.85288 * Y,
        0.00082,
        slotdark,
        wheel,
        6,
    )
# Pin catches in the light as the wheel begins to run out of true.
for j in (-1, 1):
    cyl("Cotter", (0.163 * j, -1.40, 0.539), 0.076, 0.059, gun, 0.006, rock, X, 8)
    cyl("End plug", (0.201 * j, -1.4, 0.539), 0.055, 0.024, oldgold, 0.003, rock, X, 32)
hookpos = V((0.073, -1.42, 0.551))
tor("Sling eye", hookpos, 0.174, 0.063, gun, rock, Y)
for dz, m, r in [(0, brass, 0.18), (0.208, steel, 0.137)]:
    cyl("Retaining pin", (0, -1.4, 0.331 + dz), r, 0.308, m, 0.012, rock, X)

stage("05   |   Reduction gears, journals and steam chest")


def gear(n, c, r, teeth, width):
    p = obj(n, pt=c)
    ring("Crown", O, r - 0.19, r - 0.036, width, gun, 0.009, p, Y, teeth * 3)
    ring(
        "Wearing race", (0, -width / 2, 0), r - 0.206, r - 0.148, 0.038, brass, 0.006, p
    )
    for k in range(teeth):
        a = TAU * k / teeth
        box(
            "Hobbed tooth",
            radial(r, -0.001, a),
            (0.136, width * 0.97, 0.48 * TAU * r / teeth),
            nickel,
            0.012,
            p,
            (0, -a, 0),
        )
    for i in range(6):
        a = TAU * i / 6
        box(
            "Fluted spoke",
            radial((r - 0.073) * 0.5, 0, a),
            (r - 0.21, width * 0.67, 0.134),
            green,
            0.022,
            p,
            (0, -a, 0),
        )
        bolt(radial(r - 0.109, -width * 0.5, a), 0.033, p, brass)
    for y, ir, L, m in [
        (0.06, 0.348, width + 0.22, iron),
        (-width / 2, 0.3, 0.183, oldgold),
        (-width / 2 - 0.129, 0.235, 0.12, steel),
        (-width / 2 - 0.199, 0.178, 0.093, gun),
    ]:
        cyl("Oil bearing", (0, y, 0), ir, L, m, 0.009, p, Y)
    return p


gears = [
    gear("Governor wheel", (3.94, -1.75, 1.262), 0.88, 44, 0.28),
    gear("Pinion", (5.389, -1.75, 1.262), 0.57, 28, 0.31),
]
seat_start = len(col.objects)
for x in [3.94, 5.389]:
    box("Drive pedestal", (x, -1.30, -0.589), (0.58, 0.56, 3.65), iron, 0.039)
    cyl("Transmission axle", (x, -1.44, 1.262), 0.159, 0.54, nickel, 0.02, None, Y)
pedestals = list(col.objects)[seat_start:]
box("Main foundation", (1.75, 2.17, -1.64), (4.14, 2.05, 4.3), stone, 0.061)
trunnion = box(
    "Rear trunnion bed", (1.75, 2.45, 2.26), (1.28, 1.03, 4.04), green, 0.092
)
piston_series = []
for x in [-5.8, -0.93, 0.14, 3.66, 5.12, 6.4]:
    k_stand = len(col.objects)
    y = 3.2 if x != -5.8 else 5.45
    for z, h, r, m in [
        (1.16, 5.86, 0.24, green),
        (4.93, 6.02, 0.142, steel),
        (4.6, 0.16, 0.204, oldgold),
        (3.99, 0.45, 0.265, brass),
        (7.915, 0.55, 0.221, brass),
        (0.8, 2, 0.39, iron),
    ]:
        cyl("Piston sleeve", (x, y, z), r, h, m, 0.021)
    for z in [2.8, 2.87, 2.96, 3.24, 3.66, 4.22, 7.71, 8.1]:
        cyl("Sleeve ring", (x, y, z), 0.302, 0.054, gun, 0.006)
    line(
        "Lubricator line",
        [
            (x + 0.33, y - 0.16, 1),
            (x + 0.33, y - 0.16, 3.84),
            (x + 0.30, y - 0.16, 3.9),
            (x, y - 0.16, 3.9),
        ],
        0.032,
        pipeM,
    )
    piston_series.append((x, y, list(col.objects)[k_stand:]))
headbar = box("Crosshead", (0.9, 3.2, 8.15), (11.54, 0.522, 0.311), gun, 0.026)
fore_start = len(col.objects)
for x in [-3.41, -2.62]:
    box("Brake bed", (x, -0.27, 0.83), (0.64, 2.25, 3.7), stone, 0.047)
    box("Bed plate", (x, -0.27, 2.69), (0.72, 2.11, 0.18), iron, 0.02)
    for y in [-1.17, 0.56]:
        bolt((x, y, 2.79), 0.091, None, brass, Z, 2)
# Secondary details on the lower deck
for x in (-3.72, -2.36):
    box("Hydraulic header", (x, -1.642, 1.938), (0.338, 1.05, 0.158), iron, 0.028)
    for z in [1.93, 1.99, 2.055]:
        box(
            "Head",
            (x, -1.642, z),
            (0.361, 1.108, 0.044),
            brass if z == 1.99 else green,
            0.008,
        )
    for y in (-2, -1.65, -1.32):
        pipe("Hydraulic line", (x, y, -2), (x, y, 1.9), 0.089, pipeM)
        for z in (0.56, 1.45, 1.56):
            cyl("Ferrule", (x, y, z), 0.113, 0.076, brass, 0.005)
fore_bed = list(col.objects)[fore_start:]
f_wind = len(col.objects)
for y in [-2.65, -3.36]:
    for r, l, x, m in [
        (0.31, 3.05, -1.85, gun),
        (0.4, 0.20, -2.67, green),
        (0.395, 0.2, -2.2, brass),
        (0.39, 0.12, -2.4, nickel),
    ]:
        cyl("Windlass", (x, y, 0.635), r, l, m, 0.017, None, X)


windlist = list(col.objects)[f_wind:]
