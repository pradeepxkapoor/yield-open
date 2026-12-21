"""Render an explicit frame range from any material study using the native Vulkan renderer."""

from study import SCENES, STUDIO, ROOT, Path, open_scene, argparse, os
import sys
from PIL import Image
import json

SETTINGS = {
    "glass": (432, 6, 0.296, 0),
    "porcelain": (336, 6, 0.367, 82),
    "wood": (304, 4, 0.346, 164),
    "steel": (336, 4, 0.38, 246),
    "concrete": (324, 6, 0.329, 328),
    "filament": (512, 4, 0.32, 0),
}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("study", choices=SCENES)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--start", type=int, required=True)
    p.add_argument("--end", type=int, required=True)
    p.add_argument("--width", type=int, default=1920)
    p.add_argument("--steps", type=int)
    p.add_argument("--samples", type=int)
    p.add_argument("--shutter", type=float)
    p.add_argument("--seed", type=int)
    p.add_argument("--resume", action="store_true")
    args = p.parse_args()
    orig = SETTINGS[args.study]
    samples, steps, shutter, seed = [
        v if v is not None else default
        for v, default in zip([args.samples, args.steps, args.shutter, args.seed], orig)
    ]
    if not 0 <= shutter <= 1 or seed < 0 or steps < 1 or samples < 1 or samples % steps:
        p.error(
            "Use a shutter in [0,1], nonnegative seed and a positive sample count divisible by the number of steps."
        )
    if args.width % 16 or not 64 <= args.width <= 8192:
        p.error("Width must be a multiple of 16.")
    dest = args.out.resolve()
    origdir = Path.cwd()
    try:
        os.chdir(STUDIO)
        from sensor import Sensor

        w = open_scene(args.study)
        if not 1 <= args.start <= args.end <= w.frames:
            p.error(f"Select frames in 1 to {w.frames}, inclusive.")
        width, height = args.width, args.width * 9 // 16
        recipe = dict(
            study=args.study,
            width=width,
            height=height,
            samples=samples,
            steps=steps,
            shutter=shutter,
            seed=seed,
        )
        dest.mkdir(parents=True, exist_ok=True)
        meta = dest / "recipe.json"
        if meta.exists():
            if (
                not args.resume
                or json.loads(meta.read_text(encoding="utf-8")) != recipe
            ):
                raise FileExistsError(
                    "Use a new folder or resume with the same settings."
                )
        elif list(dest.glob("*.png")):
            raise FileExistsError("Choose an empty directory.")
        else:
            meta.write_text(json.dumps(recipe, indent=2) + "\n", encoding="utf-8")
        sensor = Sensor(width, height, w)
        dt = samples // steps
        for num in range(args.start, args.end + 1):
            target = dest / f"{num:04d}.png"
            if target.exists():
                with Image.open(target) as pic:
                    if pic.size != (width, height):
                        raise ValueError(target)
                    pic.verify()
                continue
            f = num - 1
            for k in range(steps):
                offset = ((k + 0.5) / steps - 0.5) * shutter
                at = f if f in w.cuts and offset < 0 else f + offset
                camera, t = w.camera(at)
                w.sample_volume = k == 0
                if k == 0 and getattr(w, "flow", None) is not None:
                    centre = w.camera(f)[1]
                    w.flow.at(
                        w.dust_time(centre) if hasattr(w, "dust_time") else centre
                    )
                dirty = w.update(t)
                if k == 0 and hasattr(w, "volume"):
                    sensor.volume(w.volume)
                sensor.shoot(
                    camera,
                    dt,
                    frame=f + seed,
                    modified=dirty,
                    offset=k * dt,
                    total=samples,
                    chunk=8,
                )
            tmp = target.with_suffix(".png.part")
            Image.fromarray(sensor.result()).save(tmp, format="PNG", compress_level=2)
            tmp.replace(target)
            print("Frame", num, flush=True)
    finally:
        os.chdir(origdir)


if __name__ == "__main__":
    main()
