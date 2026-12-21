"""Create an unlocked 24 fps assembly with three synchronized stereo stems."""

from pathlib import Path
import bpy, sys, os, argparse
from tempfile import NamedTemporaryFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sequence import ROOT, CUT, MEDIA, read_cut


def main():
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Run this builder in a fresh, background Blender instance.")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cut", type=Path, default=CUT)
    p.add_argument("--media", type=Path, default=MEDIA)
    p.add_argument("--mix", type=Path, default=ROOT / "audio")
    p.add_argument("--out", type=Path, default=ROOT / "timeline" / "Under Load.blend")
    args = p.parse_args(
        sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    )
    cfg = read_cut(args.cut)
    dest = args.out.resolve()
    if dest.exists():
        raise FileExistsError("Choose a new timeline filename.")
    dest.parent.mkdir(exist_ok=True, parents=True)
    bpy.context.preferences.filepaths.save_version = 0
    with NamedTemporaryFile(
        dir=dest.parent, suffix=".blend", delete_on_close=False
    ) as blank:
        blank.close()
        bpy.ops.wm.save_as_mainfile(
            filepath=blank.name, relative_remap=False, compress=True
        )

    def local(path):
        if not path.is_file():
            raise FileNotFoundError(path)
        return bpy.path.relpath(str(path.resolve()), start=str(dest.parent)).replace(
            chr(92), "/"
        )

    s = bpy.context.scene
    s.name = cfg["title"]
    s.frame_start = 1
    s.frame_end = cfg["frames"]
    s.render.fps = 24
    s.render.fps_base = 1
    s.render.resolution_x = 1920
    s.render.resolution_y = 1080
    s.render.resolution_percentage = 100
    s.render.use_sequencer = True
    s.render.filepath = "//../build/under-load"
    s.render.ffmpeg.audio_mixrate = 48000
    s.render.ffmpeg.audio_bitrate = 320
    s.sync_mode = "AUDIO_SYNC"
    s.view_settings.view_transform = "Standard"
    s.view_settings.look = "None"
    s.view_settings.exposure = 0
    ed = s.sequence_editor_create()
    # The untrimmed head of each camera is kept outside its strip handles.
    for i, c in enumerate(cfg["clips"]):
        name = f"{i + 1:02d}    {c['title']}"
        path = local(args.media / (c["id"] + ".mp4"))
        pos = 1 + c["at"]
        end = pos + c["frames"]
        v = ed.strips.new_movie(name, path, 5, pos - c["start"])
        v.filepath = path
        if v.duration != c["length"]:
            raise ValueError(f"{v.name} has {v.duration} frames.")
        v.left_handle = pos
        v.right_handle = end
        v.color_tag = {"mill": "COLOR_04", "lamp": "COLOR_02", "table": "COLOR_05"}[
            c["look"]
        ]
        s.timeline_markers.new(name, frame=pos)
        if v.left_handle != pos or v.right_handle != end:
            raise ValueError("Cut moved")
    ed.channels[5].name = "Picture"
    for i, stem in enumerate(["Location", "Flywheel", "Rooms", "Under Load"], 1):
        src = local(args.mix / (stem + ".wav"))
        name = stem if i != 4 else "Comparison master"
        sound = ed.strips.new_sound(name, src, i, 1)
        sound.sound.filepath = src
        sound.show_waveform = True
        sound.mute = i == 4
        sound.color_tag = ["COLOR_03", "COLOR_04", "COLOR_05", "COLOR_08"][i - 1]
        ed.channels[i].name = name
        if sound.duration != cfg["frames"]:
            raise ValueError("Rebuild sound.py after changing cut length")
    for item in ed.strips:
        item.select = False
    s.frame_set(1)
    for ui in bpy.data.screens:
        for area in ui.areas:
            for sp in area.spaces:
                if sp.type == "FILE_BROWSER" and sp.params:
                    sp.params.directory = b"//"
    bpy.data.texts.new("READ ME").write("""YIELD    /    UNDER LOAD

Movies are unlocked. Each cut has a marker on its first visible frame.
Channel 1 plays the scene sound, 2 the rotation and air, 3 the room.
Channel 4 is a muted master for comparison. Solo it to check the sum.
Channel 5 contains the source pictures. The publication export also applies
the matching curves from edit/picture.py to the early tabletop shots.
The film clock starts at frame zero in cut.json and frame one here.
The timeline does not run code or need any cloud service.
""")
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), relative_remap=False, compress=True)
    print("EDIT SAVED", len(ed.strips), "strips", s.frame_end, "frames")


if __name__ == "__main__":
    main()
