"""Rigid-body post-fracture solve and transform cache interpolation."""

from forge import *
from pathlib import Path

Q = [0, 0, 0, 1]


def quat(R):
    return Rotation.from_matrix(R).as_quat().tolist()


def compose(rot, trans, orig=None):
    if orig is not None:
        trans = trans - np.einsum("nij,nj->ni", rot, orig)
    return np.concatenate([rot, trans[:, :, None]], axis=-1).astype(F)


def posearray(x):
    return np.concatenate(
        [x, np.broadcast_to([0, 0, 0, 1], (len(x), 4))], axis=1
    ).astype(F)


def poseat(arr, pos):
    t = min(max(pos, 0.0), len(arr) - 1.000001)
    k = int(t)
    f = t - k
    a = arr[k]
    b = arr[k + 1]
    q, r = a[:, 3:7], b[:, 3:7]
    q = (1 - f) * q + f * np.where(np.sum(q * r, 1)[:, None] < 0, -r, r)
    return a[:, :3] * (1 - f) + b[:, :3] * f, Rotation.from_quat(q).as_matrix()


class Bullet:
    def __init__(self, dt, gravity=9.81, scale=5, iterations=12):
        import pybullet as pb

        self.p = p = pb
        self.scale = scale
        self.dt = dt
        self.id = p.connect(p.DIRECT)
        p.resetSimulation()
        p.setGravity(0, 0, -gravity * scale)
        p.setPhysicsEngineParameter(
            fixedTimeStep=dt,
            numSolverIterations=iterations,
            enableConeFriction=1,
            contactBreakingThreshold=0.0018 * scale,
            contactSlop=0.000066 * scale,
            allowedCcdPenetration=0.0003 * scale,
            deterministicOverlappingPairs=1,
            restitutionVelocityThreshold=0.19 * scale,
        )
        self.shapes = {}

    def shape(self, obj, v):
        p = self.p
        s = self.scale
        if obj == "mesh":
            return p.createCollisionShape(
                p.GEOM_MESH, vertices=(np.asarray(v) * s).tolist()
            )
        key = (obj, *np.ravel(v))
        if key not in self.shapes:
            if obj == "box":
                sh = p.createCollisionShape(
                    p.GEOM_BOX, halfExtents=(np.array(v) * s * 0.5).tolist()
                )
            elif obj == "ball":
                sh = p.createCollisionShape(p.GEOM_SPHERE, radius=v * s)
            elif obj == "cyl":
                sh = p.createCollisionShape(
                    p.GEOM_CYLINDER, radius=v[0] * s, height=v[1] * s
                )
            elif obj == "empty":
                sh = -1
            else:
                raise KeyError(obj)
            self.shapes[key] = sh
        return self.shapes[key]

    def body(
        self,
        key,
        v,
        c,
        mass=0.0,
        R=None,
        vel=None,
        om=None,
        fr=0.49,
        re=0.54,
        ld=0.013,
        ad=0.05,
        margin=0.00007,
        rolling=0.0,
    ):
        p = self.p
        s = self.scale
        sh = self.shape(key, v)
        j = p.createMultiBody(
            baseMass=mass,
            baseCollisionShapeIndex=sh,
            basePosition=(np.array(c) * s).tolist(),
            baseOrientation=Q if R is None else quat(R),
        )
        p.changeDynamics(
            j,
            -1,
            lateralFriction=fr,
            restitution=re,
            linearDamping=ld,
            angularDamping=ad,
            collisionMargin=margin * s,
            rollingFriction=rolling,
            spinningFriction=rolling * 0.3,
        )
        if vel is not None or om is not None:
            self.speed(j, vel if vel is not None else O, om if om is not None else O)
        return j

    def speed(self, j, vel, om=O):
        self.p.resetBaseVelocity(
            j,
            linearVelocity=(np.array(vel) * self.scale).tolist(),
            angularVelocity=list(om),
        )

    def move(self, j, c, R=E):
        self.p.resetBasePositionAndOrientation(
            j, (np.array(c) * self.scale).tolist(), quat(R)
        )

    def step(self, n=1):
        for _ in range(n):
            self.p.stepSimulation()

    def data(self, ids):
        get = self.p.getBasePositionAndOrientation
        ps = [get(int(j)) for j in ids]
        a, b = zip(*ps)
        return np.hstack([np.asarray(a, F) / self.scale, np.asarray(b, F)])

    def release(self):
        self.p.disconnect()


