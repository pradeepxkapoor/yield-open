from bpy_extras.object_utils import world_to_camera_view

print("Starting occlusion audit", flush=True)
for f in range(1, N + 1, 3):
    s.frame_set(f)
    dep = bpy.context.evaluated_depsgraph_get()
    frustum = cam.data.view_frame(scene=s)
    tl, brx = frustum[2], frustum[0]
    mat = cam.matrix_world.to_3x3()
    near = {}
    for u in np.linspace(0.05, 0.95, 11):
        for v in np.linspace(0.08, 0.92, 7):
            ray = (
                mat
                @ V(
                    (
                        float(tl.x + u * (brx.x - tl.x)),
                        float(tl.y + v * (brx.y - tl.y)),
                        tl.z,
                    )
                )
            ).normalized()
            hit, pt, nrm, ind, thing, tr = s.ray_cast(
                dep, cam.location, ray, distance=1.87
            )
            if hit:
                near[thing.name.split(".")[0]] = (
                    near.get(thing.name.split(".")[0], 0) + 1
                )
    if near:
        print("PROXIMITY", f, near, flush=True)
s.frame_set(1)
