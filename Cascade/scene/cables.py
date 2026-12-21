"""Two safety ropes fail in succession. The free ends unwind, whip and fall."""

stage("10   |   Laid steel slings")


def fray_path(angle, direction, length, rad, phase, start, open01):
    pts = []
    for j in range(24):
        u = j / 23.0
        spin = angle + direction * (1 - u) * length * TAU / 0.765
        x0 = 0.042 * cos(spin)
        y0 = 0.042 * sin(spin)
        spread = 0.046 + open01 * rad
        turn = angle + 0.39 * sin(u * 4.5 + phase)
        offset = length * u**2 * spread
        x = x0 * (1 - u) + offset * cos(turn)
        y = y0 * (1 - u) + offset * sin(turn)
        z = start - direction * (0.65 - open01 * 0.083) * u * length
        pts.append((x, y, z))
    return pts


def springback(parent, start, length, direction, when):
    for i in range(28):
        a = TAU * i / 28 + U(-0.08, 0.08)
        seg = U(0.166, 0.355)
        r = U(0.33, 1.14)
        phase = U(0.0, TAU)
        broken = i < 11
        loc = start + direction * U(0.0, 0.076)
        off = loc + direction * seg * 0.36
        shape0 = fray_path(a, direction, seg, r, phase, off, 0.91 if broken else 0.078)
        stem = line(
            "Unwinding wire",
            shape0,
            U(0.0015, 0.0046),
            [wire, nickel, steel, gun][i % 4],
            parent,
            1,
        )
        stem.shape_key_add(name="Tension")
        tip = stem.shape_key_add(name="Wire snap", from_mix=False)
        for point, co in zip(
            tip.data, fray_path(a, direction, seg, r, phase, off, 1.24)
        ):
            point.co = co
        delay = when + U(-0.043, 0.008)
        for t0, q in [
            (delay - 0.035, 0.0),
            (delay + 0.049, 1.0),
            (delay + 0.137, 0.4),
            (delay + 0.216, 0.73),
            (delay + 0.49, 0.55),
        ]:
            tip.value = q
            key(tip, frame_at(t0), "value")


def attach(index, t):
    p, ori, _ = mount_pose(t)
    low = V(p) + Matrix(ori) @ (hookpos + V(((index - 0.5) * 0.096, 0, 0.153)))
    high = anchor + V(((index - 0.5) * 0.24, 0, 0))
    return low, high, (high - low).normalized()


for idx, f0 in enumerate([17, 32]):
    t0 = seconds(f0)
    seglen = [0.716, 0.816][idx]
    root0, top0, dir0 = attach(idx, t0)
    length = (top0 - root0).length - seglen
    lower = cable("Sling tail " + str(idx), O, seglen, 0.051, None)
    upper = cable("Sling crown " + str(idx), O, length, 0.051, None)
    # Torsion leaves the proximal and distal ends at different times.
    springback(lower, seglen, -1.0, -1, t0)
    springback(upper, 0.0, 1.0, 1, t0)
    for f, t in enumerate(TIME, 1):
        p, top, d = attach(idx, t)
        dt = max(0, t - t0)
        sig = 1 if idx else -1
        updir = d
        downdir = d
        dist = (top - p).length - seglen
        if dt > 0:
            relax = 1 - exp(-dt * 8.8)
            twist = (2.47 + 0.61 * sig) * relax + 0.98 * decay(t, t0, 2.74, 19.0)
            rot = Quaternion(Y, sig * twist) @ Quaternion(X, 0.67 * relax)
            downdir = rot @ dir0
            droop = smooth(0.752, 1.54, dt)
            downdir = downdir.lerp(V((sig * 0.49, -0.79, -0.97)), droop).normalized()
            # A moving cable end on a fixed crane. Slight wave travel before swing.
            pull = sin(dt * 3.54) * exp(-0.78 * dt)
            updir = (
                Quaternion(Y, -sig * (0.287 * pull + 0.087 * relax))
                @ Quaternion(X, 0.267 * pull)
            ) @ dir0
            dist = length - 0.26 * (1 - exp(-dt * 12))
        a = Z.rotation_difference(downdir) @ Quaternion(
            Z, 1.42 * sig * (1 - exp(-dt * 19.4))
        )
        v = Z.rotation_difference(updir) @ Quaternion(
            Z, -1.49 * sig * (1 - exp(-dt * 16.2))
        )
        assign(lower, f, p, a.to_matrix())
        upper.scale = (1, 1, dist / length)
        assign(upper, f, top - updir * dist, v.to_matrix())
        key(upper, f, "scale")
