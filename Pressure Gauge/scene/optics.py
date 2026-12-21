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
        roll, stop, focus = data[6:]
        amps = sum(k * exp(-(f - frame) * 0.213) for frame, k in impacts if f >= frame)
        shake = V((sin(1.462 * f), cos(1.853 * f), sin(2.01 * f))) * amps
        cam.location = centre + offset + shake * 0.66
        cam.rotation_quaternion = (-offset + shake * 0.8).to_track_quat(
            "-Z", "Y"
        ) @ Quaternion(Z, rad(roll + 0.076 * sin(0.16 * f) + amps * 9))
        key(cam, f, "location", "rotation_quaternion")
        camdata.dof.focus_distance = float(offset.length + focus)
        camdata.dof.aperture_fstop = float(stop * (0.45 + 0.21 * ease(66, 100, f)))
        key(camdata.dof, f, "focus_distance", "aperture_fstop")


# f, subject, in-camera arm, roll, aperture, focus trim
film_lens(
    [
        [1, 0.092, -0.177, -0.101, -2.69, -11.29, 0.79, -4.1, 0.82, 0],
        [26, 0.531, -0.14, -0.039, -1.36, -13.76, 0.35, -1.18, 0.79, 0.057],
        [50, 0.674, -0.17, 0.184, 1.37, -12.745, 0.49, -0.33, 0.723, -0.019],
        [69, 1.034, -0.202, 0.197, 1.98, -8.11, 0.614, -2.3, 0.662, -0.091],
        [80, 1.107, -0.239, 0.191, 2.124, -7.91, 0.82, -2.41, 0.71, -0.107],
        [94, 0.828, -0.292, 0.06, 2.471, -9.96, 0.819, -1.76, 0.706, -0.421],
        [110, 0.477, -0.083, -0.369, 2.41, -11.12, 0.31, -0.41, 0.88, -0.376],
        [124, 0.076, 0.024, -0.92, 1.23, -7.15, -0.62, 0.7, 0.66, -0.108],
        [139, 0.22, -0.247, -1.04, -0.477, -6.54, -1.15, 2.3, 0.51, -0.198],
        [155, 0.532, -0.582, -1.583, -1.63, -7.31, -1.136, 3.5, 0.68, -0.344],
        [168, 1.014, -0.13, -2.154, -1.64, -8.538, -1.21, 1.5, 0.77, 0.117],
        [180, 1.741, -0.069, -2.051, -0.916, -7.628, -1.039, 0.5, 0.793, 0.11],
    ],
    lens=66.0,
    impacts=[(71, 0.033), (85, 0.031), (126, 0.021), (147, 0.02)],
)
# Gentle sensor halation around the very brightest reflections.
nt = bpy.data.node_groups.new("Pressure Gauge | optics", "CompositorNodeTree")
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
