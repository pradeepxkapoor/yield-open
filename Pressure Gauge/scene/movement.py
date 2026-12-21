"""Pointer and counterweight, driving gears and a compressed return spring."""

stage("06   |   Movement")


def reading(f):
    # Key the reach and the final recoil separately so the tip never crosses the mechanical stop.
    n = float(
        smoothpath(
            [
                (1, 3.74),
                (11, 5.158),
                (21, 6.12),
                (27, 5.97),
                (34, 7.58),
                (46, 9.18),
                (51, 9.97),
                (59, 10.46),
                (63, 10.792),
                (67, 10.94),
                (71, 12.12),
            ],
            min(71, f),
        )[0]
    )
    if f < 71:
        return n + 0.037 * sin(0.788 * f) * ease(9, 42, f)
    if f < 122:
        return (
            12.0
            - 0.186 * exp(-0.101 * (f - 71)) * abs(sin(0.619 * (f - 71)))
            - 0.083 * abs(sin(f * 0.441)) * ease(94, 112, f)
        )
    if f < 151:
        return (
            11.943
            - 1.375 * ease(122, 131, f)
            + 0.327 * sin(0.546 * (f - 131)) * ease(131, 139, f)
            + 1.622 * ease(139, 151, f)
        )
    return 12.31 + 0.368 * sin((f - 151) * 0.292) * exp(-0.063 * (f - 151))


def spindle(radius, y, l, mt, p):
    return cyl("Shaft", (0, y, 0), radius, l, mt, 0.0026, p, Y, 72)


def gear(n, pt, rr, teeth, th, mt):
    p = obj(n, pt=pt)

    def g(t, r):
        return (r * cos(t), r * sin(t))

    profile = []
    for i in range(teeth):
        for u, offset in [
            (0, -0.012),
            (0.155, -0.012),
            (0.286, 0.0188),
            (0.58, 0.0188),
            (0.744, -0.012),
        ]:
            profile.append(g(TAU * (i + u) / teeth, rr + offset))
    flatpoly("Involute teeth", profile, th, mt, 0.0034, p)
    for sd in (-1, 1):
        ring(
            "Machined relief",
            (0, sd * (th * 0.5 + 0.005), 0),
            rr * 0.572,
            rr * 0.786,
            0.014,
            oldgold,
            0.003,
            p,
            Y,
            84,
        )
        tor(
            "Tooth rim",
            (0, sd * (th * 0.5 + 0.013), 0),
            rr * 0.759,
            0.0036,
            burnish,
            p,
            Y,
            80,
            6,
        )
    spindle(rr * 0.355, 0, th + 0.064, mt, p)
    for j in range(6):
        a = TAU * j / 6
        x, z = rr * 0.477 * cos(a), rr * 0.477 * sin(a)
        cyl(
            "Relief shadow",
            (x, -th * 0.5 - 0.003, z),
            rr * 0.067,
            0.009,
            gun,
            0.001,
            p,
            Y,
            22,
        )
        tor(
            "Bore bevel",
            (x, -th * 0.5 - 0.008, z),
            rr * 0.068,
            0.0023,
            bronze,
            p,
            Y,
            24,
            6,
        )
    screw("Shaft stud", (0, -th * 0.5 - 0.041, 0), 0.148 * rr, p, shineMetal, ang=0.24)
    return p


shineMetal = nickel
big = gear("Sector wheel", (-0.41, 0.165, -1.047), 0.37, 32, 0.093, bronze)
small = gear("Pinion", (0.145, 0.165, -1.047), 0.185, 16, 0.09, nickel)
for x in (-0.41, 0.145):
    cyl("Post", (x, 0.268, -1.047), 0.05, 0.242, gun, 0.004, None, Y, 32)
# Visible driveshaft and return spring behind the porcelain.
spr = obj("Hairspring", pt=(0.897, 0.172, -1.036))
line(
    "Tempered winding",
    [
        (-0.553 * t, 0.065 * cos(27 * pi * t), 0.065 * sin(27 * pi * t))
        for t in np.linspace(0, 1, 264)
    ],
    0.0146,
    steel,
    spr,
    2,
)
cyl("Slide", (0.629, 0.172, -1.036), 0.022, 0.89, bronze, 0.002, None, X, 42)
for x in (0.346, 0.91):
    objp = cyl(
        "Spring retainer", (x, 0.172, -1.036), 0.099, 0.037, brass, 0.005, None, X, 36
    )
# Two arms meet in the centre. Their hinge is forced forward as the needle jams.
joint = obj("Toggle")
linkbars = [obj("Toggle link"), obj("Follower")]
for bar in linkbars:
    box("Connecting bar", (0, 0, 0.5), (0.069, 0.052, 1), bronze, 0.008, bar)
    box("Bar inset", (0, -0.026, 0.5), (0.021, 0.005, 0.717), oldgold, 0.0019, bar)
    cyl("Pin boss", O, 0.058, 0.053, brass, 0.004, bar, Y, 40)
    screw("Steel pin", (0, -0.032, 0), 0.031, bar, nickel)
