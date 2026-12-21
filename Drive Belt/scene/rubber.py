"""True rib cross-section, two woven plies, torn lips and delaminating strips."""

stage("04   |   Moulded drive belt")


def band(side):
    n = cfg["ribs"]
    y0 = np.linspace(-W + 0.111, W - 0.111, 6 * n + 1)
    hem = np.array(
        [0.006, 0.016, 0.023, 0.036, 0.045, 0.059, 0.067, 0.076, 0.084, 0.096, 0.106]
    )
    y = np.r_[-W + hem, y0, W - hem[::-1]]
    # Slightly rounded shoulders and worn ridges, with fine valleys.
    g = (y - y0[0]) / (y0[-1] - y0[0]) * n
    ribs = np.where(
        abs(y) <= y0[-1], 0.0088 * (0.5 + 0.5 * np.cos(g * 2 * pi)) ** 4, 0.0
    )
    t = -ribs - 0.005 * blend(W - 0.022, W, y.__abs__())
    top = len(y)
    edge_y = np.array([W - 0.0015, W, W, W, W, W, W, W, W, W - 0.0015])
    edge_h = np.array(
        [-0.011, -0.017, -0.029, -0.036, -0.043, -0.089, -0.1, -0.107, -0.13, -0.136]
    )
    yy = np.r_[y, edge_y, y[::-1], -edge_y[::-1]]
    zz = np.r_[t, edge_h, -DEPTH - t[::-1] * 0.32, edge_h[::-1]]
    # Densest at the fracture. Extend beyond the field of view on both sides.
    u = np.unique(
        np.r_[
            0.0,
            0.014,
            0.029,
            0.053,
            0.078,
            0.109,
            0.15,
            0.21,
            0.279,
            0.36,
            0.43,
            np.linspace(0.481, 2.6, 23),
            np.linspace(2.73, 6, 22),
            np.linspace(6.25, 12.8, 25),
        ]
    )
    uq, yq = np.meshgrid(u, yy, indexing="ij")
    height = zz[None, :] + np.zeros_like(uq)
    gv = (
        height
        + 0.0011 * np.sin(11 * uq + 56 * yq)
        + 0.00068 * np.cos(1.46 * uq + 149 * yq)
    )
    gv += 0.0011 * np.sin(3 * uq - 32 * yq)
    # Successively shorter upper and lower lips leave an irregular dark cross section.
    exposed = np.exp(-uq * 8)

    def deform(f):
        a = blend(0, 11, unzip(yq, f))
        carry = 0.021 * np.sin(yq * 39 + 2.0) + 0.008 * np.sin(125 * yq)
        hh = gv + a * exposed * (
            0.022 * np.sin(yq * 20) * np.cos(yq * 37) + side * 0.017
        )
        rest_u = (
            uq
            + exposed
            * a
            * ((hh + 0.073) * (0.36 * np.cos(yq * 49) + 0.28) + carry)
            * side
        )
        return coords(side, rest_u, yq, hh, f)

    total = len(yy)
    faces = tiles(len(u), total, side < 0, True)
    c = []
    for j in range(total):
        ym = abs((yy[j] + yy[(j + 1) % total]) * 0.5)
        h = (zz[j] + zz[(j + 1) % total]) * 0.5
        margin = W - ym
        if j < top - 1:
            c.append(3 if 0.023 < margin < 0.036 or 0.059 < margin < 0.076 else 0)
        elif margin > 0.01:
            c.append(2)
        elif -0.043 <= h < -0.036 or -0.107 <= h < -0.100:
            c.append(4)
        else:
            c.append(2 if h > -0.029 or h < -0.118 else 1)
    codes = c * (len(u) - 1)

    # Cap against the matching underside, preserving the jagged outline.
    def addcap(ids):
        faces.append(tuple(ids if side > 0 else ids[::-1]))
        codes.append(1)

    bot = 2 * top + len(edge_y) - 1
    for j in range(top - 1):
        addcap([j, bot - j, bot - j - 1, j + 1])
    addcap(list(range(top - 1, top + len(edge_y) + 1))[::-1])
    addcap([bot] + list(range(bot + 1, total)) + [0])
    uv = np.stack([uq * side, yq + 0.51 * height], -1)
    ob = surface(
        ("Recoil" if side < 0 else "Driven") + " | ribbed carcass",
        deform,
        faces,
        [rubber, inner, edge, pigment, web],
        codes,
        uv,
    )
    for p in list(ob.data.polygons)[-top - 1 :]:
        p.use_smooth = False
    ob["nominal_width_mm"] = round(200 * W)
    ob["rib_count"] = cfg["ribs"]
    ob["side"] = side
    return ob


HALVES = [band(-1), band(1)]


def peeling(side):
    # Lifting slivers of the cover rubber. Hide the tongues within the carcass until the front reaches them.
    rg = np.random.default_rng(cfg["seed"] + 441 + side)
    count = 33
    rows = 12
    bands = 6
    j, t, d = np.meshgrid(
        np.arange(count),
        np.linspace(0, 1, rows),
        np.array([-1.0, 0.0, 1.0, 1.0, 0.0, -1.0]),
        indexing="ij",
    )

    def vari(lo, hi):
        return rg.uniform(lo, hi, (count, 1, 1))

    upper = np.asarray([1.0 if n % 5 else -1.0 for n in range(count)])[:, None, None]
    y0 = (
        (np.arange(count)[:, None, None] + vari(0.12, 0.88)) / count * 2 * (W - 0.033)
        - W
        + 0.033
    )
    width = vari(0.032, 0.121)
    length = vari(0.157, 0.485)
    lift = vari(0.053, 0.156)
    delta = vari(0.018, 0.117)
    warp = vari(-0.47, 0.42)
    phase = vari(0, pi * 2)
    y = (
        y0
        + d * width * (1.0 - 0.65 * t**4) * (1.0 + 0.089 * np.sin(13 * t + phase))
        + 0.048 * t * warp
    )
    a = np.broadcast_to(np.array([0, 0.004, 0, -0.011, -0.014, -0.011]), d.shape)

    def sample(f):
        age = unzip(y0, f)
        p = blend(-3.0, 14.0, age)
        u = (
            length * (1.0 - t)
            - p * delta * t**1.8
            + (0.042 - 0.01 * np.sin(phase)) * t * (1 - p)
        )
        z = -0.019 + (0.008 + 0.004 * np.sin(phase + t * 9)) * p * t
        z += (
            p
            * t**1.52
            * (
                lift * (1 + 0.23 * np.sin(0.32 * f + phase + 3 * t))
                + 0.016 * np.sin(25 * y + phase)
                + warp * d * 0.035
            )
        )
        z += a
        pos = coords(side, u, y, np.where(upper > 0, z, -DEPTH - z), f)
        return pos

    faces = []
    codes = []
    for i in range(count):
        for k, q in enumerate(tiles(rows, bands, side * upper[i, 0, 0] > 0, True)):
            faces.append(tuple(v + i * rows * bands for v in q))
            codes.append(0 if k % 6 < 2 else 1)
        for k in (0, rows - 1):
            faces.append(tuple((i * rows + k) * bands + j for j in range(bands)))
            codes.append(1)
    uv = np.stack((side * (length * (1 - t)), y), -1)
    surface(
        ("Inboard" if side < 0 else "Outboard") + " | lifting lips",
        sample,
        faces,
        [rubber, inner],
        codes,
        uv,
    )


for side in (-1, 1):
    peeling(side)
