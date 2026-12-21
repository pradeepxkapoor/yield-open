"""Secondary breakage. A deterministic ballistic layer, separate from the Bullet bodies."""

stage("14   |   Spall and splinters")
pewter = aged("Shorn tread", "302422", "756856", 0.41, 0.372, 8, 0.0012)
glaze = material("Cast safety glass", "94bbbf", 0.39, 0.172)
rimshine = material("Shear flash", "ffd584", 0.27, 0.23, 6.65)
redheat = material("Dying iron", "fa4615", 0.17, 0.43, 13)
for lightmat in [glint, redheat, spark, sparkhot, rimshine]:
    lightmat.cycles.emission_sampling = "NONE"


def shard_cache(m):
    vs = []
    for i in range(5):
        q = TAU * i / 5 + 0.193
        r = U(0.64, 1.12)
        vs.append((r * cos(q), r * sin(q), U(-0.35, 0.29)))
    vs.extend([(0.22, -0.14, 0.94), (-0.15, -0.19, -0.82)])
    fs = [(i, (i + 1) % 5, 5) for i in range(5)] + [
        (i, 6, (i + 1) % 5) for i in range(5)
    ]
    return mesh(m.name + " • splinter", vs, fs, m)


spall_types = [
    green,
    greenedge,
    gold,
    cut,
    black,
    tile,
    iron,
    wire,
    pewter,
    stone,
    shale,
    chalk,
    pine,
    oak,
    brass,
    nickel,
    glaze,
    glass,
    ceramic,
    cobalt,
    glint,
    linen,
]
seeds = {m: [shard_cache(m) for _ in range(3)] for m in spall_types}
metal_break = [
    cut,
    green,
    greenedge,
    green,
    gold,
    black,
    pewter,
    iron,
    nickel,
    brass,
    wire,
]
ground_break = [tile, shale, stone, stone, shale, cut, chalk, pewter]
hardwood = [oak, pine, pine, oak, black]
optical = [glass, glass, glaze, glaze, glint]
china = [ceramic, ceramic, cobalt, glass]


def rockbit(n, m, pt):
    return obj(n, random.choice(seeds[m]), pt)


def scatter():
    # Remnants of First Strike on the mill deck before this shot starts.
    for i in range(469):
        z = 1.244
        if i < 222:
            x = U(-7.081, -4.579)
            y = U(-7.95, 0.81)
        elif i < 344:
            x = U(-4.41, 6.11)
            y = U(-9.942, -8.347)
            z = 1.278 if y > -8.91 else z
        else:
            x = U(6.369, 8.444)
            y = U(-6.15, 1.713)
        k = U(0.002, 0.075)
        ob = rockbit(
            "Old debris",
            random.choice(optical + ground_break + optical),
            (x, y, z + 0.049 * k),
        )
        ob.scale = (k * 1.38, k * U(0.42, 1.43), k * 0.117)
        ob.rotation_euler = (U(-0.1, 0.18), U(-0.05, 0.08), U(0, TAU))
    for i in range(169):
        p = (U(-3.72, -0.57), U(-6.31, -2.73), U(-3.55, -3.53))
        ob = rockbit("Sheared cover", random.choice(optical + metal_break), p)
        k = U(0.041, 0.231)
        ob.scale = (k, k * 0.44, k * 0.162)
        ob.rotation_euler = (U(-0.5, 0.32), U(-0.63, 0.31), U(0, TAU))


