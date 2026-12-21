"""The wheel pit. One shared origin for each collision proxy and detailed casting."""

stage("11   |   Oil sump and shattered machine bed")
shale = aged("Sheared limestone", "484442", "a29686", 0.013, 0.83, 9, 0.012)
chalk = aged("Fresh stone", "756c5c", "cec9b3", 0.012, 0.91, 16, 0.0069)
oxide = aged("Ferric oxide", "3b211b", "926344", 0.28, 0.691, 5, 0.0024)
pit_oil = aged("Black sump oil", "080d11", "39200a", 0.23, 0.11, 0.74, 0.00038)
rail_oil = material("Oil in sun", "a1510c", 0.29, 0.119)
tar = material("Vulcanised rubber", "14181b", 0.04, 0.736)
linen = material("Fibre exposed at a tear", "dbc384", 0.07, 0.74)
ceramic = material("Ivory on porcelain", "e2d9c0", 0.04, 0.175)
cobalt = material("Blue kiln lining", "153260", 0.031, 0.139)


def fiberwood():
    m = aged("Quarter sawn oak", "1b120b", "79401d", 0.025, 0.57, 3, 0.0019)
    v = addnode(m, "TexCoord", -1410, -550)
    narrow = addnode(m, "VectorMath", -1250, -550)
    narrow.operation = "MULTIPLY"
    narrow.inputs[1].default_value = (71, 2.18, 78)
    link(m, v, "Object", narrow, 0)
    grain = addnode(m, "TexNoise", -988, -533)
    grain.inputs["Detail"].default_value = 3.91
    grain.inputs["Distortion"].default_value = 1.27
    grain.inputs["Scale"].default_value = 1.0
    link(m, narrow, 0, grain, "Vector")
    rgb = ramp(
        m,
        grain,
        -810,
        [(0.21, "0a0807"), (0.46, "311e14"), (0.63, "532f19"), (0.765, "926347")],
    )
    bs = m.node_tree.nodes.get("Principled BSDF")
    link(m, rgb, 0, bs, "Base Color")
    return m


oak = fiberwood()
pine = aged("Fresh splinters", "5a361a", "ad7946", 0.042, 0.62, 8, 0.003)


def hewn(n, sz, m, tone, a=0.22):
    # Two hand-chipped edge loops. Fracture facets take a lighter exposed material.
    x, y, z = V(sz) * 0.5
    vs = []
    fs = []
    for j, z0 in enumerate((-z, -z * 0.721, z * 0.79, z)):
        margin = [0.87, 1.0, 1.0, 0.83][j]
        for dx, dy in (
            (1, 0.66),
            (0.67, 1),
            (-0.58, 1),
            (-1, 0.64),
            (-1, -0.71),
            (-0.7, -1),
            (0.64, -1),
            (1, -0.65),
        ):
            vs.append(
                (
                    x * dx * margin * U(1 - a, 1.025),
                    y * dy * margin * U(1 - a, 1.025),
                    z0 * U(1 - a, 1.01),
                )
            )
    for i in range(8):
        for j in range(3):
            k = i + 8 * j
            h = (i + 1) % 8 + 8 * j
            fs.extend(((k, h, h + 8), (h + 8, k + 8, k)))
    fs.extend((tuple(range(7, -1, -1)), tuple(range(24, 32))))
    ob = make(n, vs, fs, m, 0.0038)
    ob.data.materials.append(tone)
    for pg in ob.data.polygons:
        if (pg.index % 6 != 2 and pg.index % 6 != 3 and R() > 0.57) or pg.index == 49:
            pg.material_index = 1
    return ob


def joist(n, sz):
    x, y, z = V(sz) * 0.5
    x *= U(0.616, 0.975)
    y *= U(0.678, 1.022)
    z *= U(0.581, 0.96)
    vs = []
    fs = []
    for j in range(13):
        xx = -x + 2 * x * j / 12
        for sy in [-1, 1]:
            height = sy * y * U(0.784, 1.04)
            vs.extend(
                [
                    (xx, height - U(-0.08, 0.08), -z * U(0.86, 1.02)),
                    (xx, height, z * U(0.85, 1.04)),
                ]
            )
        a = j * 4
        if j:
            fs.extend(
                (
                    (a - 4, a - 3, a + 1, a),
                    (a - 1, a - 2, a + 2, a + 3),
                    (a - 2, a - 4, a, a + 2),
                    (a - 3, a - 1, a + 3, a + 1),
                )
            )
    fs.extend(((0, 2, 3, 1), (48, 49, 51, 50)))
    ob = make(n, vs, fs, oak, 0.0035)
    for i in ob.data.polygons:
        i.flip()
    ob.data.materials.append(pine)
    for pg in ob.data.polygons[:48]:
        if pg.index % 4 < 2:
            pg.material_index = 1
    for j in range(6):
        dx = U(-x, x)
        beam(
            "Splinter",
            (dx, 0.62 * y, 0.7 * z),
            (dx + U(-0.04, 0.04), U(1.08, 1.45) * y, U(0.32, 1.64) * z),
            U(0.009, 0.034),
            0.013,
            pine,
            0,
            ob,
        )
    if R() > 0.33:
        for j in (-1, 1):
            box(
                "Oak reinforcement",
                (0, y * 0.59 * j, z + 0.008),
                (x * 1.91, 0.078, 0.019),
                iron,
                0.004,
                ob,
            )
    for j in (-1, 1):
        cyl("Coach head", (0.4 * j * x, 0.521 * y, z), 0.022, 0.017, gun, 0, ob, Z, 10)
    return ob


