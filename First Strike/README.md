# Yield / First Strike

> **From GitHub** The [complete studio](https://github.com/pradeepxkapoor/yield-open/releases/tag/v1.0.0) supplies the large files used in this guide. To add them to a clone, see [the installation steps](../RELEASE.md).

[![A mirrored pendulum breaking the glass in front of a green and brass mill wheel](preview/first-strike.png)](preview/first-strike.png)

A steel pendulum drives through a glass guard, shears the brake and knocks a flywheel off its bearings. The camera follows the weight of the wheel into two steel slings. Their wires start to unravel.

**One continuous shot · 9.5 seconds · 228 frames · 24 fps · 1920 × 1080 · stereo**

## Start here

Extract the entire folder. Open **[index.html](index.html)** in a browser to watch, step through the impact, hear each sound layer and save your own scene settings. The page runs offline. The arrow keys step through the film and the space bar toggles playback when the page has focus. The included movie in **preview** also plays on its own.

| To do this | Open this |
| --- | --- |
| Change the camera, shape, lighting or timing | **scenes/First Strike.blend** |
| Import the machinery with its animation | **props/mechanism.glb** |
| Reuse one part | [Eight individual GLBs](props/) and [their pivot points, dimensions and axes](props/catalog.json) |
| Recut sound to picture in Blender | **scenes/Sound edit.blend** |
| Remix in another editor | [Stereo stems and master](audio/mix/) and [sound events](audio/mix/events.csv) |
| Try another finish or break pattern | [Preset controls](index.html#rebuild) and [rebuild instructions](WORKFLOW.md) |
| Adapt the shot in code | [Scene generator](scene/build.py), [sound builder](audio/mix.py) and [export tools](workflow/) |

The Blender files were built in **Blender 5.3.1**. The main scene contains all of its geometry, materials, lights and animation. You can scrub the timeline without installing scripts or enabling automatic Python execution. It is silent by design. The sound edit uses relative links to the movie and five WAV files, so keep the folder layout intact. No account, API key or paid renderer is required.

## Reuse the parts

In Blender, use **File → Append** and open the main scene. Its 12 reusable collections, 12 materials and compositor node group are marked as assets. Collection 04 contains the wheel and its slings. Collection 06 contains the ball. Collection 08 contains the glass. Keep the parent objects when moving a collection. Solid view uses approximate color swatches. Render in Cycles for the glass, surface finish, reflections and dust.

The GLBs use meters and the glTF Y-up convention. The eight static parts have local pivots so a wheel turns around its axle and a bolt around its own centerline. The combined mechanism retains the animated hierarchy. Its first pose is at time zero and its last at 227/24 seconds. Hold that last pose for one frame when matching the movie. The Blender timeline numbers the same poses 1 through 228.

The GLBs have simpler materials. The complete hall, crack lines, sparks, atmospheric effects, fine cable fraying, camera and procedural wear live in the Blender scene. The combined export contains over half a million triangles. For lightweight scenes, start with a single part.

## Find the action

| Frame | What happens |
| ---: | --- |
| 1 | The pendulum is already moving. |
| 49 | First contact, after the camera and action have slowed. |
| 67 | The pane separates. |
| 89 | The brake begins to tear away. |
| 127 | The flywheel breaks free. |
| 180 | The steel slings take the load. |
| 227 | Individual wires recoil as the shot ends. |

The shot combines a calculated pendulum swing, gravity, drag and selected bounces with directed fracture timing, mechanical release and cable recoil. The motion is editable. Its purpose is cinematic animation. Loads and failure thresholds have no engineering validation.

## Sound

Four stereo WAV layers start together on frame 1. Mill carries the air and machinery. Glass contains the first break and scattering fragments. Iron carries the brake, stud and wheel. Sling contains the catch and individual snaps. The four tracks sum to a mix with headroom. The 24-bit master has separate loudness processing. In the sound edit the master is muted. For a comparison, mute channels 1 through 4 before unmuting channel 5.

## Modify and verify

See the [workflow guide](WORKFLOW.md) for quick experiments, rendering, exports and tests. When adding another part or shot, follow the [contribution checklist](CONTRIBUTING.md) so it remains usable on other computers.

## Credits and license

The original work is supplied under the [MIT license](LICENSE). The source recordings have their own CC0 notices. See [credits and provenance](CREDITS.md) before sharing a modified version.
