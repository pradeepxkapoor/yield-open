"""Sample one portable glTF clip from the shot. Run in a background process.
This operates on an in-memory copy of the project, never saving the source file.
"""

import sys, argparse
from pathlib import Path
import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from export_props import simplify


def export():
    if not bpy.app.background:
        raise RuntimeError("Run this exporter in a new Blender background process.")
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--out",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "props" / "mechanism.glb",
    )
    ap.add_argument("--replace", action="store_true")
    ap.add_argument(
        "--one-based", action="store_true", help="Keep the Blender offset of one frame"
    )
    options = ap.parse_args(
        sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    )
    dst = options.out.resolve()
    if dst.exists() and not options.replace:
        raise FileExistsError(str(dst))
    dst.parent.mkdir(exist_ok=True, parents=True)
    s = bpy.context.scene
    s.frame_set(1)
    source = bpy.data.objects
    # Include the original TRS keys and their children. The theatrical effects
    # and hand-keyed fracture lines are only part of the full Blender scene.
    roots = [
        "Ball and sling",
        "Brake shoe",
        "Framed shield",
        "Trunnion • constrained fall",
        "Safety sling 0",
        "Safety sling 1",
        "Governor wheel",
        "Pinion",
    ]
    roots.extend(o.name for o in source if o.name.startswith("Freed stud"))
    include = set()
    for n in roots:
        ob = source[n]
        include.add(ob)
        include.update(ob.children_recursive)
    include.update(o for o in source if o.name.startswith("Pane • "))
    include = {ob for ob in include if not ob.name.startswith("Steel strand •")}
    donor = sorted(include, key=lambda o: o.name)
    print("Selected", len(donor), "nodes", flush=True)
    # Capture only meshes used by this clip, evaluating bevels on frame one.
    deps = bpy.context.evaluated_depsgraph_get()
    mats = {}
    copies = []
    for ob in donor:
        if ob.type not in {"CURVE", "MESH"}:
            continue
        d = bpy.data.meshes.new_from_object(ob.evaluated_get(deps), depsgraph=deps)
        for i, mat in enumerate(list(d.materials)):
            if not mat:
                continue
            if mat.name not in mats:
                mats[mat.name] = simplify(mat)
            d.materials[i] = mats[mat.name]
        copies.append((ob, d))
    # Empty holders retain each animated parent even if that parent is a curve.
    for ob, d in copies:
        if ob.type == "MESH":
            ob.modifiers.clear()
            ob.data = d
        else:
            proxy = bpy.data.objects.new(ob.name + " mesh", d)
            s.collection.objects.link(proxy)
            proxy.parent = ob
            include.add(proxy)
            ob.data.bevel_depth = 0
    # Strip the static environment before sampling. This script runs in an isolated background process.
    bpy.data.batch_remove(ids=[o for o in list(source) if o not in include])
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="SELECT")
    result = bpy.ops.export_scene.gltf(
        filepath=str(dst),
        export_format="GLB",
        check_existing=False,
        use_selection=True,
        export_apply=False,
        export_cameras=False,
        export_lights=False,
        export_animations=True,
        export_animation_mode="SCENE",
        export_anim_scene_split_object=False,
        export_frame_range=True,
        export_anim_slide_to_zero=not options.one_based,
        export_frame_step=1,
        export_force_sampling=True,
        export_bake_animation=True,
        export_optimize_animation_size=True,
        export_morph=False,
        export_skins=False,
        export_materials="EXPORT",
        export_normals=True,
        export_yup=True,
    )
    if "FINISHED" not in result:
        raise RuntimeError("Motion export failed")
    print("Wrote", dst.name, dst.stat().st_size, "bytes", flush=True)


if __name__ == "__main__":
    export()
