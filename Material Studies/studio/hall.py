from forge import *


def drills(w, c, R, rad, n, r, b=0, mode=0, detail=1, phase=0):
    for j in range(n):
        a = phase + TAU * j / n
        q = np.array(c) + R @ V(rad * cos(a), rad * sin(a), 0)
        z = R[:, 2]
        d = R @ rz(a * 2.3)
        if detail > 0:
            w.cyl(q, r * 1.39, r * 0.29, IRON if mode == 0 else BLACK, b, R, 20)
        w.cyl(
            q + z * r * 0.39,
            r,
            0.78 * r,
            BRASS if mode == 1 else STEEL if mode == 0 else DULL,
            b,
            d,
            6,
        )
        if detail > 0:
            w.cyl(q + z * r * 0.789, r * 0.424, r * 0.025, RUBBER, b, d, 6)


def knurl(w, c, r, h, n, mat, b=0, R=E, th=0.003, wid=0.002):
    for j in range(n):
        k = R @ rz(j * TAU / n)
        w.box(np.array(c) + r * k[:, 0], (th, wid, h), mat, b, k)


def stage(w, style=0, scale=1.0, desk=True):
    # All test stands share a single instrument shop. Set dressing surrounds the camera.
    w.kind = style
    rg = np.random.default_rng(233)
    w.scale = scale
    w.haze = 0.037
    w.env = 0.22
    w.ambient = [0.31, 0.387, 0.474]
    w.bounce = 0.082
    w.fogcol = [0.034, 0.049, 0.063]
    w.grade = [1.02, 1.0, 0.963]
    w.noise = 0.84
    w.contrast = 1.047
    s = scale
    if desk:
        w.cyl([0, 0, -0.111], 2.96, 0.222, FLOOR, s=192, bevel=0.038)
        w.tube([0, 0, -0.064], 2.99, 2.94, 0.047, BRASS, s=192, bev=0.01)
        w.cyl([0, 0, -0.4], 2.68, 0.44, IRON, s=160)
        for r in (1.11, 1.126, 1.915, 1.918, 2.3, 2.655, 2.69):
            w.ring(
                [0, 0, -0.0015], r, 0.0024, BLACK if r < 2.29 else BRONZE, s=240, tube=6
            )
        for j in range(24):
            a = j * TAU / 24
            k = rz(a)
            p = k[:, 0] * 2.25
            w.cyl(p + V(0, 0, -0.0003), 0.036, 0.002, RUBBER, s=24)
            w.cyl(p + V(0, 0, 0.0005), 0.027, 0.002, DULL, s=6)
            for r in [1.25, 1.3]:
                w.cyl(r * k[:, 0], 0.013, 0.001, BLACK, s=18)
            if j % 3 == 0:
                w.box(k[:, 0] * 2.05, (1.77, 0.006, 0.001), BLACK, R=k)
        w.box([0, 0, -1.16], (42, 42, 0.16), TILE)
    else:
        w.box([0, 0, -0.16 * s], (60 * s, 60 * s, 0.32 * s), TILE)
    # A deep industrial light well, with bays, dark girders and overhead pipes.
    for j in range(4):
        R = rz(j * pi / 2)

        def point(x, y, z):
            return (R @ V(x, y, z)) * s

        def box(x, y, z, dx, dy, dz, m, par=0):
            return w.box(point(x, y, z), V(dx, dy, dz) * s, m, R=R, par=par)

        def rod(u, v, r, m, seg=9):
            w.rod(point(*u), point(*v), r * s, m, s=seg)

        dist = [9.5, 11.2, 12.8, 9.3][j]
        box(0, dist + 0.15, 3.8, 28, 0.24, 11, DEEP)
        for k in range(-5, 6):
            x = k * 2.45
            y = dist - 0.1
            box(x, y - 0.24, 3.73, 0.123, 0.34, 10, IRON)
            box(x, y - 0.45, 3.73, 0.245, 0.106, 10, BLACK)
            box(x, y - 0.52, 0.58, 0.305, 0.125, 2.5, GRID)
            if (j + k) % 3:
                box(x, y - 0.552, 1.97, 0.26, 0.14, 0.21, PAINT)
            if j != 2 and k % 5 != 1:
                brightness = [0.19, 0.38, 0.092, 0.22][j] * rg.uniform(0.36, 1.32)
                islit = (j == 0 and k in (-2, 1)) or (j == 3 and k == 2)
                panel = DAY if islit or j == 1 or k % 4 == 1 else GRID
                box(x + 1.226, y - 0.009, 4.296, 2.18, 0.055, 3.94, panel, brightness)
                for kx in range(1, 8):
                    box(x + kx * 2.45 / 8, y - 0.063, 4.37, 0.032, 0.053, 4.1, BLACK)
                for kz in range(7):
                    box(
                        x + 1.23,
                        y - 0.074,
                        2.335 + kz * 0.65,
                        2.39,
                        0.044,
                        0.046,
                        BLACK,
                    )
            # Distant controls and tiny practical lights
            if rg.random() < 0.68:
                a = rg.uniform(0.19, 0.85)
                z = rg.uniform(-0.33, 1.33)
                box(x + 0.81, y - 1.42, z, 0.77, 0.65, 1.52, IRON)
                box(x + 0.81, y - 1.772, z + 0.35, 0.631, 0.08, 0.38, BLACK)
                for n in range(4):
                    if rg.random() < 0.65:
                        rod(
                            [x + 0.611 + n * 0.137, y - 1.85, z + 0.414],
                            [x + 0.611 + n * 0.137, y - 1.88, z + 0.414],
                            0.031,
                            rg.choice([LAMP, STREAK, GLIMMER, BLACK]),
                            12,
                        )
            if rg.random() < 0.65:
                k1 = rg.uniform(-0.36, 0.36)
                z = rg.uniform(0.14, 2.4)
                box(x + k1, y - 0.68, z, 0.137, 0.18, 1.41, IRON)
                box(
                    x + k1,
                    y - 0.78,
                    z,
                    0.042,
                    0.036,
                    1.33,
                    rg.choice([WARM, GLIMMER, COOL, DAY]),
                )
            for m in range(3):
                d = rg.uniform(-0.25, 0.25)
                rod(
                    [x + 0.42 * m - 0.3, y - 1 + d, rg.uniform(-1.25, 0.11)],
                    [x + 0.42 * m - 0.3, y - 1 + d, 7.32],
                    rg.uniform(0.021, 0.103),
                    rg.choice([IRON, BLACK, BRONZE]),
                )
            if k % 2 == 0:
                rod([x, y - 0.6, 2.3], [x + 2.45, y - 0.6, 6.37], 0.052, BLACK)
                rod([x, y - 0.6, 6.37], [x + 2.45, y - 0.6, 2.3], 0.052, BLACK)
            if j == 2 and k % 2 == 0:
                box(x + 0.12, y - 0.55, 2.4, 1.46, 0.021, 4.35, DAY, 0.27)
        for z in [-0.55, 0.02, 0.124, 1.82, 2.12, 2.2, 6.25, 7.7]:
            box(0, dist - 0.73, z, 25, 0.18, 0.117, IRON)
        for m in range(7):
            rod(
                [-12, dist - 1.26 - m * 0.19, 6.6 + (m % 2) * 0.29],
                [12, dist - 1.26 - m * 0.19, 6.6 + (m % 2) * 0.29],
                rg.uniform(0.027, 0.119),
                IRON,
            )
        for k in range(-2, 3):
            p = point(k * 3.2, dist - 2.0, 3.66 + rg.random() * 1.4)
            w.rod(p, p + s * Z * 3.5, 0.017 * s, IRON)
            w.lathe(
                p,
                [
                    (0.36 * s, 0),
                    (0.346 * s, 0.06 * s),
                    (0.18 * s, 0.201 * s),
                    (0.14 * s, 0.28 * s),
                    (0.01 * s, 0.28 * s),
                ],
                BLACK,
                s=32,
            )
            w.cyl(
                p - Z * 0.01 * s,
                0.303 * s,
                0.025 * s,
                WARM if (j + k) % 2 == 0 else GLIMMER,
                s=32,
            )
    w.box([0, 0, 8.36 * s], (28 * s, 28 * s, 0.48 * s), DEEP)
    for j in range(-4, 5):
        w.box([j * s * 2.5, 0, 7.4 * s], (0.146 * s, 22 * s, 0.5 * s), IRON)
        w.box([0, j * s * 2.5, 7.1 * s], (22 * s, 0.147 * s, 0.25 * s), IRON)
        if j % 2 == 1:
            w.box(
                [j * 2.5 * s, 0, 7.12 * s],
                (0.22 * s, 10 * s, 0.048 * s),
                DAY,
                par=0.012,
            )
    # Black flats with warm, narrow reflected strips just outside the hero framing.
    for sign in (-1, 1):
        for y, h, m in [
            (-0.91, 2.12, DAY),
            (0.6, 1.63, IRON),
            (1.16, 2.34, WARM),
            (1.39, 2.15, BLACK),
            (1.52, 2.9, COOL),
        ]:
            w.box(
                [sign * 5.24 * s, y * s, 1.76 * s],
                (0.074 * s, s * (0.34 if m == DAY else 0.111), h * s),
                m,
            )
    # Sparse airborne motes catch light in and out of focus.
    w.motes([0, 1, 1.76 * s], [8 * s, 6 * s, 3.98 * s], 2100, 0.00131 * s, GLIMMER)
    w.motes([0, 1, 2.5 * s], [11 * s, 9 * s, 5 * s], 2000, 0.0031 * s, IRON)


