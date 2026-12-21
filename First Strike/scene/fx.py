stage("09   |   Iron splinters, shorn bolts and sparks")
if not lite:
    # Transverse through bolts spin out of their seats on the front face.
    for idx, (x, z) in enumerate(
        [(-0.367, 1.083), (0.347, 1.205), (-0.265, 1.92), (0.362, 1.908)]
    ):
        boltgroup = obj("Freed stud", pt=br.location + V((x, -0.716, z)))
        cyl("Thread root", (0, 0.171, 0), 0.049, 0.371, gun, 0.003, boltgroup, Y, 24)
        cyl(
            "Pressure washer",
            (0, -0.018, 0),
            0.108,
            0.024,
            nickel,
            0.003,
            boltgroup,
            Y,
            36,
        )
        cyl("Bolt head", (0, -0.075, 0), 0.083, 0.102, gun, 0.005, boltgroup, Y, 6)
        cyl("Cupped end", (0, -0.128, 0), 0.043, 0.007, iron, 0.002, boltgroup, Y, 24)
        line(
            "Thread helix",
            [
                (0.049 * cos(i * 0.6), 0.098 + i * 0.0016, 0.049 * sin(i * 0.6))
                for i in range(162)
            ],
            0.0051,
            nickel,
            boltgroup,
            1,
        )
        schedule(
            boltgroup,
            0.068 + idx * 0.012,
            (U(-2, 3), U(-7.6, -4.5), U(2.0, 5.2)),
            (U(-14, 11), U(-12, 9), U(-24, 22)),
            9.81,
            1.346,
            0.03,
        )

    # Sleeve metal flakes with irregular facets
    def flake(r, m, n):
        vs = [
            (-r, -r * 0.38, -r * 0.06),
            (r * 0.86, -r * 0.45, 0),
            (r * 0.5, r * 0.54, r * 0.12),
            (-r * 0.36, r * 0.57, -r * 0.045),
            (-r * 0.3, r * 0.03, r * 0.42),
            (0, 0, -r * 0.35),
        ]
        fs = [(j, (j + 1) % 4, 4) for j in range(4)] + [
            ((j + 1) % 4, j, 5) for j in range(4)
        ]
        return mesh(n, vs, fs, m)

    for mode, count, m in [
        ("micro", 590, glass),
        ("iron", 156, cut),
        ("spark", 394, spark),
        ("speck", 341, glint),
    ]:
        flakes = [
            flake(1, mat, mode)
            for mat in (
                [m, nickel, glass, m]
                if mode == "micro"
                else [m, green, cut, oldgold]
                if mode == "iron"
                else [sparkhot, spark, spark]
                if mode == "spark"
                else [m, glass, glass]
            )
        ]
        for k in range(count):
            if mode in ("micro", "speck"):
                a = U(0, TAU)
                r = U(0.01, 0.85)
                start = ptguard(cos(a) * r, sin(a) * r)
                dr = U(0.1, 1.35)
                v = V((U(3, 12), U(-7.1, 2.5) + cos(a) * 2, U(-4, 7.8) + sin(a) * 3.46))
                if k % 3:
                    start -= Y * U(0.32, 0.76)
                    v = V((U(3, 10), U(-12.7, -4.44), U(-7.9, 10.4)))
                t = U(0.006, 0.026) + 0.002 * r
                life = U(0.25, 0.95)
                size = U(0.006, 0.036) if mode == "micro" else U(0.003, 0.011)
                drag = U(0.83, 3.38)
            elif mode == "spark":
                a = U(-1.9, 1.8)
                start = V((-2.545, -0.412, 4.23)) + V(
                    (U(-0.038, 0.04), U(-0.037, 0.07), U(-0.16, 0.18))
                )
                if k % 2:
                    start += V((-0.745, -0.834, 0.109))
                t = U(0.073, 0.248) if k < 296 else U(0.329, 0.59)
                if k >= 296:
                    start.z -= (t - 0.2) ** 2 * 4.4
                v = V(
                    (
                        U(-6.25, 4.2),
                        U(-10.0, -3.81),
                        U(-8.83, -0.3) if k % 4 else U(0.31, 4.3),
                    )
                )
                life = U(0.049, 0.24)
                size = U(0.0044, 0.0115)
                drag = U(1.6, 3.2)
            else:
                start = br.location + V(
                    (U(-0.5, 0.42), U(-0.61, 0.15), 1.069 + U(-0.094, 0.091))
                )
                t = U(0.074, 0.119)
                v = V((U(-3.7, 5.8), U(-6.4, 0.55), U(-3.4, 5.77)))
                life = 2
                size = 0.006 + 0.116 * R() ** 3
                drag = U(0.28, 1.3)
            it = obj(mode, random.choice(flakes), start, (U(0, 6), U(0, 6), U(0, 6)))
            it.scale = (size * U(0.74, 1.3), size, size * 0.6)
            if mode == "spark":
                it.scale = (U(0.027, 0.141), size * 1.52, size * 1.51)
                it.rotation_euler = X.rotation_difference(v.normalized()).to_euler()
            schedule(
                it,
                t,
                v,
                (0, 0, 0) if mode == "spark" else (U(-26, 26), U(-33, 33), U(-26, 26)),
                9.81,
                1.29 if v.y < -3.6 else -3.34,
                drag,
                life,
                mode,
            )
    # Floating dust is distributed through the light, never attached to the lens.
    motes = obj("Fine particles in sunlight")
    grit = flake(1, material("Dust • amber", "ddbc86", 0, 0.6, 0.51), "Dust")
    for k in range(640):
        loc = V((U(-8.5, 9), U(-6.1, 6), U(1.3, 11.6)))
        it = obj("Dust", grit, loc, (U(0, 5), U(0, 6), U(0, 6)), motes)
        it.scale = V((1, 1, 1)) * U(0.001, 0.008)
    key(motes, 1, "location")
    motes.location += V((0.33, 0.12, -0.42))
    key(motes, N, "location")
