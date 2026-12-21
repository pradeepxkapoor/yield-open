# Rebuild First Strike

Run these commands from the extracted **First Strike** folder. All scripts read local files. Use separate output names for experiments. Keep source files, sound sources and the original scene together.

## What to install

| Task | Tools |
| --- | --- |
| Play the shot and make a preset | A browser with local MP4 and WAV playback |
| Edit, build or render | Blender 5.3.1, including Cycles and the bundled glTF exporter |
| Inspect the kit or rebuild the color table | Python 3.12 or newer |
| Remake the master and stems | Python, NumPy, SciPy and FFmpeg with WAV, Vorbis and loudness filtering |
| Finish a movie | Python, FFmpeg with the selected H.264 encoder and AAC, plus ffprobe for inspection |

The supplied scenes and WAVs work without rebuilding anything. All command examples assume the tools are on your path. On Windows, a PowerShell session can run a program with spaces in its path using `& "your path to blender.exe"` in place of `blender`. The sound and finishing tools also accept an `FFMPEG` environment variable pointing to an executable. Blender uses its own Python installation.

## 1. Try a variation

Open [the guide](index.html#rebuild), change the colors or break pattern and save the preset next to this document as `preset.json`. For a hand-written example, save the following as the same file.

```json
{
  "glass_rays": 26,
  "wire_breaks": 6,
  "wheel_speed": 2.74,
  "gold_light": "fe9243",
  "initial_dust": false
}
```

Run the first line to build a new project. Run the second line to check it. These operations create no rendered footage.

```sh
blender -b --factory-startup --python-exit-code 1 -P scene/build.py -- --settings preset.json --save Variant.blend --audit
blender -b --factory-startup --python-exit-code 1 scenes/Variant.blend -P workflow/check_scene.py -- preset.json
```

To reconstruct the original scene, leave out the preset.

```sh
blender -b --factory-startup --python-exit-code 1 -P scene/build.py -- --save Rebuild.blend --audit
blender -b --factory-startup --python-exit-code 1 scenes/Rebuild.blend -P workflow/check_scene.py
```

The supplied version has 8,020 objects, 664 glass pieces and 28 loose wire ends. The example above changes it to 533 glass pieces and 12 wire ends. The generator saves the camera, object animation and curve shapes as native Blender data. The audit samples rays from the camera and prints nearby objects for review. It is a framing aid. Inspect the result before committing to a full render.

### Settings

Each preset overrides only the keys it supplies in [scene/settings.json](scene/settings.json). The guide exports those overrides locally. Importing a preset does not modify an already open project.

| Setting | Effect |
| --- | --- |
| `seed` | Integer seed for the main random sequence. Some detail layers use their own fixed seed. |
| `enamel_dark`, `enamel_light` | Six hex digits without a hash sign, for the paint endpoints |
| `gold_dark`, `gold_light` | Same format, for the gilt pinstriping |
| `glass_rays` | 12 to 72 radial divisions. The number of shards also depends on the irregular rings. |
| `wire_breaks` | 0 to 14 break events, each with two loose ends |
| `wheel_speed` | Initial shaft speed in radians per second of scene time |
| `initial_dust` | Enables the plumes from the break. Room haze is separate. |
| `exposure`, `shutter`, `samples` | Exposure in stops, shutter interval in frames and maximum Cycles samples per pixel |

## 2. Inspect a still before rendering

This example renders a single small frame of the saved variation. Replace `scenes/Variant.blend` with `"scenes/First Strike.blend"` to try the original. Review the first contact on frame 49, the sparks on 119, the dust on 171 and the close-up on 228.

```sh
blender -b --factory-startup --python-exit-code 1 scenes/Variant.blend -P workflow/render.py -- --frames 119 --samples 8 --size 40 --out var/check
```

For a faster framing test while building from source, use the generator directly. This omits fracture detail and haze. The pane stays intact.

```sh
blender -b --factory-startup --python-exit-code 1 -P scene/build.py -- --test --lite --clear --frame 49 --samples 4 --size 30 --out var/blocking
```

## 3. Render a sequence

```sh
blender -b --factory-startup --python-exit-code 1 "scenes/First Strike.blend" -P workflow/render.py -- --out renders
```

The script chooses a supported GPU or falls back to the CPU. Request `--device cpu` to render on a CPU or `--device gpu` to require an accelerator. For a partial run, add `--start 1 --end 72`. The default scene uses adaptive sampling up to 160 samples, motion blur and denoising. The window reflections, airborne glass and dust are expensive. Short tests should include a dusty frame as well as the opening.

The output is 228 PNGs, named `0001.png` through `0228.png`. Repeating the command skips complete files and stops on an incomplete image. Move incomplete frames out of the way before resuming. Choose a fresh folder for each new look or camera. The renderer cannot tell whether an existing file came from an older variation. Use `--replace` only when deliberately replacing a render. Allow about 1.5 GB for a full set of frames at production resolution.

## 4. Mix sound

Use the supplied audio directly, adjust the four strips in **scenes/Sound edit.blend**, or rebuild the sound. To use the script with an existing Python environment containing NumPy and SciPy, run the first command. The second line is an alternative using uv, which may download missing libraries the first time.

```sh
python audio/mix.py --out remix
uv run --no-project --with numpy --with scipy python audio/mix.py --out remix
```

Run only one of the two alternatives per destination. The mix uses FFmpeg to read the source sounds and finish the stereo master. Supply `--scene-settings preset.json` when changing the wire count. Copy [audio/mix.json](audio/mix.json) to experiment with individual levels, room decay or cue times, then point `--settings` to that copy. Preserve the four layer names and 48 kHz sample rate.

To open that remix in a new editable sound timeline, use the movie supplied with the kit or add `--movie path/to/your-film.mp4` for another 228-frame cut.

```sh
blender -b --factory-startup --python-exit-code 1 --app-template Video_Editing -P workflow/sound_edit.py -- --mix remix --out scenes/Remix.blend
```

The picture is locked. Its embedded audio is excluded. The muted fifth audio strip holds the mastered version for comparison. The four active effects strips can be trimmed, muted, moved or keyframed independently.

## 5. Finish a movie

```sh
python workflow/finish.py renders var/first-strike.mp4
```

This checks every frame, applies the finishing color, includes the default master and writes a new movie. Supply `--audio "remix/First Strike.wav"` for a custom track or `--silent` for picture only. The script selects the first available encoder in this order, libx264, h264_mf, h264_videotoolbox and h264_nvenc. To specify one, add an option such as `--encoder h264_nvenc`. The supplied film uses that option. The encoder and hardware may affect exact pixels.

The frame sequence already includes the scene's AgX display transform. The finishing pass blends in [FirstStrike.cube](workflow/FirstStrike.cube) at 39 percent, then applies the curves in [finish.py](workflow/finish.py). Use `--flat` to skip this extra pass. Do not apply the display transform a second time. To recreate the original color table or try a reduced version, run either of these.

```sh
python workflow/palette.py var/original.cube
python workflow/palette.py var/subtle.cube --amount 0.5 --size 33
```

## 6. Export individual parts or all the motion

These exporters work in independent background sessions. The moving assembly uses just the mechanism, with its props and glass, and leaves out the hall and small effects. The static exporter groups evaluated geometry by material relative to each part's pivot. It writes a catalog including dimensions in meters, axes and triangle counts.

```sh
blender -b --factory-startup --python-exit-code 1 "scenes/First Strike.blend" -P workflow/export_props.py -- --out var/parts
blender -b --factory-startup -t 3 --python-exit-code 1 "scenes/First Strike.blend" -P workflow/export_motion.py -- --out var/parts/mechanism.glb
blender -b --factory-startup --python-exit-code 1 -P workflow/check_props.py -- var/parts
```

The example limits Blender to three threads for the animated export. The exported data is the same as with eight threads in our test. For a single prop use `--only flywheel` or another key in the [catalog](props/catalog.json) with the first command. The last command expects the full set. The moving export starts at zero in ordinary glTF players. Add `--one-based` when reimporting to align with Blender frame 1. The check for the animated prop measures travel for the original action. Adjust it if your change intentionally limits that travel.

## 7. Check a copy of the release

```sh
python workflow/verify.py
python workflow/verify.py --blender
```

The first command checks local links, GLBs, cues, WAVs and, when ffprobe is available, movie timing. The second repeats those checks, reopens both Blender projects and imports all nine GLBs. If Blender is outside your path, supply its executable after `--blender`. A clean run requires no rendering.

If you rendered the PNG sequence, you can check the order of the encoded frames against it with NumPy and FFmpeg. The check applies the same color finish, compares small grayscale images and flags likely duplicates, shifts or large changes. Review flagged frames visually. Intentional stills or a custom grade can trigger warnings.

```sh
python workflow/compare_frames.py renders var/first-strike.mp4 --csv var/frame-check.csv
```

## Source map

[scene/build.py](scene/build.py) loads the scene files into one shared Blender namespace in a fixed order. Run the entry point instead of individual modules.

| Where to change it | Contents |
| --- | --- |
| [materials.py](scene/materials.py) | Metal, glass, chips, roughness and wear |
| [mill.py](scene/mill.py), [dress.py](scene/dress.py) | Engine hall, pit, ironwork, stairs and pipes |
| [engine.py](scene/engine.py) | Wheel, spokes, journals, reduction gears and suspended slings |
| [impact.py](scene/impact.py) | Pendulum, brake, pane subdivision and the conversion between screen time and scene time |
| [fx.py](scene/fx.py) | Small debris, bolts, dust particles and sparks |
| [motion.py](scene/motion.py) | Swing, guided collapse, trajectories, camera path and focus |
| [tension.py](scene/tension.py) | Wire break times and recoil shapes |
| [lighting.py](scene/lighting.py), [finish.py](scene/finish.py) | Windows, haze, dust plumes and glare inside Blender |
| [assets.py](scene/assets.py), [audit.py](scene/audit.py) | Asset marks, relative paths, opening view and camera checks |

For retiming, edit the screen-to-scene time pairs in `clock` in the impact module, keep the times increasing, and check the sound cues, markers, wire breaks and the guide. The movie, master and kit checks assume a 228-frame shot. A change in duration also needs an update to those files.
