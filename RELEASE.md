# Working with the release

[Version 1.0.0 on GitHub](https://github.com/pradeepxkapoor/yield-open/releases/tag/v1.0.0) has two useful starting points.

- **Yield-Open-v1.0.0.zip** is the complete studio. Extract it before opening **Yield Open/index.html**. The browser, slides, 77 preview models and movie play locally.
- **Source code** is the same tracked tree as a Git checkout. Start with **replay.html** for the 26-piece wheel. It includes the motion, standalone models for that assembly, the scene scripts, source recordings, slides and reference guide. Large models, native scenes, cached movement and film media are in the complete studio.

## Check or install

Run these commands from the project root using Python 3.11 or later. The scripts use the standard library. When FFprobe is available the full check also inspects the movie streams and chapters.

| Goal | Command |
| --- | --- |
| Check the original Git files and wheel preview | `python -B verify.py --source` |
| Download and restore missing assets | `python -B get_assets.py --download` |
| Add missing files from an existing download | `python -B get_assets.py /path/to/Yield-Open-v1.0.0.zip` |
| Verify the complete extracted studio | `python -B verify.py --full` |

The installer checks each missing file against **ASSETS.sha256** from this checkout. It reads only the listed ZIP members and refuses to replace existing edits. Run the command again after an interruption. For a local copy keep about 2 GB available for the expanded files. Allow an additional 1.5 GB for the download.

**SHA256SUMS** covers the complete package except for the manifest itself. Use it before editing. Do not run a script from an untrusted copy to validate that same copy. To check the download directly, compare the ZIP's SHA-256 digest with the checksum on the GitHub release.

No cloud account, paid model or hosting is needed to open the extracted studio.

## Release a smaller part

The chapter folders are portable. Send any one of them with its notices. The Montage directory includes the picture and sound media required for a recut. The master film is in **film** in the complete studio. The six older object studies have a separate directory so a filmmaker can use them without the mill models.

## Keep generated reference pictures separate

The motion-picture and model kits do not rely on the AI reference images in **Making of**. To share a version without generated references, distribute the individual film chapters and Montage folders. Those contain their own source notices. The complete studio website links to the making-of material and uses its fonts. If repackaging the website separately, supply the two font notices, update the links and replace the film poster with a cleared film frame.

## Preserve reproducibility

The archive includes large binary models, audio and clips. Keep release binaries outside a source-only repository or use appropriate large-file storage, especially for the completed film. Verify an extracted download before publishing. Keep the original movement arrays and the saved scenes beside any new versions until a clean rebuild passes. Optional volumes can be generated again. The full-resolution intermediate image sequences remain in the production project and are excluded from this portable release.

## Contributions

For a change to a material, include the object, source frame number, changed settings and an image of the result. For an edit, include the cut list, audio changes, frame rate and the result of the frame audit. For new media, provide a source, author, applicable license and any credit required. Keep private machine paths, account data and local scratch work out of shared files.
