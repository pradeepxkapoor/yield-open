"""Analytical travel, delamination and elastic release in belt coordinates.

One drawing unit is ten centimetres. u is distance from the torn edge.
The positive half feeds onto the pulley. y runs across the belt.
All layers sample this path. The saved file only needs Blender's native keys.
"""

W, DEPTH = 1.16, 0.144
RADIUS = 2.88
AXLE = 1.64
CENTER = V((AXLE, 0.0, -RADIUS - DEPTH))
RANGE = (
    list(range(1, 22, 4))
    + list(range(22, 123, 3))
    + list(range(123, 151, 2))
    + list(range(151, 169, 2))
    + [168]
)
for fr, name in CUES:
    s.timeline_markers.new(name, frame=fr)


def key(o, f, *fields):
    for field in fields:
        o.keyframe_insert(data_path=field, frame=float(f))


def blend(a, b, f):
    x = np.clip((f - a) / (b - a), 0, 1)
    return x * x * (3.0 - 2 * x)


def feed(f):
    # A camera following the join and a speed ramp just before the damage.
    return -0.36 - 1.66 * exp(-(f - 1) / 10.2) + 0.00615 * (f - 14)


def over(f):
    # Release the rim into a coast. It keeps rotating after the tail disappears.
    d = max(0.0, f - 122.0)
    return 0.246 * (d - 6.6 * (1.0 - exp(-d / 6.6)))


def angle(f):
    return 0.172 + cfg["wheel_speed"] * (feed(f) + over(f)) / RADIUS


def saw(y):
    k = y / W
    return (
        0.067 * np.sin(8 * k)
        + 0.044 * np.sin(19 * k + 0.9)
        + 0.024 * np.sin(46 * k - 0.3)
        + 0.015 * np.sin(79 * k + 2.6)
        + 0.010 * np.sin(163 * k)
        + 0.009 * np.sin(218 * k)
        + 0.004 * np.sin(420 * k)
    )


def unzip(y, f):
    q = 0.5 + 0.5 * y / W
    return f - (22.0 + 82.0 * (q + 0.038 * np.sin(15 * q) + 0.011 * np.sin(43 * q)))


def coords(side, u, y, h, f):
    # Stretch is local. The disturbance travels as a transverse pulse along the strip.
    u, y, h = np.broadcast_arrays(
        np.asarray(u, float), np.asarray(y, float), np.asarray(h, float)
    )
    a = unzip(y, f)
    tearing = blend(-1.0, 14.0, a)
    opening = 0.365 * tearing + 0.718 * blend(5, 46, a) + 0.489 * blend(28.0, 94.0, a)
    open_full = blend(121, 143, f)
    opening = opening * (1.0 - open_full) + open_full * 0.61
    strain = np.exp(-u * 1.05)
    serration = saw(y) * (1.0 - blend(0.02, 0.585, u))
    if side > 0:
        blend_out = blend(0.22, 0.91, u)
        opening = opening * (1.0 - blend_out) + blend_out * 0.58 * blend(29.0, 115.0, f)
    # Both copies share the same surface at the seam before the nick opens.
    z = 0.006 * np.cos(8 * y + 4 * u * side) * np.exp(-u * 0.66)
    wave = 0.019 * sin(0.32 * f) * np.cos(u * 3.2) * np.exp(-u)
    z += wave + 0.028 * np.sin(f * 0.44 - u * 4.6) * np.exp(-u * 0.71) * blend(
        -3.0, 12.0, a
    )
    z += strain * (
        0.064 * np.sin(f * 0.18 + 0.68 * y - 2.2 * u) * tearing
        + side * (0.089 + 0.079 * np.cos(3.2 * y + 2.45 * u)) * tearing
    )
    x = feed(f) + serration + side * (u + 0.5 * opening * np.exp(-u * 0.76))
    # The free end sweeps toward the lens. A second damped bend follows it.
    t = max(0, f - 122)
    if side < 0:
        x -= 0.253 * (t - 5.55 * (1.0 - exp(-t / 5.55)))
        pulse = blend(0, 11, t) * np.exp(-u * 0.83)
        x += 0.46 * pulse
        z += pulse * (1.69 * np.cos(0.162 * (t - 12) - 1.28 * u + 0.43 * y) + 0.36)
        y = y - 0.52 * pulse + 0.057 * tearing * np.sin(1.6 * u + 0.18 * f) * np.exp(-u)
        z += 0.095 * (1.0 - np.exp(-0.32 * u)) * np.sin(2.3 * u - f * 0.33)
        z += h
    else:
        x += over(f)
        pulse = blend(0.0, 10.0, t) * np.exp(-1.5 * u)
        z += pulse * (0.45 + 0.31 * np.sin(0.34 * t + 2.75 * y + 1.8 * u))
        # The underside contacts the drum at z = -DEPTH. Wrap by arc length.
        z *= 1.0 - blend(AXLE - 1.05, AXLE + 0.22, x) * (1.0 - 0.65 * pulse)
        if t > 0:
            z += 0.082 * pulse * np.sin(3.0 * y - 0.26 * t)
        extra = np.maximum(0.0, x - AXLE)
        th = np.minimum(extra / (RADIUS + DEPTH * 0.43), pi)
        r = RADIUS + DEPTH + h + z
        x = (
            np.minimum(x, AXLE)
            + np.sin(th) * r
            - np.maximum(0.0, extra - (RADIUS + DEPTH * 0.43) * pi)
        )
        z = np.cos(th) * r - RADIUS - DEPTH
    return np.stack((x, y, z), -1)


