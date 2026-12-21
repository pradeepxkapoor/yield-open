stage("13   |   Fracture dust")


def puffmat():
    m = bpy.data.materials.new("Iron and limestone • airborne dust")
    m.use_nodes = True
    v = addnode(m, "TexCoord", -1690, -80)
    tex = addnode(m, "TexNoise", -1310, -350)
    tex.inputs["Scale"].default_value = 3.54
    tex.inputs["Roughness"].default_value = 0.68
    tex.inputs["Detail"].default_value = 4
    link(m, v, "Generated", tex, 0)
    dist = addnode(m, "VectorMath", -1310, 120)
    dist.operation = "DISTANCE"
    dist.inputs[1].default_value = (0.5, 0.5, 0.5)
    link(m, v, 0, dist, 0)
    rim = addnode(m, "MapRange", -1068, 145)
    rim.inputs[1].default_value = 0.10
    rim.inputs[2].default_value = 0.484
    rim.inputs[3].default_value = 1
    rim.inputs[4].default_value = 0
    link(m, dist, "Value", rim, 0)
    variation = ramp(m, tex, -220, [(0.335, 0.03), (0.49, 0.19), (0.61, 0.97)])
    mix = addnode(m, "Math", -280, -40)
    mix.operation = "MULTIPLY"
    link(m, variation, 0, mix, 0)
    link(m, rim, 0, mix, 1)
    vol = addnode(m, "VolumeScatter", -35, -206)
    vol.inputs["Color"].default_value = (0.58, 0.415, 0.30, 1)
    vol.inputs["Anisotropy"].default_value = 0.28
    link(m, mix, 0, vol, "Density")
    out = m.node_tree.nodes.get("Material Output")
    m.node_tree.links.remove(out.inputs["Surface"].links[0])
    link(m, vol, 0, out, "Volume")
    return m


if not lite and cfg["initial_dust"]:
    dm = puffmat()
    for i in range(6):
        t = U(0.06, 0.155)
        pt = V((-3.31 + U(-0.25, 0.25), -0.84 + U(-0.12, 0.36), 4.01 + U(-0.3, 0.26)))
        vel = V((U(-1.35, 1.86), U(-3, -0.4), U(0.3, 1.68)))
        d = box("Cast dust", pt, (1.0, 1.0, 1.0), dm, rot=(R(), R(), R()))
        size = V((U(0.65, 1.72), U(0.6, 1.28), U(0.85, 1.56)))
        for dt, q in (
            (0, 0.0001),
            (0.051, 0.38),
            (0.146, 0.82),
            (0.42, 1.25),
            (0.9, 1.64),
        ):
            d.location = pt + (1 - exp(-dt * 3.5)) * 0.45 * vel - Z * dt * dt * 0.54
            d.scale = size * q
            key(d, at(t + dt), "location", "scale")
# A gentle optical halo on window highlights and sparks.
nt = bpy.data.node_groups.new("First Strike | optics", "CompositorNodeTree")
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
