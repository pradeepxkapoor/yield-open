"""Check a Cascade motion bake before committing to a render."""

import sys, json
from pathlib import Path
import numpy as np

file = (
    Path(sys.argv[1])
    if len(sys.argv) > 1
    else Path(__file__).resolve().parents[1] / "scene" / "rigid.npz"
)
with np.load(file, allow_pickle=False) as sim:
    poses, times, imp = sim["poses"], sim["times"], sim["impulses"]
    info = json.loads(str(sim["metadata"]))
    names = [e["name"] for e in info]
if len(names) != 240 or len(set(names)) != len(names):
    raise ValueError("Expected 240 individually named bodies")
if poses.shape != (312, 240, 7) or not np.all(np.isfinite(poses)):
    raise ValueError("Invalid shape or pose")
if not np.allclose(np.linalg.norm(poses[:, :, 3:], axis=-1), 1, atol=1e-5):
    raise ValueError("Rotation drift")
if not np.all((poses[1:, :, 3:] * poses[:-1, :, 3:]).sum(-1) > -1.0e-6):
    raise ValueError("Long-path quaternion")
if len(times) != 312 or not (np.diff(times) > 0).all():
    raise ValueError("Check the time map")
if imp.shape[1] != 5 or len(imp) < 50 or not np.isfinite(imp).all():
    raise ValueError("Check impulses")
if not all(0 <= d["release"] < times[-1] for d in info):
    raise ValueError("Invalid release time")
if np.max(np.abs(poses[:, :, :3])) > 120:
    raise ValueError("Escaped body")
print(
    f"PASS {file.name}   {len(names)} trajectories, {len(times)} frames, {len(imp)} recorded contacts"
)
