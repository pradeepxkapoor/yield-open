"""Small balled-up fragments, grain and lint kicked into the air by each tear."""

stage("07   |   Air and debris")
rgd = np.random.default_rng(cfg["seed"] + 918)
lint = material("Window dust | amber glint", "f2ba66", 0.125, 0.38, 2.33)
litgrain = material("Window dust | ivory", "fff0c6", 0.11, 0.32, 4.8)


def fragments(n, atmos=False):
    def rng(lo, hi):
        return rgd.uniform(lo, hi, (n, 1))

    # Irregular, three-dimensional chips. Sample an ellipsoid around each axis.
    unit = np.array(
        [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]]
    )
    basepos = unit[None, :, :] + rgd.normal(0, 0.203, (n, 6, 3))
    radii = np.c_[rng(0.53, 1.91), rng(0.34, 1.17), rng(0.54, 1.34)]
    if atmos:
        labels = rgd.choice([2, 3, 4], n, p=[0.47, 0.32, 0.21])
        radius = 0.00094 + 0.0041 * rng(0, 1) ** 2
        pos = np.c_[rng(-3.5, 4.77), rng(-1.77, 4.3), rng(-2.9, 3.38)]
    else:
        labels = rgd.choice([0, 1, 2, 3, 4], n, p=[0.43, 0.25, 0.17, 0.09, 0.06])
        radius = (0.00154 + 0.015 * rng(0, 1) ** 4) * np.where(
            labels[:, None] > 1, 0.485, 1.0
        )
        width = rng(-W + 0.009, W - 0.009)
        born = 22.0 - unzip(width, 22.0) + rng(-0.13, 23.36)
        born[::4] = (
            np.asarray([failure(i % NCORE, NCORE) for i in range(len(born[::4]))])[
                :, None
            ]
            + rng(0.1, 1.3)[::4]
        )
        born[3::8] = 121.61 + rng(0, 1.9)[3::8]
        side = rgd.choice([-1, 1], n)
        pos = np.array(
            [
                P(int(sd), 0.005, float(y), -0.043, float(f))
                for sd, y, f in zip(side, width[:, 0], born[:, 0])
            ]
        )
    basepos *= radii[:, None, :] * radius[:, None, :]
    v = np.c_[rng(-0.048, 0.059), rng(-0.039, 0.043), rng(0.009, 0.068)]
    v[labels > 1, 2] *= 1.27
    axis = normalize(rgd.normal(0, 1, (n, 3)))[:, None, :]
    speed = rng(-0.33, 0.32)
    drag = rng(0.004, 0.026)
    pulse = rng(0, 2 * pi)

    def calc(f):
        if atmos:
            age = np.ones((n, 1)) * f
            size = 0.36 + 0.55 * (0.5 + 0.5 * np.sin(0.074 * f + pulse)) ** 2
            center = pos + v * age * 0.075
            center[:, 2] += (0.11 * np.sin(pulse + f * 0.068)).ravel()
        else:
            age = np.maximum(f - born, 0.0)
            age += max(f - 122, 0) * blend(122.0, 142.0, f) * 1.32
            size = blend(0.0, 1.12, age) * (1.0 - blend(31.0, 69.0, age))
            size *= blend(-0.01, 0.8, f - born)
            center = pos + v * (1.0 - np.exp(-drag * age)) / drag
            center[:, 2] -= (0.00083 * age**2)[:, 0]
            # On the covered part of the rim the crumbs skip along the belt.
            near = (
                (np.abs(center[:, 1]) < W)
                & (center[:, 0] > AXLE - 0.14)
                & (center[:, 0] < AXLE + RADIUS)
            )
            dz = np.minimum(np.maximum(0.0, center[:, 0] - AXLE), RADIUS)
            surf = np.sqrt(np.maximum(0.0, RADIUS**2 - dz**2)) - RADIUS + 0.012
            center[near, 2] = np.maximum(center[near, 2], surf[near])
        c = np.cos(age * speed)[:, :, None]
        d = np.sin(age * speed)[:, :, None]
        rot = (
            basepos * c
            + np.cross(axis, basepos) * d
            + axis * np.sum(axis * basepos, -1)[:, :, None] * (1 - c)
        )
        return center[:, None, :] + rot * np.maximum(0.0001, size[:, :, None])

    tri = np.array(
        [
            (0, 2, 4),
            (0, 4, 3),
            (0, 3, 5),
            (0, 5, 2),
            (1, 4, 2),
            (1, 3, 4),
            (1, 5, 3),
            (1, 2, 5),
        ]
    )
    faces = (tri[None, :, :] + 6 * np.arange(n)[:, None, None]).reshape(-1, 3)
    surface(
        "Mill dust" if atmos else "Carbon crumbs",
        calc,
        faces.tolist(),
        [inner, edge, web, lint, litgrain],
        np.repeat(labels, 8),
        smooth=False,
        frames=thread_frames if not atmos else RANGE,
    )


if not lite:
    fragments(526)
    if cfg["initial_dust"]:
        fragments(267, True)
