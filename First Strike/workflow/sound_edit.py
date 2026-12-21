"""Build an editable audio timeline with a movie reference in Blender's Video Editing template."""

import argparse
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

import bpy

if not bpy.app.background or bpy.data.filepath:
    raise RuntimeError(
        "Start a fresh Blender background process using --app-template Video_Editing."
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path, default=Path(__file__).resolve().parents[1]
    )
    parser.add_argument("--mix", type=Path, help="Folder of alternate WAV files")
    parser.add_argument("--movie", type=Path, help="Alternate 228-frame picture")
    parser.add_argument("--out", type=Path, help="New Blender timeline")
    parser.add_argument("--replace", action="store_true")
    args = parser.parse_args(
        sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    )
    base = args.root.resolve()
    mix = (args.mix or base / "audio/mix").resolve()
    movie = (args.movie or base / "preview/first-strike.mp4").resolve()
    dest = (args.out or base / "scenes/Sound edit.blend").resolve()
    if (
        dest.suffix.lower() != ".blend"
        or dest == (base / "scenes/First Strike.blend").resolve()
    ):
        parser.error("Choose a separate .blend file for the audio timeline")
    if dest.exists() and not args.replace:
        raise FileExistsError("Use another --out path or --replace.")
    dest.parent.mkdir(exist_ok=True, parents=True)
    bpy.context.preferences.filepaths.save_version = 0
    # Establish the base folder with an empty file. Leave the destination alone
    # until all source files have been read and their durations checked.
    with NamedTemporaryFile(
        dir=dest.parent, suffix=".blend", delete_on_close=False
    ) as anchor:
        anchor.close()
        bpy.ops.wm.save_as_mainfile(
            filepath=anchor.name, compress=True, relative_remap=False
        )

    def relative(p):
        if not p.is_file():
            raise FileNotFoundError(p)
        return bpy.path.relpath(str(p), start=str(dest.parent)).replace(chr(92), "/")

    s = bpy.context.scene
    s.name = "First Strike | Sound edit"
    s.render.fps, s.render.fps_base = 24, 1
    s.frame_start, s.frame_end = 1, 228
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = (
        1920,
        1080,
        100,
    )
    s.render.use_sequencer = True
    s.render.filepath = "//../renders/Sound edit"
    s.render.ffmpeg.audio_mixrate = 48000
    s.render.ffmpeg.audio_bitrate = 320
    s.sync_mode = "AUDIO_SYNC"
    s.view_settings.view_transform = "Standard"
    s.view_settings.look = "None"
    s.view_settings.exposure = 0
    ed = s.sequence_editor_create()
    reference = ed.strips.new_movie("Picture only", relative(movie), 6, 1)
    if reference.duration != 228:
        raise ValueError(f"Expected 228 movie frames. Found {reference.duration}.")
    reference.filepath = relative(movie)
    reference.color_tag = "COLOR_04"
    reference.lock = True
    ed.channels[6].name = "Picture"
    for ch, (stem, tag) in enumerate(
        [
            ("Mill", "COLOR_05"),
            ("Glass", "COLOR_06"),
            ("Iron", "COLOR_02"),
            ("Sling", "COLOR_03"),
            ("First Strike", "COLOR_08"),
        ],
        1,
    ):
        path = mix / (stem + ".wav")
        name = stem if ch != 5 else "Master • reference only"
        audio = ed.strips.new_sound(name, relative(path), ch, 1)
        if audio.duration != 228:
            raise ValueError(f"Expected 9.5 seconds of audio for {stem}.")
        audio.show_waveform = True
        audio.color_tag = tag
        audio.sound.filepath = relative(path)
        audio.mute = ch == 5
        ed.channels[ch].name = name
    for strip in ed.strips:
        strip.select = False
    for f, label in [
        (1, "Swing"),
        (49, "Glass"),
        (67, "Shards"),
        (89, "Brake"),
        (127, "Wheel"),
        (180, "Catch"),
        (185, "Wire"),
    ]:
        s.timeline_markers.new(label, frame=f)
    s.frame_set(1)
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type == "FILE_BROWSER" and space.params:
                    space.params.directory = b"//"
    bpy.data.texts.new("READ ME").write(
        "The film is a locked picture guide. Only the four independent stems play.\n"
        "To hear the normalized master alone, mute 1 through 4 and unmute 5.\n"
        "Media paths are relative. Keep the preview and audio folders alongside scenes.\n"
        "Set playback to 24 fps. The timing markers match the original shot.\n"
    )
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True, relative_remap=False)
    print("SOUND EDIT", dest.name, len(ed.strips), "strips", flush=True)


if __name__ == "__main__":
    main()
