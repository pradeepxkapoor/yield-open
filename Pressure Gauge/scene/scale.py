"""Fired dial, letterpress graduations and a real aperture over the gearing."""

stage("05   |   Ivory dial")
ink = material("Printed carbon", "121214", 0.05, 0.54)
red = aged("Overload | carmine", "8d0c04", "df210b", 0.12, 0.33, 10, 0.00032)
white = material("Ivory | fine crazing", "f2e3c3", 0.024, 0.58)
sh = white.node_tree.nodes.get("Principled BSDF")
sh.inputs["Coat Weight"].default_value = 0.065
v = addnode(white, "TexCoord", -1275, 126)
grain = noise(white, 43, -63, v, 4)
back = noise(white, 2.19, 532, v, 4)
wear = addnode(white, "TexVoronoi", -710, -356)
wear.feature = "DISTANCE_TO_EDGE"
wear.inputs["Scale"].default_value = 6.84
wrinkle = addnode(white, "VectorMath", -995, -347)
wrinkle.operation = "SCALE"
wrinkle.inputs["Scale"].default_value = 0.053
link(white, grain, "Color", wrinkle, 0)
wplus = addnode(white, "VectorMath", -836, -489)
wplus.operation = "ADD"
link(white, v, "Object", wplus, 0)
link(white, wrinkle, 0, wplus, 1)
link(white, wplus, 0, wear, "Vector")
baseglaze = ramp(
    white,
    back,
    460,
    [(0.19, "a67a4d"), (0.393, "dbc8a4"), (0.619, "f6eac9"), (0.87, "eee2cb")],
)
mot = ramp(white, wear, -345, [(0.002, 0.48), (0.016, 1.0)])
mix = addnode(white, "MixRGB", -371, 349)
mix.blend_type = "MULTIPLY"
mix.inputs[0].default_value = 0.47
link(white, baseglaze, 0, mix, 1)
link(white, mot, 0, mix, 2)
link(white, mix, 0, sh, "Base Color")
bump = addnode(white, "Bump", -278, -286)
bump.inputs["Distance"].default_value = 0.0014
bump.inputs["Strength"].default_value = 0.26
link(white, grain, "Fac", bump, "Height")
link(white, bump, 0, sh, "Normal")
face = obj("Dial assembly")


def window_profile():
    # Crown of the cutout and its lower arc, both sampled right to left.
    a = [(t * 1.08, -0.486 - 0.63 * t**2) for t in np.linspace(1.0, -1.0, 129)]
    b = [(t * 1.08, -1.58 + 0.464 * t**2) for t in np.linspace(-1.0, 1.0, 129)[1:-1]]
    return a + b


def cutaway():
    points = window_profile()
    count = len(points)
    vs = []
    fs = []
    rim = []
    for i, (x, z) in enumerate(points):
        d = V((x, 0, z + 1.0)).normalized()
        radius = d.z + sqrt(d.z * d.z + 1.705**2 - 1.0)
        outer = d * radius - Z
        rim.append((x, -0.031, z))
        for yy in (-0.003, 0.043):
            vs.append((x, yy, z))
            vs.append((outer.x, yy, outer.z))
        k = (i + 1) % count
        a = i * 4
        b = k * 4
        fs.extend(
            [
                (a, a + 1, b + 1, b),
                (a + 2, b + 2, b + 3, a + 3),
                (a, b, b + 2, a + 2),
                (a + 1, a + 3, b + 3, b + 1),
            ]
        )
    make("Porcelain annulus", vs, fs, white, p=face)
    line("Window trim", rim + [rim[0]], 0.021, bronze, face, 3)
    line(
        "Window filet",
        [(x * 1.035, -0.012, -1.0 + (z + 1.0) * 1.063) for x, y, z in rim + [rim[0]]],
        0.005,
        oldgold,
        face,
        2,
    )


cutaway()
for x in (-1.104, 1.104):
    screw("Dial screw", (x, -0.011, -1.022), 0.042, face, bronze)
# Clockwise from left to right. A pointer with reading n rotates by n*15 degrees.
annular("Red sector", (0, 0), 1.391, 1.534, 0.0, pi * 0.244, -0.007, red, face, 72)
for r, thickness in [(1.385, 0.0042), (1.535, 0.0052), (1.551, 0.0024)]:
    annular("Dial rule", (0, 0), r, r + thickness, 0.0, pi, -0.011, ink, face, 180)
for j in range(121):
    a = pi - j * pi / 120.0
    l = 0.17 if j % 10 == 0 else 0.117 if j % 5 == 0 else 0.067
    w = 0.0147 if j % 10 == 0 else 0.008 if j % 5 == 0 else 0.0055
    centre = 1.534 - l * 0.5
    box(
        "Graduation",
        (centre * cos(a), -0.013, centre * sin(a)),
        (l, 0.004, w),
        ink,
        0.0,
        face,
        (0, -a, 0),
    )
typeface = bpy.data.fonts.load(str(root / "fonts" / "OldStandard-Regular.ttf"))


def label(txt, x, z, size, mat=ink, weight=0.002):
    data = bpy.data.curves.new("Typeset", "FONT")
    data.font = typeface
    data.body = txt
    data.align_x = "CENTER"
    data.align_y = "CENTER"
    data.size = size
    data.resolution_u = 14
    data.offset = weight
    data.materials.append(mat)
    txtob = obj(txt, data, (x, -0.016, z), (pi / 2, 0, 0), face)
    # Freeze glyphs in mesh form so the .blend needs no installed fonts.
    bpy.context.view_layer.update()
    geometry = bpy.data.meshes.new_from_object(
        txtob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    )
    vertex = geometry.vertices
    low = min(v.co.y for v in vertex)
    high = max(v.co.y for v in vertex)
    for v in vertex:
        v.co.y -= 0.5 * (low + high)
    geometry.name = "Imprint " + txt
    obj(
        "Mark " + txt,
        geometry,
        txtob.location.copy(),
        txtob.rotation_euler.copy(),
        face,
    )
    bpy.data.objects.remove(txtob, do_unlink=True)
    bpy.data.curves.remove(data)


for j in range(13):
    a = pi - j * pi / 12
    x = 1.216 * cos(a)
    z = 1.216 * sin(a)
    if j in (0, 12):
        z += 0.092
    label(str(j), x, z, 0.281 if j < 10 else 0.252)
label("B A R", 0, 0.678, 0.121, ink, 0.00093)
label("Nº  04", 0, 0.508, 0.074, oldgold, 0.0006)
bpy.data.fonts.remove(typeface, do_unlink=True)
# Small glaze inclusions and an oxidised edge near the case.
freckle = material("Foxing", "7f5939", 0.04, 0.68)
for j in range(236):
    ang = U(0, pi * 2)
    r = U(1.538, 1.666) if j < 184 else U(0.85, 1.628)
    if r * sin(ang) < -0.36 and abs(r * cos(ang)) < 1.138:
        continue
    x = U(0.001, 0.0063)
    cyl(
        "Patina", (r * cos(ang), -0.005, r * sin(ang)), x, 0.002, freckle, 0, face, Y, 5
    )
