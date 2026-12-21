stage("08   |   Skylight and raking sun")
s.world = bpy.data.worlds.new("Glazing fill")
s.world.use_nodes = True
s.world.node_tree.nodes["Background"].inputs["Color"].default_value = (
    0.24,
    0.39,
    0.6,
    1,
)
s.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.34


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
    "Late sun • fibre rim",
    (1.64, 4.62, 2.74),
    (-0.22, 0, -0.31),
    1.05,
    1.49,
    (1.0, 0.838, 0.698),
    446,
    117,
)
area(
    "North rooflight",
    (-1.87, -0.47, 6.13),
    (0, 0, 0),
    5.2,
    3.27,
    (0.654, 0.81, 1.0),
    440,
)
area(
    "Bright pane over rim",
    (4.67, 0.65, 4.55),
    (1.0, -0.58, -0.81),
    0.56,
    3.68,
    (1.0, 0.846, 0.638),
    296,
)
area(
    "Enamel reflector",
    (0.2, -5.84, -1.18),
    (1.71, -1.2, -2.66),
    3.58,
    4.1,
    (0.778, 0.918, 1.0),
    562,
)
area(
    "Window upright",
    (-3.91, 1.91, 2.67),
    (0, 0, -0.47),
    0.72,
    3.89,
    (1.0, 0.859, 0.676),
    352,
)
area(
    "Cold steel bounce",
    (-4.8, 1.3, -1.49),
    (0.3, -0.73, -2.09),
    1.02,
    3.27,
    (0.721, 0.859, 1.0),
    174,
)
area(
    "Steam gallery",
    (-0.3, 2.49, 1.37),
    (5.79, 6.3, -3.65),
    4.71,
    4.65,
    (1.0, 0.766, 0.526),
    568,
    146,
    False,
)
area(
    "Under the gallery",
    (1.74, 3.53, -4.8),
    (-0.94, -1.2, -2.8),
    1.37,
    2.6,
    (1.0, 0.517, 0.183),
    252,
)
# Gentle sensor halation around the very brightest reflections.
nt = bpy.data.node_groups.new("Drive Belt | optics", "CompositorNodeTree")
s.compositing_node_group = nt
nt.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
rl = nt.nodes.new("CompositorNodeRLayers")
rl.location = (-320, 0)
rl.scene = s
gl = nt.nodes.new("CompositorNodeGlare")
gl.location = (10, 0)
for k, v in [
    ("Type", "Fog Glow"),
    ("Quality", "Medium"),
    ("Threshold", 4.58),
    ("Strength", 0.091),
    ("Size", 0.572),
    ("Smoothness", 0.37),
]:
    gl.inputs[k].default_value = v
out = nt.nodes.new("NodeGroupOutput")
out.location = (310, 0)
nt.links.new(rl.outputs["Image"], gl.inputs["Image"])
nt.links.new(gl.outputs["Image"], out.inputs[0])