def P(side, u, y, h, f):
    return V(coords(side, u, y, h, f).tolist())


def local_axes(side, u, y, h, f):
    p = P(side, u, y, h, f)
    x = (P(side, u + 0.01, y, h, f) - p).normalized() * side
    v = P(side, u, y + 0.007, h, f) - p
    z = x.cross(v).normalized()
    return p, Matrix([x, z.cross(x), z]).transposed().to_quaternion()


def absolute(o, fn, frames=RANGE):
    """Native absolute shape keys. No driver namespace or playback script."""
    coords_buffer = np.empty((len(o.data.vertices), 3), np.float32)
    for i, f in enumerate(frames):
        shape = o.shape_key_add(name="Frame %03d" % f, from_mix=False)
        sk = o.data.shape_keys
        sk.use_relative = False
        shape.interpolation = "KEY_LINEAR"
        if i:
            coords_buffer[:] = fn(f).reshape(-1, 3)
            shape.data.foreach_set("co", coords_buffer.ravel())
        sk.eval_time = shape.frame
        sk.keyframe_insert(data_path="eval_time", frame=f)
    sk.name = o.name + " | Deform"
    o.cycles.use_deform_motion = True
    return o


def surface(n, fn, faces, mats, codes=None, uv=None, smooth=True, frames=RANGE):
    """Make a moving mesh from a frame sampler and fixed topology."""
    co = fn(frames[0]).reshape(-1, 3)
    o = make(n, co.tolist(), faces, mats[0], sm=smooth)
    me = o.data
    for m in mats[1:]:
        me.materials.append(m)
    if codes is not None:
        me.polygons.foreach_set("material_index", np.asarray(codes, np.int32))
    if uv is not None:
        attr = me.uv_layers.new(name="Belt coordinates")
        ids = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get("vertex_index", ids)
        attr.data.foreach_set(
            "uv", np.asarray(uv, np.float32).reshape(-1, 2)[ids].ravel()
        )
    return absolute(o, fn, frames)


def tiles(m, n, reverse=False, closed=False):
    # Flat index grid in u,v. Optional periodic second index.
    i, j = np.mgrid[0 : m - 1, 0 : n if closed else n - 1]
    a = i * n + j
    b = i * n + (j + 1) % n
    quad = np.stack([a, a + n, b + n, b], -1).reshape((-1, 4))
    return (quad[:, ::-1] if reverse else quad).tolist()
