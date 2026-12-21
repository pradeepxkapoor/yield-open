"""Recompute the rigid-body cache. Run beside clock.py with CPython.
Controlled releases feed the impact solver. This is staged for film.
"""

from clock import *
from pathlib import Path
import json, sys, argparse
import pybullet as b
from scipy.spatial.transform import Rotation

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--out", type=Path, default=root / "rigid.npz")
parser.add_argument("--replace", action="store_true")
parser.add_argument("--seed", type=int, default=41057)
args = parser.parse_args()
if args.out.exists() and not args.replace:
    raise FileExistsError("Supply --out for a fresh take, or use --replace.")
rng = np.random.default_rng(args.seed)
u = rng.uniform
dt = 1 / 180.0
b.connect(b.DIRECT)
b.setGravity(0, 0, -9.81)
b.setPhysicsEngineParameter(
    fixedTimeStep=dt,
    numSolverIterations=22,
    deterministicOverlappingPairs=1,
    contactBreakingThreshold=0.007,
)
qof = lambda m: Rotation.from_matrix(np.array(m)).as_quat()


def shape(size):
    return b.createCollisionShape(b.GEOM_BOX, halfExtents=np.array(size) * 0.5)


def fixed(p, sz):
    return b.createMultiBody(0, shape(sz), -1, p)


fixed([0, 0, -3.799], [47, 45, 0.36])
for x in (-14.71, 14.71):
    fixed([x, -4, 4], [0.77, 36, 22])
for y in (-19.5, 10.5):
    fixed([0, y, 4], [33, 0.71, 22])
fixed([-8.05, -0.4, -1.25], [7.05, 19, 4.90])
fixed([10.12, 0.2, -1.25], [7.61, 19, 4.9])
fixed([0, -12.83, -1.25], [13.0, 9.11, 4.88])
fixed([1.75, 2.17, -1.64], [4.14, 2.05, 4.3])
fixed([2.12, -0.22, -3.209], [4.93, 2.32, 0.811])
fixed([-2.77, -0.225, -1.338], [1.274, 1.57, 3.457])
# Horizontal separation and torque are art-directed at fracture only.
parts = []


def emit(name, t, p, r, sz, m, v, w, kind=None, mesh=None, rest=0.17):
    parts.append(
        dict(
            name=name,
            t=t,
            p=np.array(p),
            q=qof(r),
            sz=np.array(sz),
            mass=m,
            v=v,
            w=w,
            kind=kind,
            mesh=mesh,
            rest=rest,
        )
    )


for i, tm in breaktime.items():
    for spoke in [False, True] if i % 2 == 0 else [False]:
        t = tm + (0.024 if spoke else 0)
        p, r = carried(i, spoke, t)
        prev, old = carried(i, spoke, t - 0.001)
        v = (p - prev) * 1000.0
        d = r[:, 0]
        v += d * u(1.38, 3.04)
        v += np.array(
            [
                (u(2.11, 4.97) if i >= 4 else u(-3.41, -0.66)),
                u(-4.36, -0.7),
                u(2.95, 6.06),
            ]
        )
        v[2] = max(v[2], u(2.38, 4.39))
        if spoke:
            v += np.array([-0.9, 2.61, -0.4])
        if i == 8 and not spoke:
            v = np.array([4.79, -1.84, 5.36])
        if i == 10 and not spoke:
            v = np.array([4.72, -1.481, 4.1])
        if i == 11:
            v = [5.28, -1.61, 4.81]
        if i == 4:
            v = [3.05, -3.15, 3.85] if not spoke else [-2.41, -1.45, 3.11]
        w = u(-2.1, 2.1, 3) + [0, 2.0, 0]
        sz = [2.37, 0.55, 0.459] if spoke else [0.731, 0.801, 1.455]
        if not spoke:
            verts = [
                [r * cos(a) - 3.888, y, r * sin(a)]
                for a in np.linspace(-pi / 16 + 0.012, pi / 16 - 0.012, 5)
                for r in (3.56, 4.23)
                for y in [-0.415, 0.411]
            ]
        else:
            verts = None
        emit(
            ("rib" if spoke else "arc") + str(i),
            t,
            p,
            r,
            sz,
            499 if spoke else 778,
            v,
            w,
            mesh=verts,
        )
