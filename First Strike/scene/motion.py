stage("10   |   Continuous camera")


def smooth(a, b, x):
    f = max(0, min(1, (x - a) / (b - a)))
    return f * f * (3 - 2 * f)


def sat(x):
    return max(0, min(1, x))


def pose(o, xyz, rot, f):
    o.location = xyz
    o.rotation_euler = rot
    key(o, f, "location", "rotation_euler")


def turn(o, f, a):
    o.rotation_euler.y = a
    o.keyframe_insert("rotation_euler", index=1, frame=float(f))


def pendxyz(t):
    # Gravity-driven lead-in, deceleration against the brake, free return swing.
    theta = 0.381
    L = 9.0
    root = B0 - L * sin(theta) * normal + Z * L * cos(theta)
    if t < 0.056:
        w = 1.062
        n = int(abs(t) * 190) + 1
        h = t / n
        for _ in range(n):
            w -= 0.5 * h * 9.81 / L * sin(theta)
            theta += h * w
            w -= 0.5 * h * 9.81 / L * sin(theta)
    else:
        u = t - 0.056
        theta = (
            0.43974
            + 0.0611 * (1 - exp(-u / 0.058))
            - 0.254 * u * u
            - 0.095 * (u - 0.028 * (1 - exp(-u / 0.028)))
        )
    return root + L * sin(theta) * normal - Z * L * cos(theta), theta


def wheelpose(t):
    # Gravity drop, cable stretch with damped rebound. Bottom rim swings into the open pit.
    q = max(t - 0.142, 0)
    if q < 0.586:
        d = 4.55 * q * q
    else:
        u = q - 0.586
        d = 1.469 + exp(-5.5 * u) * (0.0935 * cos(29 * u) + 0.202 * sin(29 * u))
    yaw = smooth(0.14, 0.86, t)
    lean = 0.19 * yaw + 0.056 * d
    return C + V((0.048 * d + 0.41 * yaw, -0.74 * yaw - 0.166 * d, -d)), Euler(
        (lean, -0.027 * yaw, -0.103 * yaw), "XYZ"
    )


def shoe(t):
    q = max(0, t - 0.056)

    def lect(t):
        return 1 - exp(-t * 13)

    v = lect(q)
    return V(
        (0.483 * v + q * 0.826, -1.585 * v - q * 1.22, -4.79 * q * q + 0.249 * q)
    ), Euler((0.78 * q, 0.12 * v + q * 1.26, 0.21 * v + 0.64 * q))


# Camera tracks the ball into the guard then moves to the suspended hub.
camData = bpy.data.cameras.new("Mill prime")
cam = obj("A • First Strike", camData)
s.camera = cam
camData.clip_start = 0.051
camData.clip_end = 160
camData.dof.use_dof = True
camData.dof.aperture_fstop = 3.1
camData.dof.aperture_blades = 9
# t, camera XYZ, aim point, lens length, focal XYZ, roll
camcurve = np.array(
    [
        [0, -12.54, -8.69, 3.18, -10.48, -3.4, 4.242, 27, -11, -3.7, 4.1, -3.6],
        [
            0.52,
            -10.706,
            -10.58,
            3.01,
            -5.41,
            -1.29,
            4.25,
            33,
            -7.97,
            -2.49,
            4.026,
            -2.42,
        ],
        [
            1.27,
            -9.598,
            -11.86,
            2.895,
            -1.745,
            -0.2,
            4.38,
            38.75,
            -4.66,
            -0.64,
            4.08,
            -0.9,
        ],
        [1.98, -8.817, -12.03, 3.075, -1.05, 0.0, 4.588, 41.05, -4.04, -0.595, 4.12, 0],
        [
            2.86,
            -8.323,
            -11.275,
            3.298,
            -1.52,
            -0.17,
            4.595,
            42.67,
            -3.84,
            -0.55,
            4.18,
            0.45,
        ],
        [
            3.71,
            -7.38,
            -10.567,
            3.435,
            -2.05,
            -0.36,
            4.528,
            42.184,
            -3.64,
            -0.75,
            4.32,
            1.12,
        ],
        [
            4.93,
            -5.886,
            -9.626,
            3.56,
            -2.38,
            -0.826,
            4.338,
            41.2,
            -3.31,
            -1.22,
            4.26,
            1.75,
        ],
        [
            5.78,
            -5.318,
            -9.115,
            3.26,
            -1.681,
            -0.727,
            4.159,
            39.29,
            -2.77,
            -1.64,
            4.17,
            1.48,
        ],
        [
            6.68,
            -3.514,
            -10.418,
            2.75,
            0.265,
            -0.19,
            3.929,
            34.07,
            0.71,
            -1.25,
            4.08,
            -0.67,
        ],
        [
            7.45,
            -1.687,
            -10.85,
            2.187,
            1.545,
            -0.774,
            3.754,
            33.0,
            1.91,
            -1.81,
            3.48,
            -2.7,
        ],
        [
            8.225,
            -0.313,
            -9.21,
            1.814,
            2.244,
            -1.47,
            3.343,
            35.66,
            2.28,
            -2.342,
            3.03,
            -3.24,
        ],
        [
            9.5,
            1.976,
            -5.046,
            2.982,
            2.458,
            -2.898,
            3.838,
            55.0,
            2.45,
            -2.896,
            3.81,
            -5.125,
        ],
    ]
)
for sec, nm in [
    (0, "Pendulum in flight"),
    (2, "First contact"),
    (2.75, "Glass parts"),
    (3.66, "Shoe fails"),
    (5.25, "Wheel breaks free"),
    (7.44, "Sling catches"),
    (9.4, "Tension"),
]:
    marker(nm, sec)
