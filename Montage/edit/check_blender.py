"""Check the source handles of each strip in a relocated cut."""

import bpy, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sequence import CUT, read_cut

if not bpy.app.background or not bpy.data.filepath:
    raise RuntimeError("Load the assembly in a background process.")
s = bpy.context.scene
cut = read_cut(Path(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else CUT)
assert s.frame_end == cut["frames"] and s.frame_start == 1 and s.render.fps == 24
for loc in bpy.utils.blend_paths():
    assert loc.startswith("//") and Path(bpy.path.abspath(loc)).is_file(), loc
clips = sorted(
    [v for v in s.sequence_editor.strips if v.type == "MOVIE"],
    key=lambda v: v.left_handle,
)
assert len(clips) == len(cut["clips"]) == len(s.timeline_markers)
assert sorted(m.frame for m in s.timeline_markers) == [
    i["at"] + 1 for i in cut["clips"]
]
for v, c in zip(clips, cut["clips"]):
    assert Path(v.filepath).stem == c["id"] and not v.mute, v.name
    assert (
        v.left_handle - 1 == c["at"] and v.right_handle - v.left_handle == c["frames"]
    ), v.name
    assert int(v.frame_offset_start) == c["start"], v.name
a = [a for a in s.sequence_editor.strips if a.type == "SOUND"]
assert len(a) == 4 and sum(not v.mute for v in a) == 3
assert all(
    v.left_handle == 1
    and v.right_handle == s.frame_end + 1
    and v.mute == (v.channel == 4)
    for v in a
)
print("PASS", len(clips), "movie strips, 4 sound tracks and relative paths.")
