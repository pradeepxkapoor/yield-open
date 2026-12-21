"""One-way coupling from fractured element impulses to incompressible dust advection."""

import numpy as np
import os, time
from pathlib import Path
from forge import V, unit, Z, X, Y

# (nx,ny,nz), spacing, world origin, tick rate, interval duration, g, attenuation, key direction
cfg = {
    "orrery": (
        (224, 168, 120),
        0.098,
        (-10.976, -9.929, 0.0),
        52,
        3.66,
        1.71,
        1.73,
        (-0.65, 0.41, 0.82),
    ),
    "concrete": (
        (208, 160, 100),
        0.025,
        (-2.6, -2.22, 0.0),
        180,
        0.8,
        1.86,
        4.61,
        (-0.63, 0.32, 0.82),
    ),
}


class Plume:
    def __init__(self, tag, w):
        dims, h, b, fps, td, g, d, ld = cfg[tag]
        self.fps = fps
        self.w = w
        self.frames = np.load("cache/" + tag + "_fog.npy", mmap_mode="r")
        size = np.array(dims) * h
        self.first = 0.054 if tag == "orrery" else 0.0001
        self.alpha = float(os.getenv("ASH_DENSITY", 1.0)) * d
        self.light = float(os.getenv("ASH_LIT", 1.0))
        w.media = np.array(
            [
                [*b, self.alpha],
                [*size, h * 0.93],
                [
                    0.281 * self.light,
                    0.216 * self.light,
                    0.162 * self.light,
                    3.15 / h * 0.025,
                ],
            ]
        )

    def at(self, t):
        z = max(0, t * self.fps)
        w = self.w
        if t < self.first:
            w.media[0, 3] = 0
            w.volume = None
            return
        w.media[0, 3] = self.alpha
        # Interpolate the transport grid in world time, with Halton shutter samples.
        a = min(int(z), len(self.frames) - 2)
        f = min(1.0, z - a)
        if not hasattr(self, "idx") or a != self.idx:
            if hasattr(self, "idx") and a == self.idx + 1:
                self.a = self.b
            else:
                self.a = np.array(self.frames[a], np.float32)
            self.b = np.array(self.frames[a + 1], np.float32)
            self.idx = a
        w.volume = self.a * (1 - f) + self.b * f


def concrete_sources():
    import concrete
    from aggregate import bond_debris

    rigid = np.load("cache/concrete_rigid.npy")
    st = concrete.beam()
    tm = np.load("cache/concrete_edges.npy")
    rg = np.random.default_rng(683)
    c, v, birth, k = bond_debris(rigid, tm, st.seams, st.co, concrete.rate, rg, 2460)
    e = c - V(0.075, -0.065, 0.914)
    outward = unit(e * V(0.55, 1.9, 0.81) + rg.normal(size=c.shape) * 0.122)
    side = np.minimum(1.0, np.abs(c[:, 1]) / 0.365)
    # Expelled air carries cement fines out of the narrow cracks.
    strength = (0.7 + side * 0.5) * rg.lognormal(0, 0.77, len(c))
    v = (
        v * 0.34
        + outward * rg.random((len(v), 1)) * 10.5
        + rg.normal(size=v.shape) * 2.1
        + V(0, 0, 0.87)
    )
    birth = birth + rg.random(len(c)) ** 1.6 * 0.024
    r = rg.uniform(0.026, 0.073, len(c))
    points = [np.c_[birth, c, v, r, strength * 0.69]]
    # Source at each substantial concrete-floor contact. Multiple impacts are retained.
    sp = np.diff(rigid[:, :-1, :3], axis=0) * concrete.rate
    d = sp[1:, :, 2] - sp[:-1, :, 2]
    idx, j = np.where(
        (d > 1.44) & (rigid[1:-1, :-1, 2] < 0.182) & (sp[:-1, :, 2] < -1.91)
    )
    tr = rigid[idx + 1, j, :3]
    v = sp[idx + 1, j, :3]
    vs = rg.normal(size=v.shape)
    v[:, :2] += 1.66 * tr[:, :2] + vs[:, :2] * 4.36
    v[:, 2] = d[idx, j] * 0.73 + abs(vs[:, 2]) * 2.21
    pow0 = np.clip(d[idx, j] * 1.67, 0.2, 17.3)
    points.append(
        np.c_[
            (idx + 1) / concrete.rate, tr, v, rg.uniform(0.066, 0.138, len(idx)), pow0
        ]
    )
    return np.vstack(points)


