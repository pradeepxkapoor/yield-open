"""A material study. Run against a copy in memory. The film scene is never saved."""

import sys
from pathlib import Path
import bpy

s = bpy.context.scene
out = Path(sys.argv[sys.argv.index("--") + 1])
s.frame_set(80)
s.cycles.device = "CPU"
s.cycles.samples = 8
s.cycles.max_bounces = 2
s.cycles.use_denoising = True
s.render.resolution_percentage = 100
s.render.resolution_x = 1440
s.render.resolution_y = 810
s.render.use_motion_blur = False
s.render.use_stamp_filename = False
out.parent.mkdir(exist_ok=True, parents=True)
s.camera.data.dof.use_dof = False
s.render.use_compositing = False
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "RGB"
s.render.filepath = str(out.resolve())
for mat in list(bpy.data.materials):
    old = mat.node_tree if mat.use_nodes else None
    if old and any(
        node.type in {"EMISSION", "PRINCIPLED_VOLUME", "VOLUME_SCATTER"}
        for node in old.nodes
    ):
        continue
    if old and any(
        n.type == "OUTPUT_MATERIAL" and n.inputs["Volume"].is_linked for n in old.nodes
    ):
        continue
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    surf = tree.nodes.new("ShaderNodeBsdfPrincipled")
    tree.links.new(
        surf.outputs[0], tree.nodes.new("ShaderNodeOutputMaterial").inputs[0]
    )
    surf.inputs["Roughness"].default_value = 0.57
    surf.inputs["Base Color"].default_value = (0.5, 0.55, 0.54, 1)
copper = bpy.data.materials.new("Guard fragments")
copper.use_nodes = True
bs = copper.node_tree.nodes.get("Principled BSDF")
bs.inputs["Base Color"].default_value = (0.87, 0.245, 0.04, 1)
bs.inputs["Roughness"].default_value = 0.56
count = 0
for ob in s.objects:
    if ob.name.startswith("Pane "):
        ob.data.materials.clear()
        ob.data.materials.append(copper)
        count += 1
    if ob.name.startswith("Dust"):
        ob.hide_render = True
print("Pane pieces", count)
s.view_settings.exposure -= 0.36
bpy.ops.render.render(write_still=True)
