# Cascade

> **From GitHub** The [complete studio](https://github.com/pradeepxkapoor/yield-open/releases/tag/v1.0.0) supplies the large files used in this guide. To add them to a clone, see [the installation steps](../RELEASE.md).

One camera takes the wheel from its last suspension to the floor of the pit. Two ropes snap, two pinions come loose and the steel ball swings back across a broken arc. The guard, flywheel and slings share the end pose of First Strike. The control bank uses nine components from the three close-ups.

[Get the shot with the full studio](https://github.com/pradeepxkapoor/yield-open/releases/tag/v1.0.0) · [Open the editing guide](index.html) · [Credits](CREDITS.md)

## Use just one part

- Open **scenes/Cascade.blend** to edit the 3D shot. Its camera and motion play offline. Use a rendered view for the reflections. Choose File, Append and open the Collection folder to reuse part of the scene.
- Open **scenes/Sound edit.blend** for the four stem tracks. Keep the audio and preview folders beside scenes. Mute the four stems and unmute the fifth track to hear the mastered version.
- Import a standalone GLB from **props**. The catalog lists origin, orientation and dimensions in metres. Portable materials approximate the native shaders. Use the main scene for matched reflections and deformation.
- Copy **workflow/DriveBelt.cube** for the shared enamel and brass color transform. The final look also blends it with the base picture and applies the curves in the finish script.
- Check the visual prompt in [reference-prompt.txt](reference-prompt.txt). It is included for context. Rebuilding needs no image service, key, cloud account or reference photo.

## Rigid animation

The motion table in **props/motion.json** names each GLB. Apply row zero to the first frame and sample at 24 fps. Translate in metres and rotate with the supplied xyzw quaternion. Objects with internal deformation or independently moving children need the native project for those details.

## Rebuild

Use Blender 5.3, Python 3.11 or newer, FFmpeg and FFprobe. The sound scripts use NumPy and SciPy. Run from this folder with Blender and FFmpeg on your PATH. The examples use uv for the Python packages. An existing Python with the same packages works too.

```sh
python workflow/verify.py
blender -b --factory-startup --python-exit-code 1 -P scene/build.py -- --save "Cascade.blend" --directory build
blender -b "build/Cascade.blend" --python-exit-code 1 -P workflow/check_scene.py
blender -b "build/Cascade.blend" --python-exit-code 1 -P workflow/render.py -- --out build/test --size 50 --samples 8 --frames 1,17,32,63,82,111,140,180,210,243,288,312
blender -b "build/Cascade.blend" --python-exit-code 1 -P workflow/render.py -- --out build/frames
uv run --no-project --with numpy --with scipy python audio/mix.py --out build/mix
python workflow/finish.py build/frames build/shot.mp4 --audio "build/mix/Cascade.wav"
uv run --no-project --with numpy python workflow/compare_frames.py build/frames build/shot.mp4
blender -b "build/Cascade.blend" --python-exit-code 1 -P workflow/export_props.py -- --out build/props
blender -b "build/Cascade.blend" --python-exit-code 1 -P workflow/export_motion.py -- --out build/props/motion.json
blender -b --factory-startup --app-template Video_Editing --python-exit-code 1 -P workflow/sound_edit.py -- --movie build/shot.mp4 --mix build/mix --out "build/Sound edit.blend"
```

The renderer can resume a folder of complete PNGs. Start each preset in a fresh output directory. Set **--device cpu** on a computer without a supported graphics card. The finish script checks the frame count and dimensions before encoding. Its **--encoder** flag selects a compatible H.264 encoder. No raw frame cache is required in the archive.

## Change the shot

The preset in **scene/settings.json** controls the casting and stripe colors, secondary chip and spark counts, dust, seed, blur, exposure and sample count. Choose another preset with **--settings** after the separator on the build command. Use the full preset for the published integrity checks.

## Rebuild the fall

The default build loads **scene/rigid.npz**, a portable, non-pickled array cache. A copy of the original scene is unnecessary. **scene/clock.py** stores the shared end pose, release timing and slow-motion curve. The overhead structure, centre bearing, initial throws, flexible parts and camera are directed. PyBullet calculates collisions for 240 released parts against proxies of the pit, hub and surviving castings at 180 steps per second. The wood chips, grit, sparks and plumes are separate layers. This is staged animation, with no engineering or safety interpretation.

To compute a separate take, run this from the kit root.

```sh
uv run --no-project --python 3.11 --with numpy --with scipy --with pybullet==3.2.7 python scene/solve.py --out build/new-rigid.npz
uv run --no-project --with numpy python workflow/check_cache.py build/new-rigid.npz
```

To use that result, copy the entire kit into a working folder, replace **scene/rigid.npz** in the copy and rebuild picture and sound together. Supply **--seed** to solve.py for a different throw. Different Bullet builds can change the landing. The included cache locks the original motion. Large pose changes may need a camera adjustment in **scene/optics.py**.

## Place the wheel in another scene

Use the hub, bearing, 16 rims and eight ribs from **props**. Each shares the same clock in the motion table. Do not parent a rim to its spoke when applying those world transforms. The staircase and rear platform rotate at different joints. The steel sling props contain their initial shape, while the scene retains the animated individual ends.

The **components** directory holds the original inputs. The gauge supplies housing, scale and sector. The oil shot supplies feed, olive, threads, valve and nut. The belt contributes the torn cover. The insert loader reads this project's tightly packed GLBs with baked transforms. The inserts have been enlarged for the wide shot and given the mill's shared materials.

The event list in **audio/mix/events.csv** combines hand-timed cues with a selection of major contacts. Change the level of any of the four groups in **audio/mix.json**. Mill carries the engine and air. Iron carries tension and friction. Impact carries principal hits. Falling carries the scattered pieces.

Render timing and shading can vary with Blender version, graphics device and denoising. The original project file is the visual reference. Use the checks on an unmodified copy before adapting the scene. The release is local. Check [licensing](CREDITS.md) before distributing it.
