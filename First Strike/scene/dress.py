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
# The scale of hand servicing
for h in (1.32, 2.83):
    box("Pit cross sill", (1.74, 1.833, h), (1.8, 0.52, 0.131), gun, 0.021)
for x in (1.22, 2.28):
    box("Gib", (x, 1.891, 2.209), (0.103, 0.186, 3.76), brass, 0.017)
    for z in np.linspace(0.488, 3.89, 9):
        bolt((x, 1.786, z), 0.064)
for x in [-3.41, -2.62]:
    box("Steel face plate", (x, -1.433, 1.891), (0.537, 0.071, 1.192), rust, 0.012)
    for z in [1.39, 2.405]:
        for i in [-1, 1]:
            bolt((x + i * 0.189, -1.472, z), 0.046, None, gun, -Y, 2)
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
