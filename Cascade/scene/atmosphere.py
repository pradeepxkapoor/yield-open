"""Localized volume scatter. Animate the density and expansion separately."""

stage("16   |   Fracture dust and steam")


def puffmat(tint, seed):
    m = bpy.data.materials.new("Iron and limestone • airborne dust")
    m.use_nodes = True
    v = addnode(m, "TexCoord", -1690, -80)
    tex = addnode(m, "TexNoise", -1310, -350)
    tex.inputs["Scale"].default_value = 4.461 + seed * 0.18
    tex.noise_dimensions = "4D"
    tex.inputs["W"].default_value = seed * 0.873
    tex.inputs["Roughness"].default_value = 0.68
    tex.inputs["Detail"].default_value = 4
    link(m, v, "Generated", tex, 0)
    dist = addnode(m, "VectorMath", -1310, 120)
    dist.operation = "DISTANCE"
    dist.inputs[1].default_value = (0.5, 0.5, 0.5)
    link(m, v, 0, dist, 0)
    rim = addnode(m, "MapRange", -1068, 145)
    rim.inputs[1].default_value = 0.10
    rim.inputs[2].default_value = 0.484
    rim.inputs[3].default_value = 1
    rim.inputs[4].default_value = 0
    link(m, dist, "Value", rim, 0)
    variation = ramp(m, tex, -220, [(0.335, 0.03), (0.49, 0.19), (0.61, 0.97)])
    mix = addnode(m, "Math", -280, -40)
    mix.operation = "MULTIPLY"
    link(m, variation, 0, mix, 0)
    link(m, rim, 0, mix, 1)
    vol = addnode(m, "VolumeScatter", -35, -206)
    vol.inputs["Color"].default_value = tint
    vol.inputs["Anisotropy"].default_value = 0.28
    gain = addnode(m, "Math", -146, 85)
    gain.operation = "MULTIPLY"
    link(m, mix, 0, gain, 0)
    link(m, gain, 0, vol, "Density")
    vol.inputs["Anisotropy"].default_value = 0.35
    if hasattr(m, "cycles"):
        m.cycles.volume_sampling = "DISTANCE"
    out = m.node_tree.nodes.get("Material Output")
    m.node_tree.links.remove(out.inputs["Surface"].links[0])
    link(m, vol, 0, out, "Volume")
    return m, gain.inputs[1], tex.inputs["W"]