cyl("Link rivet", O, 0.049, 0.066, gun, 0.006, joint, Y, 32)
stage("07   |   Red pointer")
needle = obj("Pointer", pt=(0, -0.104, 0))
crimson = material("Baked vermilion", "d51e0a", 0.236, 0.217)
crimson.node_tree.nodes.get("Principled BSDF").inputs[
    "Coat Weight"
].default_value = 0.42
stem = flatpoly(
    "Red spear",
    [
        (-1.536, 0),
        (-1.457, 0.017),
        (-0.311, 0.051),
        (-0.163, 0.083),
        (-0.039, 0.048),
        (-0.039, -0.048),
        (-0.163, -0.083),
        (-0.311, -0.051),
        (-1.457, -0.017),
    ],
    0.039,
    crimson,
    0.006,
    needle,
)
line(
    "Needle highlight",
    [(-1.485, -0.023, 0), (-0.211, -0.023, 0)],
    0.0036,
    red,
    needle,
    1,
)
flatpoly(
    "Counterbalance arm",
    [(0.14, 0.053), (0.87, 0.019), (0.87, -0.019), (0.14, -0.053)],
    0.039,
    bronze,
    0.0036,
    needle,
)
cyl("Balance", (0.822, 0.022, 0), 0.123, 0.056, gun, 0.009, needle, Y, 62)
cyl("Weight screw", (0.822, -0.021, 0), 0.036, 0.033, brass, 0.007, needle, Y, 32)
tor("Balance line", (0.822, -0.009, 0), 0.106, 0.0043, oldgold, needle, Y)
ax = obj("Main arbor")
for r, y, length, m in [
    (0.256, -0.044, 0.064, bronze),
    (0.207, -0.083, 0.048, burnish),
    (0.158, -0.124, 0.062, oldgold),
    (0.13, -0.164, 0.045, brass),
    (0.081, -0.191, 0.02, gun),
]:
    spindle(r, y, length, m, ax)
screw("Pivot screw", (0, -0.211, 0), 0.065, ax, nickel, ang=0.05)
for x in (-1.535, 1.535):
    stop = obj("Overload pin" if x > 0 else "Idle pin", pt=(x, -0.081, -0.048))
    cyl("Stop pin", O, 0.052, 0.148, bronze, 0.007, stop, Y, 48)
    cyl("Stop crown", (0, -0.073, 0), 0.069, 0.038, burnish, 0.005, stop, Y, 48)
    if x > 0:
        striker = stop


def fall(f):
    u = max(0, f - 126)
    return 0.013 * u + 0.00043 * u * u


for f in range(1, N + 1):
    ang = reading(f) * pi / 12.0
    strain = ease(69, 73, f)
    # The stop pin punches the cover from behind.
    striker.location = V((1.535, -0.081, -0.048)) + V((0.028, -0.102, 0.027)) * strain
    v = max(0, f - 91.0) * 0.035
    striker.location += V((0.263, -0.683, 0.377)) * v - Z * 0.86 * v * v
    striker.rotation_euler = (v * 4.77, 0, v * 6.15)
    key(striker, f, "location", "rotation_euler")
    needle.rotation_euler = (
        0.0,
        ang,
        -0.033 * strain * exp(-max(0, f - 73) * 0.044) * cos(0.812 * (f - 73)),
    )
    needle.location = V((0, -0.104, 0))
    drop = max(0, (f - 146) / 24.0)
    needle.location += V((-0.193, -0.814, -1.326)) * drop - Z * 4.085 * drop**2
    needle.rotation_euler.y += 1.06 * drop
    needle.rotation_euler.z += 0.57 * drop
    key(needle, f, "rotation_euler", "location")
    ax.rotation_euler.y = ang
    key(ax, f, "rotation_euler")
    big.rotation_euler.y = -ang * 1.78 + 0.015 * sin(0.89 * f) * strain
    key(big, f, "rotation_euler")
    p = 0.174 + 3.56 * ang
    u = fall(f)
    small.rotation_euler = (u * 3.282, p + u * 10.316, u * 2.43)
    small.location = (
        V((0.145, 0.165, -1.047)) + V((0.96, -1.402, 1.11)) * u - Z * 1.881 * u * u
    )
    small.location.y -= 0.217 * ease(113, 129, f)
    key(small, f, "location", "rotation_euler")
    spr.scale.x = (
        1.0
        + 0.117 * cos(ang * 2.15)
        - 0.255 * ease(68, 88, f)
        + 0.57 * ease(125, 133, f)
    )
    spr.rotation_euler.y = (
        0.283 * ease(113, 123, f)
        - 0.481 * ease(127, 133, f)
        + 0.217 * exp(-abs(f - 131) * 0.067) * sin(0.547 * (f - 131))
    )
    key(spr, f, "scale", "rotation_euler")
    joint.location = (
        0.184 + 0.067 * sin(p),
        0.045 - 0.088 * ease(94, 118, f),
        -0.749 + 0.043 * cos(p),
    )
    key(joint, f, "location")
    a = V((0.142, 0.104, -0.357))
    b = V((0.142, 0.043, -1.047)) + V((0.082 * cos(p), -0.003, 0.082 * sin(p)))
    v = ease(112, 122, f)
    joint.location.x += 0.223 * v
    joint.location.y -= 0.142 * v
    joint.location.z -= 0.065 * v
    key(joint, f, "location")
    for bar, other in zip(linkbars, [a, b]):
        bar.location = other
        d = joint.location - other
        bar.rotation_mode = "QUATERNION"
        q = d.to_track_quat("Z", "Y")
        if bar.rotation_quaternion.dot(q) < 0:
            q.negate()
        bar.rotation_quaternion = q
        bar.scale.z = d.length
        key(bar, f, "location", "rotation_quaternion", "scale")
