# Yield · Under Load

> **From GitHub** The [complete studio](https://github.com/pradeepxkapoor/yield-open/releases/tag/v1.0.0) supplies the large files used in this guide. To add them to a clone, see [the installation steps](../RELEASE.md).

A 76-second film in eleven movements. A polished sphere tears into an engine. The camera stays with the machine until the last few strands hold. Six material studies and three close-ups delay the fall. The oil drop carries us back to the damaged wheel.

## Start here

Open **timeline/Under Load.blend** in Blender 5.3 for editable cuts. The picture is on track 5. Three stereo tracks play below it. The fourth is the mastered comparison and starts muted. Mute the first three before listening to the comparison. Only the separate WAVs are used for sound.

Open **timeline/Under Load.otio** in an application that reads OpenTimelineIO. If it asks for media, point it to the adjacent **media** and **audio** folders. **timeline/cuts.csv** lists the in and out points for other editors. Each timecode is hours, minutes, seconds and frames at 24 fps. Stops are exclusive.

Both timelines reference the available source picture with extra frames around the material studies. **edit/picture.py** applies the final matching curves to these early studies. The mill scenes already carry their finished grade. Use the movie export for the exact published color and the timelines to start a new edit.

## Rebuild the movie

The package is self-contained apart from software. Start with Python 3.11 or later and FFmpeg with FFprobe, AAC and an H.264 encoder. Run in the folder containing this guide. Use a fresh output folder for each version. No account, paid model, download or 3D render is needed to cut the included material. The mix and audit scripts use NumPy and SciPy. The examples use uv to provide those libraries.

```sh
python -B edit/verify.py
python -B edit/picture.py build/film.mp4
uv run --no-project --with numpy --with scipy python -B edit/audit.py build/film.mp4 --report build/check.csv
```

The export chooses an encoder present in FFmpeg. For a compatible NVIDIA GPU use **--encoder h264_nvenc**. Choose **--encoder h264_mf** on Windows or **--encoder h264_videotoolbox** on macOS if desired. Compression can vary by device.

## Make your own cut

Copy **cut.json** to **my-cut.json**. Each row names a movie and matching WAV by a single file stem. Change the order, shorten or lengthen shots within their handles, or change per-chapter gain. Start and end are zero-based source frames. The end is the first frame left out. Adjust **bridge_ms** to change how far available sound from either side crosses a cut. **internal** records the camera changes already present inside a source. It does not create cuts. The Blender timeline numbers its first frame 1.

```sh
python -B edit/sequence.py --cut my-cut.json --out build/revision
uv run --no-project --with numpy --with scipy python -B edit/sound.py --cut my-cut.json --out build/revision/audio
python -B edit/picture.py build/revision/film.mp4 --cut my-cut.json --audio "build/revision/audio/Under Load.wav"
blender -b --factory-startup --app-template Video_Editing --python-exit-code 1 -P edit/blender_cut.py -- --cut my-cut.json --mix build/revision/audio --out build/revision/edit.blend
uv run --no-project --python 3.11 --with opentimelineio python -B edit/interchange.py --cut my-cut.json --audio build/revision/audio --out build/revision/edit.otio
uv run --no-project --with numpy --with scipy python -B edit/audit.py build/revision/film.mp4 --cut my-cut.json --master "build/revision/audio/Under Load.wav"
```

The mix builds a linked stereo gain envelope across three layers. Location contains the shot mixes and handles. Flywheel adds a changing vibration and short stereo passes. Rooms supplies the shared reflections. The stem sum reproduces the master to rounding accuracy. Each individual engine kit has the earlier, more detailed sound edit.

The chapters are embedded in the movie. Markers in Blender, the interchange file and the CSV come from the same cut. If you edit the Blender timeline directly, use that editor's export. It does not rewrite the JSON.

## Reuse

All edits stay local. Read [the credits](CREDITS.md) before publishing. Source images in the film are rendered from the project's own geometry. External research photos are excluded. The original motion studies are framed as cinematic experiments. Their animations are unsuitable for engineering analysis.