def solve(tag, feed=None):
    import torch
    import torch.nn.functional as tf

    torch.set_grad_enabled(False)
    dev = "cuda"
    torch.set_default_device(dev)
    sec = time.perf_counter()
    (nx, ny, nz), h, b, fps, duration, g, atten, key = cfg[tag]
    path = "cache/" + tag + "_fog.npy"
    ns = int(round(duration * fps)) + 1
    if feed is None:
        feed = concrete_sources()
    print(
        "Density sources",
        len(feed),
        "size",
        nx,
        ny,
        nz,
        "ticks",
        ns,
        "device",
        torch.cuda.get_device_name(0),
        flush=True,
    )
    out = np.lib.format.open_memmap(
        path, mode="w+", shape=(ns, nz, ny, nx, 2), dtype=np.float16
    )
    rx, ry, rz = [
        (torch.arange(n, dtype=torch.float32) + 0.5) * (2.0 / n) - 1
        for n in [nx, ny, nz]
    ]
    grid = torch.stack(torch.meshgrid(rz, ry, rx, indexing="ij")[::-1], dim=-1)
    ground = grid[..., 2]
    spacing = torch.tensor([2 / (nx * h), 2 / (ny * h), 2 / (nz * h)])
    dt = 1.0 / fps

    def field():
        return torch.zeros((nz, ny, nx), dtype=torch.float32)

    flow = torch.zeros((4, nz, ny, nx), dtype=torch.float32)
    pressure = field()
    # Non-periodic scalar inflow and absorbing far walls, impermeable floor.
    wall = ((1 - grid[..., :2].abs().amax(-1)) * 17.0).clamp(0, 1)
    wall = wall * ((1 - ground) * 8.0).clamp(0, 1)

    # Build world-size kernels and splat instantaneous impulses as a sparse stream.
    def emit():
        field = np.zeros(1)
        src = feed[(feed[:, 0] >= 0) & (feed[:, 0] < duration)]
        src = src[np.argsort(src[:, 0])]
        ids = np.maximum(1, (src[:, 0] * fps + 0.5).astype(int))
        counts = np.bincount(ids, minlength=ns)
        for j in range(ns):
            a = counts[:j].sum()
            n = counts[j]
            if not n:
                yield None
                continue
            items = src[a : a + n]
            r = h
            width = int(np.ceil(1.87 * np.max(items[:, 7]) / r))
            k = torch.arange(-width, width + 1, dtype=torch.float32)
            offset = torch.stack(torch.meshgrid(k, k, k, indexing="ij"), -1).reshape(
                -1, 3
            )
            starts = torch.tensor(((items[:, 1:4] - b) / h - 0.5).astype(np.float32))
            size = torch.tensor((items[:, 7:8] / h).astype(np.float32))
            weight = torch.tensor(items[:, 8:9].astype(np.float32))
            spd = torch.tensor(items[:, 4:7].astype(np.float32))
            base = starts.round()[:, None, :]
            flat = (offset[:, 0] + nx * (offset[:, 1] + ny * offset[:, 2])).long()
            volume = nx * ny * nz
            s = torch.zeros((4, volume))
            for head in range(0, len(items), 384):
                span = slice(head, head + 384)
                positions = base[span]
                t = (
                    positions[..., 0]
                    + nx * (positions[..., 1] + ny * positions[..., 2])
                ).long()
                linear = t + flat
                delta = positions - starts[span, None, :] + offset
                dist2 = (delta**2).sum(-1) / (size[span] ** 2)
                amp = torch.exp(-1.54 * dist2) * weight[span]
                amp *= ((linear >= 0) & (linear < volume)).float()
                ii = linear.reshape(-1).clamp_(0, volume - 1)
                for i in range(3):
                    s[i].scatter_add_(
                        0,
                        ii,
                        (
                            amp
                            * (
                                spd[span, i : i + 1]
                                + delta[..., i] * (0.27 / size[span])
                            )
                        ).flatten(),
                    )
                s[3].scatter_add_(0, ii, amp.flatten())
            yield s.reshape(4, nz, ny, nx)

    def sample(v, coord):
        return tf.grid_sample(
            v[None],
            coord[None],
            align_corners=False,
            mode="bilinear",
            padding_mode="border",
        )[0]

    def delta(a, i):
        return torch.roll(a, -1, i) - torch.roll(a, 1, i)

    def deriv(a):
        return torch.stack([delta(a, -1), delta(a, -2), delta(a, -3)])

    def advect(q, ds):
        src = grid - ds * q[:3].permute(1, 2, 3, 0)
        a = sample(q, src)
        rev = sample(a, grid + ds * a[:3].permute(1, 2, 3, 0))
        # Limited MacCormack correction to preserve rolling billows without overshoot.
        corr = (q - rev) * 0.28
        corr[:3].clamp_(-0.98, 0.98)
        corr[3] = corr[3].clamp(-a[3] * 0.84, 0.37 * a[3])
        return (a + corr) * wall

    def convey(q, p, step):
        a = advect(q, spacing * dt)
        sp = a[:3]
        x, y, z = sp
        # Vorticity confinement.
        omega = torch.stack(
            [
                delta(z, -2) - delta(y, -3),
                delta(x, -3) - delta(z, -1),
                delta(y, -1) - delta(x, -2),
            ]
        )
        om = torch.linalg.vector_norm(omega, dim=0)
        k = deriv(om)
        k *= torch.rsqrt((k * k).sum(0) + 1.0e-5)
        sp += torch.cross(k, omega, dim=0) * 0.052
        sp *= 1.0 - dt * 0.871
        sp[2] += dt * (0.224 - g * (a[3] * 0.59).clamp(0.0, 1.0))
        sp[2, 0] = 0.0
        # Pressure Poisson equation on the collocated grid.
        div = (delta(x, -1) + delta(y, -2) + delta(z, -3)) * 0.5
        p *= 0.81
        for _ in range(12):
            a0 = torch.roll(p, 1, -3)
            a0[0] = p[0]
            p = (
                torch.roll(p, -1, -3)
                + a0
                + torch.roll(p, -1, -2)
                + torch.roll(p, 1, -2)
                + torch.roll(p, -1, -1)
                + torch.roll(p, 1, -1)
                - div
            ) / 6.0
        sp -= deriv(p) * 0.49
        sp.clamp_(-12.0, 12.0)
        sp[2, 0] = 0.0
        sp[2, 1] *= 0.59
        a[3].clamp_(0, 20.0)
        damp = 1.0 - dt * 0.532
        a[3] *= damp * (q[3].sum() / (1.0e-6 + a[3].sum())).clamp(0.65, 1.025)
        return a, p

    def light(d):
        vx, vy, vz = key
        v = d
        # Parallel prefix optical depth in the principal softbox direction.
        step = 1
        while step < nz:
            t = torch.roll(
                v, (-step, int(-step * vy / vz), int(-step * vx / vz)), (0, 1, 2)
            )
            t[-step:] = 0
            v = v + t
            step *= 2
        return torch.exp(-(v - 0.47 * d) * h * atten * 0.89 / vz)

    out[0] = 0
    out[0, ..., 1] = 1.0
    torch.manual_seed(74036)
    for j, event in enumerate(emit()):
        if j == 0:
            continue
        if event is not None:
            density = event[3]
            add = density * 0.91
            # Blend momentum impulses, each weighted by the mass of dust in a cell.
            flow[:3] = (flow[:3] * (0.29 + flow[3]) + 0.91 * event[:3]) / (
                0.29 + flow[3] + add
            )
            flow[3] += add
        flow, pressure = convey(flow, pressure, j)
        d = flow[3]
        out[j] = torch.stack((d, light(d)), -1).half().cpu().numpy()
        if j in (2, 8, 26, 50, 90, 120, ns - 1) or j % 64 == 0:
            print(
                "Transport",
                j,
                round(time.perf_counter() - sec, 2),
                "s",
                "max",
                round(d.max().item(), 2),
                "load",
                round(h**3 * d.sum().item(), 2),
                "v",
                round(flow[:3].abs().max().item(), 3),
                flush=True,
            )
    out.flush()
    print("Baked", path, "in", round(time.perf_counter() - sec, 2), flush=True)


if __name__ == "__main__":
    solve("concrete")
