"""Photograph the same glTF components people can import from the source kits.
Run with Blender in background factory mode. See the making-of README."""

import argparse
import json
import math
import sys
from pathlib import Path
import bpy
from mathutils import Quaternion, Vector

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("study", choices=("gauge", "wheel"))
parser.add_argument("--library", type=Path, default=root.parent)
parser.add_argument("--output", type=Path, default=root / "images")
parser.add_argument("--save", action="store_true")
parser.add_argument("--scale", type=float, default=1.0)
parser.add_argument("--samples", type=int, default=10)
parser.add_argument("--frame", type=int, default=1)
parser.add_argument("--spread", type=float, default=1.0)
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
coll = scene.collection


def add(name, data, p):
    obj = bpy.data.objects.new(name, data)
    coll.objects.link(obj)
    obj.location = p
    return obj


def aim(o, p):
    o.rotation_euler = (Vector(p) - o.location).to_track_quat("-Z", "Y").to_euler()


is_wheel = args.study == "wheel"
path = args.library / ("Cascade" if is_wheel else "Pressure Gauge") / "props"
m = json.loads((path / "motion.json").read_text(encoding="utf8"))
nodes = {}
for node, coords in zip(m["nodes"], m["frames"][args.frame - 1]):
    tag = node["asset"].split(".")[0]
    x, y, z, qx, qy, qz, qw = coords
    p = Vector((x, -z, y))
    q = Quaternion((qw, qx, -qz, qy))
    nodes[tag] = (p, q)
base = nodes["hub" if is_wheel else "housing"][0]


def place(tag, offset=(0, 0, 0)):
    p, q = nodes[tag]
    obj = add(tag, None, p - base + Vector(offset) * args.spread)
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = q
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str((path / (tag + ".glb")).resolve()))
    for part in set(bpy.data.objects) - old:
        if part.parent is None:
            part.parent = obj
    return obj


if is_wheel:
    for tag, (pos, _) in nodes.items():
        if tag.startswith("rim-"):
            place(tag, (pos - base).normalized() * 1.24)
        if tag.startswith("rib-"):
            place(tag, (pos - base).normalized() * 0.57)
    place("hub")
    place("bearing", (0, -1.45, 0))
    w, h = 1440, 1440
    width = 12.2
    eye = Vector((0.45, -1.0, 0.19))
    target = Vector((0, 0, 0))
else:
    # Move the working parts along the shaft. Keep the gears meshed.
    place("housing", (0, 0.33, 0))
    place("sector", (0, 0.022, 0.082))
    place("pinion", (0, 0.022, 0.082))
    place("scale", (0, -0.27, 0))
    place("pointer", (0, -0.55, 0))
    w, h = 1720, 950
    width = 1.126
    eye = Vector((1.36, -1.0, 0.38))
    target = Vector((0, -0.032, 0))
cam = add(
    "Orthographic plate", bpy.data.cameras.new("Studio"), target + eye * width * 2
)
cam.data.type = "ORTHO"
cam.data.ortho_scale = width
cam.data.clip_start = width * 0.003
cam.data.clip_end = width * 12
aim(cam, target)
scene.camera = cam


def softbox(name, pos, size, depth, power, tint):
    light = add(name, bpy.data.lights.new(name, "AREA"), Vector(pos) * width + target)
    aim(light, target)
    light.data.shape = "RECTANGLE"
    light.data.size = size * width
    light.data.size_y = depth * width
    light.data.energy = power * width * width
    light.data.color = tint


softbox("Key", (-0.45, -0.61, 0.74), 0.75, 0.38, 16, (1, 0.9, 0.74))
softbox("Window", (0.45, -0.45, 0.2), 0.18, 0.78, 6, (0.77, 0.89, 1))
softbox("Edge", (0.08, 0.45, 0.61), 0.81, 0.16, 25, (1, 0.82, 0.62))
softbox("Return", (-0.66, 0.18, -0.02), 0.19, 0.45, 7, (0.74, 0.86, 1))
softbox("Bottom", (-0.08, -0.25, -0.53), 0.64, 0.16, 3.1, (1, 0.86, 0.69))
world = bpy.data.worlds.new("Studio sky")
world.use_nodes = True
world.node_tree.nodes.get("Background").inputs["Color"].default_value = (
    0.26,
    0.3,
    0.33,
    1,
)
world.node_tree.nodes.get("Background").inputs["Strength"].default_value = 0.62
scene.world = world
scene.render.engine = "CYCLES"
scene.cycles.samples = args.samples
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 4
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = 0.04
scene.render.film_transparent = True
scene.render.resolution_x = round(w * args.scale)
scene.render.resolution_y = round(h * args.scale)
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
args.output.mkdir(exist_ok=True, parents=True)
stem = args.output.resolve() / ("parts-" + args.study)
scene.render.use_stamp_filename = False
for win in bpy.data.screens:
    for area in win.areas:
        for space in area.spaces:
            if space.type == "FILE_BROWSER" and space.params:
                space.params.directory = b"//"
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.region_3d.view_perspective = "CAMERA"
            view.region_3d.view_camera_zoom = 4
            view.overlay.show_overlays = False
            view.shading.color_type = "MATERIAL"
if args.save:
    scene.render.filepath = "//" + stem.name + ".png"
    bpy.ops.wm.save_as_mainfile(filepath=str(stem.with_suffix(".blend")), compress=True)
scene.render.filepath = str(stem.with_suffix(".png"))
bpy.ops.render.render(write_still=True)
