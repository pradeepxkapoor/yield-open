"""Machined bezel, rolled shoulders, case, fill union and shutoff."""

stage("03   |   Pressure head")
case = obj("Gauge housing")
glaze = aged("Deep enamel", "063236", "087061", 0.38, 0.24, 6, 0.00054)
bronze = aged(
    "Turned brass | polished", "855020", "efbe69", 0.927, 0.202, 3.83, 0.00049
)
burnish = aged("Gilt chamfer", "c48638", "ffe19a", 0.929, 0.154, 8, 0.000113)
for r1, r2, y, t, mt, b in [
    (1.741, 2.008, 0.285, 0.713, green, 0.058),
    (1.903, 2.067, 0.437, 0.21, greenedge, 0.029),
    (1.817, 2.022, -0.061, 0.196, gun, 0.012),
    (1.704, 2.012, -0.177, 0.246, bronze, 0.041),
    (1.965, 2.013, -0.292, 0.038, burnish, 0.007),
    (1.916, 1.962, -0.299, 0.027, oldgold, 0.006),
    (1.783, 1.927, -0.314, 0.041, brass, 0.006),
    (1.771, 1.819, -0.329, 0.062, burnish, 0.017),
    (1.704, 1.774, -0.277, 0.079, bronze, 0.008),
    (1.673, 1.711, -0.247, 0.063, iron, 0.009),
    (1.663, 1.701, -0.211, 0.105, oldgold, 0.006),
    (1.641, 1.669, -0.173, 0.049, gun, 0.006),
    (1.65, 1.713, -0.085, 0.116, brass, 0.004),
]:
    ring("Bezel", (0, y, 0), r1, r2, t, mt, b, case, Y, 208)
for r, y, d, mt in [
    (1.93, -0.334, 0.004, iron),
    (1.884, -0.334, 0.0033, oldgold),
    (1.855, -0.333, 0.0033, gun),
    (1.824, -0.332, 0.004, burnish),
    (1.759, -0.318, 0.007, oldgold),
    (1.735, -0.316, 0.0039, gun),
    (1.696, -0.279, 0.0046, burnish),
    (2.009, -0.231, 0.008, gun),
]:
    tor("Lathe line", (0, y, 0), r, d, mt, case, Y, 208, 6)
for j in range(6):
    a = TAU * j / 6 + pi * 0.5
    screw("Bezel screw", (1.864 * cos(a), -0.333, 1.864 * sin(a)), 0.068, case, bronze)
cyl("Case back", (0, 0.496, 0), 1.884, 0.128, green, 0.028, case, Y, 168)
cyl("Recess", (0, 0.38, 0), 1.745, 0.1, black, 0.004, case, Y, 140)
for x in [-0.48, 0.48]:
    box("Cast lug", (x, 0.247, -1.92), (0.274, 0.55, 0.56), green, 0.05, case)
    box(
        "Burnished edge",
        (x + 0.117, 0.015, -2.022),
        (0.013, 0.117, 0.341),
        oldgold,
        0.005,
        case,
    )
box("Mounting ledge", (0, 0.285, -2.096), (1.351, 0.611, 0.229), green, 0.036, case)
stage("04   |   Feed pipe")
circuit = obj("Feed assembly")
union("Bottom ferrule", (0, 0.082, -2.136), Z, 0.224, circuit)
knurl = cyl(
    "Knurled nut", (0, 0.078, -2.297), 0.303, 0.235, bronze, 0.015, circuit, Z, 124
)
for j in range(92):
    a = j / 92 * TAU
    for side in (-1, 1):
        pts = [
            (
                0.303 * cos(a + side * k * 0.038),
                0.078 + 0.303 * sin(a + side * k * 0.038),
                -2.398 + 0.0334 * k,
            )
            for k in range(7)
        ]
        line("Knurl", pts, 0.0039, oldgold if j % 4 else gold, circuit, 0)
pipe("Gauge neck", (0, 0.078, -2.391), (0, 0.078, -2.68), 0.127, pipeM, circuit, 56)
pipe("Supply tube", (-5, 0.08, -2.644), (1.58, 0.08, -2.644), 0.143, pipeM, circuit, 96)
elbow = (
    [(1.76, 0.08, -2.644), (2.55, 0.08, -2.644)]
    + [
        (2.55 + 0.443 * sin(t), 0.08, -2.201 - 0.443 * cos(t))
        for t in np.linspace(0.02, pi / 2, 36)
    ]
    + [(2.993, 0.08, -0.604)]
)
rounded_pipe("Return elbow", elbow, 0.143, pipeM, circuit)
for x in [-1.861]:
    union("Locknut", (x, 0.08, -2.644), X, 0.144, circuit)
union("Rising union", (2.993, 0.08, -1.193), Z, 0.144, circuit)
valve = obj("Gate valve", pt=(2.993, 0.081, -0.59))
pipe("Copper return", (0, 0, 0), (4.02, 0, 0), 0.143, pipeM, valve, 48)
union("Union nut", (0.669, 0, 0), X, 0.145, valve)
sphere("Valve body", O, 0.287, bronze, valve, 64, 32)
for r, d, z, mt, b in [
    (0.186, 0.308, 0.242, bronze, 0.018),
    (0.223, 0.086, 0.354, brass, 0.011),
    (0.124, 0.322, 0.541, nickel, 0.007),
    (0.113, 0.303, 0.709, oldgold, 0.009),
    (0.169, 0.086, 0.662, bronze, 0.011),
    (0.129, 0.149, 0.839, brass, 0.007),
]:
    cyl("Valve stem", Z * z, r, d, mt, b, valve)
tor("Valve grip", Z * 0.842, 0.444, 0.049, bronze, valve, Z, 96, 16)
for i in range(5):
    a = TAU * i / 5
    pipe(
        "Grip spoke",
        Z * 0.816,
        (0.439 * cos(a), 0.439 * sin(a), 0.842),
        0.029,
        oldgold,
        valve,
    )
bolt((0, 0, 0.912), 0.084, valve, gun, Z, 2)
