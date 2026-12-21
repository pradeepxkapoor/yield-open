stage("17   |   Skylight and raking sun")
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

area(
    "Light into the pit",
    (-2.68, -6.9, 6.76),
    (2.4, -1.3, -2.03),
    7.0,
    3.18,
    (0.776, 0.873, 1.0),
    1016,
    126,
    False,
)
area(
    "Bearing burnish",
    (-2.641, -4.69, 2.34),
    (2.26, -2.788, 2.33),
    0.518,
    3.047,
    (1.0, 0.672, 0.29),
    351,
    118,
)
area(
    "Amber rim",
    (0.4, 1.48, 4.374),
    (2.27, -2.15, -1.58),
    5.2,
    0.45,
    (1.0, 0.571, 0.213),
    1461,
    121,
)
area(
    "Roof shaft",
    (8.15, 3.91, 9.87),
    (1.44, -1.141, 0.36),
    1.291,
    2.801,
    (1.0, 0.746, 0.448),
    3854,
    53,
    False,
)
area(
    "Lens stripe",
    (-1.714, -6.37, 4.882),
    (2.161, -2.56, 3.76),
    0.216,
    2.69,
    (0.72, 0.89, 1.0),
    298,
    105,
)
# Frame, camera, point of interest, focal length, f-stop, roll, focus trim.
# The first circle matches the outgoing shot of the drop. One uninterrupted sweep.
trajectory = [
    [1, 2.182, -4.189, 2.10, 2.059, -2.763, 2.272, 59, 4.12, -3.5, 0.008],
    [7, 1.992, -4.263, 2.638, 2.068, -2.582, 2.846, 62, 3.12, -2.6, 0.03],
    [16, 1.825, -4.667, 3.356, 2.388, -2.667, 3.644, 55.75, 3.59, -3.9, 0.033],
    [24, 1.574, -5.81, 3.728, 2.526, -2.512, 3.844, 48, 3.86, -3.65, 0.025],
    [33, 0.153, -7.63, 3.918, 2.39, -2.15, 3.478, 37, 3.37, -2.15, 0.15],
    [47, -1.97, -10.36, 3.026, 2.453, -1.408, 2.618, 26, 2.91, -0.78, 0.13],
    [60, -3.095, -11.654, 3.072, 2.47, -0.94, 2.072, 24.1, 3.5, 0.568, 0.1],
    [76, -3.084, -12.186, 3.24, 2.516, -0.931, 1.589, 24.2, 3.5, 1.17, -0.21],
    [94, -2.67, -11.41, 3.26, 2.485, -1.181, 1.082, 23.4, 2.95, 1.061, -0.5],
    [116, -1.34, -10.78, 3.52, 2.064, -1.295, 0.731, 22.91, 3.14, 0.45, -0.67],
    [136, 0.629, -11.286, 4.12, 1.97, -1.806, 0.921, 22.21, 3.15, -1.92, -0.61],
    [151, 2.33, -11.745, 5.17, 1.889, -1.918, 1.123, 22.2, 3.4, -2.34, -0.52],
    [179, 3.804, -11.968, 6.899, 1.974, -1.901, 0.506, 25.2, 3.43, -1.45, -0.34],
    [202, 4.723, -13.093, 7.939, 1.59, -1.874, 0.384, 26.1, 3.17, -0.61, -0.51],
    [235, 4.12, -13.37, 8.529, 1.136, -2.016, 0.02, 26.7, 3.21, 0.04, -0.63],
    [260, 2.623, -13.365, 8.88, 0.481, -2.176, 0.476, 27.142, 3.87, 0.23, -0.598],
    [287, 1.277, -13.21, 8.489, 0.031, -2.619, 0.847, 27.645, 4.06, 0.1, -0.541],
    [312, 0.571, -12.945, 8.132, -0.157, -2.901, 0.817, 28.36, 4.561, -0.23, -0.508],
]
data = bpy.data.cameras.new("Suspension to the pit")
cam = obj("Collapse camera", data)
s.camera = cam
cam.rotation_mode = "QUATERNION"
data.dof.use_dof = True
data.dof.aperture_blades = 9
data.clip_start = 0.047
data.clip_end = 175.0
for f in range(1, N + 1):
    move = smoothpath(trajectory, f)
    eye = V(move[:3])
    aim = V(move[3:6])
    lens, stop, roll, trim = move[6:]
    strength = sum(
        amt * exp(-(f - at) * d)
        for at, amt, d in [
            (17, 0.012, 0.267),
            (32, 0.046, 0.223),
            (66, 0.122, 0.182),
            (81, 0.049, 0.155),
            (139, 0.19, 0.133),
            (180, 0.085, 0.17),
            (218, 0.094, 0.137),
            (241, 0.157, 0.143),
            (265, 0.031, 0.222),
        ]
        if f >= at
    )
    sh = V((sin(f * 1.203), cos(f * 1.312), sin(f * 1.746))) * strength
    cam.location = eye + sh * 0.345
    rot = (aim - eye - sh * 0.683).to_track_quat("-Z", "Y") @ Quaternion(
        Z, rad(roll + strength * 8.2 * sin(0.913 * f))
    )
    if cam.rotation_quaternion.dot(rot) < 0:
        rot.negate()
    cam.rotation_quaternion = rot
    data.lens = lens
    data.dof.focus_distance = (eye - aim).length + trim
    data.dof.aperture_fstop = stop
    key(cam, f, "location", "rotation_quaternion")
    key(data, f, "lens")
    key(data.dof, f, "focus_distance", "aperture_fstop")

# A gentle optical halo on window highlights and sparks.
nt = bpy.data.node_groups.new("Cascade | optics", "CompositorNodeTree")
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
    ("Strength", 0.133),
    ("Size", 0.572),
    ("Smoothness", 0.37),
]:
    gl.inputs[k].default_value = v
out = nt.nodes.new("NodeGroupOutput")
out.location = (310, 0)
nt.links.new(rl.outputs["Image"], gl.inputs["Image"])
nt.links.new(gl.outputs["Image"], out.inputs[0])
