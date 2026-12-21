"""Export local-space, static glTF props from the open shot, with no add-ons beyond Blender's glTF exporter."""

import argparse, json, sys
from pathlib import Path
import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
PARTS = {
    "housing": ["Gauge housing", "Centre of dial", "Y"],
    "scale": ["Dial assembly", "Centre of dial", "Y"],
    "pointer": ["Pointer", "Needle spindle", "Y"],
    "sector": ["Sector wheel", "Spindle", "Y"],
    "pinion": ["Pinion", "Spindle", "Y"],
    "valve": ["Gate valve", "Valve stem", "Z"],
    "feed": ["Feed assembly", "Gauge centre", "Y"],
    "wheel": ["Pump wheel", "Shaft", "Y"],
}


def simplify(src):
    target = bpy.data.materials.new(src.name + " | portable")
    target.use_nodes = True
    shader = target.node_tree.nodes.get("Principled BSDF")
    base = src.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = src.diffuse_color
    if base:
        for key in (
            "Roughness",
            "Metallic",
            "Transmission Weight",
            "IOR",
            "Coat Weight",
            "Coat Roughness",
        ):
            shader.inputs[key].default_value = base.inputs[key].default_value
    target.use_backface_culling = False
    return target


def main():
    if not bpy.app.background:
        raise RuntimeError("Run this exporter in a new Blender background process.")
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=HERE.parent / "props")
    p.add_argument("--only", choices=sorted(PARTS))
    p.add_argument("--replace", action="store_true")
    args = p.parse_args(
        sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    )
    output = args.out.resolve()
    output.mkdir(exist_ok=True, parents=True)
    scene = bpy.context.scene
    # glTF uses metres. Bake the shot's scale into the vertex coordinates.
    length_scale = scene.unit_settings.scale_length
    scene.unit_settings.scale_length = 1.0
    scene.frame_set(1)
    view = bpy.context.view_layer
    view.update()
    deps = bpy.context.evaluated_depsgraph_get()
    made = {}
    for key, (parent, pivot, axis) in PARTS.items():
        if args.only and key != args.only:
            continue
        filename = output / (key + ".glb")
        if filename.exists() and not args.replace:
            raise FileExistsError(str(filename))
        # Read the evaluated mesh after bevels and shape keys, then bake it into
        # the prop's local coordinate system. The source objects stay untouched.
        scene.frame_set(1)
        view.update()
        deps = bpy.context.evaluated_depsgraph_get()
        origin = bpy.data.objects[parent]
        members = list(origin.children_recursive)
        local = origin.matrix_world.to_translation()
        rot = origin.matrix_world.to_quaternion().inverted().to_matrix().to_4x4()
        inv = Matrix.Scale(length_scale, 4) @ rot @ Matrix.Translation(-local)
        meshdata = {}
        for ob in members:
            if ob.type not in {"MESH", "CURVE"} or ob.hide_render:
                continue
            original = ob.evaluated_get(deps)
            d = original.to_mesh()
            M = inv @ original.matrix_world
            if not d or len(d.polygons) == 0:
                original.to_mesh_clear()
                continue
            for poly in d.polygons:
                material = d.materials[poly.material_index]
                faces, vertices, lookup, smooth = meshdata.setdefault(
                    material, ([], [], {}, [])
                )
                face = []
                for k in poly.vertices:
                    vkey = (ob.name, k)
                    if vkey not in lookup:
                        lookup[vkey] = len(vertices)
                        vertices.append(M @ d.vertices[k].co)
                    face.append(lookup[vkey])
                faces.append(tuple(face))
                smooth.append(poly.use_smooth)
            original.to_mesh_clear()
        bpy.ops.object.select_all(action="DESELECT")
        parts = []
        triangles = 0
        points = []
        for material, (faces, verts, keys, smooth) in meshdata.items():
            d = bpy.data.meshes.new(key + " " + material.name)
            d.from_pydata(verts, [], faces)
            d.update()
            for p, sm in zip(d.polygons, smooth):
                p.use_smooth = sm
            d.materials.append(simplify(material))
            obj = bpy.data.objects.new(d.name, d)
            scene.collection.objects.link(obj)
            obj.select_set(True)
            parts.append(obj)
            triangles += sum(len(f) - 2 for f in faces)
            points.extend(verts)
        if not parts:
            raise ValueError("No visible meshes for " + key)
        view.objects.active = parts[0]
        view.update()
        options = {
            "filepath": str(filename),
            "export_format": "GLB",
            "use_selection": True,
            "export_animations": False,
            "export_cameras": False,
            "export_lights": False,
            "export_yup": True,
            "export_normals": True,
            "export_materials": "EXPORT",
            "export_extras": False,
            "check_existing": False,
        }
        if "FINISHED" not in bpy.ops.export_scene.gltf(**options):
            raise RuntimeError("Export failed")
        dimensions = [
            round(max(v[j] for v in points) - min(v[j] for v in points), 5)
            for j in range(3)
        ]
        made[key] = {
            "file": filename.name,
            "source_object": parent,
            "origin": pivot,
            "axis_blender": axis,
            "axis_gltf": {"X": "+X", "Y": "-Z", "Z": "+Y"}[axis],
            "size_m_xyz_gltf": [dimensions[0], dimensions[2], dimensions[1]],
            "triangles": triangles,
            "materials": len(parts),
        }
        print("EXPORTED", key, triangles, dimensions, flush=True)
        for ob in parts:
            bpy.data.objects.remove(ob, do_unlink=True)
    if not args.only:
        (output / "catalog.json").write_text(
            json.dumps(made, indent=2, ensure_ascii=False) + "\n", encoding="utf8"
        )


if __name__ == "__main__":
    main()
