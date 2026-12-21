stage("10   |   Skylight and raking sun")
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
    "Morning window",
    (-3.42, -4.72, 5.31),
    (0, 0, 0),
    3.6,
    4.87,
    (0.985, 0.844, 0.656),
    354,
)
area(
    "Blue skylight",
    (5.3, -3.89, 2.16),
    (0, 0, -0.5),
    1.8,
    4.7,
    (0.608, 0.794, 1.0),
    293,
)
area(
    "Brass rim",
    (-4.39, 1.22, 1.4),
    (0, -0.68, 0.08),
    0.63,
    3.2,
    (1.0, 0.644, 0.322),
    476,
)
area(
    "Edge of the gallery",
    (4.6, 0.74, 3.85),
    (0, -0.89, 0),
    0.87,
    3.1,
    (1.0, 0.635, 0.255),
    721,
)
area(
    "Copper bounce",
    (-1.65, -2.37, -3.5),
    (0.23, -0.164, -1.4),
    3.2,
    0.48,
    (1.0, 0.672, 0.357),
    173,
)
area(
    "Turned glint",
    (0.574, -3.568, 3.56),
    (0.44, 0.1, 0.38),
    0.28,
    0.46,
    (1.0, 0.91, 0.81),
    224,
)
area(
    "Rim pin",
    (3.1, -0.8, -1.51),
    (1.0, -0.13, 0.68),
    0.25,
    0.56,
    (1.0, 0.615, 0.234),
    38,
)
area(
    "Soft fill",
    (-5.122, -1.427, 0.663),
    (0.61, 0.52, -0.07),
    2.67,
    3.2,
    (0.536, 0.756, 1.0),
    167,
)
area("Window bank", (4.76, 3.2, 1.66), (1.5, 8.41, 0.24), 6, 3, (1.0, 0.67, 0.445), 744)
area(
    "Gearing slit",
    (-0.361, -0.48, -0.83),
    (-0.272, 0.16, -1.156),
    0.82,
    0.14,
    (1.0, 0.697, 0.408),
    3.21,
    84,
    False,
)
if cfg["initial_dust"]:
    background_motes(cfg["dust_count"])
# Raking strips and a small warm sun reflected by the liquid.
area(
    "Leadlight",
    (1.294, -1.084, -1.78),
    (1.956, -0.03, -2.65),
    0.12,
    1.14,
    (1.0, 0.688, 0.341),
    10.46,
)
area(
    "Glancing filament",
    (2.35, -0.752, -1.397),
    (1.981, -0.104, -2.64),
    1.25,
    0.036,
    (1.0, 0.784, 0.48),
    9.51,
)
area(
    "Wake",
    (2.31, 0.89, -1.43),
    (1.83, -0.1, -2.413),
    0.621,
    0.336,
    (1.0, 0.732, 0.451),
    115,
)
area(
    "Specular line",
    (2.8, -0.6, -3.16),
    (2.0, 0.0, -2.5),
    1.43,
    0.076,
    (1.0, 0.93, 0.75),
    12,
)
area(
    "Sun through splash",
    (2.86, 0.294, -1.291),
    (2.35, -0.22, -2.11),
    0.046,
    0.03,
    (1.0, 0.763, 0.317),
    7.61,
)
for lamp in s.objects:
    if lamp.type == "LIGHT":
        lamp.visible_transmission = False
        if lamp.name in [
            "Wake",
            "Blue skylight",
            "Morning window",
            "Soft fill",
            "Window bank",
            "Turned glint",
        ]:
            lamp.visible_glossy = False


def film_lens(move, lens=68.0, impacts=()):
    camdata = bpy.data.cameras.new("Macro lens")
    cam = obj("Taking camera", camdata)
    s.camera = cam
    cam.rotation_mode = "QUATERNION"
    camdata.sensor_width = 36
    camdata.lens = lens
    camdata.clip_start = 0.039
    camdata.clip_end = 245
    camdata.dof.use_dof = True
    camdata.dof.aperture_blades = 9
    camdata.dof.aperture_ratio = 1.124
    for f in range(1, N + 1):
        data = smoothpath(move, f)
        centre = V(data[:3])
        offset = V(data[3:6])
        centre = centre.lerp(V(hero(f)), ease(107, 156, f))
        roll, stop, focus = data[6:]
        amps = sum(k * exp(-(f - frame) * 0.213) for frame, k in impacts if f >= frame)
        shake = V((sin(1.462 * f), cos(1.853 * f), sin(2.01 * f))) * amps
        cam.location = centre + offset + shake * 0.66
        cam.rotation_quaternion = (-offset + shake * 0.8).to_track_quat(
            "-Z", "Y"
        ) @ Quaternion(Z, rad(roll + 0.076 * sin(0.16 * f) + amps * 9))
        key(cam, f, "location", "rotation_quaternion")
        camdata.dof.focus_distance = float(offset.length + focus)
        camdata.dof.aperture_fstop = float(stop)
        key(camdata.dof, f, "focus_distance", "aperture_fstop")


film_lens(
    [
        [1, 1.753, -0.069, -2.079, -0.916, -7.5, -1.006, 0.5, 0.527, 0.11],
        [18, 1.698, -0.053, -2.521, 0.221, -3.894, -0.237, 0.5, 1.36, 0.018],
        [35, 1.762, -0.048, -2.588, 0.866, -1.693, 0.227, -3.16, 3.164, -0.016],
        [49, 1.865, -0.093, -2.519, 0.561, -1.928, 0.329, -5.92, 3.52, -0.001],
        [71, 2.009, -0.134, -2.403, 0.143, -2.469, 0.414, -6.1, 3.07, -0.022],
        [97, 2.133, -0.207, -2.331, -0.199, -2.656, 0.346, -3.51, 3.34, -0.076],
        [115, 2.234, -0.313, -2.278, -0.255, -2.16, 0.213, -1.41, 3.63, -0.071],
        [133, 2.548, -0.411, -2.186, -0.21, -1.474, 0.137, -0.2, 4.63, -0.031],
        [154, 2.718, -0.491, -2.097, 0.024, -0.83, 0.024, 0.17, 7.579, 0.011],
        [168, 2.86, -0.571, -2.073, 0.261, -0.536, -0.147, 0.14, 9.38, 0.018],
    ],
    lens=66.0,
    impacts=[(31, 0.007), (42, 0.004)],
)
# Gentle sensor halation around the very brightest reflections.
nt = bpy.data.node_groups.new("Oil Line | optics", "CompositorNodeTree")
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
