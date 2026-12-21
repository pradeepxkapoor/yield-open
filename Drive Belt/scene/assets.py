"""Collection and shading assets. All animation is baked into native data."""

for collection in list(bpy.data.collections):
    if not len(collection.objects):
        bpy.data.collections.remove(collection)
        continue
    collection.asset_mark()
    collection.asset_data.description = (
        "Yield | Drive Belt. "
        + collection.name.split("|")[-1].strip()
        + ". 10 cm per Blender unit. 24 fps."
    )
    collection.asset_data.tags.new("Drive Belt")
    collection.asset_data.tags.new("Machinery")
for m in [
    rubber,
    inner,
    edge,
    pigment,
    web,
    green,
    greenedge,
    iron,
    brass,
    steel,
    gold,
    brick,
    tin,
    shine,
] + cord_mats:
    m.asset_mark()
    m.asset_data.description = "Yield | Cycles. Belt top uses UVs. Other finishes use object or generated coordinates."
    m.asset_data.tags.new("Drive Belt")
nt.asset_mark()
s.unit_settings.system = "METRIC"
s.unit_settings.scale_length = 0.1
s.render.filepath = "//../renders/"
s["shot"] = "Drive Belt"
s["seed"] = cfg["seed"]
s["cords"] = cfg["cords"]
s["clips"] = cfg["clips"]
s["filaments"] = cfg["filaments"]
s["preset"] = json.dumps(cfg, sort_keys=True)
for ui in bpy.data.screens:
    for a in ui.areas:
        # Avoid recording a contributor's home folder in the Shading workspace.
        for sp in a.spaces:
            if sp.type == "FILE_BROWSER" and sp.params:
                sp.params.directory = b"//"
        if a.type == "VIEW_3D":
            area3 = a.spaces.active
            area3.overlay.show_overlays = False
            area3.shading.type = "SOLID"
            area3.shading.color_type = "MATERIAL"
            area3.region_3d.view_perspective = "CAMERA"
            area3.region_3d.view_camera_zoom = 12
doc = bpy.data.texts.new("READ ME")

doc.write("""YIELD    /    DRIVE BELT

Seven seconds, 168 frames at 24 fps. Use the timeline markers to move between events.
The outer rubber and reinforcement are native absolute shape keys. No playback scripts.
The drum, hinge clips, loose parts, camera and focus are keyed independently.
One Blender unit = 10 cm. The scene displays physical measurements in metric units.
Use the rendered view for the wear pattern and the fine ridges. The workbench uses swatches.
Append collections from this file or export selected parts via the scripts in workflow.
For new variations use scene/settings.json and see WORKFLOW.md.
""")
