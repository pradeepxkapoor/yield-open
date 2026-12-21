"""Collection and shading assets. All animation is baked into native data."""

for collection in list(bpy.data.collections):
    if not len(collection.objects):
        bpy.data.collections.remove(collection)
        continue
    collection.asset_mark()
    collection.asset_data.description = (
        "Yield | Pressure Gauge. "
        + collection.name.split("|")[-1].strip()
        + ". 10 cm per Blender unit. 24 fps."
    )
    collection.asset_data.tags.new("Pressure Gauge")
    collection.asset_data.tags.new("Machinery")
for m in bpy.data.materials:
    if m.users == 0:
        continue
    m.asset_mark()
    m.asset_data.description = "Yield | Cycles. Procedural shader for Cycles."
    m.asset_data.tags.new("Pressure Gauge")
nt.asset_mark()
s.unit_settings.system = "METRIC"
s.unit_settings.scale_length = 0.1
s.render.filepath = "//../renders/"
s["shot"] = "Pressure Gauge"
s["seed"] = cfg["seed"]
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

doc.write("""YIELD   /   PRESSURE GAUGE

180 frames at 24 fps. Use the timeline markers for the action.
The camera and all animation are stored in this scene. No scripts run on opening.
Use Cycles to see the materials. A drawing unit equals ten centimetres.
The sound edit lives in its own scene. See README.md for rebuilds.
""")