scatter()
# Each pulse gives the time, contact point, horizontal bias, and the upward speed.
spall_events = [
    (0.128, (2.491, -2.54, 3.883), -0.29, 1.56, [wire, nickel, black], 0.12, 1.0),
    (0.205, (2.683, -2.438, 3.965), 0.72, 2.311, [wire, nickel, black], 0.126, 1.6),
    (0.611, (2.248, -0.961, -1.571), -0.76, 10.74, ground_break, 0.88, 7.1),
    (0.659, (4.219, -1.439, 1.127), 3.47, 6.444, metal_break, 0.8, 6.74),
    (0.72, (0.479, -1.387, -0.394), -2.369, 8.176, metal_break, 1.112, 5.511),
    (0.797, (5.679, -1.44, 0.712), 3.316, 9.09, metal_break, 0.94, 6.219),
    (0.822, (-2.063, -2.437, 1.483), -2.014, 5.49, optical + metal_break, 0.621, 4.33),
    (0.858, (1.848, -3.933, -0.46), -0.399, 6.377, hardwood, 0.937, 4.664),
    (0.936, (4.072, -1.09, 3.251), 3.28, 4.032, metal_break, 0.673, 6.738),
    (
        1.057,
        (2.043, -2.739, -0.706),
        0.229,
        8.119,
        ground_break + hardwood,
        0.999,
        5.038,
    ),
    (1.133, (2.518, -4.751, -0.331), 1.03, 6.004, hardwood, 0.727, 4.587),
    (
        1.372,
        (6.191, -1.914, 1.24),
        -1.185,
        6.247,
        ground_break + metal_break,
        0.828,
        5.22,
    ),
    (1.491, (5.923, -6.098, 1.789), -1.076, 5.322, china, 0.744, 4.822),
    (1.55, (-2.387, -5.561, 1.312), -0.26, 4.09, optical + [brass], 0.6, 3.131),
    (1.876, (2.339, 3.761, 6.04), -0.789, 1.82, metal_break + optical, 0.611, 4.3),
    (2.25, (4.184, 2.591, 2.483), -1.318, 4.16, optical + china, 0.931, 4.741),
    (
        2.584,
        (4.536, -0.638, 0.084),
        -1.744,
        6.18,
        metal_break + ground_break,
        0.88,
        4.826,
    ),
    (
        2.687,
        (-2.119, -4.364, -1.608),
        0.985,
        4.421,
        ground_break + metal_break,
        0.741,
        3.532,
    ),
]


def chip_pass(count):
    weights = [1, 1, 9, 6, 5, 10, 5, 7, 6, 8, 8, 6, 5, 4, 3, 4, 5, 3]
    for i in range(count):
        at, point, bias, up, kind, mag, lateral = random.choices(
            spall_events, weights=weights, k=1
        )[0]
        mat = random.choice(kind)
        frag = rockbit("Spall", mat, point)
        st = at + U(-0.007, 0.146 if mag > 0.23 else 0.02)
        site = V(point) + V((U(-0.72, 0.72), U(-0.389, 0.47), U(-0.341, 0.27))) * mag
        v0 = V(
            (
                U(-0.98, 1.05) * lateral + bias,
                U(-0.76, 0.56) * lateral,
                up * U(0.08, 1.14),
            )
        )
        scale = (0.007 + 0.073 * R() ** 2.52) * mag
        if mat in (pine, oak):
            shape = V((0.328, 0.13, U(1.42, 4.63)))
        elif mat in (glass, glaze, glint):
            shape = V((1.442, 0.117, 2.016))
        else:
            shape = V((1.23, 0.699, 1.49))
        if mat == glint:
            scale *= 0.271
        spin = V((U(-19, 21), U(-24, 16), U(-18, 18)))
        tilt = V((U(-2, 2), U(-2, 2), U(-2, 2)))
        frag.scale = V((0.0, 0.0, 0.0))
        key(frag, frame_at(st) - 0.153, "scale")
        frag.scale = scale * shape
        key(frag, frame_at(st), "scale")
        # Closed-form flight with linear drag. Land lightly on the pit or the steel deck.
        dt = 0.035
        drag = 0.23 + min(1.3, 0.0041 / scale)
        pos = site.copy()
        vg = v0.copy()
        bounces = 0
        rot = tilt
        for j in range(89):
            tx = st + j * dt
            if tx > TIME[-1]:
                break
            floor = (
                1.254 if pos.x < -4.467 or pos.x > 6.271 or pos.y < -8.267 else -3.539
            )
            if j and pos.z < floor and vg.z < 0:
                if pos.z < floor - 0.928 and floor > 0:
                    key(frag, frame_at(tx) - 0.5, "scale")
                    frag.scale = (0,) * 3
                    key(frag, frame_at(tx), "scale")
                    break
                pos.z = floor + scale * 0.621
                vg = V((vg.x * 0.54, vg.y * 0.54, -vg.z * U(0.23, 0.41)))
                spin *= 0.441
                bounces += 1
            if j % 2 == 0 or bounces:
                frag.location = pos
                frag.rotation_euler = rot
                key(frag, frame_at(tx), "location", "rotation_euler")
            if bounces >= 3:
                break
            vg = (vg - Z * 9.81 * dt) * exp(-dt * drag)
            pos = pos + vg * dt
            rot = rot + spin * dt
        else:
            # A chip still airborne leaves the frame, never freeze mid-flight.
            key(frag, frame_at(tx) - 0.5, "scale")
            frag.scale = (0, 0, 0)
            key(frag, frame_at(tx), "scale")


