"""Closed oil surfaces. A finite pressure pulse disperses into sheets, threads and ballistic beads.

The surface follows a directed stream rather than a voxel bake. Distances are
decimetres and the interpolated launch clock runs in physical seconds. Shapes
are native absolute keys. No frame handlers or external caches are needed.
"""

stage("08   |   Oil")
oil = material("Light through oil", "ffdb86", 0.0, 0.029)
sh = oil.node_tree.nodes.get("Principled BSDF")
sh.inputs["Transmission Weight"].default_value = 0.993
sh.inputs["IOR"].default_value = 1.471
sh.inputs["Coat Weight"].default_value = 0.118
sh.inputs["Coat Roughness"].default_value = 0.028
vol = addnode(oil, "VolumeAbsorption", -150, -483)
vol.inputs["Color"].default_value = color("ffc35b")
vol.inputs["Density"].default_value = 8.25
link(oil, vol, 0, oil.node_tree.nodes.get("Material Output"), "Volume")
E = np.array([1.769, -0.058, -2.554])
VEL = np.array([11.04, -4.96, 10.2])
G = np.array([0, 0, -98.1])


def time_at(f):
    return float(
        smoothpath(
            [
                [1, -0.036],
                [24, -0.011],
                [34, 0.0],
                [52, 0.020],
                [93, 0.060],
                [118, 0.078],
                [143, 0.089],
                [168, 0.098],
            ],
            f,
        )[0]
    )


def flight(dt, v=VEL, start=E):
    d = np.asarray(dt)[..., None]
    return start + d * (v + 0.5 * G * d)


def hero(f):
    a = max(time_at(f), 0.0)
    return flight(a) + np.array([0.0, -0.011, 0.022]) * np.sin(a * 34.4)


def unit(m):
    return m / np.maximum(1e-9, np.linalg.norm(m, axis=-1, keepdims=True))


def deform(label, fun, faces, frames, mat=oil):
    # Freeze absolute shapes sampled on a constant interval in film frames.
    data = fun(frames[0]).reshape((-1, 3))
    ob = make(label, data, faces, mat, sm=True)
    ob.visible_shadow = False
    ob["fluid"] = "loft"
    for i, f in enumerate(frames):
        k = ob.shape_key_add(name="Moment %03d" % f, from_mix=False)
        if i == 0:
            ob.data.shape_keys.use_relative = False
        k.interpolation = "KEY_LINEAR"
        pts = np.ascontiguousarray(fun(f), dtype=np.float32)
        k.data.foreach_set("co", pts.ravel())
        track = ob.data.shape_keys
        track.eval_time = k.frame
        key(track, f, "eval_time")
    return ob


def loft_faces(n, q):
    # Right handed frame and closed cross sections.
    faces = []
    for i in range(n - 1):
        for j in range(q):
            a = i * q + j
            b = i * q + (j + 1) % q
            faces.append((a, b, b + q, a + q))
    faces += [tuple(reversed(range(q))), tuple(range((n - 1) * q, n * q))]
    return faces


sq = lambda t: np.sin(np.pi * np.clip(t, 0, 1)) ** 0.5
hold = (cfg["viscosity"] - 5) * 1.91