class Flecks:
    """Small secondary chips with finite impact times, ballistic drag, bounce, spin and settling."""

    def __init__(
        self,
        w,
        c,
        v,
        size,
        start,
        m=8,
        seed=590,
        spin=36.0,
        elong=(1.0, 0.72, 0.45),
        ground=0.001,
        g=12.4,
        drag=0.88,
        bounce=0.31,
        stone=False,
    ):
        rg = np.random.default_rng(seed)
        self.c = np.asarray(c)
        self.v = np.asarray(v)
        self.r = np.asarray(size).reshape(-1, 1)
        self.birth = np.asarray(start).reshape(-1, 1)
        self.ground = np.broadcast_to(np.asarray(ground).reshape(-1, 1), self.r.shape)
        self.g = g
        self.drag = drag
        self.bounce = bounce
        n = len(c)
        off = len(w.nodes)
        self.sl = slice(off, off + n)
        w.nodes.extend([mat() for _ in range(n)])
        self.omega = rg.normal(0, spin, (n, 3))
        self.orient = Rotation.random(n, random_state=rg).as_matrix()
        vtx = np.array(
            [
                [-0.92, -0.23, -0.54],
                [0.97, -0.94, -0.18],
                [0.63, 0.8, -0.67],
                [-0.39, 0.46, 0.91],
                [-0.39, 0.91, 0.3],
            ]
        )
        ff = np.array(
            [[0, 2, 1], [0, 1, 3], [0, 3, 4], [0, 4, 2], [1, 2, 3], [2, 4, 3]]
        )
        if stone:
            from scipy.spatial import ConvexHull

            th = np.arange(14) * 2.39996323
            zc = np.linspace(-0.98, 0.98, len(th))
            vtx = np.stack(
                [
                    np.cos(th) * np.sqrt(1.0 - zc * zc),
                    np.sin(th) * np.sqrt(1.0 - zc * zc),
                    zc,
                ],
                1,
            )
            ff = ConvexHull(vtx).simplices
        points = (
            vtx[None, :, :]
            * self.r[:, :, None]
            * np.array(elong)
            * rg.uniform(0.56, 1.28, (n, len(vtx), 3))
        )
        f = ff + np.arange(n)[:, None, None] * len(vtx)
        mats = np.repeat(np.broadcast_to(m, (n,)), len(ff))
        w.mesh(points, f, mats, np.repeat(np.arange(off, off + n), len(vtx)))
        self.rest = np.array(
            [np.abs(np.min((points @ self.orient.transpose(0, 2, 1))[:, :, 2], axis=1))]
        ).T

    def at(self, w, t):
        age = np.maximum(0, t - self.birth)
        tleft = age.copy()
        p = self.c.copy()
        v = self.v.copy()
        spinage = np.zeros_like(tleft)
        floor = self.ground + 0.67 * self.r
        for k in range(4):
            duration = (
                v[:, 2:3]
                + np.sqrt(
                    np.maximum(
                        0,
                        v[:, 2:3] ** 2 + 2 * self.g * np.maximum(0, p[:, 2:3] - floor),
                    )
                )
            ) / self.g
            dt = np.minimum(duration, tleft)
            plane = (1.0 - np.exp(-dt * self.drag)) / self.drag
            p[:, :2] += plane * v[:, :2]
            p[:, 2:3] += dt * (v[:, 2:3] - 0.5 * dt * self.g)
            v[:, 2:3] -= dt * self.g
            spinage += dt * (0.48**k)
            tleft -= dt
            hit = (tleft > 0).ravel()
            if not np.any(hit):
                break
            p[hit, 2:3] = floor[hit]
            v[hit, 2:3] *= -self.bounce
            v[hit, :2] *= 0.66 * np.exp(-dt[hit] * self.drag)
        R = Rotation.from_rotvec(spinage * self.omega).as_matrix() @ self.orient
        R *= np.minimum(age / 0.00057, 1)[:, :, None]
        w.nodes[self.sl] = compose(R, p)
