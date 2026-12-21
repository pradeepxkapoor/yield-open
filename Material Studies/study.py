"""Pose, export and photograph a single material. The command never advances a live scene."""

from pathlib import Path
import sys, os, argparse, json, importlib, time, gc
import numpy as np

ROOT = Path(__file__).resolve().parent
STUDIO = ROOT / "studio"
sys.path.insert(0, str(STUDIO))
SCENES = {
    "glass": ("glass", "Glass", 128),
    "filament": ("bulb", "Filament", 138),
    "porcelain": ("ceramic", "Ceramic", 83),
    "steel": ("steel", "Steel", 144),
    "concrete": ("concrete", "Concrete", 120),
    "wood": ("wood", "Wood", 132),
}


def open_scene(key):
    mod, symbol, _ = SCENES[key]
    cls = getattr(importlib.import_module(mod), symbol)
    if key == "filament":
        from shots_bulb2 import SHOTS

        class Lamp(cls):
            def socket_and_cap(self):
                self.part_begin = self.count
                super().socket_and_cap()

            def ballmesh(self):
                self.part_end = self.count
                super().ballmesh()

        return Lamp().use(SHOTS[0])
    return cls()


def pose(w, frame):
    if frame < 1 or frame > w.frames:
        raise ValueError(f"Choose frame 1 to {w.frames}.")
    cam, t = w.camera(frame - 1)
    if getattr(w, "flow", None) is not None and hasattr(w, "dust_time"):
        w.flow.at(w.dust_time(t))
    w.update(t)
    for a in (w.nodes, w.vert, cam):
        if not np.isfinite(a).all():
            raise ValueError("Nonfinite geometry or view")
    return cam, t


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("study", choices=[*SCENES, "all"])
    p.add_argument("--frame", type=int, help="1-based source frame")
    p.add_argument("--out", type=Path, default=ROOT / "build")
    p.add_argument(
        "--screen", choices=["portrait", "opening", "pair"], default="portrait"
    )
    p.add_argument(
        "--still",
        action="store_true",
        help="Also render the full scene. Requires Vulkan ray queries.",
    )
    p.add_argument(
        "--check", action="store_true", help="Evaluate the pose and camera only"
    )
    p.add_argument("--width", type=int, default=768)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument(
        "--scale",
        type=float,
        default=0.1,
        help="Metres per scene unit in exported parts",
    )
    p.add_argument("--replace", action="store_true")
    args = p.parse_args()
    args.out = args.out.resolve()
    if args.width % 16 or not 64 <= args.width <= 8192 or args.samples < 1:
        p.error("Use a width divisible by 16 and a positive sample count.")
    if not 0 < args.scale < 1000:
        p.error("Scale must be positive and below 1000.")
    if args.check and args.still:
        p.error("Choose either --still or --check.")
    if args.frame is not None and args.screen != "portrait":
        p.error("Use --frame alone or choose a screen preset.")
    if not args.check:
        args.out.mkdir(exist_ok=True, parents=True)
    for key in SCENES if args.study == "all" else [args.study]:
        end = SCENES[key][-1]
        frames = (
            [args.frame]
            if args.frame is not None
            else dict(opening=[1], portrait=[end], pair=[1, end])[args.screen]
        )
        previous = Path.cwd()
        try:
            os.chdir(STUDIO)
            w = open_scene(key)
            if args.still:
                from sensor import Sensor

                sensor = Sensor(args.width, args.width * 9 // 16, w)
            for f in frames:
                cam, t = pose(w, f)
                print(f"{key}, frame {f}/{w.frames}, motion clock {t:.7f} s")
                if args.check:
                    continue
                from export_glb import write

                base = args.out / (f"{key}-{f:03d}")
                if not args.replace and any(
                    base.with_suffix(x).exists() for x in [".glb", ".json", ".png"]
                ):
                    raise FileExistsError(base)
                info = write(base.with_suffix(".glb"), key, w, args.scale, f)
                info.update(
                    source_frame=f,
                    source_frames=w.frames,
                    simulation_seconds=float(t),
                    fps=24,
                    camera={
                        "eye": cam[0, :3].tolist(),
                        "forward": cam[1, :3].tolist(),
                        "right": cam[2, :3].tolist(),
                        "up": cam[3, :3].tolist(),
                        "horizontal_fov_deg": float(
                            np.degrees(2 * np.arctan(cam[0, 3]))
                        ),
                        "coordinate_space": "Source, Z up, before floor-centering or scale",
                    },
                )
                base.with_suffix(".json").write_text(
                    json.dumps(info, indent=2) + "\n", encoding="utf-8"
                )
                if args.still and hasattr(w, "volume"):
                    sensor.volume(w.volume)
                if args.still:
                    sensor.still(
                        str(base.with_suffix(".png")), cam, args.samples, f - 1, True
                    )
            if args.still:
                del sensor
            del w
        finally:
            os.chdir(previous)
        gc.collect()


if __name__ == "__main__":
    main()
