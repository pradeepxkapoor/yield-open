# The Drive Belt

> **From GitHub** The [complete studio](https://github.com/pradeepxkapoor/yield-open/releases/tag/v1.0.0) supplies the large files used in this guide. To add them to a clone, see [the installation steps](../RELEASE.md).

A seven-second study in stored tension. A black industrial belt pulls apart across its width. The reinforcing cords stay taut after the rubber opens and the last cord breaks at frame 122. The camera follows the exposed drum to the shaft.

[Get the shot with the full studio](https://github.com/pradeepxkapoor/yield-open/releases/tag/v1.0.0) · [Open the editing guide](index.html) · [Credits](CREDITS.md)

## Use just one part

- Open **scenes/Drive Belt.blend** to edit the 3D shot. Its camera and motion play offline. Use a rendered view for the reflections. Choose File, Append and open the Collection folder to reuse part of the scene.
- Open **scenes/Sound edit.blend** for the four stem tracks. Keep the audio and preview folders beside scenes. Mute the four stems and unmute the fifth track to hear the mastered version.
- Import a standalone GLB from **props**. The catalog lists origin, orientation and dimensions in metres. Portable materials approximate the native shaders. Use the main scene for matched reflections and deformation.
- Copy **workflow/DriveBelt.cube** for the shared enamel and brass color transform. The final look also blends it with the base picture and applies the curves in the finish script.
- Check the visual prompt in [reference-prompt.txt](reference-prompt.txt). It is included for context. Rebuilding needs no image service, key, cloud account or reference photo.

## Rebuild

Use Blender 5.3, Python 3.11 or newer, FFmpeg and FFprobe. The sound scripts use NumPy and SciPy. Run from this folder with Blender and FFmpeg on your PATH. The examples use uv for the Python packages. An existing Python with the same packages works too.

```sh
python workflow/verify.py
blender -b --factory-startup --python-exit-code 1 -P scene/build.py -- --save "Drive Belt.blend" --directory build
blender -b "build/Drive Belt.blend" --python-exit-code 1 -P workflow/check_scene.py
blender -b "build/Drive Belt.blend" --python-exit-code 1 -P workflow/render.py -- --out build/test --size 50 --samples 8 --frames 1,45,84,119,132,168
blender -b "build/Drive Belt.blend" --python-exit-code 1 -P workflow/render.py -- --out build/frames
uv run --no-project --with numpy --with scipy python audio/mix.py --out build/mix
python workflow/finish.py build/frames build/shot.mp4 --audio "build/mix/Drive Belt.wav"
uv run --no-project --with numpy python workflow/compare_frames.py build/frames build/shot.mp4
blender -b "build/Drive Belt.blend" --python-exit-code 1 -P workflow/export_props.py -- --out build/props
blender -b --factory-startup --app-template Video_Editing --python-exit-code 1 -P workflow/sound_edit.py -- --movie build/shot.mp4 --mix build/mix --out "build/Sound edit.blend"
```

The renderer can resume a folder of complete PNGs. Start each preset in a fresh output directory. Set **--device cpu** on a computer without a supported graphics card. The finish script checks the frame count and dimensions before encoding. Its **--encoder** flag selects a compatible H.264 encoder. No raw frame cache is required in the archive.

## Change the shot

Start with scene/settings.json. Save a partial preset such as `{"cords":26,"ribs":22,"clips":8,"filaments":6}` in a new file. Pass it to the builder with **--settings** and to the audio script with **--scene-settings**. Their shared timing file recalculates cord snaps. A smaller filament count is useful on a laptop.

The belt is 232 mm wide. The two moving halves share a path over the pulley. The geometry uses native absolute shape keys, reversible by changing their evaluation time. The tear, free strands and fragments follow authored motion equations. The model illustrates a failure mechanism and is unsuitable for engineering predictions.

To export rigid motion, run **blender -b "build/Drive Belt.blend" -P workflow/export_motion.py -- --out build/props/motion.json**. Row zero is the first frame. Each node references a GLB, with metre positions and XYZW quaternions in the coordinate system of glTF. The table animates the pulley, bearing and eleven clamps. The belt and loose fibres deform in the Blender scene.

Render timing and shading can vary with Blender version, graphics device and denoising. The original project file is the visual reference. Use the checks on an unmodified copy before adapting the scene. The release is local. Check [licensing](CREDITS.md) before distributing it.