for f, t in zip(frames, stamps):
    sec = (f - 1) / FPS
    xyz, theta = pendxyz(t)
    pose(pend, xyz, (0, -theta, atan2(normal.y, normal.x)), f)
    a, r = wheelpose(t)
    pose(rock, a, r, f)
    angle = cfg["wheel_speed"] * t - 0.368 * max(t - 0.059, 0) ** 2 + 0.05
    turn(wheel, f, angle)
    turn(roller, f, -angle * 6.79)
    turn(gears[0], f, -angle * 2.5)
    turn(gears[1], f, angle * 2.5 * 44 / 28 + 0.093)
    # Cast housing rotates about its centre of mass after the fracture.
    # The crown of the guard bends away. The front upright unfolds onto its base.
    j = max(0, t - 0.026)
    ang = 0.5 * (1 - math.cos(min(pi, j * 10.4)))
    mullion.rotation_euler = (1.22 * ang, 0.59 * ang, -0.17 * ang)
    key(mullion, f, "rotation_euler")
    lintel.rotation_euler = (0.94 * ang, -0.14 * ang, 0.67 * ang)
    lintel.location = V((0, u1, v1)) + V((0.34 * ang, 1.38 * ang, -5.1 * j * j))
    key(lintel, f, "rotation_euler", "location")
    mov, rt = shoe(t)
    pivot = V((0, 0, 1.465))
    pose(mount, pivot + mov - rt.to_matrix() @ pivot, rt, f)
    # The sling is drawn out of the crane's slipping clutch.
    for i, sl in enumerate(slings):
        orig = a + r.to_matrix() @ (hookpos + V(((i - 0.5) * 0.096, 0, 0.153)))
        end = anchor + V(((i - 0.5) * 0.24, 0, 0))
        axis = end - orig
        sl.location = orig
        sl.rotation_mode = "QUATERNION"
        sl.rotation_quaternion = Z.rotation_difference(axis.normalized())
        sl.scale.z = axis.length / 7.74
        key(sl, f, "location", "rotation_quaternion", "scale")
    v = timepath(sec, camcurve)
    eye = V(v[:3])
    aim = V(v[3:6])
    focus = V(v[7:10])
    roll = v[10] * pi / 180
    for start, strength, lag in [
        (2.0, 0.009, 6),
        (3.68, 0.039, 4.9),
        (7.405, 0.112, 5.95),
    ]:
        if sec > start:
            u = sec - start
            vib = strength * exp(-lag * u)
            aim += V((sin(42 * u) * 0.63, 0, sin(32 * u))) * vib
            roll += 0.108 * vib * sin(26 * u)
    cam.location = eye
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = (aim - eye).to_track_quat("-Z", "Y") @ Quaternion(Z, roll)
    key(cam, f, "location", "rotation_quaternion")
    camData.lens = v[6]
    key(camData, f, "lens")
    anchorpoint = orig + (end - orig) * 0.095
    focus = focus.lerp(anchorpoint, smooth(8.25, 9.16, sec))
    camData.dof.focus_distance = (focus - eye).length
    key(camData.dof, f, "focus_distance")
    camData.dof.aperture_fstop = 2.75 + 2.48 * smooth(8.11, 9.47, sec)
    key(camData.dof, f, "aperture_fstop")


# Air drag and gravity, first bounce against the local floor, piecewise analytic trajectories.
def do_debris():
    for ob, t0, v, spin, g, floor, k, life, kind in debris:
        c = ob.location.copy()
        orient = ob.rotation_quaternion.copy()
        size = ob.scale.copy()
        amp = spin.length
        axis = spin.normalized() if amp else X
        begin = at(t0)
        if kind not in ("glass", "burst"):
            switch(ob, begin, True)
        segments = 4 if kind == "spark" else 12 if kind in ("speck", "micro") else 29
        lasts = min(t0 + life, stamps[-1])
        tk = np.linspace(t0, lasts, segments + 1)
        ts = sorted(
            set([t0, min(t0 + 0.009, lasts), min(t0 + 0.032, lasts)] + list(tk))
        )
        for ti in ts:
            elapsed = ti - t0
            fr = at(ti)
            tau = (1 - exp(-k * elapsed)) / k
            pos = c + v * tau - Z * (g * (elapsed - tau) / k)
            if pos.z < floor:
                pos.z = floor + 0.137 * abs(pos.z - floor) * exp(-1.4 * (floor - pos.z))
            ob.location = pos
            ob.rotation_quaternion = Quaternion(axis, amp * tau) @ orient
            key(ob, fr, "location", "rotation_quaternion")
        if t0 + life < stamps[-1]:
            fade = at(t0 + life * 0.67)
            ob.scale = size
            key(ob, fade, "scale")
            ob.scale = size * 0.00001
            key(ob, at(t0 + life), "scale")


do_debris()
