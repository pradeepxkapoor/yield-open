"""Open every model with Blender's glTF reader. No Python extras required."""

from pathlib import Path
import json, sys
import bpy
from mathutils import Vector

root = Path(__file__).resolve().parent
paths = list(sorted((root / "models").glob("*.glb")))
if len(paths) != 12:
    raise ValueError("Expected a pair of models for each study")
for fp in paths:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    meta = json.loads(fp.with_suffix(".json").read_text(encoding="utf-8"))
    bpy.ops.import_scene.gltf(filepath=str(fp))
    bpy.context.view_layer.update()
    members = [ob for ob in bpy.context.scene.objects if ob.type == "MESH"]
    assert len(members) == len(meta["groups"]), fp
    points = [ob.matrix_world @ Vector(x) for ob in members for x in ob.bound_box]
    bounds = [
        [op((v.x, v.z, -v.y)[axis] for v in points) for axis in range(3)]
        for op in [min, max]
    ]
    for side, guess in zip(bounds, meta["bounds_m_y_up"]):
        assert max(abs(a - b) for a, b in zip(side, guess)) < 0.00004, (fp, side, guess)
    assert sum(len(ob.data.polygons) for ob in members) == meta["triangles"], fp
    assert all(ob.data.materials and ob.data.materials[0] for ob in members), fp
    print("PASS", fp.name, meta["triangles"])
print("Verified all twelve imports with Blender", bpy.app.version_string)
