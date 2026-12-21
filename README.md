# Yield · Under Load

[![A steel ball shatters the guard of a green flywheel in a sunlit engine house](Making%20of/images/strike-115.jpg)](https://github.com/pradeepxkapoor/yield-open/releases/tag/v1.0.0)

**A short film you can take apart.** A steel ball hits a glass guard. Two steel slings catch a falling flywheel. While the last wires strain, the film moves through glass, a lit bulb, porcelain, steel, concrete, wood, a rubber belt, a pressure gauge and an oil line. Then the cables give way.

[Download the complete studio](https://github.com/pradeepxkapoor/yield-open/releases/download/v1.0.0/Yield-Open-v1.0.0.zip) · [Release notes](https://github.com/pradeepxkapoor/yield-open/releases/tag/v1.0.0) · [Credits and rights](CREDITS.md)

## Start in a browser

**To watch and explore everything**, download the complete studio above, extract the whole ZIP and open **index.html** inside **Yield Open**. Allow about 2 GB for the extracted folder. It runs offline. The studio includes the 76-second film, 77 models, the 11 source clips, Blender scenes, both edit timelines, sound layers and presentation files.

**To try the code first**, clone this repository or use GitHub’s *Code → Download ZIP* and extract it. Open **replay.html** in a current desktop browser. Drag the wheel, pause on any frame and pick a part to download its GLB. The [18 slides](Making%20of/index.html) and [six original prompts](Making%20of/prompts/index.html) also work from disk. The interactive viewer needs WebGL 2. No server, account, render or generation is required.

```sh
git clone https://github.com/pradeepxkapoor/yield-open.git
cd yield-open
python -B verify.py --source
```

To add the large files to an existing checkout, use Python 3.11 or later. The installer reads the ZIP locally or downloads the version pinned to this release. It checks each added file and preserves existing work.

```sh
python -B get_assets.py --download
python -B verify.py --full
```

If you already have the ZIP, use `python -B get_assets.py /path/to/Yield-Open-v1.0.0.zip` instead of downloading it again. Open **index.html** after installation. See [the release guide](RELEASE.md) for details.

| The belt tears | The gauge breaks | The gallery falls |
| :---: | :---: | :---: |
| [![Rubber tearing away from pale cords](Making%20of/images/belt-121.jpg)](Drive%20Belt/README.md) | [![Shards around a pressure dial](Making%20of/images/gauge-111.jpg)](Pressure%20Gauge/README.md) | [![A flywheel disintegrating over the pit](Making%20of/images/cascade-174.jpg)](Cascade/README.md) |

## Work on a shot

The checkout includes the scene generators, shaders, motion tables, sound recipes, image references, slides and 26 wheel models. The full release also includes the larger exports and caches referenced by the chapter guides.

| To change | Open | What you can reuse |
| --- | --- | --- |
| A cut, chapter length or sound level | [Montage](Montage/README.md) | All eleven source clips and stereo recordings, separate music-free layers, Blender and OpenTimelineIO edits |
| The opening strike | [First Strike](First%20Strike/README.md) | Pendulum, flywheel, glass guard, cable breaks and an animated assembly |
| How the belt stretches | [Drive Belt](Drive%20Belt/README.md) | Reinforced rubber, steel clips and the final cord release |
| The gauge’s limit | [Pressure Gauge](Pressure%20Gauge/README.md) | Dial, pointer, gear train, bezel and break timing |
| A fluid silhouette | [Oil Line](Oil%20Line/README.md) | Copper fittings, oil streams, drop paths and optical close-up |
| The final collapse | [Cascade](Cascade/README.md) | A complete room, 34 exported groups, motion tables, cached collisions and the solver |
| One tabletop object | [Material Studies](Material%20Studies/README.md) | Twelve standalone poses, six source scenes, shaders, recorded movement and an exporter |
| A talk or workshop | [Making of](Making%20of/README.md) | 18 slides, six image prompts with their real inputs, diagrams, native projects and stills |

## Try a ten-minute exercise

1. In **Inside the machine**, select **Wheel in motion**. Drag to turn the assembly. Use the arrow keys while the view has focus, + or − for zoom, and 0 to reset. Pause near frame 82 to find the first opening in the rim. Move to frame 140 to see what happens when the hub lands.
2. Search for **Rim 00**. Download the original component and import it into a 3D application that reads glTF. The moving wheel uses 16 curved castings, eight spokes, the hub and its bearing. Its local preview uses compressed geometry, approximate materials and the actual 312 recorded poses.
3. Open **Cascade/props/motion.json**. Match the asset names to the GLBs. Each row gives world translation in metres and quaternion rotation in xyzw order. The first row is frame one. The glTF coordinate system has Y up. Use the native scenes for deforming pieces, lighting and the complete camera.
4. Try a timing change in a copy of **Montage/cut.json**. The edit guide shows how to generate another film and sound mix. No cloud account or AI request is needed to recut the supplied movies.

## Make your own version

Each chapter directory is self-contained. Keep the folders beside the native projects, especially **audio** and **preview**. Work in a copy, or give each build a fresh output name. The source colors and preview lights may look different in another 3D viewer. Use the rendered movie to compare a change. The engineering is staged for a film and is unsuitable for load or safety calculations.

The root browser is original HTML, CSS and JavaScript. To rebuild its compact geometry after changing a model, run the following in this folder. Verify the extraction before modifying it, then run the second command after changing the models.

```sh
python -B verify.py --full
uv run --no-project --with numpy --with pillow python -B library/prepare.py
```

## License and contributions

The [MIT license](LICENSE) covers the original code, artwork and documentation. Keep the [notices](CREDITS.md) with reused material. Sound recordings, fonts and generated concept images are documented separately. If you change the work, the [contribution guide](CONTRIBUTING.md) explains what to include.
