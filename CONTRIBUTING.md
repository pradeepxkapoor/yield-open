# Working on Yield

Pick one change you can show. A still before and after a break, a short sound example or a reproducible command makes a review much easier.

1. Start from a clean checkout and run `python -B verify.py --source` with Python 3.11 or newer. Open **replay.html** for the wheel study. Use the [release guide](RELEASE.md) to add the full assets when needed.
2. Make edits in a branch. Send renders, exported models and alternate mixes to a fresh output folder. Keep the originals for comparison.
3. Run the check from the affected chapter's README. The checksum lists describe the distributed files. They will report edits, so check a clean extraction first. When a change is intentional, include the changed paths in your notes.
4. For a motion change, give the frame and units. If a sound changes, give the cue or time. If the camera changes, show how the action reads before and after the cut.
5. Submit code, settings and small examples. Keep large exports, personal file paths, provider keys, local project history and temporary files out of commits.

## Reuse and credits

Include the creator, source URL, license and any required notice for a new asset. Keep the [original contribution license](LICENSE) and [existing notices](CREDITS.md). Avoid adding references whose terms prevent sharing the project.

## Where the work lives

- Scene code and motion settings live beside each film chapter.
- The [edit](Montage/README.md) uses a single cut list for sound and picture.
- The viewer uses plain JavaScript, WebGL 2 and compressed preview meshes. Keep it usable from disk without a server.
- The [making-of kit](Making%20of/README.md) has the slide layouts, prompt records, reference stills and behind-the-scenes views.
