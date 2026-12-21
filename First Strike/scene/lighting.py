stage("11   |   Skylight and raking sun")
s.world = bpy.data.worlds.new("Glazing fill")
s.world.use_nodes = True
s.world.node_tree.nodes["Background"].inputs["Color"].default_value = (
    0.24,
    0.39,
    0.6,
    1,
)
s.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.52


def area(n, pt, tgt, w, h, col, power, spread=158, gloss=True):
    d = bpy.data.lights.new(n, "AREA")
    d.shape = "RECTANGLE"
    d.size = w
    d.size_y = h
    d.color = col
    d.energy = power
    d.spread = rad(spread)
    o = obj(n, d, pt)
    o.rotation_euler = (V(tgt) - V(pt)).to_track_quat("-Z", "Y").to_euler()
    o.visible_glossy = gloss
    return o


area(
    "Raking sun",
    (10.85, 5.8, 12.2),
    (-2, -0.4, 3.74),
    3,
    4,
    (1, 0.67, 0.395),
    18900,
    76,
)
area("Glazed roof", (-4.2, -0.1, 13.57), (-1, -1, 2), 7, 5, (0.672, 0.804, 1), 3860)
area(
    "Mill windows", (-11.7, -0.9, 7.16), (-1.4, -0.6, 4), 4, 7, (0.545, 0.747, 1), 1160
)
area(
    "Ball rim",
    (-11.9, 2.14, 8.45),
    (-10.14, -4.797, 3.71),
    1.19,
    6.19,
    (1, 0.661, 0.36),
    3280,
    68,
)
area(
    "Reflected windows",
    (-8.94, -11.72, 7.25),
    (-5.67, -3.83, 4.94),
    2.94,
    4.86,
    (0.64, 0.816, 1),
    1545,
    72,
    False,
)
area(
    "Right pane",
    (12.05, -4.7, 6.71),
    (0.5, -1, 3.69),
    2.6,
    5.83,
    (1, 0.772, 0.55),
    2170,
)
area(
    "Lens side fill",
    (-4.99, -8.822, 7.12),
    (-1.2, 0, 3.9),
    7.6,
    4.3,
    (0.79, 0.87, 1),
    482,
    150,
    False,
)
area(
    "Glazing edge",
    (-4, 6.88, 7.86),
    (-4, -0.44, 4.12),
    4,
    6.39,
    (0.582, 0.782, 1),
    2080,
    125,
)
area(
    "Copper bounce",
    (3, -4.34, 0.31),
    (1.65, -1, 3.5),
    3.5,
    0.81,
    (1, 0.5, 0.251),
    324,
    145,
)
if "--clear" not in argv:
    vol = bpy.data.materials.new("Sunlit dust")
    vol.use_nodes = True
    vs = addnode(vol, "VolumeScatter", -200, 0)
    vs.inputs["Color"].default_value = (0.88, 0.823, 0.74, 1)
    vs.inputs["Anisotropy"].default_value = 0.27
    vs.inputs["Density"].default_value = 0.00019
    out = vol.node_tree.nodes.get("Material Output")
    out.inputs["Surface"].links and vol.node_tree.links.remove(
        out.inputs["Surface"].links[0]
    )
    link(vol, vs, 0, out, "Volume")
    box("Fine haze", (0, -1, 5), (29, 32, 18), vol)