chip_pass(cfg["chips"] if not lite else min(96, cfg["chips"]))
stage("15   |   Incandescent iron")


# The tip points down the tangent. The elongated tail is a little persistence of vision.
def hot_shape(m):
    vs = [(0, 0, 0.39), (0, 0, -1.48)] + [
        (cos(i * TAU / 5), sin(i * TAU / 5), 0) for i in range(5)
    ]
    return mesh(
        "Grinding spray",
        vs,
        [(0, 2 + i, 2 + (i + 1) % 5) for i in range(5)]
        + [(1, 2 + (i + 1) % 5, 2 + i) for i in range(5)],
        m,
        True,
    )


streaks = [hot_shape(m) for m in [spark, sparkhot, redheat, rimshine]]
# Worn contact patches rather than radial fireballs. A fan is narrow at its source.
jets = [
    (0.622, (2.43, -0.91, -1.292), 1, 1.08, 0.243, 13),
    (0.649, (3.694, -1.976, 0.934), 1, 0.76, 0.202, 12),
    (0.729, (1.065, -2.166, 0.26), -1, 0.947, 0.254, 22),
    (0.794, (5.814, -1.601, 1.152), 1, 0.722, 0.253, 14),
    (0.872, (2.138, -2.981, 0.288), -1, 0.819, 0.315, 21),
    (1.045, (2.18, -3.228, -0.26), 1, 0.734, 0.311, 22),
    (1.344, (6.435, -3.223, 1.328), -1, 0.64, 0.138, 6),
    (1.916, (-2.769, -4.266, -1.73), 1, 0.729, 0.181, 3),
    (2.529, (3.942, -0.84, 0.391), -1, 0.778, 0.176, 6),
]


def fire(count):
    for i in range(count):
        at, point, side, elev, span, _ = random.choices(
            jets, weights=[j[-1] for j in jets]
        )[0]
        st = at + span * (R() ** 1.34)
        site = V(point) + V((U(-0.41, 0.41), U(-0.273, 0.129), U(-0.038, 0.08)))
        speed = U(6.16, 22.9)
        angle = U(-0.207, 0.784) + elev * 0.496
        v0 = V((side * cos(angle), U(-0.526, 0.524), sin(angle))).normalized() * speed
        life = U(0.218, 0.712) * (1.31 - 0.394 * R())
        w = U(0.0031, 0.0087) * (0.824 + 0.196 * R())
        leng = w * U(1.043, 26.15)
        drag = U(1.711, 3.338)
        streak = obj(
            "Iron filings",
            random.choices(streaks, weights=[0.39, 0.23, 0.34, 0.04])[0],
            site,
        )
        streak.rotation_mode = "QUATERNION"
        streak.scale = (0.0,) * 3
        key(streak, frame_at(st) - 0.08, "scale")
        for u in (0, 0.081, 0.193, 0.299, 0.42, 0.54, 0.69, 0.811, 0.94, 1.0):
            t = life * u
            r = (1 - exp(-drag * t)) / drag
            streak.location = site + v0 * r - Z * (t - r) * 9.81 / drag
            vel = v0 * exp(-drag * t) - Z * r * 9.81
            q = Z.rotation_difference(vel.normalized())
            if q.dot(streak.rotation_quaternion) < 0:
                q.negate()
            streak.rotation_quaternion = q
            weight = 1 - u**1.616
            streak.scale = V((w, w, leng * vel.length / 10.0)) * weight
            if streak.location.z < -3.44:
                streak.scale = (0,) * 3
            key(streak, frame_at(st + t), "location", "scale", "rotation_quaternion")
            if streak.scale.x <= 0:
                break


fire(cfg["sparks"] if not lite else min(168, cfg["sparks"]))
for at, point, side, elev, span, weight in jets:
    lamp_data = bpy.data.lights.new("Contact flare", "POINT")
    lamp_data.color = (1.0, 0.379, 0.067)
    lamp_data.shadow_soft_size = 0.525
    impact_lamp = obj("Kick from iron", lamp_data, V(point) + V((0, -0.186, 0.343)))
    for u, ratio in [
        (-0.041, 0.0),
        (0.032, 0.871),
        (0.12, 1.0),
        (0.36, 0.435),
        (0.44, 0.58),
        (0.654, 0.141),
        (1.0, 0.0),
    ]:
        lamp_data.energy = weight * ratio * 36.0
        key(lamp_data, frame_at(at + u * span), "energy")
if cfg["initial_dust"]:
    background_motes(225)