puffs = [
    (0.58, (2.0, -0.816, -1.572), (0, 0.2, 1), (4.47, 3.572, 4.182), 1.12, 2.32),
    (
        0.632,
        (3.274, -0.908, -0.7),
        (1.28, -0.54, 1.348),
        (4.89, 3.204, 4.6),
        1.184,
        2.034,
    ),
    (
        0.71,
        (0.814, -1.498, -0.47),
        (-1.549, 0, 1.083),
        (4.234, 3.652, 3.134),
        0.811,
        2.373,
    ),
    (
        0.753,
        (4.752, -0.947, 0.27),
        (1.277, 0.049, 1.526),
        (3.831, 5.155, 4.561),
        0.764,
        2.786,
    ),
    (
        0.791,
        (0.023, -1.91, 0.721),
        (-2.097, 0.351, 1.436),
        (4.27, 2.354, 4.837),
        0.627,
        2.231,
    ),
    (
        0.894,
        (5.073, -1.127, 0.85),
        (2.254, 0.739, 1.251),
        (3.331, 2.324, 3.917),
        1.255,
        2.763,
    ),
    (
        0.999,
        (1.762, -3.739, -0.477),
        (-0.462, -1.063, 1.117),
        (3.903, 3.118, 2.527),
        0.555,
        1.821,
    ),
    (
        1.089,
        (2.413, -2.387, -0.911),
        (0.851, -0.228, 1.188),
        (5.495, 3.84, 2.251),
        0.486,
        2.477,
    ),
    (
        1.174,
        (-2.618, -2.05, -0.082),
        (-1.475, 0.048, 1.239),
        (3.84, 3.846, 5.147),
        0.934,
        2.79,
    ),
    (
        1.18,
        (4.822, -2.641, -0.74),
        (1.244, -1.13, 1.532),
        (4.234, 3.454, 3.267),
        0.731,
        2.951,
    ),
    (
        1.31,
        (1.171, 1.737, 0.45),
        (-0.47, 1.0, 2.147),
        (6.046, 4.113, 6.191),
        1.355,
        3.745,
    ),
    (
        1.487,
        (5.965, -1.347, 1.005),
        (0.609, -0.759, 1.356),
        (4.728, 3.348, 4.441),
        1.245,
        2.913,
    ),
    (
        1.617,
        (6.552, -3.552, 1.237),
        (0.376, -1.263, 0.837),
        (4.517, 2.831, 3.039),
        0.728,
        2.395,
    ),
    (
        1.731,
        (4.563, 2.289, 2.343),
        (0.771, 0.246, 2.744),
        (1.985, 1.151, 5.313),
        1.989,
        3.275,
    ),
    (
        1.91,
        (2.868, 2.037, 4.613),
        (-1.343, 0.316, 1.751),
        (4.892, 2.968, 6.227),
        1.384,
        4.026,
    ),
    (
        2.042,
        (0.373, -2.441, -1.715),
        (-1.352, 0.96, 1.59),
        (3.537, 3.397, 3.838),
        0.984,
        2.981,
    ),
    (
        2.207,
        (6.741, 2.644, 1.453),
        (-0.686, 1.175, 2.814),
        (6.093, 4.178, 4.825),
        1.346,
        3.39,
    ),
    (
        2.585,
        (4.605, -0.493, 0.015),
        (1.623, -0.811, 1.178),
        (4.201, 3.764, 4.395),
        1.165,
        3.386,
    ),
    (
        2.639,
        (1.165, -0.533, -1.496),
        (-0.991, -0.341, 1.376),
        (4.543, 3.837, 3.766),
        1.051,
        3.361,
    ),
    (
        2.656,
        (-2.395, -4.227, -1.724),
        (-0.284, -1.843, 1.234),
        (4.432, 2.54, 4.528),
        1.215,
        3.927,
    ),
    (
        2.699,
        (-0.083, -0.017, 0.324),
        (-0.655, 1.19, 1.183),
        (3.456, 2.924, 4.017),
        1.336,
        3.626,
    ),
    (
        2.823,
        (3.649, -4.762, -2.642),
        (0.984, -0.696, 1.872),
        (4.231, 4.564, 3.455),
        1.186,
        3.729,
    ),
    (
        2.937,
        (5.21, -1.61, -1.813),
        (-0.61, 0.81, 1.077),
        (5.416, 6.069, 4.81),
        0.82,
        3.704,
    ),
    (
        3.284,
        (2.911, -0.413, -2.144),
        (-1.02, -0.351, 1.046),
        (4.133, 3.361, 3.669),
        0.56,
        3.914,
    ),
]


def dust_pass(limit):
    for i in range(limit):
        st, pt, vel, extent, amt, life = puffs[i % len(puffs)]
        pt = V(pt)
        vel = V(vel)
        extent = V(extent)
        if i >= len(puffs):
            pt += V((U(-2, 2), U(-2, 2), U(-0.3, 1.612)))
            st += U(-0.15, 0.46)
            amt *= 0.77
        tint = (
            (0.694, 0.742, 0.787, 1.0)
            if i == 13
            else random.choice(
                [
                    (0.568, 0.467, 0.354, 1.0),
                    (0.564, 0.535, 0.478, 1.0),
                    (0.474, 0.313, 0.19, 1.0),
                ]
            )
        )
        m, density, drift = puffmat(tint, i)
        startpose = V((U(-0.3, 0.3), U(-0.34, 0.34), U(0, TAU)))
        puff = box("Steam" if i == 13 else "Concrete bloom", pt, (1.0, 1.0, 1.0), m)
        puff.visible_glossy = False
        for u, scale, gain in [
            (0, 0.004, 0),
            (0.031, 0.278, 0.939),
            (0.078, 0.577, 1.0),
            (0.167, 0.824, 0.813),
            (0.274, 0.96, 0.53),
            (0.471, 1.15, 0.327),
            (0.688, 1.28, 0.168),
            (0.875, 1.472, 0.06),
            (1.0, 1.577, 0),
        ]:
            dt = life * u
            f = frame_at(st + dt)
            if st + dt > TIME[-1]:
                f = N + (st + dt - TIME[-1]) / 0.042
            puff.rotation_euler = startpose + V((u * 0.31, u * 0.199, -u * 0.28))
            puff.location = (
                pt + vel * (1 - exp(-dt * 2.61)) + V((0.379, -0.12, 0.464)) * dt
            )
            puff.scale = extent * scale
            key(puff, f, "location", "rotation_euler", "scale")
            density.default_value = amt * gain
            drift.default_value = i * 0.873 + u * 0.824
            key(density, f, "default_value")
            key(drift, f, "default_value")
        if f < N:
            puff.scale = (0.0005,) * 3
            key(puff, f + 0.1, "scale")


if not lite:
    dust_pass(cfg["dust_count"])
