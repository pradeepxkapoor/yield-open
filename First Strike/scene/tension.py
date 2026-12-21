stage("12   |   The last strands")


def shape_curve(ob, coords, times):
    ob.shape_key_add(name="Steady")
    for label, pts, keys in zip(("Release", "Whip", "Hang"), coords, times):
        sk = ob.shape_key_add(name=label, from_mix=False)
        for v, co in zip(sk.data, pts):
            v.co = co
        for sec, value in keys:
            sk.value = value
            key(sk, 1 + sec * FPS, "value")


rng = random.Random(10)


def strand(sl, idx, h0, alpha, angle, sec, width, length, sign):
    # Two independently animated ends of a formerly continuous helical wire.
    md = rng.choice([nickel, wire, steel, gun])
    variant = rng.uniform(0.6, 1.33)

    def coords(q):
        pts = []
        num = 48
        for i in range(num + 1):
            f = i / num
            z = h0 + sign * length * (1 - f)
            a = alpha + z * TAU / (0.051 * 15)
            n = angle + 0.16 * sin(pi * f)
            rad = 0.053
            if q:  # torsion relaxes as the free end straightens
                a -= (
                    sign
                    * TAU
                    * length
                    / (0.051 * 15)
                    * f
                    * 0.94
                    * [0, 0.52, 1, 0.93][q]
                )
                rad *= 1 - [0, 0.31, 0.91, 0.86][q] * f
            xx, yy = rad * cos(a), rad * sin(a)
            if q:
                arm = length * f**1.8 * variant
                amp = [0, 0.35, 0.94, 0.68][q]
                kink = sin(7.6 * f + alpha) * 0.153
                off = (amp + kink * 0.43) * arm
                tilt = (alpha + 15) * 0.23
                xx += cos(n) * off + sin(n) * arm * kink * 0.55
                yy += sin(n) * off - cos(n) * arm * kink * 0.55
                z += sign * arm * [0, 0.12, 0.89, 0.53][q] + arm * 0.092 * sin(
                    tilt + f * 8
                )
            pts.append((xx, yy, z))
        return pts

    ob = line("Steel strand • breaking", coords(0), width, md, sl, 1)
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    sl.users_collection[0].objects.link(ob)
    dur = rng.uniform(0.078, 0.18)
    h = sec + dur
    j = h + dur * 0.62
    k = j + dur * 1.7
    shape_curve(
        ob,
        [coords(1), coords(2), coords(3)],
        [[(sec, 0), (h, 1), (j, 0)], [(h, 0), (j, 1), (k, 0)], [(j, 0), (k, 1)]],
    )


if not lite:
    for i in range(max(0, min(14, int(cfg["wire_breaks"])))):
        j = i % 2
        sl = slings[j]
        sec = 7.66 + 0.121 * i + 0.063 * sin(2.74 * i)
        h = rng.uniform(0.596, 0.866)
        angle = (pi if j == 0 else TAU) + rng.uniform(-1, 0.12) * (j * 2 - 1)
        alpha = (i % 6) * TAU / 6 + rng.uniform(-0.185, 0.185)
        for k in (-1, 1):
            strand(
                sl,
                i,
                h,
                alpha,
                angle + rng.uniform(-0.34, 0.26),
                sec,
                rng.uniform(0.0021, 0.0048),
                rng.uniform(0.192, 0.428),
                k,
            )
