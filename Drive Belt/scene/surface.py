"""All surface detail is generated from UVs or mesh coordinates, no image dependency."""


def elastomer():
    m = material("Carbon rubber | longitudinal calender marks", "222931", 0.105, 0.395)
    sh = m.node_tree.nodes.get("Principled BSDF")
    uv = addnode(m, "TexCoord", -1580, 80)

    def uvnoise(f, scale, y):
        mp = addnode(m, "VectorMath", -1340, y)
        mp.operation = "MULTIPLY"
        mp.inputs[1].default_value = scale
        link(m, uv, "UV", mp, 0)
        nn = addnode(m, "TexNoise", -1090, y)
        nn.inputs["Scale"].default_value = f
        nn.inputs["Detail"].default_value = 4
        nn.inputs["Roughness"].default_value = 0.678
        link(m, mp, "Vector", nn, "Vector")
        return nn

    a = uvnoise(3.4, (0.999, 5.22, 1), 535)
    b = uvnoise(38.0, (0.53, 5.51, 1), 165)
    c = uvnoise(158.0, (1.3, 1.3, 1), -270)
    ab = addnode(m, "MixRGB", -814, 452)
    ab.inputs[0].default_value = 0.46
    link(m, a, 0, ab, 1)
    link(m, b, 0, ab, 2)
    rr = ramp(
        m,
        ab,
        530,
        [(0.23, "05070c"), (0.42, "0a1118"), (0.586, "1e232b"), (0.761, "373f49")],
    )
    # Isolated tiny scuffs and speckled filler, in the undeformed belt coordinates.
    wear = uvnoise(16.3, (0.385, 8.32, 1), -704)
    scars = ramp(
        m,
        wear,
        -727,
        [
            (0.22, 0.28),
            (0.32, 0.08),
            (0.41, 0.00),
            (0.62, 0.0),
            (0.665, 0.038),
            (0.758, 0.48),
        ],
    )
    scratches = addnode(m, "MixRGB", -245, 538)
    scratches.inputs[2].default_value = color("827d72")
    link(m, rr, 0, scratches, 1)
    link(m, scars, 0, scratches, 0)
    link(m, scratches, 0, sh, "Base Color")
    link(
        m,
        ramp(m, ab, 255, [(0.24, 0.81), (0.44, 0.647), (0.61, 0.47), (0.713, 0.273)]),
        0,
        sh,
        "Roughness",
    )
    bn = addnode(m, "Bump", -532, -141)
    bn.inputs["Strength"].default_value = 0.64
    bn.inputs["Distance"].default_value = 0.0079
    link(m, b, "Fac", bn, "Height")
    b2 = addnode(m, "Bump", -312, -270)
    b2.inputs["Strength"].default_value = 0.45
    b2.inputs["Distance"].default_value = 0.0039
    link(m, c, "Fac", b2, "Height")
    link(m, bn, 0, b2, "Normal")
    link(m, b2, 0, sh, "Normal")
    sh.inputs["Specular IOR Level"].default_value = 0.171
    return m


def stipple(n, lo, hi, rough, scale, depth, metal=0):
    m = material(n, hi, metal, rough)
    sh = m.node_tree.nodes.get("Principled BSDF")
    v = addnode(m, "TexCoord", -1270, 232)
    nn = addnode(m, "TexNoise", -945, 162)
    nn.inputs["Scale"].default_value = scale
    nn.inputs["Detail"].default_value = 3
    link(m, v, "Generated", nn, "Vector")
    link(m, ramp(m, nn, 335, [(0.263, lo), (0.689, hi)]), 0, sh, "Base Color")
    link(
        m,
        ramp(m, nn, 117, [(0.164, rough * 0.72), (0.858, min(rough * 1.25, 1))]),
        0,
        sh,
        "Roughness",
    )
    bn = addnode(m, "Bump", -297, -73)
    bn.inputs["Strength"].default_value = 0.49
    bn.inputs["Distance"].default_value = depth
    link(m, nn, 0, bn, "Height")
    link(m, bn, 0, sh, "Normal")
    return m


rubber = elastomer()
inner = stipple("Rubber | torn core", "0b0c0f", "413e3d", 0.69, 183, 0.007)
edge = stipple("Rubber | bevel", "090c11", "272b31", 0.48, 190, 0.0026)
pigment = stipple("Ochre | moulded tracer", "5b3512", "d88b2b", 0.47, 103, 0.003)
web = stipple("Cotton breaker ply", "5e4828", "dac192", 0.69, 181, 0.004)
tin = aged("Stamped steel | burnished", "50515a", "d1d0cc", 0.882, 0.3, 23, 0.00069)
shine = aged("Countersunk | zinc", "a2a4af", "dadcd9", 0.941, 0.231, 12, 0.00022)
cord_mats = []
for name, hexcol in (
    ("Honey", "edb341"),
    ("Straw", "ffdf85"),
    ("Deep", "ba7623"),
    ("Unwound", "ffedb5"),
):
    m = material("Aramid | " + name, hexcol, 0.053, 0.455)
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Sheen Weight"].default_value = 0.28
    bs.inputs["Sheen Tint"].default_value = color("ffffcf")
    bs.inputs["Anisotropic"].default_value = 0.38
    bs.inputs["Emission Color"].default_value = color(hexcol)
    bs.inputs["Emission Strength"].default_value = 0.166
    cord_mats.append(m)
