"""Radial glass fracture from the overload stop, followed by free shards."""

stage("08   |   Front crystal")
glass = material("Optical glass", "f0fbff", 0, 0.018)
sh = glass.node_tree.nodes.get("Principled BSDF")
sh.inputs["Transmission Weight"].default_value = 1.0
sh.inputs["IOR"].default_value = 1.371
pane = cyl("Cover glass", (0, -0.253, 0), 1.683, 0.025, glass, 0.0036, None, Y, 224)
pane.visible_shadow = False

# Use one seamless optical disk before release. At frame 85 it swaps to the
# exact tessellation behind the travelling cracks. This avoids premature seams.
SPLIT = 85
R_GLASS = 1.68
HITPOINT = V((1.529, -0.253, -0.011))
pane.scale = (1, 1, 1)
key(pane, SPLIT - 0.68, "scale")
pane.scale = (0, 0, 0)
key(pane, SPLIT - 0.34, "scale")
glint = material("Silvered crack", "bfe8fc", 0.33, 0.12, 1.22)
glintdark = material("Internal reflection", "2d383e", 0.62, 0.28, 0.015)
flash = material("Bright glint", "ffefcd", 0.35, 0.09, 2.48)
chips = []


def fissure(pts, start, stop, r):
    path = [(x, -0.267, z) for x, z in pts]
    n = line(
        "Travelling split",
        path,
        r,
        random.choice([glint, steel, glintdark, glintdark, nickel]),
        None,
        0,
    )
    n.data.bevel_factor_end = 0.0
    key(n.data, start, "bevel_factor_end")
    n.data.bevel_factor_end = 1.0
    key(n.data, stop, "bevel_factor_end")
    key(n, SPLIT - 0.69, "scale")
    n.scale = (0.0, 0.0, 0.0)
    key(n, SPLIT - 0.32, "scale")
    if len(pts) > 5 and r > 0.0023:
        p = line(
            "Fissure lip",
            [(x + 0.006, -0.2674, z + 0.003) for x, z in pts],
            r * 0.491,
            glint,
            None,
            0,
        )
        p.data.bevel_factor_end = 0.0
        key(p.data, start + 0.2, "bevel_factor_end")
        p.data.bevel_factor_end = 1.0
        key(p.data, stop + 0.2, "bevel_factor_end")
        key(p, SPLIT - 0.69, "scale")
        p.scale = (0.0, 0.0, 0.0)
        key(p, SPLIT - 0.32, "scale")


def chip(p):
    k = len(p)
    indices = list(range(k))
    vertices = [(x, y, z) for y in (-0.2655, -0.2405) for x, z in p]
    faces = [tuple(indices), tuple(reversed(range(k, 2 * k)))] + [
        (j, j + k, (j + 1) % k + k, (j + 1) % k) for j in indices
    ]
    area = 0.5 * sum(
        (p[j][0] * p[(j + 1) % k][1] - p[(j + 1) % k][0] * p[j][1]) for j in indices
    )
    if abs(area) < 0.00002:
        return
    if area < 0:
        faces = [tuple(reversed(face)) for face in faces]
    ob = centered(
        "Crystal %03d" % len(chips),
        vertices,
        faces,
        glass,
        min(0.0021, sqrt(abs(area)) * 0.0184),
    )
    ob.visible_shadow = False
    for face in list(ob.data.polygons)[2:]:
        if R() < 0.111:
            if len(ob.data.materials) < 2:
                ob.data.materials.append(steel if R() < 0.887 else glint)
            face.material_index = 1
    chips.append(ob)
    ob["shard"] = True
    ob.scale = (0, 0, 0)
    key(ob, SPLIT - 0.72, "scale")
    ob.scale = (1, 1, 1)
    key(ob, SPLIT - 0.32, "scale")
    init = ob.location.copy()
    r = math.hypot(init.x, init.z)
    v = init - HITPOINT
    d = v.length
    if r > 1.526 and d > 0.63 and R() < 0.61:
        ob["retained"] = True
        return
    out = (V((init.x, 0, init.z)) + V((U(-0.61, 0.47), 0, U(-0.48, 0.54)))).normalized()
    thrust = 1.0 + 0.763 * exp(-d * 0.83)
    velocity = (
        out * U(1.55, 5.1) + V((U(-1.23, 1.576), -U(3.3, 11.6), U(-0.113, 3.458)))
    ) * thrust
    omega = V((U(-1, 1), U(-1, 1), U(-1, 1))).normalized() * U(2.22, 16.8) * thrust
    start = SPLIT + U(-0.31, 0.37) + 1.48 * d
    for f in (
        [start] + [float(f) for f in range(85, 159, 3) if f > start] + [164.0, 180.0]
    ):
        t = (f - start) * 0.00496 + 0.000141 * max(0.0, f - start - 17) ** 2
        ob.location = init + velocity * t - Z * (48.97 * t * t)
        ob.rotation_euler = omega * t
        key(ob, f, "location", "rotation_euler")
        if ob.location.z < -9.19:
            break


