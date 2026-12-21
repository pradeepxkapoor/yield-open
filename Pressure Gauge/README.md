# Redline

> **From GitHub** The [complete studio](https://github.com/pradeepxkapoor/yield-open/releases/tag/v1.0.0) supplies the large files used in this guide. To add them to a clone, see [the installation steps](../RELEASE.md).

The needle hits the stop. A crack crosses the glass, the cover bursts and a silver gear tumbles past the lens. The camera follows the copper line to the next shot.

[Get the shot with the full studio](https://github.com/pradeepxkapoor/yield-open/releases/tag/v1.0.0) · [Open the editing guide](index.html) · [Credits](CREDITS.md)

## Use just one part

- Open **scenes/Pressure Gauge.blend** to edit the 3D shot. Its camera and motion play offline. Use a rendered view for the reflections. Choose File, Append and open the Collection folder to reuse part of the scene.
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
blender -b --factory-startup --python-exit-code 1 -P scene/build.py -- --save "Pressure Gauge.blend" --directory build
blender -b "build/Pressure Gauge.blend" --python-exit-code 1 -P workflow/check_scene.py
blender -b "build/Pressure Gauge.blend" --python-exit-code 1 -P workflow/render.py -- --out build/test --size 50 --samples 8 --frames 1,48,71,85,116,133,180
blender -b "build/Pressure Gauge.blend" --python-exit-code 1 -P workflow/render.py -- --out build/frames
uv run --no-project --with numpy --with scipy python audio/mix.py --out build/mix
python workflow/finish.py build/frames build/shot.mp4 --audio "build/mix/Pressure Gauge.wav"
uv run --no-project --with numpy python workflow/compare_frames.py build/frames build/shot.mp4
blender -b "build/Pressure Gauge.blend" --python-exit-code 1 -P workflow/export_props.py -- --out build/props
blender -b "build/Pressure Gauge.blend" --python-exit-code 1 -P workflow/export_motion.py -- --out build/props/motion.json
blender -b --factory-startup --app-template Video_Editing --python-exit-code 1 -P workflow/sound_edit.py -- --movie build/shot.mp4 --mix build/mix --out "build/Sound edit.blend"
```

The renderer can resume a folder of complete PNGs. Start each preset in a fresh output directory. Set **--device cpu** on a computer without a supported graphics card. The finish script checks the frame count and dimensions before encoding. Its **--encoder** flag selects a compatible H.264 encoder. No raw frame cache is required in the archive.

## Change the shot

Set the dial colors, random seed and sample count in **scene/settings.json**. Change **rays** from 17 to 42 to redistribute fracture directions or set **dust_count** to zero to omit fine chips. Change the needle sweep and spring recoil in **scene/movement.py**. The transitions in **scene/crystal.py** lead up to the change of glass at frame 85. These timings are staged by hand. The shard flight uses launch angles, spin and gravity. This is animation for film, with no engineering load calculations. Sound cues and markers share **scene/timing.py**. The four knobs in **audio/mix.json** change the level of each layer in decibels. The Old Standard font in this kit is needed for scripted rebuilds only.

Render timing and shading can vary with Blender version, graphics device and denoising. The original project file is the visual reference. Use the checks on an unmodified copy before adapting the scene. The release is local. Check [licensing](CREDITS.md) before distributing it.
