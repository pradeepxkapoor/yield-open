stage("01   |   Cast iron and polished metal")


def color(c):
    if isinstance(c, str):
        return tuple((int(c[i : i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)) + (1,)
    return (*c[:3], 1)


def material(n, c, metal=0, rough=0.4, glow=0):
    m = bpy.data.materials.new(n)
    m.use_nodes = True
    m.diffuse_color = color(c)
    sh = m.node_tree.nodes.get("Principled BSDF")
    for k, v in [("Base Color", color(c)), ("Roughness", rough), ("Metallic", metal)]:
        sh.inputs[k].default_value = v
    if glow:
        sh.inputs["Emission Color"].default_value = color(c)
        sh.inputs["Emission Strength"].default_value = glow
    return m


def addnode(m, kind, x, y):
    n = m.node_tree.nodes.new("ShaderNode" + kind)
    n.location = (x, y)
    return n


def link(m, a, out, b, idx):
    m.node_tree.links.new(a.outputs[out], b.inputs[idx])


def noise(m, scale, y, v, detail=4):
    nn = addnode(m, "TexNoise", -920, y)
    nn.inputs["Scale"].default_value = scale
    nn.inputs["Detail"].default_value = detail
    nn.inputs["Roughness"].default_value = 0.65
    link(m, v, "Object", nn, "Vector")
    return nn


def ramp(m, nn, y, items):
    c = addnode(m, "ValToRGB", -617, y)
    cr = c.color_ramp
    cr.elements.remove(cr.elements[1])
    for i, (x, t) in enumerate(items):
        e = cr.elements.new(x) if i else cr.elements[0]
        e.position = x
        e.color = color(t) if isinstance(t, str) else (t, t, t, 1)
    link(m, nn, 0, c, "Fac")
    return c


def aged(n, d, l, metal=0.65, rgh=0.31, freq=3, pit=0.001, chip=False):
    m = material(n, l, metal, rgh)
    sh = m.node_tree.nodes.get("Principled BSDF")
    v = addnode(m, "TexCoord", -1150, 160)
    nn = noise(m, freq, 480, v, 5)
    palette = [(0.16, d), (0.70, l)]
    if chip:
        palette = [
            (0.10, "a07c50"),
            (0.312, "584336"),
            (0.324, d),
            (0.659, l),
            (0.693, l),
            (0.709, "987650"),
            (0.88, "6c4f38"),
        ]
    link(m, ramp(m, nn, 470, palette), 0, sh, "Base Color")
    link(
        m,
        ramp(m, nn, 190, [(0.18, min(1, rgh * 1.7)), (0.55, rgh), (0.79, rgh * 0.61)]),
        0,
        sh,
        "Roughness",
    )
    if pit:
        grain = noise(m, 178, -125, v, 2)
        bn = addnode(m, "Bump", -275, -150)
        bn.inputs["Strength"].default_value = 0.391
        bn.inputs["Distance"].default_value = pit
        link(m, grain, "Fac", bn, "Height")
        link(m, bn, 0, sh, "Normal")
    if (
        chip
        or n.startswith("Pendulum")
        or n.startswith("Turned")
        or n.startswith(
            (
                "Steel tyre",
                "Gunmetal",
                "Machined",
                "Spun",
                "Oiled",
                "Rough",
                "Old brass",
                "Copper",
                "Blackened",
            )
        )
    ):
        # Dense fine abrasion, layered above the broad cast texture.
        grain = noise(m, 32, -480, v, 3)
        gp = ramp(
            m,
            grain,
            -490,
            [(0.246, "2c3030"), (0.39, "aaaaa7"), (0.49, "fffffd"), (0.753, "ddd6cf")],
        )
        mix = addnode(m, "MixRGB", -266, 620)
        mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = 0.57 if chip else 0.438
        source = sh.inputs["Base Color"].links[0].from_socket
        m.node_tree.links.new(source, mix.inputs[1])
        link(m, gp, 0, mix, 2)
        link(m, mix, 0, sh, "Base Color")
    if chip:
        sh.inputs["Coat Weight"].default_value = 0.26
        sh.inputs["Coat Roughness"].default_value = 0.19
    return m


black = material("Oxide • black", "15191b", 0.42, 0.55)
iron = aged("Blackened steel", "151c20", "454648", 0.73, 0.4, 2, 0.0014)
gun = aged("Gunmetal", "272932", "646260", 0.84, 0.29, 4, 0.00064)
wire = aged("Spiral steel • burnish", "333c42", "938d82", 0.88, 0.31, 14, 0.00032)
nickel = aged("Machined edge", "797873", "c1bdb3", 0.91, 0.21, 3, 0.00029)
steel = aged("Steel tyre • polished", "777779", "d2cec7", 0.94, 0.201, 3, 0.00019)
brass = aged("Turned bronze", "825020", "e8ac57", 0.89, 0.25, 4, 0.00052)
oldgold = aged("Old brass", "623b15", "d99240", 0.8, 0.33, 2, 0.00082)
gold = aged("Gilt lining", cfg["gold_dark"], cfg["gold_light"], 0.81, 0.23, 6, 0.00022)
green = aged(
    "Bottle green • chipped enamel",
    cfg["enamel_dark"],
    cfg["enamel_light"],
    0.29,
    0.34,
    3.1,
    0.00165,
    True,
)
greenedge = aged("Casting fillets", "0a2120", "255446", 0.38, 0.3, 5, 0.00113, True)
cut = aged("Rough iron fracture", "383334", "988672", 0.41, 0.58, 13, 0.005)
pipeM = aged("Copper pipework", "602d1b", "bf7543", 0.82, 0.28, 4, 0.0006)
rail = aged("Old ochre rails", "92521b", "dca345", 0.35, 0.35, 4, 0.001, True)
rust = aged("Roof truss", "221d1e", "47413f", 0.56, 0.49, 0.68, 0.0011)
stone = aged("Cast plinth", "343539", "837c69", 0.07, 0.76, 2, 0.01)
deck = aged("Oiled floor plates", "1d2227", "535250", 0.54, 0.316, 1.55, 0.0012)
tile = aged("Old refractory", "412822", "965e44", 0.023, 0.78, 3, 0.014)
chrome = aged(
    "Pendulum • polished steel", "616672", "9c9ba0", 0.995, 0.041, 1.5, 0.000060
)
for m in (chrome, steel, brass, nickel):
    sh = m.node_tree.nodes.get("Principled BSDF")
    sh.inputs["Anisotropic"].default_value = 0.22 if m != chrome else 0.012
glass = material("Guard glass • laminated edge", (0.83, 0.975, 0.968), 0, 0.019)
sh = glass.node_tree.nodes.get("Principled BSDF")
sh.inputs["Transmission Weight"].default_value = 1
sh.inputs["IOR"].default_value = 1.51
lamp = material("Safety lamp • ivory", "ffb15a", 0, 0.36, 17)
spark = material("Grinding sparks", "ff812a", 0, 0.22, 43)
sparkhot = material("Hot iron core", "ffd488", 0, 0.13, 91)
glint = material("Glint", "d0ebe9", 0.25, 0.23, 1.7)
windows = [
    material("Factory glass %d" % i, "cee6ff", 0, 0.6, l)
    for i, l in enumerate([6.6, 7.3, 8.73, 9.51, 10.6, 12.4])
]
for m in windows:
    m.cycles.emission_sampling = "NONE"
# Kiln-fired Flemish coursing using real scale in the X,Z plane.
brick = aged("Engine house brick", "341f1d", "633e2e", 0, 0.79, 1.2, 0.004)
v = addnode(brick, "TexCoord", -1330, 730)
mp = addnode(brick, "Mapping", -1130, 800)
mp.inputs["Rotation"].default_value[0] = pi / 2
link(brick, v, "Object", mp, "Vector")
bc = addnode(brick, "TexBrick", -670, 950)
for k, val in [
    ("Scale", 1.0),
    ("Color1", color("392722")),
    ("Color2", color("976144")),
    ("Mortar", color("63564e")),
    ("Mortar Size", 0.006),
    ("Mortar Smooth", 0.005),
    ("Brick Width", 0.31),
    ("Row Height", 0.115),
]:
    bc.inputs[k].default_value = val
link(brick, mp, 0, bc, "Vector")
bs = brick.node_tree.nodes.get("Principled BSDF")
link(brick, bc, 0, bs, "Base Color")
bp = addnode(brick, "Bump", -230, 400)
bp.inputs["Distance"].default_value = 0.014
bp.invert = True
link(brick, bc, 1, bp, "Height")
link(brick, bp, 0, bs, "Normal")