for i in range(2):
    t = [0.641, 0.752][i]
    p, r = gearpose(i, t)
    rad = [0.89, 0.577][i]
    verts = [
        [rad * cos(a), y, rad * sin(a)]
        for a in np.linspace(0, 2 * pi, 29)
        for y in [-0.17, 0.159]
    ]
    emit(
        "gear" + str(i),
        t,
        p,
        r,
        [rad * 2, 0.39, rad * 2],
        422 - i * 166,
        [[2.679, -4.227, 5.2], [1.53, -2.987, 6.121]][i],
        [[4.03, -8.22, 3.38], [2.4, 11, -1.72]][i],
        mesh=verts,
    )
for i in range(13):
    for j in range(4):
        x = (i - 6) * 0.532
        tm = 0.614 + abs(x) * 0.032 + abs(j - 1.2) * 0.009 + u(0, 0.026)
        v = [x * 0.93 + u(-1.43, 1.43), 1.51 * (j - 1.99) + u(-2.82, 0.15), u(2.0, 8.9)]
        emit(
            f"block_{i}_{j}",
            tm,
            [2.39 + x, -0.974 + 0.48 * j, -2.189],
            np.eye(3),
            [0.519, 0.472, 0.421],
            211,
            v,
            u(-6, 6, 3),
            "limestone",
        )
for i in range(11):
    x = -1.315 + i * 0.708
    for j in range(2):
        y = -3.621 - 1.03 * j
        v = [(x - 2.18) * 1.3, u(-4.1, 0.5), u(3.48, 7.31)]
        emit(
            f"tie_{i}_{j}",
            0.831 + 0.052 * abs(x - 2.31) + 0.069 * j,
            [x, y, -0.84],
            np.eye(3),
            [0.686, 0.988, 0.219],
            31,
            v,
            u(-8.2, 8.2, 3),
            "plank",
        )
for i in range(35):
    x = u(0.1, 4.17)
    y = u(-4.22, -1.47)
    emit(
        f"metal_{i}",
        u(0.715, 1.19),
        [x, y, u(-0.661, 0.919)],
        turn_x(u(-3, 3)),
        [0.097, 0.314, 0.094],
        5.81,
        [u(-5, 6), u(-4.6, 3.9), u(2.15, 9.44)],
        u(-14, 14, 3),
        "stud",
        rest=0.396,
    )
# Eight stair treads and the broken landing drop into the pit.
for i in range(10):
    emit(
        "step" + str(i),
        1.296 + i * 0.025,
        [7.73, -4.05 + i * 0.268, 1.383 + i * 0.21],
        np.eye(3),
        [1.68, 0.275, 0.08],
        49.0,
        [-2.28 + u(-2, 1.5), u(-2.25, 1.53), u(1.91, 4.11)],
        u(-4.6, 5.7, 3),
    )
# A sheltered lower run of refractory bricks shears under the descending bridge.
for i in range(7):
    for j in range(5):
        emit(
            f"brick_{i}_{j}",
            1.318 + u(0, 0.31),
            [5.659, -1.88 + i * 0.483 + (0.038 if j % 2 else 0.0), -0.829 + j * 0.218],
            np.eye(3),
            [0.331, 0.46, 0.207],
            22.2,
            [u(-3.27, 1.93), u(-6, 2.2), u(2.02, 6.97)],
            u(-10, 10, 3),
            "brick",
        )
for i in range(24):
    p = [u(-1, 4.0), u(-2, 0.8), u(5.8, 9.1)]
    emit(
        f"rain_{i}",
        u(1.76, 2.25),
        p,
        turn_z(u(-1.5, 1.52)),
        [u(0.33, 1.39), 0.152, 0.121],
        26.0,
        [u(-3, 4), u(-3.4, 2), u(-1.66, 1.63)],
        u(-7, 7, 3),
        "iron",
    )
