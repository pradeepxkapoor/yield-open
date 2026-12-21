# Contributing to First Strike

Start with a copy of the kit. Keep changes small enough that another artist can inspect them in a still or a short preview.

## A new prop

1. Build the part in meters, using a named parent at its real pivot. Give the material a readable name and a useful solid-view color.
2. Add the root object, pivot description and rotation axis to `PARTS` in [export_props.py](workflow/export_props.py). Add it to [export_motion.py](workflow/export_motion.py) if it moves with the assembly.
3. Export into a separate folder. Check the GLB, its dimensions, pivot, orientation and triangle count. Update the guide, catalog and expected counts in the release check if the new prop ships in the kit.

## A change in motion

Keep the original shot editable. Document which settings control the change and how to regenerate the same take. For a new kind of break, include an intact frame, a clear moment of separation and the first frame after release. Check adjacent frames for intersections and sudden changes in brightness.

The shot uses a variable time scale. Camera moves, timeline markers and sound cues refer to screen time. Particle motion and the pendulum also use the scene clock. If an impact moves, check both clocks. Keep the WAV layers aligned at the first sample, including silence at the start of a layer.

## A release

- Use local paths. Exclude account names, credentials, temporary folders and personal file browser state.
- Include the editable source, default settings, relevant scripts, a preview and a short explanation of how to reuse each new feature.
- Document each outside asset with a source link and redistribution terms in [CREDITS.md](CREDITS.md). Keep any original notices with the files. Leave research images outside the release unless their terms permit distribution.
- Run [the checks](WORKFLOW.md#7-check-a-copy-of-the-release) from a freshly extracted copy. Rebuild one variation. Check the marked assets, all links, the sound timeline and the zero-based motion clip.
- Review the movie with sound. Inspect action frames where rapid motion or reflections make automatic checks uncertain.

Describe the change, tools used, affected files and test results with a contribution. Keep each shot self-contained so someone can take just the scene, a prop or a workflow into another project.