def riglight(w, aim=(0, 0, 0.9), amp=1.0, sz=1.0, warm=1.0):
    a = np.array(aim)
    w.area(
        a + V(-1.76, 0.69, 2.08) * sz,
        a,
        1.83 * sz,
        1.48 * sz,
        15.0 * amp,
        (0.79, 0.918, 1.0),
    )
    w.area(
        a + V(1.65, 1.37, 0.93) * sz,
        a,
        0.49 * sz,
        1.83 * sz,
        23.0 * amp * warm,
        (1.0, 0.573, 0.267),
    )
    w.area(
        a + V(0.88, -2.05, 0.92) * sz,
        a,
        0.42 * sz,
        1.12 * sz,
        3.5 * amp,
        (0.94, 0.95, 1),
    )
    w.area(
        a + V(-0.36, 2.07, 0.38) * sz,
        a,
        1.73 * sz,
        0.157 * sz,
        9.6 * amp,
        (0.42, 0.759, 1.0),
    )


def rig_base(w, r=0.9, detail=True, height=0.16):
    h = height
    w.cyl([0, 0, h * 0.36], r, h * 0.72, IRON, s=164, bevel=0.036)
    w.cyl([0, 0, h * 0.68], r * 0.974, h * 0.215, BRONZE, s=164, bevel=0.007)
    w.cyl([0, 0, h * 0.873], r * 0.957, h * 0.254, BLACK, s=164, bevel=0.0095)
    w.ring([0, 0, h * 0.48], r, 0.0041, STEEL, s=164)
    w.ring([0, 0, h * 0.424], r, 0.0027, BLACK, s=164)
    w.cyl([0, 0, h - 0.003], r * 0.799, 0.0135, FLOOR, s=164, bevel=0.005)
    if detail:
        drills(w, [0, 0, h], E, r * 0.874, 18, 0.021)
        knurl(w, [0, 0, h * 0.35], r, 0.03, 192, BLACK, th=0.0027, wid=0.0087)


