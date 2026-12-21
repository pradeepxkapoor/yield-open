"""A dragged staircase, failing crossbeam and split crosshead.
These larger, readable failures are posed. The loose treads are dynamic bodies.
"""

stage("12   |   Gallery failure")


def hinge_track(ob, pivot, start, end, tilt, drift=(0, 0, 0), bounce=0.052, whip=False):
    ob["fold_second"] = start
    base_pos = V(pivot)
    turn = V(tilt)
    carry = V(drift)
    for f, t in enumerate(TIME, 1):
        if f < int(frame_at(start)) - 1:
            continue
        if f > int(frame_at(end + 0.836)) + 1:
            break
        k = min(1, max(0, (t - start) / (end - start)))
        frac = k * k * (1.21 - 0.21 * k) if not whip else smooth(0, 1, k)
        rot = frac - bounce * decay(t, end, 5.6, 21.3)
        ob.rotation_euler = turn * rot
        ob.location = (
            base_pos + carry * frac + Z * (0.592 * bounce * decay(t, end, 5.4, 24.1))
        )
        key(ob, f, "location", "rotation_euler")
    return ob


def breakaway(name, parts, pivot, start, end, tilt, drift=(0, 0, 0), bounce=0.052):
    return hinge_track(
        bind_at(name, parts, pivot), pivot, start, end, tilt, drift, bounce
    )


# Stairs falling toward the pit. The gallery tears off the opposite end.
for side in (-1, 1):
    xx = 7.73 + side * 0.782
    for i in range(25):
        runout.append(
            cyl(
                "Rail bracket",
                (xx - 0.091 * side, -4.08 + i * 0.267, 1.328 + i * 0.21),
                0.047,
                0.026,
                nickel,
                0.003,
                None,
                X,
                8,
            )
        )
    bridging.append(
        box(
            "Landing fascia",
            (7.73 + side * 1.676, 5.49, 6.122),
            (0.173, 6.37, 0.202),
            iron,
            0.009,
        )
    )
steps = breakaway(
    "Broken stringers",
    runout,
    (7.73, -4.10, 1.212),
    1.312,
    2.077,
    (-0.657, -0.226, 0.504),
    (-0.34, 0.081, -0.169),
    0.068,
)
landing = breakaway(
    "Gallery overhang",
    bridging,
    (7.732, 8.424, 6.31),
    1.537,
    2.471,
    (0.71, -0.37, -0.311),
    (-0.66, -0.113, -0.268),
    0.069,
)
near_pier = [mbr for mbr in gallery_members if mbr.location.y < 5.4]
breakaway(
    "Front pier",
    near_pier,
    (7.73, 3.7, 1.16),
    1.441,
    2.28,
    (-0.546, -0.874, -0.012),
    (-0.45, 0, -0.26),
)
# Side cradle and heavy windlass are torn loose separately.
for xx in (-3.12, -0.501):
    windlist.append(
        box("Windlass cheek", (xx, -2.997, -0.42), (0.182, 1.924, 2.805), green, 0.042)
    )
    windlist.append(
        box("Roller base", (xx, -2.997, -1.821), (0.54, 2.113, 0.23), gun, 0.037)
    )
    for yy in (-2.65, -3.36):
        windlist.append(
            cyl("End bearing", (xx, yy, 0.635), 0.433, 0.269, iron, 0.029, None, X)
        )
        windlist.append(
            cyl(
                "Journal boss",
                (xx + 0.156, yy, 0.635),
                0.24,
                0.08,
                oldgold,
                0.022,
                None,
                X,
            )
        )
        windlist.append(
            cyl(
                "Journal pin",
                (xx + 0.204, yy, 0.635),
                0.131,
                0.072,
                gun,
                0.013,
                None,
                X,
                8,
            )
        )
breakaway(
    "Rollers tear free",
    windlist,
    (-3.134, -2.93, -1.76),
    0.727,
    1.266,
    (0.409, 0.932, -0.213),
    (-0.849, -0.42, -0.387),
    0.083,
)
breakaway(
    "Brake collapse",
    fore_bed + faces_bed + [br, guard],
    (-3.414, -0.34, -1.073),
    0.737,
    1.628,
    (-0.81, -0.244, -0.056),
    (0.11, -0.572, -0.62),
    0.037,
)
breakaway(
    "Rear shaft",
    gibs + [trunnion],
    (1.68, 2.3, 0.338),
    1.344,
    2.281,
    (-1.208, 0.427, 0.036),
    (-0.039, 0.53, -0.25),
    0.074,
)
# Drop in two sections. Bent bronze lubricators stay attached to the pistons.
headbar.hide_render = True
headbar.hide_viewport = True
for ix, (xp, yp, rods) in enumerate(piston_series):
    if ix in (0, 5):
        continue
    start = [0, 1.966, 1.784, 1.651, 1.881, 0][ix]
    ang = [
        (0, 0, 0),
        (-1.089, -0.247, 0.389),
        (-1.283, 0.299, -0.141),
        (-0.864, 0.871, -0.4),
        (-0.969, 0.377, 0.1),
        (0, 0, 0),
    ][ix]
    breakaway(
        "Wrenched piston " + str(ix),
        rods,
        (xp, yp, 0.642),
        start,
        start + 0.865,
        ang,
        (U(-0.5, 0.5), 0, -0.334),
        0.063,
    )


