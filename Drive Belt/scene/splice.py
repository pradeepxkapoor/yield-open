"""A line of hinged stamped cleats just ahead of the fatigue tear."""

stage("05   |   Steel splice")
SP = cfg["clips"]
JOIN = 0.827
PITCH = (2 * W - 0.081) / SP
RUNAWAY = clip_numbers(SP)
SPLICES = []


def spool_piece(j):
    y = -W + 0.0405 + (j + 0.5) * PITCH
    carrier = obj("Clamp %02d" % (j + 1))
    SPLICES.append(carrier)
    carrier["cleat"] = j
    if j in RUNAWAY:
        release = latch_time(RUNAWAY.index(j))
        carrier["lets_go"] = int(release)
    else:
        release = 10000
    carrier.rotation_mode = "QUATERNION"
    # Rows share a pivot pin in short knuckles. A punch holds each side.
    cyl("Hinge pin", (0, 0, 0.026), 0.019, PITCH * 1.008, gun, 0.002, carrier, Y, 24)
    for k in (-1, 1):
        yy = k * 0.232 * PITCH
        ring(
            "Rolled knuckle",
            (0, yy, 0.026),
            0.019,
            0.033,
            0.464 * PITCH,
            nickel,
            0.0024,
            carrier,
            Y,
            32,
        )
        box(
            "Punched web",
            (0.064 * k, yy, 0.022),
            (0.108, 0.432 * PITCH, 0.022),
            tin,
            0.005,
            carrier,
        )
        box(
            "Rivet pad",
            (0.103 * k, 0, 0.016),
            (0.105, PITCH * 0.929, 0.028),
            tin,
            0.009,
            carrier,
        )
        box(
            "Folded edge",
            (0.143 * k, 0, 0.005),
            (0.048, PITCH * 0.76, 0.029),
            steel,
            0.005,
            carrier,
        )
        cyl(
            "Punch seat",
            (0.107 * k, 0, 0.03),
            0.041,
            0.006,
            gun,
            0.0015,
            carrier,
            Z,
            32,
        )
        tor(
            "Swage line",
            (0.107 * k, 0, 0.0315),
            0.039,
            0.0021,
            nickel,
            carrier,
            Z,
            24,
            6,
        )
        rivet = sphere(
            "Domed rivet", (0.107 * k, 0, 0.032), 0.03, shine, carrier, 20, 10
        )
        rivet.scale.z = 0.52
        # Small gripping teeth are visible on the loose pieces.
        for v in (-0.24, 0.24):
            cyl(
                "Gripping tooth",
                (0.113 * k, PITCH * v, -0.022),
                0.016,
                0.06,
                iron,
                0.0015,
                carrier,
                Z,
                8,
            )
    if j in RUNAWAY:
        init, q0 = local_axes(1, JOIN, y, 0.0, release)
        vel = [
            V((-0.014, -0.045, 0.078)),
            V((-0.053, -0.018, 0.092)),
            V((0.043, 0.024, 0.088)),
        ][RUNAWAY.index(j)]
        spin = V((U(0.32, 1), U(-0.7, 0.7), U(-0.7, 0.7))).normalized()
    last = None
    for f in sorted(set(RANGE + [i for i in range(1, N + 1) if abs(i - release) < 36])):
        if f <= release:
            pos, q = local_axes(1, JOIN, y, -0.002, f)
        else:
            t = f - release
            # The fastener bounces loose at its own frame. Speed up with the belt.
            t += max(f - 122, 0) * 1.75
            pos = init + vel * t - Z * (0.00118 * t * t)
            q = Quaternion(spin, 0.173 * t) @ q0
        if last is not None and last.dot(q) < 0:
            q.negate()
        carrier.location = pos
        carrier.rotation_quaternion = q
        key(carrier, f, "location", "rotation_quaternion")
        last = q.copy()


for j in range(SP):
    spool_piece(j)