# Bake contact with the moving, still connected bearing and its surviving ribs.
shadow_hub = b.createMultiBody(
    0, b.createCollisionShape(b.GEOM_CYLINDER, radius=1.0, height=1.22), -1, [0, 0, 12]
)
shadow_arcs = [
    (
        idx,
        is_rib,
        b.createMultiBody(
            0,
            shape([2.32, 0.49, 0.418] if is_rib else [0.738, 0.802, 1.394]),
            -1,
            [0, 0, 12],
        ),
    )
    for idx in sorted(intact)
    for is_rib in ([False, True] if idx % 2 == 0 else [False])
]
# A fractured concrete sill under the rear of the bearing.
for i in range(7):
    for j in range(4):
        p = [0.14 + 0.534 * i, 1.11 + j * 0.45, 0.594]
        emit(
            f"curb_{i}_{j}",
            1.262 + u(0.06, 0.37),
            p,
            np.eye(3),
            [0.508, 0.437, 0.199],
            96,
            [u(-3.11, 4.45), u(-3.73, 1.62), u(2.05, 6.61)],
            u(-5, 5, 3),
            "curb",
        )
# The other half of each wooden joist breaks toward the camera.
for i in range(16):
    emit(
        f"spar_{i}",
        1.118 + u(0, 0.132),
        [i * 0.44 - 1.21, -4.29, -1.127],
        turn_z(u(-0.04, 0.04)),
        [0.414, 1.67, 0.209],
        88,
        [(i - 7) * 0.413, u(-5.66, -1.6), u(4.44, 8.23)],
        u(-7.92, 6.77, 3),
        "beam",
    )
count = len(parts)
positions = np.empty((len(TIME), count, 7))
for j, p in enumerate(parts):
    positions[:, j] = [*p["p"], *p["q"]]
active = {}
hits = []
slots = np.rint(TIME / dt).astype(int)
pressure = {}
for tick in range(slots[-1] + 1):
    now = dt * tick
    p0, r0, r2 = mount_pose(now)
    b.resetBasePositionAndOrientation(shadow_hub, p0, qof(r0 @ turn_x(pi * 0.5)))
    for idx, is_rib, object_id in shadow_arcs:
        pt, rt = wheel_piece(idx, is_rib)
        b.resetBasePositionAndOrientation(object_id, p0 + r2 @ pt, qof(r2 @ rt))
    for j, p in enumerate(parts):
        if now + 1e-6 < p["t"] or j in active:
            continue
        collider = (
            shape(p["sz"] * 0.987)
            if p["mesh"] is None
            else b.createCollisionShape(b.GEOM_MESH, vertices=p["mesh"])
        )
        body = b.createMultiBody(p["mass"], collider, -1, p["p"], p["q"])
        b.changeDynamics(
            body,
            -1,
            lateralFriction=0.69,
            restitution=p["rest"],
            rollingFriction=0.013,
            angularDamping=0.101,
            linearDamping=0.031,
            collisionMargin=0.003,
        )
        b.resetBaseVelocity(body, p["v"], p["w"])
        active[j] = body
    for f in np.where(slots == tick)[0]:
        for j, body in active.items():
            pos, quat = b.getBasePositionAndOrientation(body)
            positions[f, j, :3] = pos
            positions[f, j, 3:] = quat
    b.stepSimulation()
    for h in b.getContactPoints():
        impulse = h[9] * dt
        if impulse < 13.6:
            continue
        key = (h[1], h[2], int(now / 0.08))
        if key not in pressure or impulse > pressure[key][0]:
            pressure[key] = [impulse, now, *h[5]]
# Flip antipodal quaternions for short-path interpolation.
for i in range(1, len(TIME)):
    change = (positions[i, :, 3:] * positions[i - 1, :, 3:]).sum(1) < 0
    positions[i, change, 3:] *= -1.0
meta = [
    dict(name=p["name"], release=p["t"], size=list(p["sz"]), kind=p["kind"])
    for p in parts
]


def tidy(x):
    return json.dumps(x, ensure_ascii=False, separators=(",", ":"))


hits = sorted(pressure.values(), reverse=True)
assert np.isfinite(positions).all() and abs(positions[:, :, :3]).max() < 120
args.out.parent.mkdir(exist_ok=True, parents=True)
np.savez_compressed(
    args.out,
    poses=positions.astype("f"),
    metadata=tidy(meta),
    impulses=np.array(hits, dtype="f"),
    times=TIME,
)
print("Cached", count, "bodies", len(TIME), "frames", len(hits), "contacts", args.out)
for i, p in enumerate(parts[:18]):
    print(p["name"], np.round(p["p"], 2), np.round(positions[-1, i, :3], 2))
b.disconnect()
