"""The union on the feed below the pressure dial. X is the line axis."""

stage("07   |   Fitting")
PIV = V((1.647, 0.08, -2.644))
sleeve = obj("Union body", pt=PIV)
left = obj("Hex compression nut", pt=PIV)
olive = obj("Olive", pt=PIV + X * 0.117)


# Add transverse scratches and small dents on the new macro surfaces.
def scuffed(n, low, high, grain):
    m = aged(n, low, high, 0.91, 0.251, 26, 0.00116)
    sh = m.node_tree.nodes.get("Principled BSDF")
    tex = addnode(m, "TexCoord", -1460, -730)
    mp = addnode(m, "Mapping", -1240, -730)
    mp.inputs["Scale"].default_value = grain
    nn = addnode(m, "TexNoise", -980, -730)
    nn.inputs["Scale"].default_value = 160
    nn.inputs["Detail"].default_value = 2.14
    link(m, tex, "Object", mp, "Vector")
    link(m, mp, 0, nn, "Vector")
    hi = ramp(m, nn, -730, [(0.23, 0.13), (0.295, 0.94), (0.36, 0.993), (0.924, 0.995)])
    q = addnode(m, "Bump", -171, -566)
    q.inputs["Strength"].default_value = 0.73
    q.inputs["Distance"].default_value = 0.00042
    link(m, sh.inputs["Normal"].links[0].from_node, 0, q, "Normal")
    link(m, hi, 0, q, "Height")
    link(m, q, 0, sh, "Normal")
    return m


polish = scuffed("Die marks | brass", "6f3719", "ffcb68", (0.061, 1.66, 2.3))
scarm = scuffed("Rubbed copper", "723219", "f4a572", (0.027, 0.28, 1.96))
thread = scuffed("Worn threads", "484954", "d8b78b", (0.41, 0.516, 1.815))
pipeM2 = scuffed("Copper | work hardened", "511a0c", "d88b54", (0.126, 0.621, 1.82))
for part in circuit.children:
    if part.name.startswith(("Supply tube", "Return elbow")):
        part.data.materials[0] = pipeM2
cyl("Core", (0, 0, 0), 0.143, 0.42, pipeM2, 0.0013, sleeve, X, 128)
for a, b, r, m in [
    (-0.171, -0.142, 0.181, bronze),
    (-0.141, -0.063, 0.167, scarm),
    (-0.087, -0.064, 0.19, oldgold),
    (-0.041, 0.097, 0.171, gun),
    (0.088, 0.149, 0.151, thread),
]:
    ring("Seat", X * (a + b) * 0.5, 0.139, r, b - a, m, 0.0031, sleeve, X, 112)
for x in [-0.169, -0.152, -0.092, -0.064, 0.013, 0.082, 0.135, 0.182]:
    tor(
        "Tool burnish",
        X * x,
        0.18 if x < -0.137 else (0.167 if x < -0.06 else 0.143),
        0.00114,
        burnish,
        sleeve,
        X,
        96,
        6,
    )


# A continuous thread with a flat crest and small bevel. Its silhouette catches sunlight.
def cut_screw():
    R = 0.171
    pitch = 0.0163
    verts = []
    faces = []
    p = [(-0.49, 0.996), (-0.095, 1.056), (0.095, 1.056), (0.43, 0.996)]
    for i in range(8 * 88 + 1):
        a = TAU * i / 88
        for dx, r in p:
            a1 = -0.03 + pitch * (i / 88 + dx)
            verts.append((a1, r * R * cos(a), r * R * sin(a)))
        if i:
            for j in range(3):
                k = (i - 1) * len(p) + j
                faces.append((k, k + 4, k + 5, k + 1))
    make("Helical thread", verts, faces, thread, 0.00038, O, None, sleeve, True)


cut_screw()
ring("Copper ferrule", O, 0.141, 0.166, 0.044, scarm, 0.0041, olive, X, 120)
for i in [-1, 1]:
    tor("Soft shoulder", X * i * 0.019, 0.159, 0.0053, burnish, olive, X, 120, 10)


# Flat wrench faces, polished bevel and asymmetric witness scratches
def hex_nut():
    vs = []
    fs = []
    n = 96
    for i in range(n):
        a = TAU * i / n
        apothem = 0.22 / cos((a % (pi / 3)) - pi / 6)
        for x, r in [
            (-0.062, 0.182),
            (-0.062, apothem - 0.009),
            (-0.057, apothem),
            (0.053, apothem),
            (0.063, apothem - 0.014),
            (0.063, 0.182),
        ]:
            vs.append((x, r * cos(a), r * sin(a)))
        for j in range(6):
            k = i * 6 + j
            l = (i + 1) % n * 6 + j
            fs.append((k, l, l - j + (j + 1) % 6, k - j + (j + 1) % 6))
    nut = make("Spanner flats", vs, fs, polish, 0.0025, p=left)
    nut.data.materials.append(burnish)
    for i, p in enumerate(nut.data.polygons):
        if i % 6 in (1, 3):
            p.material_index = 1
        if i % 6 == 5:
            p.use_smooth = True


hex_nut()
ring("Polished flank", X * 0.0633, 0.174, 0.205, 0.008, polish, 0.0019, left, X, 128)
tor("Compression recess", X * 0.068, 0.19, 0.00138, gun, left, X, 116, 8)
for i in range(6):
    a = TAU * (i + 0.5) / 6
    d = V((0, cos(a), sin(a)))
    b = V((0, -sin(a), cos(a)))
    for j in range(32):
        h = U(-0.113, 0.114)
        c = U(-0.051, 0.018)
        start = d * 0.22005 + X * c + b * h
        r = U(0.000048, 0.000345)
        u = U(0.001, 0.045)
        v = U(-0.026, 0.026)
        line(
            "Dressing",
            [start, start + X * 0.64 * u + b * v * 0.596, start + X * u + b * v],
            r,
            random.choice([burnish, oldgold, gun, polish]),
            left,
            1,
        )
for f in range(1, N + 1):
    jit = ease(2, 28, f) * (1 - ease(47, 70, f))
    release = ease(28, 44, f)
    follow = ease(43, 73, f)
    left.rotation_euler.x = (
        0.255
        + 0.014 * sin(f * 1.053) * jit
        - 0.39 * release
        - 0.234 * follow
        + 0.038 * sin(f * 0.369) * exp(-0.05 * abs(f - 43))
    )
    left.location = PIV - X * (
        0.00182 * sin(f * 3.1) * jit + 0.0298 * release + 0.0084 * follow
    )
    olive.location = PIV + X * (
        0.113 + 0.046 * ease(33, 62, f) + 0.00231 * sin(0.27 * f)
    )
    key(left, f, "location", "rotation_euler")
    key(olive, f, "location")
