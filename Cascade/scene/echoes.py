"""Reuse the published component format inside the wide shot. No external libraries.
Only reads the static, unmapped triangle groups made by this project's prop exporter.
"""

import struct

stage("13   |   The gauge, line, belt and bulb")


def insert_prop(n, pivot, at=O, rotation=(0, 0, 0)):
    group = obj("Insert • " + n, pt=at, rot=rotation, parent=pivot)
    binary = (root / "components" / (n + ".glb")).read_bytes()
    magic, version, size, chars, first = struct.unpack_from("<4sIII4s", binary)
    if (magic, version, size, first) != (b"glTF", 2, len(binary), b"JSON"):
        raise ValueError(n)
    gltf = json.loads(binary[20 : 20 + chars])
    if any(set(node) - {"mesh", "name", "extras"} for node in gltf["nodes"]):
        raise ValueError("The component must have baked transforms")

    def read(a):
        acc = gltf["accessors"][a]
        view = gltf["bufferViews"][acc["bufferView"]]
        off = 28 + chars + view.get("byteOffset", 0) + acc.get("byteOffset", 0)
        if "byteStride" in view:
            raise ValueError("Use tightly packed components.")
        dtype = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[
            acc["componentType"]
        ]
        dim = {"SCALAR": 1, "VEC3": 3}[acc["type"]]
        return np.frombuffer(binary, dtype, dim * acc["count"], off).reshape(-1, 3)

    def up(ar):
        return np.ascontiguousarray(ar[:, [0, 2, 1]] * [1, -1, 1], dtype=np.float32)

    for item in gltf["meshes"]:
        for pri in item["primitives"]:
            p0 = gltf["materials"][pri["material"]]
            pbr = p0["pbrMetallicRoughness"]
            nm = p0["name"].split(" |")[0]
            finishes = {
                "Machined edge": nickel,
                "Turned brass": brass,
                "Old brass": oldgold,
                "Gilt lining": gold,
                "Gilt chamfer": gold,
                "Turned bronze": brass,
                "Copper pipework": pipeM,
                "Copper": pipeM,
                "Casting fillets": greenedge,
                "Gunmetal": gun,
                "Blackened steel": iron,
                "Bottle green • chipped enamel": green,
                "Carbon rubber": tar,
            }
            mat = finishes.get(nm)
            if mat is None:
                mat = material(
                    "Insert • " + nm,
                    pbr.get("baseColorFactor", (1, 1, 1)),
                    pbr.get("metallicFactor", 1),
                    pbr.get("roughnessFactor", 1),
                )
            positions = up(read(pri["attributes"]["POSITION"]))
            normals = up(read(pri["attributes"]["NORMAL"]))
            inds = read(pri["indices"]).astype(np.int32).flatten()
            m = bpy.data.meshes.new(n + " • " + nm)
            m.vertices.add(len(positions))
            m.vertices.foreach_set("co", positions.ravel())
            m.loops.add(len(inds))
            m.loops.foreach_set("vertex_index", inds)
            m.polygons.add(len(inds) // 3)
            m.polygons.foreach_set(
                "loop_start", np.arange(0, len(inds), 3, dtype=np.int32)
            )
            m.polygons.foreach_set("use_smooth", np.ones(len(inds) // 3, dtype=bool))
            m.update()
            m.normals_split_custom_set_from_vertices(normals)
            m.materials.append(mat)
            obj("Reprise " + n + " • " + nm, m, parent=group)
    return group


# The broken gauge is canted toward the flying wheel. Its pointer and pinion are gone.
bank = obj("Oil bank", pt=(-4.119, -5.703, -0.629))
meter = obj(
    "Broken dial", pt=(1.608, 0.344, 1.883), rot=(-0.224, -0.129, 0.281), parent=bank
)
meter.scale = (2.832,) * 3
for prop in ["housing", "scale", "feed"]:
    insert_prop(prop, meter)
insert_prop("sector", meter, (-0.041, 0.0165, -0.1047), (0, -0.58, 0))
insert_prop("valve", meter, (0.2993, 0.0081, -0.059))
insert_prop("nut", meter, (0.16088, 0.008, -0.2644), (-0.369, 0, 0))
insert_prop("threads", meter, (0.1647, 0.008, -0.2644))
insert_prop("olive", meter, (0.1808, 0.008, -0.2644))
cyl("Indicator arbor", (0, -0.006, 0), 0.011, 0.019, oldgold, 0.001, meter, Y)
cyl("Shaft stub", (0, -0.016, 0), 0.005, 0.005, gun, 0.001, meter, Y)
for j in range(12):
    a = TAU * (j + 0.078) / 12
    b = a + 0.482
    d = U(0.104, 0.168)
    pts = [
        (0.168 * cos(a), 0.168 * sin(a)),
        (0.168 * cos(b), 0.168 * sin(b)),
        (0.152 * cos(b), 0.152 * sin(b)),
        (d * cos(a + 0.27), d * sin(a + 0.27)),
        (0.143 * cos(a), 0.143 * sin(a)),
    ]
    shard = flatpoly("Glass tooth", pts, 0.0017, glass, 0.00027, meter)
    shard.location.y = -0.0187
for x in (0.016, 1.184, 2.423):
    box(
        "Instrument backrest",
        (x, 0.616, 0.431),
        (0.171, 0.173, 2.68),
        green,
        0.012,
        bank,
    )
    for z in [0.26, 0.891, 1.599]:
        bolt((x, 0.519, z), 0.062, bank, brass)
box("Service bench", (1.248, 0.486, 0.939), (2.907, 1.341, 0.11), gun, 0.018, bank)
box("Cast return", (1.217, -0.186, 0.913), (2.85, 0.115, 0.237), greenedge, 0.009, bank)
for i in range(15):
    bolt((-0.077 + 0.19 * i, -0.243, 0.913), 0.035, bank, nickel, -Y, 0)
for z in [0.109, 0.534]:
    pipe("Pressure feed", (-0.782, 0.147, z), (2.431, 0.147, z), 0.125, pipeM, bank)
    for x in [-0.35, 0.305, 1.875, 2.324]:
        cyl("Compression collar", (x, 0.147, z), 0.159, 0.139, brass, 0.012, bank, X)
        cyl(
            "Hex union", (x - 0.019, 0.147, z), 0.173, 0.076, oldgold, 0.009, bank, X, 8
        )
for z in [0.146, 0.828, 1.07, 1.783]:
    cyl("Main cock", (0.236, 0.663, z), 0.149, 0.083, oldgold, 0.013, bank)
pipe("Fixed branch", (0.236, 0.663, -0.782), (0.236, 0.663, 1.743), 0.099, pipeM, bank)
for j in range(4):
    cyl(
        "Bench spacer",
        (0.571 + 0.587 * j, 0.647, 1.058),
        0.093,
        0.141,
        oldgold,
        0.009,
        bank,
        Z,
        8,
    )
hinge_track(
    bank,
    bank.location,
    1.598,
    2.687,
    (-0.312, 0.742, 0.177),
    (-0.182, -0.499, -0.418),
    0.131,
)
# Droplets escape into the pit from the same burst fitting.
amber = material("Viscous machine oil", "d5760b", 0.208, 0.078)
wet = amber.node_tree.nodes.get("Principled BSDF")
wet.inputs["Transmission Weight"].default_value = 0.528
wet.inputs["IOR"].default_value = 1.466
wet.inputs["Coat Weight"].default_value = 0.328
fleck = sphere("Oil bead", O, 1, amber, seg=12, lat=7)
fleck.hide_render = True
fleck.hide_viewport = True


def beads():
    for j in range(155):
        t0 = U(-0.91, 1.61)
        size = U(0.005, 0.033) * (1 - 0.337 * t0)
        vx = U(0.42, 3.84)
        vo = V((vx, U(-2.35, 0.23), U(-0.54, 1.21)))
        ob = obj("Spilled amber", fleck.data)
        for tx in [0, 0.049, 0.131, 0.29, 0.41, 0.62, 0.74, 0.928, 1.093, 1.16]:
            dt = max(tx, -t0)
            ob.location = V((-1.83, -5.278, 0.611)) + vo * dt - Z * 4.905 * (dt**2)
            ob.scale = (size, size, size * (1.044 + 0.79 * dt))
            ob.rotation_euler = (vo - dt * 9.81 * Z).to_track_quat("Z", "Y").to_euler()
            if ob.location.z < -3.557 or tx == 1.16:
                ob.scale = (0, 0, 0)
            if tx > 0 and t0 + tx < 0:
                continue
            key(ob, frame_at(max(0, t0 + tx)), "location", "rotation_euler", "scale")
            if ob.scale.z == 0:
                break
        if t0 > 0:
            ob.scale = (0, 0, 0)
            key(ob, frame_at(t0) - 0.26, "scale")


beads()
# Short return shaft, slipped covering and the torn cords seen earlier in the film.
idler = obj("Driven side of the belt", pt=(-2.431, -4.25, 2.16), rot=(0, 0.229, 0.061))
idler.scale = (2.31,) * 3
insert_prop("rupture", idler)
for r, depth, y, m in [
    (0.278, 0.259, 0, green),
    (0.282, 0.022, -0.137, gun),
    (0.259, 0.019, -0.151, oldgold),
    (0.246, 0.014, -0.167, greenedge),
    (0.119, 0.05, -0.175, brass),
    (0.084, 0.13, -0.19, iron),
]:
    cyl("Loose pulley", (0, y, 0), r, depth, m, 0.005, idler, Y)
for j in range(12):
    a = j * TAU / 12
    bolt((0.208 * cos(a), -0.178, 0.208 * sin(a)), 0.0123, idler, nickel, -Y, 1)
for i in [-1, 1]:
    box(
        "Jockey support",
        (i * 0.061, 0.213, -0.57),
        (0.095, 0.19, 1.382),
        gun,
        0.009,
        idler,
    )
    cyl("Rear extension", (0, 0.181, 0), 0.138, 0.282, gun, 0.011, idler, Y)
hinge_track(
    idler,
    idler.location,
    0.824,
    1.837,
    (0.661, -0.736, -0.083),
    (-0.85, 0.239, -3.47),
    0.069,
)
# A paired fuse block, old porcelain and a spent lamp at the opposite end.
fusebank = obj("Ceramic carrier", pt=(6.096, -6.354, 1.37), rot=(0.13, 0, -0.442))
box("Breakaway plate", (0, 0, -0.051), (1.966, 0.89, 0.141), green, 0.021, fusebank)
for j in range(3):
    x = 0.537 * (j - 1)
    cyl("Porcelain insulator", (x, 0, 0.231), 0.105, 0.414, ceramic, 0.022, fusebank)
    for z in [0.064, 0.185, 0.309]:
        cyl("Shed", (x, 0, z), 0.183, 0.084, ceramic, 0.03, fusebank)
        tor("Painted stripe", (x, 0, z), 0.183, 0.007, cobalt, fusebank, Z)
    cyl("Cap", (x, 0, 0.446), 0.127, 0.114, brass, 0.013, fusebank)
    if j == 0:
        for i in range(13):
            a = i * TAU / 13
            hi = 0.582 + U(0, 0.143)
            sh0 = [
                (0.114 * cos(a + u), 0.114 * sin(a + u), z)
                for u, z in [
                    (0, 0.478),
                    (0.48, 0.483),
                    (0.51, 0.561),
                    (0.23, hi),
                    (0, 0.573),
                ]
            ]
            sh1 = make("Spent bulb", sh0, [(0, 1, 2, 3, 4)], glass, 0, p=fusebank)
            sh1.location.x = x
            sh1.modifiers.new("Glass thickness", "SOLIDIFY").thickness = 0.0038
        for d in (-1, 1):
            line(
                "Lead wire",
                [
                    (x + 0.044 * d, 0, 0.49),
                    (x + 0.036 * d, 0, 0.682),
                    (x + 0.081 * d, 0, 0.772),
                    (x + 0.062 * d, 0.041, 0.738),
                ],
                0.006,
                gun,
                fusebank,
            )
    else:
        bolt((x, 0, 0.506), 0.061, fusebank, nickel, Z, 2)
hinge_track(
    fusebank,
    fusebank.location,
    1.467,
    2.601,
    (0.49, -1.97, -1.28),
    (-1.33, 0.719, -3.713),
    0.159,
)