def strand(num, vel, delta, thick, birth, cut, drift, phase, sheet=0):
    # The twist is built from the tangent of the jet. Leading edge is
    # attached to the large, nearly spherical drop until the neck thins.
    rows = 85 if sheet else 51
    cols = 20 if sheet else 10
    u = np.linspace(0, 1, rows)
    a = np.arange(cols) * TAU / cols
    C = np.cos(a)[None, :, None]
    S = np.sin(a)[None, :, None]
    src = E + delta
    v = np.array(vel)

    def section(f):
        t = max(0.00005, time_at(f) - time_at(birth))
        on = ease(birth - 1, birth + 14, f)
        off = ease(cut + hold, cut + 32 + hold, f)
        rec = ease(cut + hold - 6, cut + hold + 16, f)
        end = t * (1.0 - rec * 0.29 - off * 0.289)
        start = max(0, t - time_at(cut + 42) + time_at(birth)) * 0.92
        tau = start + (end - start) * u
        centre = flight(tau, v, src)
        amplitude = (0.15 + 0.85 * min(1, t * 17)) * np.sin(u * pi)
        p = phase - 94 * tau + f * 0.0464
        centre[:, 0] += drift * amplitude * 0.013 * np.sin(p + u * 11)
        centre[:, 1] += amplitude * (
            0.023 * np.sin(p + 8.0 * u) * drift - 0.015 * np.cos(p * 2.59)
        )
        centre[:, 2] += (
            amplitude
            * (0.049 * np.cos(phase + u * 10.0 - f * 0.053) + 0.016 * np.sin(p * 2.4))
            * drift
        )
        if num == 0:
            centre += np.array([0.0, -0.011, 0.022]) * np.sin(tau[:, None] * 34.4)
        tangent = unit(np.gradient(centre, axis=0))
        right = unit(np.cross(tangent, [0.0, -1, 0]))
        up = unit(np.cross(tangent, right))
        theta = (
            phase
            + 0.982 * np.sin(u * 6.0 + p * 0.33)
            + 0.34 * np.sin(p * 1.18 + u * 6.12)
        )
        if sheet:
            theta = (
                0.24
                + 0.89 * np.sin(phase + u * 8 + t * 23.5)
                + 0.222 * np.sin(p + u * 17)
            )
        cosa = np.cos(theta)[:, None]
        sina = np.sin(theta)[:, None]
        side = right * cosa + up * sina
        normal = -right * sina + up * cosa
        # Bulges travel away from the sealing ring. The ends taper at breakup.
        ripple = (
            0.947
            + 0.155 * np.cos(27 * u - f * 0.186 + phase)
            + 0.053 * np.sin(61 * u + phase - f * 0.11)
        )
        radius = (
            thick
            * ripple
            * (1 - 0.52 * u)
            * (1 + np.exp(-(((u - 0.967) / 0.039) ** 2)) * 1.77)
        )
        radius *= 1 - 0.94 * ease(cut - 17 + hold, cut + hold, f) * np.exp(
            -(((u - 0.838) / 0.06) ** 2)
        )
        if sheet:
            radius *= 0.904 + 0.141 * np.sin(36 * u + 3.1 * p)
            width = radius * (
                0.77
                + sheet
                * (1.94 + np.sin(14 * u - 2 * phase + f * 0.112))
                * sq(u) ** 0.913
            )
            height = radius * (1.02 - 0.519 * sq(u))
        else:
            width = radius * (1.1 + 0.28 * np.cos(9 * u + p))
            height = radius
        mask = (
            np.sqrt(np.clip((1.0 - u) * 31, 0.0001, 1))
            * max(0.001, on)
            * (1.0 - off * 0.86)
        )
        if start > 0.00015:
            mask *= np.sqrt(np.clip(u * 19, 0.001, 1.0))
        height = (height * mask)[:, None, None]
        width = (width * mask)[:, None, None]
        ripple = np.sin(16 * u[:, None, None] + phase + S * 5.2 - 0.085 * f)
        return (
            centre[:, None, :]
            + side[:, None, :] * width * C * (1.0 + 0.073 * ripple)
            + normal[:, None, :] * height * (S * (1.0 + 0.31 * C**4) + 0.22 * ripple)
        )

    end = min(N, cut + 38)
    frames = list(range(birth - 2, end + 1, 3))
    ob = deform(
        "Oil fan" if sheet else "Oil filament", section, loft_faces(rows, cols), frames
    )
    ob["detach_frame"] = cut
    reveal(ob, birth - 1)
    if end < N:
        key(ob, end - 6, "scale")
        ob.scale = (0.00001, 0.00001, 0.00001)
        ob.location = V(E)
        key(ob, end, "scale", "location")
        ob.location = (0, 0, 0)
        key(ob, end - 6, "location")
    return ob


# main stream with a wet, thick leading edge and a second departing sheet
strand(0, VEL, [0.0, 0.0, 0.0], 0.025, 34, 107, 1.0, 0.183, 1.04)
strand(1, [9.8, -6.04, 8.5], [0.013, -0.004, -0.016], 0.0167, 36, 102, 0.76, 2.14, 1.18)
strand(2, [7.21, -4.31, 11.65], [0, 0.007, 0.014], 0.0116, 39, 82, 1.32, -1.3, 0.43)
for i in range(14):
    v = VEL * np.array([U(0.39, 1.19), U(0.32, 1.91), U(0.37, 1.24)])
    strand(
        i + 3,
        v,
        [U(-0.014, 0.012), -0.003, U(-0.031, 0.021)],
        U(0.00127, 0.0061),
        random.randrange(34, 57),
        random.randrange(78, 134),
        U(0.56, 1.72),
        U(0, TAU),
    )
