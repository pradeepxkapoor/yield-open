"""Validate the delivered blend or a fresh build in a clean background process."""
from pathlib import Path
import bpy,json,sys,math
from mathutils import Vector as V
s=bpy.context.scene
assert bpy.app.background and bpy.data.filepath
assert (s.frame_start,s.frame_end,s.render.fps,s.render.fps_base)==(1,168,24,1.)
assert s.camera and s.camera.type=="CAMERA"
assert (s.render.resolution_x,s.render.resolution_y)==(1920,1080)
assert abs(s.unit_settings.scale_length-.1)<1.e-6
assert not bpy.utils.blend_paths() and not bpy.data.libraries
assert all(not o.animation_data or not o.animation_data.drivers for o in s.objects)
preset=json.loads(s["preset"])
clips=[o for o in s.objects if "cleat" in o]
assert len(clips)==preset["clips"] and len([o for o in clips if "lets_go" in o])==3
assert len([o for o in s.objects if o.get("cord_count")==preset["cords"]]) in (2,4)
assert len([o for o in s.objects if "side" in o])==2
assert len(s.timeline_markers)==10
rotor=s.objects["Clockwise flywheel"]
evaluated=[]
for f in [1,22,66,84,119,131,149,168]:
    s.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get()
    evaluated.append((rotor.rotation_euler.y,tuple(s.camera.location)))
    for o in s.objects:
        if o.type!="MESH" or not o.data.shape_keys:
            continue
        k=o.data.shape_keys
        assert not k.use_relative
        assert k.eval_time>=0
        ev=o.evaluated_get(dg)
        for i in range(0,len(ev.data.vertices),max(1,len(ev.data.vertices)//47)):
            assert all(math.isfinite(a) and abs(a)<80 for a in ev.data.vertices[i].co), (o.name,f)
assert len(set(p[1] for p in evaluated))==len(evaluated)
assert all(b[0]>a[0] for a,b in zip(evaluated,evaluated[1:]))
print("PASS  Self-contained scene, moving lens and rotor, finite deformations,",len(clips),"clips,",preset["cords"],"cords.")