rays = cfg["rays"]
directions = [(TAU * (i + U(-0.329, 0.329)) / rays) for i in range(rays)]
net = []
for i, theta in enumerate(directions):
    edgepoint = V((R_GLASS * cos(theta), -0.253, R_GLASS * sin(theta)))
    arrow = edgepoint - HITPOINT
    length = arrow.length
    arrow.normalize()
    transverse = V((arrow.z, 0, -arrow.x))
    chain = [(HITPOINT.x, HITPOINT.z)]
    for k, dist in enumerate(
        (
            0.047,
            0.104,
            0.209,
            0.358,
            0.542,
            0.791,
            1.092,
            1.464,
            1.848,
            2.233,
            2.615,
            2.956,
        )
    ):
        along = dist + min(0.118, 0.179 * dist) * U(-1, 1)
        if along > length - 0.041:
            continue
        v = HITPOINT + along * arrow + transverse * min(0.063, 0.036 * dist) * U(-1, 1)
        if V((v.x, 0, v.z)).length < 1.641:
            chain.append((v.x, v.z))
    chain.append((edgepoint.x, edgepoint.z))
    net.append(chain)
for i, a in enumerate(net):
    b = net[(i + 1) % rays]
    reveal_f = U(71.26, 73.06)
    if i % 3 == 1:
        reveal_f += U(5.7, 7.6)
    if i % 3 == 2:
        reveal_f += U(2.6, 5.1)
    rng_branch = random.Random(138 + i)
    limit = (
        len(a) if i % 3 == 0 else max(3, int(rng_branch.uniform(0.38, 0.94) * len(a)))
    )
    fissure(
        a[:limit],
        reveal_f,
        min(84.1, reveal_f + 1.89 + 0.461 * len(a)),
        U(0.00237, 0.00348) if i % 3 == 0 else U(0.001, 0.0022),
    )
    for k in range(2, min(limit - 1, len(b) - 1)):
        if rng_branch.random() < 0.54:
            continue
        p0 = np.array(a[k])
        p1 = np.array(b[k + 1])
        mid = p0 * 0.64 + p1 * 0.36
        stem = [p0, mid + rng_branch.uniform(-0.013, 0.013), p1]
        fissure(
            stem,
            min(83.82, reveal_f + 0.55 * k),
            min(84.4, reveal_f + 0.63 * k + 1.3),
            U(0.0013, 0.0025),
        )
    for j in range(1, max(len(a), len(b))):
        ids = [
            a[min(j - 1, len(a) - 1)],
            a[min(j, len(a) - 1)],
            b[min(j, len(b) - 1)],
            b[min(j - 1, len(b) - 1)],
        ]
        p = list(dict.fromkeys(ids))
        if len(p) < 3:
            continue
        if R() < 0.568:
            fissure(
                ids[1:3],
                min(83.0, reveal_f + U(0.83, 2.1) + j * 0.367),
                min(84.14, reveal_f + 3.79 + j * 0.518),
                U(0.0014, 0.00336),
            )
        if len(p) == 4 and R() < 0.59:
            if R() < 0.5:
                p = p[1:] + p[:1]
            chip(p[:3])
            p = [p[0], p[2], p[3]]
        chip(p)
stage("09   |   Crystal dust")
for j in range(157 if not lite else 24):
    if j < 63:
        p = HITPOINT + V((U(-0.058, 0.059), -0.032, U(-0.063, 0.063)))
        born = U(71.34, 78.22)
    else:
        p = V((U(-1.244, 1.411), -0.265, U(-1.23, 1.183)))
        born = U(84.3, 91.3)
    r = U(0.0036, 0.0241)
    o = make(
        "Glass grit",
        [(0, 0, r), (r, 0, -r), (-r, 0, -r * 0.44), (0, r * 0.5, 0)],
        [(0, 1, 2), (0, 2, 3), (0, 3, 1), (1, 3, 2)],
        random.choice([glass, nickel, glint, flash]),
    )
    o.visible_shadow = False
    reveal(o, born)
    vel = V(
        (
            U(0.004, 0.063) if j < 63 else U(-0.054, 0.064),
            U(-0.113, -0.023),
            U(-0.025, 0.068),
        )
    )
    spin = V((U(-0.21, 0.35), U(0.022, 0.19), U(0.021, 0.22)))
    for f in [born] + [born + k for k in (3, 8, 14, 22, 35, 49, 67, 88)]:
        dt = f - born
        o.location = p + vel * dt - Z * 0.001747 * dt * dt
        o.rotation_euler = spin * dt
        key(o, f, "location", "rotation_euler")
print("Crystal pieces", len(chips), flush=True)
