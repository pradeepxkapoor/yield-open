"""Re-import the exported props into a blank scene and compare to their source measurements."""

import bpy
import sys
from pathlib import Path
import json, struct
from mathutils import Vector

if not bpy.app.background:
    raise RuntimeError("Run these import tests in a new Blender background process.")


def load_file(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = 24
    result = bpy.ops.import_scene.gltf(filepath=str(path))
    if "FINISHED" not in result:
        raise RuntimeError("Could not import " + path.name)
    bpy.context.view_layer.update()
    return sc


def worldbounds(objects):
    pts = [
        o.matrix_world @ Vector(c)
        for o in objects
        if o.type == "MESH"
        for c in o.bound_box
    ]
    return [max(v[i] for v in pts) - min(v[i] for v in pts) for i in (0, 2, 1)]


folder = Path(__file__).resolve().parents[1] / "props"
if "--" in sys.argv and sys.argv.index("--") < len(sys.argv) - 1:
    folder = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
data = json.loads((folder / "catalog.json").read_text(encoding="utf8"))
for name, entry in data.items():
    path = folder / entry["file"]
    sc = load_file(path)
    dims = worldbounds(sc.objects)
    err = max(abs(a - b) for a, b in zip(dims, entry["size_m_xyz_gltf"]))
    tris = sum(len(o.data.loop_triangles) for o in sc.objects if o.type == "MESH")
    if err > 0.00015 or tris != entry["triangles"]:
        raise AssertionError((name, err, tris, entry))
    print("VERIFIED", name, tris, round(err, 7), flush=True)
clip = folder / "mechanism.glb"
sc = load_file(clip)
with clip.open("rb") as f:
    head = f.read(20)
    data = json.loads(f.read(struct.unpack_from("<I", head, 12)[0]))
if len(data["animations"]) != 1:
    raise AssertionError("Expected one combined action")
if not bpy.data.actions:
    raise AssertionError("No animated objects imported")
tracks = [data["accessors"][c["input"]] for c in data["animations"][0]["samplers"]]
first_frame = round(min(a["min"][0] for a in tracks) * 24)
if first_frame not in (0, 1) or any(
    a["count"] != 228
    or abs(a["min"][0] * 24 - first_frame) > 0.001
    or abs(a["max"][0] * 24 - first_frame - 227) > 0.001
    for a in tracks
):
    raise AssertionError(
        "The glTF timeline must contain the 228 original poses at 24 fps"
    )


def loc(n, f):
    sc.frame_set(f - 1 + first_frame)
    return bpy.data.objects[n].matrix_world.translation.copy()


for label, first, last, travel in [
    ("Ball and sling", 1, 49, 6.0),
    ("Trunnion • constrained fall", 110, 188, 1.28),
    ("Freed stud", 66, 144, 0.99),
    ("Safety sling 0", 92, 190, 1.5),
]:
    length = (loc(label, last) - loc(label, first)).length
    if length < travel:
        raise AssertionError((label, length))
    print("MOTION", label, round(length, 3), "m", flush=True)
print("PASS", len(data["meshes"]), "meshes in the animated prop", flush=True)
