# Cascade · Credits and reuse

## What was made for this shot

Yield contributors created the mill, machinery, materials, animation, lighting, camera, edit, color transform, sound design, mix, code and offline guide for this project with AI assistance. The scene uses procedural geometry and shading. The rendered images, video, GLB exports and stems are derived from these sources. There is no narration, music, downloaded mesh, photographic plate or paid sound effect.

The accompanying [MIT license](LICENSE) applies to the original contributions in this folder, including the original art, code and documentation. Keep the license and copyright notice with copies or substantial portions. Source recordings retain their own terms, detailed below. The Blender, Python and FFmpeg applications and their libraries are separate tools and are not bundled.

## Source recordings

Six recordings by Joseph SARDIN from BigSoundBank are included as WAV files under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).

| File in `audio/sources` | Recording and source |
| --- | --- |
| 0387.wav | [A Mirror Explodes](https://bigsoundbank.com/mirror-explodes-s0387.html) |
| 1043.wav | [Metal grinding #3](https://bigsoundbank.com/metal-grinding-3-s1043.html) |
| 1300.wav | [Broken twigs #2](https://bigsoundbank.com/brindilles-cassees-2-s1300.html) |
| 1591.wav | [Broken Glass of Champagne](https://bigsoundbank.com/broken-glass-of-champagne-s1591.html) |
| 1773.wav | [Falling sheet steel bar #3](https://bigsoundbank.com/falling-sheet-steel-bar-3-s1773.html) |
| 1778.wav | [Fall 2 sheet steel bars #3](https://bigsoundbank.com/fall-2-sheet-steel-bars-3-s1778.html) |

All 11 OGG files in `audio/sources` are from [Kenney's Impact Sounds 1.0](https://kenney.nl/assets/impact-sounds), released under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The [original notice](audio/sources/Kenney-CC0.txt) is included. The mix layers these recordings with synthesized tones, impacts, filtered noise and room reflections. The event list is in [audio/mix/events.csv](audio/mix/events.csv).

## Type

The dial uses [Old Standard TT](https://github.com/google/fonts/tree/main/ofl/oldstandardtt) by the Old Standard Project Authors. Its source font is distributed under the [SIL Open Font License 1.1](fonts/OFL.txt). The scene stores the dial lettering as geometry.

## Visual research

- [National Park Service, mill machinery](https://www.nps.gov/media/photo/gallery-item.htm?gid=9D7CBA27-A41B-43A0-A7C3-7E36741843FE&id=53f964b5-0051-44d1-b026-07398ec1c8cb) for the relation between wheel and wall.
- [Another Century, machinery accident archive](https://anothercenturyblog.wordpress.com/2019/06/14/postcard-opens-a-window-to-a-near-family-tragedy/) for the shape of a damaged rim.
- [Broken concrete and rebar](https://commons.wikimedia.org/wiki/File:Pile_of_concrete_and_rebar.jpg) for the exposed reinforcing bars.

The rigid-body bake used [PyBullet](https://github.com/bulletphysics/bullet3) under the zlib license. Only the resulting data is included. The original dial lettering is supplied as geometry. The accompanying OFL notice covers Old Standard TT.

Only our own visual inputs went to the concept model. See [the prompt](reference-prompt.txt). The external reference photographs and generated key image are excluded.

Check all applicable rights before public release. The publisher is responsible for clearing assets.
