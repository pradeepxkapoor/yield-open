# Yield | Material Studies

> **From GitHub** The [complete studio](https://github.com/pradeepxkapoor/yield-open/releases/tag/v1.0.0) supplies the large files used in this guide. To add them to a clone, see [the installation steps](../RELEASE.md).

[Browse the six studies](index.html) · [Credits](CREDITS.md) · [Original work license](LICENSE)

Start with the **models** folder. Each object is available twice, in the opening pose and during failure. Drop a GLB into a 3D application. Each material has a separate mesh. The small JSON beside it gives the original camera position, frame, bounds, material groups and conversion to metres.

These objects come from the six close studies in *Under Load*. For the original rendered clips with cutting room at each end, see the separate Montage package. The music-free sound edit also lives there.

## Choose a pose

| Study | Source frames at 24 fps | Included frames | What to try |
| --- | ---: | ---: | --- |
| glass | 264 | 1, 128 | Set the frame near 56 to see the first broken bonds. |
| filament | 348 | 1, 138 | Frame 73 starts the strike. Try 100 for the spreading cracks. |
| porcelain | 240 | 1, 83 | Follow the tilted blue vessel into contact. |
| steel | 216 | 1, 144 | Compare the height and the folded stripe. |
| concrete | 240 | 1, 120 | Follow each fractured portion of the beam. |
| wood | 240 | 1, 132 | Look between the long splinters under the wedge. |

## Make a new model

Run these commands in this folder with [uv](https://docs.astral.sh/uv/). Python 3.12, NumPy 2.4.6 and SciPy 1.17.1 were used for the release. The first run downloads the dependencies. Once installed, the packaged poses need no service, account or graphics card.

```sh
uv run --no-project --python 3.12 --with numpy==2.4.6 --with scipy==1.17.1 python -B study.py steel --frame 110 --out build/can
uv run --no-project --python 3.12 --with numpy==2.4.6 --with scipy==1.17.1 python -B study.py all --screen pair --out build/pairs
```

Choose another output directory for each variation. Use **--check** to evaluate the camera and deformation in memory. The flag **--scale** sets metres per source unit. The default is 0.1 for a set of tabletop objects. Space in the older renderer is artistic. This choice makes the can 114 mm tall before compression. The JSON reports the height removed at the base. From source XYZ to exported XYZ, first subtract that value from Z, then take X, Z, −Y and apply the scale. The falling vase starts in the air. The origin stays consistent as the object moves.

## Render with the original camera

This path uses SlangPy, Vulkan hardware ray queries and Pillow. The camera renders the lit set and moving machinery. Choose a different empty output directory to change settings.

```sh
uv run --no-project --python 3.12 --with numpy==2.4.6 --with scipy==1.17.1 --with pillow==13.0.0 --with slangpy==0.43.1 python -B sequence.py glass --start 128 --end 128 --width 640 --samples 180 --steps 6 --out build/still
```

Frame numbers start at one and both ends are included. For a moving excerpt, use **--start 48 --end 144**. Choose a sample count divisible by the exposure steps. The larger defaults use the original studies’ sampling budgets. The **--resume** flag checks the settings and integrity of completed PNGs before continuing. Keep the code, cache, working directory and device consistent throughout a render.

Use the frame range as a numbered image sequence at 24 fps in a video editor. For a freely playable VP9 preview with FFmpeg, run the line below after rendering frames 48 through 144 to build/clip.

```sh
ffmpeg -n -framerate 24 -start_number 48 -i build/clip/%04d.png -frames:v 97 -c:v libvpx-vp9 -b:v 0 -crf 18 -pix_fmt yuv420p build/clip.webm
```

## Change the motion

The **studio** folder contains the scene generators, corresponding physics functions, Slang shaders and sampled movement. Read the camera function in a scene module to see how a source frame maps to an instant in the simulated action. Filament uses the RATE_KEYS timing curve in bulb.py. Its geometry is rebuilt directly. Other studies read the compact arrays under studio/cache. Keep them beside the scripts.

If changing a structure, use a separate working copy of **studio**. The solvers overwrite same-named motion tables. Run the following from the copied studio folder with the additional libraries listed. The packaged tables are sufficient for all normal exports.

| Object | Invocation from that copy | Additional packages |
| --- | --- | --- |
| Glass | `python -c "import glass; glass.solve()"` | PyBullet |
| Porcelain | `python ceramic.py` | PyBullet |
| Concrete | `python concrete.py` | PyBullet |
| Steel | `python buckle.py` | NVIDIA Warp on CUDA |
| Wood | `python grain_solve.py` then `python splinters.py` | NVIDIA Warp on CUDA |
| Optional smoke | `python -c "import bulb; bulb.bake_smoke()"` | PyTorch with CUDA |
| Optional concrete dust | `python vapour.py` | PyTorch with CUDA |

These are the production solver sources. The release checks use the preserved motion tables. Solving again can change the motion or require a different hardware and package combination. This is a filmmaking model with directed forces, timing and scale.

## Fidelity and checks

Glass uses the glTF transmission and index-of-refraction extensions. A viewer with transmission disabled can show solid glass. Light it with a bright environment. The GLBs are single poses with portable surface approximations. They omit scenery, tools, lights and flying dust. The renderer has its own material functions, including the finer glaze and grain. Large volume caches and the optional compiled denoising filter are omitted. The source for the latter is in studio/clean.cpp. Exact final color, motion, dust and sound remain available in the Montage movies.

Run **python verify.py** in a fresh extraction. Run **blender -b --factory-startup --python-exit-code 1 -P check_import.py** to check each model against its recorded dimensions and triangle count. These tests need no project files outside this folder.
