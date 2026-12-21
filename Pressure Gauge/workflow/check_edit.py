"""Open the sound project in the background to check the edit after moving the kit."""

import bpy
from pathlib import Path

if not bpy.app.background or not bpy.data.filepath:
    raise RuntimeError(
        "Run this check with the sound project loaded in a background Blender."
    )
s = bpy.context.scene
if not s.sequence_editor or len(s.sequence_editor.strips) != 6:
    raise AssertionError("Expected one picture, four layers and a reference master")
if (
    s.render.fps != 24
    or s.render.fps_base != 1
    or s.frame_start != 1
    or s.frame_end != 180
):
    raise AssertionError("Incorrect timeline")
for location in bpy.utils.blend_paths():
    if not location.startswith("//") or not Path(bpy.path.abspath(location)).is_file():
        raise AssertionError("Unresolved or absolute path: " + location)
expected = {
    1: "Mill.wav",
    2: "Movement.wav",
    3: "Glass.wav",
    4: "Spring.wav",
    5: "Pressure Gauge.wav",
}
for strip in s.sequence_editor.strips:
    if (strip.left_handle, strip.right_handle) != (1, 181) or strip.duration != 180:
        raise AssertionError("Unexpected edit point: " + strip.name)
    if strip.channel == 6:
        if strip.type != "MOVIE" or not strip.lock:
            raise AssertionError("Missing locked video reference")
    elif (
        strip.type != "SOUND"
        or Path(strip.sound.filepath).name != expected[strip.channel]
    ):
        raise AssertionError("Wrong audio file: " + strip.name)
    if strip.mute != (strip.channel == 5):
        raise AssertionError("Check the reference mute and stem mutes.")
print(
    "PASS  Four active stems, one muted master and one locked picture. All media resolved."
)
