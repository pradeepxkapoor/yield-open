dress_start = 0
stage("05b  |   Service pipework")
# Assembly details in the sphere's environment
for i in range(-3, 4):
    x = i * 4.63
    heavy("Riveted upright", (x, -15.86, -3.55), (x, -15.86, 14.6), 0.57, 0.47)
    for z in (1.38, 6.67, 9.34):
        box("End plate", (x, -15.68, z), (0.67, 0.41, 0.62), rust, 0.019)
        for sd in (-1, 1):
            for hh in [-1, 1]:
                bolt((x + sd * 0.224, -15.47, z + hh * 0.193), 0.055, None, gun, Y, 0)
    for z in [6.93, 9.13]:
        beam("Raker", (x, -15.86, z), (x + 2.31, -15.86, z + 1.94), 0.17, 0.16, iron)
        beam(
            "Raker",
            (x + 4.6, -15.86, z),
            (x + 2.31, -15.86, z + 1.94),
            0.17,
            0.16,
            iron,
        )
for z in (6.74, 9.11):
    box("Bridge", (-0.115, -15.3, z), (28, 1.49, 0.25), iron, 0.02)
    handrail(None, (-14, -14.57, z + 0.13), (14, -14.57, z + 0.13))
for y in (-14.39, -13.88, -13.31):
    for z in [2.36, 2.74, 3.12]:
        pipe("Supply line", (-14, y, z), (14, y, z), 0.166, pipeM if z == 2.74 else gun)
        for x in range(-14, 15, 3):
            cyl("Gasket", (x, y, z), 0.252, 0.144, oldgold, 0.014, None, X)
for x in [8, 11, 14]:
    for z, h, r, m in [
        (2.18, 2.27, 0.962, green),
        (3.483, 0.39, 1.01, gun),
        (3.81, 0.38, 0.841, iron),
        (4.07, 0.23, 0.631, oldgold),
        (4.78, 1.34, 0.29, gun),
    ]:
        cyl("Steam accumulator", (x, -7.41, z), r, h, m, 0.025)
gib_i = len(col.objects)
# The scale of hand servicing
for h in (1.32, 2.83):
    box("Pit cross sill", (1.74, 1.833, h), (1.8, 0.52, 0.131), gun, 0.021)
for x in (1.22, 2.28):
    box("Gib", (x, 1.891, 2.209), (0.103, 0.186, 3.76), brass, 0.017)
    for z in np.linspace(0.488, 3.89, 9):
        bolt((x, 1.786, z), 0.064)
gibs = list(col.objects)[gib_i:]
frp = len(col.objects)
for x in [-3.41, -2.62]:
    box("Steel face plate", (x, -1.433, 1.891), (0.537, 0.071, 1.192), rust, 0.012)
    for z in [1.39, 2.405]:
        for i in [-1, 1]:
            bolt((x + i * 0.189, -1.472, z), 0.046, None, gun, -Y, 2)
faces_bed = list(col.objects)[frp:]
# Vertical lines enliven the far side without obscuring the big wheel.
for x in [-8.5, -7.89, 7.7, 8.4, 9.36, 10.1]:
    for z, r, h, m in [
        (4.56, 0.184, 11.9, pipeM if x < 8.7 else gun),
        (3.6, 0.266, 0.13, gun),
        (8, 0.219, 0.19, brass),
        (8.4, 0.255, 0.104, nickel),
    ]:
        cyl("Riser", (x, 6.86, z), r, h, m, 0.008)
    line(
        "Steam bend",
        [(x, 6.86, 10.46)]
        + [
            (x, 7.36 - 0.5 * cos(q * pi / 32), 10.46 + 0.50 * sin(q * pi / 32))
            for q in range(1, 17)
        ]
        + [(x, 10.9, 10.96)],
        0.184,
        gun,
    )
for x in (-1.59, -0.26, 1.005, 2.27, 3.56):
    heavy("Cast support", (x, 5.53, 0.76), (x, 5.53, 9.78), 0.28, 0.31)
    for z in [2.14, 3.43, 4.75, 5.72, 7.05]:
        box("Joint", (x, 5.391, z), (0.309, 0.088, 0.41), iron, 0.01)
        for sd in (-1, 1):
            bolt((x, 5.342, z + 0.134 * sd), 0.041)
for z in [3.06, 5.5, 9.64]:
    heavy("Transfer beam", (-3.3, 5.52, z), (5.75, 5.52, z), 0.312, 0.322)
for x in [-2.31, 2.99]:
    beam("Diagonal", (x, 5.38, 3.14), (x + 2.13, 5.38, 5.48), 0.192, 0.154, gun)
# Floor-side guide leading the eye toward the strike.
box(
    "Service plate",
    (-4.032, -3.26, 1.261),
    (2.25, 1.117, 0.102),
    deck,
    0.012,
    rot=(0, 0, 0.3),
)
for x in [-4.83, -4.38, -3.86, -3.43]:
    for y in (-0.36, 0.36):
        cyl(
            "Flush stud",
            (x, -3.26 + 0.31 * (x + 4) + y, 1.321),
            0.045,
            0.03,
            gun,
            0.003,
            None,
            Z,
            8,
        )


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

# The ball, casting and guard use the geometry from the original shot.
mullion.rotation_euler = (1.22, 0.59, -0.17)
lintel.rotation_euler = (2.34, -0.04, -0.69)
lintel.location = V((0.34, u1 + 0.2, -2.811))
mount.location = (-0.539, -2.832, -3.96)
mount.rotation_euler = (1.736, 0.54, 1.098)
# The pendulum swings free. The overhead traveller drops a little on the last strike.
M0 = np.array(MOUNT["ball"])
ball_p = V(M0[:3, 3])
ball_r = Matrix(M0[:3, :3])
anchor_ball = ball_p + ball_r @ Z * 9.0
for f, t in enumerate(TIME, 1):
    arc = -0.082821 * cos(1.044 * t) - 0.59 * sin(1.044 * t)
    r = Euler((0, -arc, atan2(normal.y, normal.x))).to_matrix()
    settle_crane = smooth(2.51, 3.826, t) - 0.059 * decay(t, 3.826, 6.4, 19.0)
    pend.location = anchor_ball - r @ Z * 9 + V((0.16, -0.574, -2.13)) * settle_crane
    pend.rotation_mode = "QUATERNION"
    pend.rotation_quaternion = r.to_quaternion()
    key(pend, f, "location", "rotation_quaternion")
