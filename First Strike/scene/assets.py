# Every saved motion is a native keyframe or a curve shape key.
# Collections with no children are skipped. Import grouped geometry with File > Append.
for collection in list(bpy.data.collections):
    if not len(collection.objects):
        bpy.data.collections.remove(collection)
        continue
    collection.asset_mark()
    collection.asset_data.description = (
        "Yield / First Strike. "
        + collection.name.split("|")[-1].strip()
        + ". Units in metres, 24 frames per second."
    )
    collection.asset_data.tags.new("First Strike")
    collection.asset_data.tags.new("Industrial")
for m in [
    green,
    greenedge,
    iron,
    chrome,
    wire,
    brass,
    glass,
    steel,
    gold,
    deck,
    cut,
    brick,
]:
    m.asset_mark()
    m.asset_data.description = (
        "Procedural material in object coordinates. Preview in Cycles."
    )
    m.asset_data.tags.new("First Strike")
for ng in [nt]:
    ng.asset_mark()
s.unit_settings.system = "METRIC"
s.render.filepath = "//../renders/"
s["shot"] = "First Strike"
s["fps_reference"] = FPS
s["seed"] = cfg["seed"]
s["material_units"] = "metres"
# Leave a clean, manageable view for artists.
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
doc.write("""YIELD   /   FIRST STRIKE
One camera, 228 frames at 24 fps. Space plays, Home fits the timeline.
Use the timeline markers to jump between contact, release and catch.
The solid viewport shows material swatches. Use Cycles for the actual glass and metal.
For reuse, append a collection or material from this file. Keep its parent objects.
Wheel and fraying strands are in 04. The ball and its twisted rope are in 06.
Glass and its fracture are in 08. Small shards, airborne parts and sparks are in 09.
Lighting and optics can be changed independently of all geometry.
The camera and motion are baked as editable keys. No external scripts are needed for playback.
The supplied source rebuilds the scene and supports variations. Read README.md before rebuilding.
""")
