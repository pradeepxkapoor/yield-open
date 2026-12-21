"""The structural layer. Use two halves for every cord so the actual endpoints
coincide until that cord lets go. Free filaments lag the main cord and curl under
stored strain. This is a repeatable reduced model, not a material strength test.
"""

stage("06   |   Tensile layer")


def normalize(v):
    return v / np.maximum(1.0e-8, np.linalg.norm(v, axis=-1, keepdims=True))


def fibre_mesh(name, curve, tints, steps, segments, materials, frames):
    """Sweep a tapered tube around each sampled path."""
    count = len(tints)
    a = np.arange(segments) * TAU / segments
    basis = tiles(steps, segments, True, True)
    faces = (
        np.asarray(basis)[None, :, :]
        + np.arange(count)[:, None, None] * steps * segments
    ).reshape(-1, 4)
    mat = np.repeat(tints, len(basis))

    def frame(f):
        pts, r = curve(f)
        direction = normalize(np.gradient(pts, axis=1))
        q = np.cross(direction, np.asarray([0.036, 0.883, 0.451]))
        n = normalize(q)
        b = np.cross(direction, n)
        return pts[:, :, None, :] + r[:, :, None, None] * (
            n[:, :, None, :] * np.cos(a)[:, None]
            + b[:, :, None, :] * np.sin(a)[:, None]
        )

    return surface(name, frame, faces.tolist(), materials, mat, frames=frames)


NCORE = cfg["cords"]
rg0 = np.random.default_rng(cfg["seed"] + 742)
sites = np.linspace(-W + 0.026, W - 0.026, NCORE) + rg0.uniform(-0.009, 0.009, NCORE)
sockets = rg0.uniform(-0.091, -0.046, NCORE)
breaks = np.asarray([failure(i, NCORE) for i in range(NCORE)])
fractions = rg0.uniform(0.29, 0.715, NCORE)
size0 = rg0.uniform(0.0047, 0.0086, NCORE)
size0[round((NCORE - 1) * 0.384)] = 0.0146
# Sample more often during fracture. We only need one keyed shape for the hidden state.
thread_frames = (
    [1, 13, 19] + list(range(22, 149, 2)) + [149, 151, 154, 157, 160, 163, 166, 168]
)