# A slower leak clings to the back of the ferrule and falls under gravity.
strand(
    91, [0.414, -0.65, -1.61], [0.009, -0.021, -0.045], 0.018, 36, 121, 0.26, 1.3, 0.625
)


def single(n, p, r, mat, seg=32, lat=16):
    ob = sphere(n, p, r, mat, None, seg, lat)
    ob.visible_shadow = False
    return ob


bigdrop = single("Catching the wheel", E, 0.072, oil, 112, 72)
bigdrop["fluid"] = "hero"
for f in range(30, N + 1):
    a = time_at(f)
    u = ease(36, 67, f)
    q = V((VEL + G * a).tolist()).to_track_quat("Z", "Y")
    k = 0.018 + 0.982 * ease(34, 66, f)
    h = (0.67 + 0.33 * ease(42, 79, f)) * (
        1.38 + 0.32 * sin(f * 0.149) - 0.39 * ease(108, 156, f)
    )
    h = max(0.89, h)
    bigdrop.rotation_mode = "QUATERNION"
    bigdrop.rotation_quaternion = q
    bigdrop.location = hero(f)
    bigdrop.scale = V((1.0 / sqrt(h), 0.956 / sqrt(h), h)) * k
    key(bigdrop, f, "scale", "location", "rotation_quaternion")
reveal_frames = (34, 106, 147)
# Fine droplets stretch in the direction of travel and return toward a sphere.
stage("09   |   Spray and beads")
template = single("Satellite surface", (0, 0, -61), 1, oil, 14, 8)
hero_mesh = single("Bead surface", (0, 0, -64), 1, oil, 40, 22)
for i in range(cfg["spray_count"]):
    st = random.randrange(35, 82)
    if i % 6 == 1:
        st = random.randrange(46, 110)
    start = E + np.array([0.024 * U(-1, 1), -0.007, U(-0.044, 0.014)])
    v = np.array([U(2.5, 19.6), U(-13.81, -2.07), U(-1.3, 15.387)])
    if i % 3 == 0:
        v = VEL * np.array([U(0.58, 1.43), U(0.714, 1.35), U(0.72, 1.34)])
    if i % 11 == 0:
        v = np.array([U(-4.86, 2.57), U(-5.61, -0.374), U(-4.72, 6.9)])
    size = 0.00117 + 0.0078 * U(0.0, 1.0) ** 2.74
    if i % 17 == 0:
        size *= 3.67
    if i % 47 == 0:
        size = U(0.0147, 0.028)
    bead = obj(
        "Free bead", hero_mesh.data if size > 0.0091 else template.data, pt=start
    )
    bead.visible_shadow = False
    bead.rotation_mode = "QUATERNION"
    bead["fluid"] = "bead"
    bead["launch"] = st
    a = time_at(st)
    phase = U(0, TAU)
    bead.scale = (0.0, 0.0, 0.0)
    key(bead, st - 2, "scale")
    for f in [st, st + 2] + list(range(st + 8, N + 10, 9)):
        dt = max(0, time_at(f) - a)
        h = 1.025 + 0.71 * exp(-dt * 90) + 0.156 * sin(232 * dt + phase) * exp(-13 * dt)
        v1 = V((v + G * dt).tolist()).to_track_quat("Z", "Y")
        bead.rotation_quaternion = v1
        bead.location = flight(dt, v, start)
        bead.scale = (
            V((0.97 / sqrt(h), 1.0 / sqrt(h), h))
            * size
            * max(0.064, ease(st - 1, st + 2, f))
        )
        key(bead, f, "scale", "location", "rotation_quaternion")
# Tiny drops wet the edge and the return line when the spray breaks.
for i in range(104):
    angle = U(0.021, pi * 0.861)
    d = U(0.0, 0.756)
    r = U(0.00082, 0.0073)
    normal = V((0, -cos(angle), sin(angle)))
    v = PIV + X * (0.182 + d) + normal * (0.14282 + 0.05 * r)
    bead = obj("Wet copper", hero_mesh.data, pt=v, rot=Z.rotation_difference(normal))
    bead.visible_shadow = False
    bead.scale = (r * 1.16, r, r * 0.71)
    reveal(bead, 44 + 80 * d + U(0.0, 21))
