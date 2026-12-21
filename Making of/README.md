# Making Yield

> **From GitHub** The slides and prompt guide open in a plain checkout. For the PowerPoint, PDF and native studies, use the [complete studio](https://github.com/pradeepxkapoor/yield-open/releases/tag/v1.0.0).

[Open the 18 slides](index.html) · [Explore all image prompts](prompts/index.html) · [Sources and permissions](CREDITS.md)

Open the HTML file in a browser and use the arrow keys. Click the right side to advance or the left edge to go back. The local site reads only bundled files. It has no analytics or network requirement. Extract the archive first.

Use the **PowerPoint** edition for live text, individual images, original prompt text in speaker notes and editable timeline and sound chart bars. Install Barlow Condensed SemiBold and Old Standard TT Regular from **fonts** to preserve the spacing. The **PDF** edition uses embedded fonts. The two editions come from one layout. The PDF was printed from the HTML version. Some presentation programs can measure the PowerPoint text differently.

## Find the working material

- **images** contains scene frames, annotated material tests, conceptual reference images and exploded views. Names ending in three digits refer to a frame within a chapter, starting at one. The two earlier pit tests use different development builds.
- **prompts** holds the exact creative text, model identifier, settings, ordered input pictures and a portable viewer for all six image requests. Private machine paths and account metadata are omitted. The brown belt was a rejected reference. It only appears in these notes.
- **studies** contains two editable exploded assemblies. Open either project in Blender 5.3. Each parent groups one imported component. Move a parent to change the spacing, or change the lens and light the parts again.
- **data** holds the edit list, 404 sound cues and the rigid assembly tracks. The chart counts when a sound begins in each quarter of a second. The lengths of the chapter bars come from the edit.
- **source** holds the build scripts. The layouts, diagrams and chart bars are defined by their original positions, so they remain editable in the PowerPoint file.

## Rebuild the slides

Run these commands here with [uv](https://docs.astral.sh/uv/). The package includes the pictures already. You can change the editorial text in source/book.py and the reusable page functions in source/layout.py.

```sh
uv run --no-project --with python-pptx --with pillow python -B source/book.py --out build
python -B source/prompts.py
```

The first command makes a new PowerPoint and HTML page under build. Keep a generated HTML page in its original relative location beside this folder. Include **--html index.html** to refresh the top-level page in place. The second command rebuilds the prompt viewer. A new destination avoids overwriting an earlier presentation.

For a PDF and page previews, supply the path to a locally installed Chrome or Chromium. Replace the browser path in this example.

```sh
uv run --no-project --with python-pptx --with pillow --with playwright python -B source/book.py --pdf --chrome "/path/to/chrome" --out build-print --shots build-print/pages
```

## Recreate the process stills

The complete studio archive adds **Pressure Gauge**, **First Strike**, **Cascade** and **Montage** as siblings of this folder. Regeneration of the underlying scenes is optional. These examples use the adjacent kits. For a custom location use **--library** with study.py or frames.py.

```sh
blender -b --factory-startup --python-exit-code 1 -P source/study.py -- wheel --output build/parts --save --samples 18
blender -b --factory-startup --python-exit-code 1 -P source/study.py -- gauge --output build/parts --save --samples 18
blender -b --factory-startup --python-exit-code 1 "../First Strike/scenes/First Strike.blend" -P source/clay.py -- build/clay.png
python source/frames.py --output build/frames
```

The first two recipes rebuild from the glTF components. Use **--spread 0** to inspect their original positions. The clay script reads the first shot at frame 80 and changes the materials in memory. The final command uses FFmpeg to extract stills from the exact chapter media.

Run **python verify.py** before modifying an extracted kit. For independent checks on the delivered slides, pass the PowerPoint and PDF paths after the script name.