def cables(side, fine):
    rg = np.random.default_rng(cfg["seed"] + side * 373 + int(fine) * 719)
    strands = cfg["filaments"] if fine else 3
    steps = 11 if fine else 20
    idx = np.repeat(np.arange(NCORE), strands)
    nu = np.tile(np.arange(strands), NCORE)
    n = len(idx)
    t = np.linspace(0, 1, steps)[None, :, None]

    def rnd(a, b):
        return rg.uniform(a, b, (n, 1, 1))

    def byrow(a, b):
        return rg.uniform(a, b, (NCORE, 1, 1))[idx]

    def per(a):
        return a[idx, None, None]

    y = sites[idx]
    z = sockets[idx]
    tint = rg.choice(
        4, n, p=[0.27, 0.43, 0.12, 0.18] if fine else [0.43, 0.35, 0.145, 0.075]
    )
    start = per(breaks) + rnd(-1.62, 0.54) if fine else per(breaks) - rnd(-0.27, 0.35)
    duty = per(fractions) if side < 0 else 1.0 - per(fractions)
    r0 = per(size0) * rnd(0.067, 0.189) if fine else per(size0) * rnd(0.42, 0.64)
    # Cords are centre-laid. Their constituent tows have real helical geometry.
    hphase = nu[:, None, None] * TAU / strands + byrow(-0.3, 0.3)
    helix = hphase + t * 2 * pi * byrow(1.13, 2.61) * (-side)
    loose = rnd(0.021, 0.066) if fine else rnd(0.002, 0.008)
    phase = byrow(-pi, pi)
    phase2 = rnd(0, TAU)
    throw = byrow(0.033, 0.299)
    bend = byrow(-0.114, 0.093)
    reach = byrow(0.102, 0.317) * (rnd(1.0, 1.95) if fine else rnd(0.88, 1.044))
    Yv = np.array([0.0, 1.0, 0.0])
    Zv = np.array([0.0, 0.0, 1.0])
    Xv = np.array([1.0, 0.0, 0.0])
    p0 = per(size0) * 0.43 * (np.cos(helix) * Yv + np.sin(helix) * Zv)
    # Extra flyaway ends become distinct as individual fibres snap.
    wisps = loose * (
        np.sin(phase2 + t * 5.72) * Zv
        + np.cos(phase2 - t * 3.63) * Yv
        + 0.36 * np.cos(phase2 + 4 * t) * Xv
    )
    v0 = rnd(-0.6, 0.82)
    kink = rnd(0.003, 0.019)

    def shape(f):
        a = coords(side, 0.042, y, z, f)[:, None, :]
        b = coords(-side, 0.042, y, z, f)[:, None, :]
        direction = (b - a) * duty
        age = f - start
        unpin = blend(0.0, 5.6, age)
        expose = blend(1.3, 14.0, unzip(y, f))[:, None, None]
        pull = np.minimum(1.0, np.maximum(age, 0.0) / 7.0)
        air = np.maximum(0, age)
        motion = phase + 0.147 * air - 1.92 * t
        amp = np.exp(-0.032 * air)
        flutter = amp * np.sin(motion)
        th = (
            np.maximum(0.0, (feed(f) + over(f) + 0.27 - AXLE) / RADIUS)
            if side > 0
            else 0.0
        )
        up = np.sin(th) * Xv + np.cos(th) * Zv
        along = np.cos(th) * Xv - np.sin(th) * Zv
        # A small proportion of free plies flare into the rim light.
        send = ((idx[:, None, None] * 37 + 7) % 13 < 3).astype(float)
        lead = -side * along * reach * (1.0 + send * 0.73)
        # Cord roots remain buried in the tear. Drag draws the released tips back.
        released = lead * t * (0.977 - 0.28 * np.sin(t * pi * 0.49) * amp)
        released += Yv * t**1.48 * (bend + 0.084 * flutter)
        released += (
            up
            * t**1.37
            * (
                throw * (0.57 + flutter)
                + 0.032 * np.sin(phase + 0.098 * f + 3 * t)
                - 0.107 * pull
            )
        )
        released += up * t**1.73 * send * (throw + 0.123 + 0.095 * flutter)
        released += (
            unpin
            * t**1.24
            * kink
            * (np.sin(t * 7.36 + phase) * Yv + np.cos(phase + t * 6.5) * up)
        )
        released += (
            side * 0.066 * amp * t * t * np.sin(air * 0.52 + phase + 1.54 * t) * Xv
        )
        if side < 0:
            released += blend(123, 142, f) * t * (0.34 * Xv + 0.19 * Zv)
        elif f > 122:
            released += blend(123, 150, f) * t * (-0.275 * along + 0.126 * up)
        attached = direction * t + (np.sin(t * pi) * 0.0065 * expose) * Zv
        center = a + attached * (1.0 - unpin) + unpin * released
        center += p0 * (1.0 + 0.56 * unpin * t**3) + wisps * t**1.86 * (
            0.055 * expose + 0.945 * unpin
        )
        center += v0 * t**4 * unpin * (0.065 if fine else 0.005) * up
        radius = r0 * (1.0 - (0.76 if fine else 0.56) * unpin * t**3.1)
        return center, radius[:, :, 0]

    ob = fibre_mesh(
        ("Return" if side < 0 else "Take-up")
        + (" | free filaments" if fine else " | laid cords"),
        shape,
        tint,
        steps,
        3 if fine else 5,
        cord_mats,
        thread_frames,
    )
    ob["cord_count"] = NCORE
    ob["strands_per_cord"] = strands


for sd in [-1, 1]:
    cables(sd, False)
    if not lite:
        cables(sd, True)
