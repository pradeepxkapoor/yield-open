"""Validate the delivered blend or a fresh build in a clean background process."""

from pathlib import Path
import bpy, json, sys, math
from mathutils import Vector as V

s = bpy.context.scene
assert bpy.app.background and bpy.data.filepath
assert (s.frame_start, s.frame_end, s.render.fps, s.render.fps_base) == (
    1,
    312,
    24,
    1.0,
)
assert s.camera and s.camera.type == "CAMERA"
assert (s.render.resolution_x, s.render.resolution_y) == (1920, 1080)
assert abs(s.unit_settings.scale_length - 1.0) < 1.0e-6
assert not bpy.utils.blend_paths() and not bpy.data.libraries
assert all(not o.animation_data or not o.animation_data.drivers for o in s.objects)
preset = json.loads(s["preset"])
assert all(s.objects["Segment %02d" % i] for i in range(16))
assert all(s.objects["Rib %02d" % i] for i in range(0, 16, 2))
assert sum("rigid_id" in o for o in s.objects) == 240
assert sum(o.get("retained", False) for o in s.objects) == 8
assert sum(o.name.startswith("Iron filings") for o in s.objects) == preset["sparks"]
assert (
    sum(o.name.startswith("Spall.") or o.name == "Spall" for o in s.objects)
    == preset["chips"]
)
s.frame_set(1)
start = s.objects["Central ironwork"].matrix_world.translation.copy()
s.frame_set(311)
end = s.objects["Central ironwork"].matrix_world.translation.copy()
assert start.z - end.z > 3.45
assert len(s.objects) > 5600
assert len(s.timeline_markers) == 12
rotor = s.objects["Central ironwork"]
evaluated = []
for f in [1, 18, 44, 72, 102, 141, 176, 225, 264, 312]:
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
