"""Closed fracture cells clipped to a prismatic mould.
Shared edge tessellation and a single continuous rock displacement field
keep both halves of each internal face in contact until release."""

from forge import *
from scipy.spatial import Voronoi
from functools import lru_cache


class Stone:
    def __init__(self, lo, hi, pts):
        self.lo = lo = np.array(lo)
        self.hi = hi = np.array(hi)
        n = self.n = len(pts)
        images = [pts]
        for a in range(3):
            for pos in (lo[a], hi[a]):
                r = pts.copy()
                r[:, a] = pos * 2.0 - r[:, a]
                images.append(r)
        v = Voronoi(np.concatenate(images))
        self.hulls = [
            np.clip(v.vertices[v.regions[v.point_region[i]]], lo, hi) for i in range(n)
        ]
        self.co = np.array([h.mean(0) for h in self.hulls])
        self.vol = np.zeros(n)
        faces = []
        ids = []
        mats = []
        seams = []
        for (i, j), inds in zip(v.ridge_points, v.ridge_vertices):
            if min(i, j) >= n:
                continue
            if i > j:
                i, j = j, i
            assert min(inds) >= 0
            ring = np.clip(v.vertices[inds], lo, hi)
            c = ring.mean(0)
            N = unit(c * 0 + v.points[j] - v.points[i])
            tang = orient(N)[:, :2]
            uv = (ring - c) @ tang
            ring = ring[np.argsort(np.arctan2(uv[:, 1], uv[:, 0]))]
            r2 = np.roll(ring, -1, 0)
            area = 0.5 * np.linalg.norm(np.cross(ring - c, r2 - c), axis=1).sum()
            if area < 1e-11:
                continue
            self.vol[i] += np.dot(c - self.co[i], N) * area / 3
            if j < n:
                self.vol[j] += np.dot(self.co[j] - c, N) * area / 3
                if area > 2.6e-6:
                    seams.append([i, j, area, *c, *N])
            tri = np.stack([ring, r2, np.broadcast_to(c, ring.shape)], 1)
            faces.append(tri)
            ids.extend([i] * len(ring))
            mats.extend([j >= n] * len(ring))
            if j < n:
                faces.append(tri[:, [1, 0, 2]])
                ids.extend([j] * len(ring))
                mats.extend([False] * len(ring))
        self.faces = np.concatenate(faces)
        self.ids = np.array(ids)
        self.out = np.array(mats)
        self.seams = np.array(seams)
        assert abs(self.vol.sum() / np.prod(hi - lo) - 1) < 1e-5

    def build(
        self,
        w,
        base,
        steps=4,
        rough=0.0045,
        rounding=0.004,
        outer=CONC,
        inside=CORE,
        xy=None,
        texture=None,
    ):
        idx = {}
        bary = []
        faces = []
        for u in range(steps + 1):
            for v in range(steps + 1 - u):
                idx[u, v] = len(bary)
                bary.append([u / steps, v / steps, (steps - u - v) / steps])
        for u, v in idx:
            if u + v == steps:
                continue
            faces.append([idx[u, v], idx[u + 1, v], idx[u, v + 1]])
            if u + v + 2 <= steps:
                faces.append([idx[u, v + 1], idx[u + 1, v], idx[u + 1, v + 1]])
        for j in range(0, len(self.faces), 2048):
            t = self.faces[j : j + 2048]
            s = self.ids[j : j + 2048]
            outer0 = self.out[j : j + 2048]
            p = (np.asarray(bary) @ t).reshape(-1, 3)
            margin = np.minimum(p - self.lo, self.hi - p)
            if rough:
                # Multiscale displacement is evaluated in rest space.
                a, b, c = (p / rough).T
                loss = np.clip(margin / (rough * 3), 0, 1)
                d = np.array(
                    [
                        np.sin(a * 0.064 + b * 0.243 + c * 0.17)
                        + 0.66 * np.sin(0.71 * c - 0.17 * a - 0.42 * b)
                        + 0.31 * np.sin(b * 2 + c),
                        np.sin(b * 0.045 + c * 0.196 - a * 0.211)
                        + 0.47 * np.sin(0.53 * a + 0.29 * b - 0.61 * c)
                        + 0.27 * np.cos(a + c * 1.86),
                        np.cos(c * 0.032 + a * 0.23 - b * 0.266)
                        + 0.63 * np.cos(b * 0.69 - c * 0.319 - a * 0.313)
                        + 0.29 * np.sin(b + a * 2.51),
                    ]
                ).T
                p += rough * d * loss
            if rounding:
                edge = np.clip(p, self.lo + rounding, self.hi - rounding)
                z = p - edge
                p = edge + z * (
                    rounding
                    / np.maximum(np.linalg.norm(z, axis=1, keepdims=True), rounding)
                )
            f = (
                np.array(faces) + np.arange(len(t))[:, None, None] * len(bary)
            ).reshape(-1, 3)
            bod = np.repeat(base + s, len(bary))
            mats = np.repeat(np.where(outer0, outer, inside), len(faces))
            w.mesh(
                p if xy is None else xy(p),
                f,
                mats,
                bod,
                uv=p if texture is None else texture(p),
            )


def bond_debris(rigid, tm, seams, co, rate, rg, number=13000):
    live = np.where(tm < (len(rigid) - 2) / rate)[0]
    weight = seams[live, 2] ** 0.44
    k = rg.choice(live, number, p=weight / weight.sum())
    ix = seams[k, 0].astype(int)
    birth = tm[k]
    idx = np.rint(birth * rate).astype(int)
    rp = rigid[idx, ix]
    c = rp[:, :3] + Rotation.from_quat(rp[:, 3:]).apply(seams[k, 3:6] - co[ix])
    v0 = (rigid[idx + 1, ix, :3] - rp[:, :3]) * rate
    return c, v0, birth, k