def model_body(d):
    k = d["kind"]
    name = d["name"]
    sz = d["size"]
    if k == "limestone":
        ob = hewn("Crusher block", sz, stone, shale, U(0.09, 0.31))
    elif k == "curb":
        ob = hewn("Bearing curb", sz, shale, chalk, U(0.13, 0.25))
    elif k == "brick":
        ob = hewn("Spalled firebrick", sz, tile, oxide, 0.081)
    elif k in ("plank", "beam"):
        ob = joist("Hardwood " + k, sz)
    elif k == "iron":
        ob = box("Transom fragment", O, sz, iron, 0.009)
        for zz in (-0.065, 0.065):
            box("Torn flange", (0, 0, zz), (sz[0] * 0.96, 0.196, 0.016), gun, 0.003, ob)
        for xx in (-0.334, 0.337):
            bolt((sz[0] * xx, -0.077, 0), 0.041, ob, nickel, -Y, 0)
    elif k == "stud":
        ob = obj("Axle stud")
        cyl("Shank", O, 0.031, 0.312, iron, 0.0021, ob, Y, 12)
        cyl("Hexagon", (0, -0.126, 0), 0.058, 0.059, nickel, 0.004, ob, Y, 6)
        cyl("Seat", (0, -0.097, 0), 0.067, 0.012, oldgold, 0.003, ob, Y, 18)
        for k0 in range(7):
            cyl(
                "Rolled thread",
                (0, 0.149 - k0 * 0.009, 0),
                0.035,
                0.0042,
                gun,
                0.001,
                ob,
                Y,
                10,
            )
    elif name.startswith("step"):
        ob = box("Loose tread", O, sz, gun, 0.009)
        box("Ochre nosing", (0, -0.122, 0.043), (1.681, 0.019, 0.007), rail, 0, ob)
        for xx in [-0.73, 0.73]:
            bolt((xx, -0.052, 0.041), 0.031, ob, nickel, Z, 0)
    else:
        return
    apply_trajectory(ob, name)
    if k in ("stud", "iron"):
        ghost_time(ob, d["release"])


for datum in bodyinfo:
    model_body(datum)
box("Buried mill foundation", (2.12, -0.22, -3.209), (4.93, 2.32, 0.811), stone, 0.066)
for ix in range(3):
    box(
        "Bed rail",
        (2.35, -1.061 + ix * 0.711, -2.604),
        (7.104, 0.221, 0.394),
        iron,
        0.019,
    )
    box(
        "Rail knuckle",
        (2.35, -1.061 + ix * 0.711, -2.417),
        (7.102, 0.343, 0.05),
        gun,
        0.009,
    )
box("Substructure", (-2.77, -0.225, -1.673), (1.274, 1.57, 3.787), stone, 0.036)
for xp, j in ((-4.548, 1), (6.363, -1)):
    box(
        "Pit wall",
        (xp - 0.234 * j, -1.55, -1.266),
        (13.73, 0.571, 4.732),
        brick,
        0.025,
        rot=(0, 0, pi / 2),
    )
    box("Tie plate", (xp, -1.47, 0.879), (0.265, 13.538, 0.491), iron, 0.011)
    for y in np.arange(-7.68, 5.2, 1.55):
        box(
            "Riveted buttress",
            (xp + j * 0.131, y, -1.239),
            (0.237, 0.317, 4.73),
            iron,
            0.011,
        )
        box("Box bracket", (xp + j * 0.128, y, 0.65), (0.309, 0.476, 0.502), gun, 0.018)
        for k in [-1, 1]:
            for h in [-1, 1]:
                bolt(
                    (xp + j * 0.297, y + 0.149 * k, 0.637 + 0.162 * h),
                    0.053,
                    None,
                    nickel,
                    X * j,
                    0,
                )
    for h in range(2):
        x = xp + j * 0.38
        z = -1.14 + h * 0.436
        pipe("Waste pipe", (x, -8.4, z), (x, 5.411, z), 0.144, pipeM if h else gun)
        for y in np.arange(-7.77, 5.2, 1.55):
            cyl("Branch clamp", (x, y, z), 0.202, 0.116, oldgold, 0.007, None, Y)
            cyl("Return lip", (x, y - 0.049, z), 0.206, 0.031, gun, 0.005, None, Y)
for j in [-1, 1]:
    x = 2.195 + 3.765 * j
    box("Floor bearer", (x, -4.17, -1.507), (0.214, 3.012, 0.499), rust, 0.013)
    for i in (-1, 1):
        box("Leg", (x, -4.17 + 0.9 * i, -2.691), (0.214, 0.214, 2.114), iron, 0.02)
for x in [5.625, -3.74]:
    box(
        "Lower retaining wall",
        (x, -0.347, -2.271),
        (3.82, 0.43, 2.697),
        brick,
        0.033,
        rot=(0, 0, pi / 2),
    )
box("Sump", (1.031, -1.713, -3.58), (10.8, 13.85, 0.056), pit_oil)
# Screwed access covers, drainage grilles and reinforcing bars at the front of the pit.
for i in range(9):
    x = -3.934 + i * 1.185
    box("Access hatch", (x, -8.633, 1.233), (1.122, 0.719, 0.029), iron, 0.011)
    for j in range(13):
        box(
            "Vent rib",
            (x + 0.081 * (j - 6), -8.633, 1.267),
            (0.033, 0.558, 0.033),
            gun,
            0.008,
        )
    for d in (-1, 1):
        bolt((x + d * 0.422, -8.938, 1.249), 0.03, None, oldgold, Z, 0)
    for j in range(2):
        c = V((x + U(-0.226, 0.226), -8.418, 1.196))
        line(
            "Rebar",
            [
                c,
                c + Y * 0.404,
                c + Y * 0.584 + X * 0.077 + Z * 0.138,
                c + Y * 0.83 + X * U(-0.22, 0.16) + Z * U(-0.081, 0.313),
            ],
            0.014,
            oxide,
        )
