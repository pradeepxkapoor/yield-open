"""Bake the suspended hub, moving castings and secondary bodies to editable poses."""

stage("09   |   Collapse rig")
with np.load(base / "rigid.npz", allow_pickle=False) as sim:
    rigid = sim["poses"]
    bodyinfo = json.loads(str(sim["metadata"]))
    blows = sim["impulses"]
    if not np.allclose(TIME, sim["times"], atol=1e-6):
        raise ValueError("Rebake rigid.npz after changing the time map.")
bodyindex = {p["name"]: j for j, p in enumerate(bodyinfo)}


def assign(ob, f, p, r):
    ob.rotation_mode = "QUATERNION"
    q = (
        Matrix(r).to_quaternion()
        if np.asarray(r).shape == (3, 3)
        else Quaternion((r[3], r[0], r[1], r[2]))
    )
    if ob.rotation_quaternion.dot(q) < 0:
        q.negate()
    ob.location = p
    ob.rotation_quaternion = q
    key(ob, f, "location", "rotation_quaternion")


def apply_trajectory(ob, name, prior=None):
    k = bodyindex[name]
    birth = bodyinfo[k]["release"]
    ob["rigid_id"] = name
    ob["release_second"] = birth
    start = 1 if prior else max(1, int(frame_at(birth)) - 1)
    for f in range(start, N + 1):
        t = TIME[f - 1]
        if t < birth and prior:
            p, r = prior(t)
        else:
            entry = rigid[f - 1, k]
            p, r = entry[:3], entry[3:]
        assign(ob, f, p, r)


for f, t in enumerate(TIME, 1):
    c0, q1, q2 = mount_pose(t)
    assign(rock, f, c0, q1)
    assign(wheel, f, c0, q2)
for kind, group in (("arc", rim), ("rib", ribs)):
    for i, ob in group.items():
        if i in intact:
            ob.parent = wheel
            x0, q0 = wheel_piece(i, kind == "rib")
            ob.location = x0
            ob.rotation_mode = "QUATERNION"
            ob.rotation_quaternion = Matrix(q0).to_quaternion()
            ob["retained"] = True
        else:
            apply_trajectory(ob, kind + str(i), lambda t: carried(i, kind == "rib", t))
for i, gear in enumerate(gears):
    apply_trajectory(gear, "gear" + str(i), lambda t: gearpose(i, t))
# The journals shear before the two independent gears.
for j in range(2):
    h = obj("Bearing pillar", pt=(3.94 + 1.449 * j, -1.33, -2.403))
    for block in pedestals[2 * j : 2 * j + 2]:
        block.parent = h
        block.location -= h.location
    for f, t in enumerate(TIME, 1):
        u = smooth(0.63 + 0.112 * j, 1.31 + 0.18 * j, t)
        h.rotation_euler = (0.887 * u, (0.258 if j else -0.77) * u, 0.13 * u)
        h.location.z = -2.403 - 0.49 * u
        key(h, f, "rotation_euler", "location")


def bind_at(label, objects, pivot):
    parent = obj(label, pt=pivot)
    for ob in objects:
        if ob.parent is None:
            ob.parent = parent
            ob.location -= parent.location
    return parent


def ghost_time(ob, t):
    # Hold a shape out of view until it clears the parent surface.
    f = frame_at(t)
    final_size = ob.scale.copy()
    ob.scale = (0.000001,) * 3
    key(ob, f - 0.51, "scale")
    ob.scale = final_size
    key(ob, f - 0.1, "scale")