def failed_header():
    bnd = [
        (1.07, -0.158),
        (0.965, -0.082),
        (1.131, 0.035),
        (0.958, 0.089),
        (1.21, 0.158),
    ]
    for left in [False, True]:
        a, b = (-4.87, 1.055) if left else (1.149, 6.666)
        # The rough joint lies between the centre pair of piston housings.
        poly = (
            bnd + [(a, 0.158), (a, -0.158)]
            if left
            else bnd[::-1] + [(b, -0.158), (b, 0.158)]
        )
        girder = flatpoly("Fractured steam chest", poly, 0.52, green, 0.012)
        girder.location += V((0, 3.20, 8.15))
        sections = [girder]
        for sign in [-1, 1]:
            sections.append(
                box(
                    "Cross flange",
                    ((a + b) * 0.5, 3.2, 8.15 + 0.189 * sign),
                    (b - a, 0.73, 0.072),
                    iron,
                    0.011,
                )
            )
        for sig in [-1, 1]:
            for kx in np.arange(a + 0.068, b - 0.12, 0.272):
                sections.append(
                    cyl(
                        "Plate bolt",
                        (kx, 3.2, 8.372 * 1 + 0.112 * (sig - 1) * 2),
                        0.046,
                        0.054,
                        gun,
                        0.007,
                        None,
                        Z,
                        6,
                    )
                )
            sections.append(
                box(
                    "Oil channel",
                    ((a + b) * 0.5, 3.2 + 0.26 * sig, 7.906),
                    (b - a, 0.038, 0.045),
                    oldgold,
                    0.005,
                )
            )
        for x in np.arange(a + 0.15, b - 0.12, 0.243):
            sections.append(
                cyl(
                    "Transom rivet",
                    (x, 2.92, 8.15),
                    0.042,
                    0.06,
                    nickel,
                    0.004,
                    None,
                    Y,
                    8,
                )
            )
        if left:
            breakaway(
                "Crosshead shear A",
                sections,
                (-4.76, 3.2, 8.15),
                1.86,
                2.674,
                (0.255, 0.926, -0.896),
                (1.018, -0.749, -4.25),
                0.048,
            )
        else:
            breakaway(
                "Crosshead shear B",
                sections,
                (6.62, 3.2, 8.15),
                1.76,
                2.581,
                (0.723, -0.543, 0.818),
                (-1.308, -1.838, -5.013),
                0.059,
            )


failed_header()
# Open the intake manifold at the back. A column of condensed steam follows.
for j in range(3):
    x = 4.27 + 0.343 * j
    elbow = obj("Broken pressure return", pt=(x, 2.363, -2.667))
    cyl("Supply riser", (0, 0, 2.31), 0.148, 5.733, pipeM, 0.018, elbow)
    cyl("Packing", (0, 0, 5.184), 0.109, 0.019, black, 0, elbow)
    for z in (1.432, 3.94, 4.161, 5.108):
        cyl("Bronze weld", (0, 0, z), 0.186, 0.095, oldgold, 0.011, elbow)
        tor("Groove", (0, 0, z - 0.053), 0.165, 0.014, gun, elbow, Z)
    hinge_track(
        elbow,
        elbow.location,
        1.529 + j * 0.043,
        2.062 + j * 0.069,
        (0.516 - 0.258 * j, 0.292 - 0.253 * j, 0.051),
        (-0.155, 0.11, -0.2),
    )

# Knot plates under the oak spans give the deck a load path before it breaks.
for side in (-1, 1):
    pivot = V((2.248 + side * 3.716, -4.755, -1.402))
    sill = obj("Shear sill", pt=pivot)
    for zz in (-0.103, 0.103):
        box(
            "Runner cheek",
            (-side * 1.904, 0, zz),
            (3.829, 0.228, 0.048),
            iron,
            0.009,
            sill,
        )
    box("Riveted web", (-side * 1.906, 0, 0), (3.818, 0.061, 0.206), rust, 0.005, sill)
    for j in range(16):
        bolt((-side * (j * 0.23 + 0.117), -0.048, 0.002), 0.037, sill, gun, -Y, 0)
    hinge_track(
        sill,
        pivot,
        1.046,
        1.758,
        (-0.67, -side * 0.492, 0.182),
        (-side * 0.64, U(-0.331, 0.063), -0.326),
        0.097,
    )