def glass_support(w):
    rig_base(w, 0.92)
    # A collet with radial machine marks and a porcelain isolator.
    w.tube([0, 0, 0.953], 0.688, 0.563, 0.078, BLACK, s=320, bev=0.006)
    w.tube([0, 0, 0.953], 0.694, 0.687, 0.03, BRASS, s=320, bev=0.002)
    w.tube([0, 0, 0.919], 0.682, 0.572, 0.03, IRON, s=320, bev=0.005)
    w.tube([0, 0, 0.990], 0.614, 0.558, 0.02, RUBBER, s=320, bev=0.001)
    w.tube([0, 0, 0.995], 0.66, 0.619, 0.013, DULL, s=320, bev=0.002)
    w.ring([0, 0, 0.992], 0.671, 0.003, BRASS, s=320)
    for z in [0.936, 0.945, 0.963, 0.97]:
        w.ring([0, 0, z], 0.691, 0.0018, BLACK, s=320, tube=6)
    drills(w, [0, 0, 1.001], E, 0.64, 20, 0.0105, detail=1, phase=0.05)
    for j in range(120):
        a = j * TAU / 120
        d = rz(a)
        b = 0.016 if j % 10 == 0 else 0.009 if j % 5 == 0 else 0.005
        w.box(d[:, 0] * (0.681 - b * 0.5) + 0.9923 * Z, (b, 0.0017, 0.0009), STEEL, R=d)
    for a in [pi * 0.035, pi * 0.49, pi * 0.96, pi * 1.45]:
        c = V(0.64 * cos(a), 0.64 * sin(a), 0)
        if a > pi * 1.3:
            continue
        w.cyl(c + Z * 0.535, 0.056, 0.755, STEEL, s=64, bevel=0.006)
        for z, h, r, m in [
            (0.224, 0.13, 0.084, BLACK),
            (0.228, 0.028, 0.086, BRASS),
            (0.301, 0.03, 0.066, DULL),
            (0.85, 0.148, 0.086, BLACK),
            (0.873, 0.029, 0.087, BRONZE),
            (0.781, 0.043, 0.067, IRON),
            (0.554, 0.08, 0.0569, BLACK),
        ]:
            w.cyl(c + Z * z, r, h, m, s=48, bevel=0.005)
        for z in np.arange(0.792, 0.845, 0.009):
            w.ring(c + Z * z, 0.085, 0.002, BALL, s=48, tube=5)
        for z in np.arange(0.32, 0.413, 0.012):
            w.ring(c + Z * z, 0.056, 0.00185, IRON, s=42, tube=5)
        for z in np.arange(0.61, 0.744, 0.01):
            w.ring(c + Z * z, 0.056, 0.0018, DULL, s=36, tube=5)
        w.ring(c + Z * 0.739, 0.056, 0.003, PAINT, s=64)
        for k in [0, 1]:
            p = c + V(0.057 * (2 * k - 1), 0, 0.224)
            w.rod(p, p + 0.055 * V(2 * k - 1, 0, 0), 0.019, BRASS, s=6)
        w.tube(c + Z * 0.186, 0.113, 0.08, 0.054, DULL, s=64, bev=0.005)
        drills(w, c + Z * 0.209, E, 0.097, 8, 0.009)
    w.cyl([0, 0, 0.17], 0.476, 0.022, BLACK, s=164, bevel=0.009)
    w.cyl([0, 0, 0.183], 0.362, 0.012, RUBBER, s=164, bevel=0.005)
    w.tube([0, 0, 0.184], 0.410, 0.395, 0.01, BRASS, s=164, bev=0.003)
    for r in [0.116, 0.202, 0.294]:
        w.ring(Z * 0.189, r, 0.0011, DULL, s=160, tube=6)
