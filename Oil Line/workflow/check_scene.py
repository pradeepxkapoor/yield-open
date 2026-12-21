"""Validate the delivered blend or a fresh build in a clean background process."""

from pathlib import Path
import bpy, json, sys, math
from mathutils import Vector as V

s = bpy.context.scene
assert bpy.app.background and bpy.data.filepath
assert (s.frame_start, s.frame_end, s.render.fps, s.render.fps_base) == (
    1,
    168,
    24,
    1.0,
)
assert s.camera and s.camera.type == "CAMERA"
assert (s.render.resolution_x, s.render.resolution_y) == (1920, 1080)
assert abs(s.unit_settings.scale_length - 0.1) < 1.0e-6
assert not bpy.utils.blend_paths() and not bpy.data.libraries
assert all(not o.animation_data or not o.animation_data.drivers for o in s.objects)
preset = json.loads(s["preset"])
beads = [o for o in s.objects if o.get("fluid") == "bead"]
sheets = [o for o in s.objects if o.get("fluid") == "loft"]
assert len(beads) == preset["spray_count"]
assert len(sheets) >= 4
s.frame_set(1)
start = s.objects["Hex compression nut"].location.copy()
s.frame_set(91)
assert (s.objects["Hex compression nut"].location - start).length > 0.021
s.frame_set(168)
drop = s.objects["Catching the wheel"]
assert 2.5 < drop.location.x < 3.24
assert (s.camera.location - drop.location).length < 0.98
print("Checked fluid elements", len(beads), len(sheets))
assert len(s.timeline_markers) == 7
rotor = s.objects["Pump wheel"]
evaluated = []
for f in [1, 18, 31, 50, 78, 98, 132, 151, 168]:
    s.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    evaluated.append(
        (tuple(rotor.matrix_world.to_quaternion()), tuple(s.camera.location))
    )
    for o in s.objects:
        if not o.animation_data and not (o.type == "MESH" and o.data.shape_keys):
            continue
        assert all(math.isfinite(a) for row in o.matrix_world for a in row), (o.name, f)
        if o.type == "MESH" and o.data.shape_keys:
            ev = o.evaluated_get(dg)
            for i in range(
                0, len(ev.data.vertices), max(1, len(ev.data.vertices) // 47)
            ):
                assert all(math.isfinite(a) for a in ev.data.vertices[i].co), (
                    o.name,
                    f,
                )
assert len(set(p[1] for p in evaluated)) >= len(evaluated) - 1
assert len(set(p[0] for p in evaluated)) > 2
print(
    "PASS  Standalone scene, camera animation, moving mechanism and deformation checks."
)
