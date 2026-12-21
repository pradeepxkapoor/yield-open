"""Render the loaded Blender scene. Frames already present are retained."""

import argparse
import sys
import time
from pathlib import Path
import bpy


def get_device(pref, mode):
    if mode == "cpu":
        return "CPU"
    for backend in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try:
            pref.compute_device_type = backend
            pref.get_devices()
        except (TypeError, RuntimeError):
            continue
        devices = [d for d in pref.devices if d.type == backend]
        if devices:
            for d in pref.devices:
                d.use = d.type == backend
            print("DEVICES", backend, [d.name for d in devices], flush=True)
            return "GPU"
    if mode == "gpu":
        raise RuntimeError(
            "No supported Cycles GPU was detected. To run on the CPU, use --device cpu."
        )
    return "CPU"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--device", choices=["cpu", "gpu", "auto"], default="auto")
    p.add_argument("--out", type=Path, default=Path("renders"))
    p.add_argument("--start", type=int)
    p.add_argument("--end", type=int)
    p.add_argument("--frames", help="Comma-separated numbers for individual tests")
    p.add_argument(
        "--size", type=int, default=100, help="Percentage of project resolution"
    )
    p.add_argument("--samples", type=int, help="Maximum samples, default from scene")
    p.add_argument("--replace", action="store_true")
    args = p.parse_args(
        sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    )
    if not bpy.data.filepath:
        raise RuntimeError("Load the project before this script.")
    s = bpy.context.scene
    start = args.start or s.frame_start
    end = args.end or s.frame_end
    nums = (
        list(range(start, end + 1))
        if not args.frames
        else [int(f) for f in args.frames.split(",")]
    )
    if not nums or min(nums) < s.frame_start or max(nums) > s.frame_end:
        p.error("Check the requested frame range")
    args.out.mkdir(parents=True, exist_ok=True)
    s.render.engine = "CYCLES"
    s.cycles.device = get_device(
        bpy.context.preferences.addons["cycles"].preferences, args.device
    )
    s.cycles.use_denoising = True
    s.cycles.denoiser = "OPENIMAGEDENOISE"
    s.cycles.denoising_use_gpu = s.cycles.device == "GPU"
    s.render.use_persistent_data = True
    if args.samples is not None:
        s.cycles.samples = args.samples
    s.render.resolution_percentage = args.size
    s.render.image_settings.compression = 10
    print(
        "SHOT",
        s.name,
        s.cycles.device,
        "SAMPLES",
        s.cycles.samples,
        "FRAMES",
        len(nums),
        flush=True,
    )
    for f in nums:
        path = (args.out / f"{f:04}.png").resolve()
        if path.exists() and not args.replace:
            with path.open("rb") as file:
                file.seek(-12, 2)
                if file.read(8) != b"\x00\x00\x00\x00IEND":
                    raise IOError(f"Incomplete image {path}. Move it before resuming.")
            continue
        tic = time.perf_counter()
        s.frame_set(f)
        s.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        print("FRAME", f, round(time.perf_counter() - tic, 2), "sec", flush=True)


if __name__ == "__main__":
    main()
