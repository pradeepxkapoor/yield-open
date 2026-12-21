"""YIELD, chapter seven: Filament. A lit vintage bulb, struck by the steel ball.
Scene units are 10 cm (the first film built its glass chapter at the same enlarged scale).
This is a cinematic interpretation. The screen clock runs at 1/60 initially, then
1/20,000 during the strike, easing to real time by 12.5 seconds. A programmed
inward impulse, fragment drag and filament recoil describe the failure."""

from forge import *
from dynamics import compose, Flecks
from scipy.spatial import SphericalVoronoi
from scipy.interpolate import CubicSpline
from scipy.integrate import cumulative_trapezoid
import os

U = 10.0  # scene units per metre
G = 9.81 * U
# ---------------------------------------------------------------- timing
S_HIT = 3.0
S_END = 14.5
# Slow motion from the first frame: the ball drifts in already slowed, decelerating to about
# 1/20,000 at contact so the cracks take over a second to spread, then the action quickens
# through the implosion and the burn and returns to real time as the shards land.
RATE_KEYS = np.array(
    [
        (0.0, 1 / 60.0),
        (S_HIT, 1 / 20000.0),
        (4.6, 1 / 20000.0),
        (7.5, 1 / 2500.0),
        (10.0, 1 / 150.0),
        (11.5, 1 / 20.0),
        (12.5, 1.0),
        (S_END, 1.0),
    ]
)
_s = np.linspace(0.0, S_END, 40001)


def _rate(s):
    k = RATE_KEYS
    lr = np.log10(k[:, 1])
    i = np.clip(np.searchsorted(k[:, 0], s) - 1, 0, len(k) - 2)
    u = np.clip((s - k[i, 0]) / (k[i + 1, 0] - k[i, 0]), 0, 1)
    u = u * u * (3 - 2 * u)
    return 10 ** (lr[i] * (1 - u) + lr[i + 1] * u)


_tau = cumulative_trapezoid(_rate(_s), _s, initial=0.0)
_tau -= np.interp(S_HIT, _s, _tau)


def tau_of(s):
    return float(np.interp(s, _s, _tau))


def s_of(tau):
    return float(np.interp(tau, _tau, _s))


# ---------------------------------------------------------------- the bulb's shape
PROFILE = np.array(
    [
        (0.128, 0.0),
        (0.13, 0.06),
        (0.138, 0.14),
        (0.158, 0.24),
        (0.198, 0.36),
        (0.25, 0.48),
        (0.292, 0.6),
        (0.318, 0.72),
        (0.322, 0.8),
        (0.312, 0.9),
        (0.282, 0.99),
        (0.228, 1.06),
        (0.15, 1.11),
        (0.06, 1.132),
        (0.0, 1.136),
    ]
)
_pz = CubicSpline(
    np.r_[0, np.cumsum(np.linalg.norm(np.diff(PROFILE, axis=0), axis=1))], PROFILE
)
CEN = V(0.0, 0.0, 0.74)
THICK = 0.0055


def radius_at(z):
    t = np.linspace(0, _pz.x[-1], 4000)
    pr = _pz(t)
    return np.interp(z, pr[:, 1], pr[:, 0])


_zz = np.linspace(0.0, 1.136, 3000)
_rr = radius_at(_zz)


def surf(u):
    """Point on the outer glass where the ray from CEN along u leaves the bulb."""
    u = np.atleast_2d(u)
    lo = np.zeros(len(u))
    hi = np.full(len(u), 1.2)
    for _ in range(40):
        m = 0.5 * (lo + hi)
        p = CEN + u * m[:, None]
        inside = (
            (p[:, 2] > 0.0)
            & (p[:, 2] < 1.136)
            & (np.hypot(p[:, 0], p[:, 1]) < np.interp(p[:, 2], _zz, _rr))
        )
        lo = np.where(inside, m, lo)
        hi = np.where(inside, hi, m)
    return CEN + u * lo[:, None]


def normal_at(p):
    r = np.hypot(p[:, 0], p[:, 1])
    dr = np.gradient(_rr, _zz)
    d = np.interp(p[:, 2], _zz, dr)
    radial = np.c_[p[:, 0], p[:, 1], np.zeros(len(p))] / np.maximum(r, 1e-6)[:, None]
    return unit(radial - Z * d[:, None])


# ---------------------------------------------------------------- the strike
BALL_R = 0.16
L_CABLE = 9.0
V_HIT = 40.0
IMPACT_DIR = unit(V(-1.0, 0.0, 0.42))
P_HIT = surf(IMPACT_DIR)[0]
N_HIT = normal_at(P_HIT[None])[0]
BALL_DIR = V(1.0, 0.0, -0.05)  # direction of travel at the strike
B0 = (
    P_HIT - unit(BALL_DIR) * BALL_R * 0.98 + V(0, 0, 0.0)
)  # ball centre at first contact
PIVOT = B0 + Z * L_CABLE


def ball_at(tau):
    """A pendulum released from 85 degrees that reaches the bulb at tau=0, then swings on."""
    w = np.sqrt(G / L_CABLE)
    th0 = np.radians(85.0)
    # Energy: angular speed at angle th; integrate time from the bottom.
    ths = np.linspace(0, th0, 4000)
    om = np.sqrt(np.maximum(2 * G / L_CABLE * (np.cos(ths) - np.cos(th0)), 1e-12))
    tt = cumulative_trapezoid(1.0 / om, ths, initial=0.0)
    sgn = -1.0 if tau < 0 else 1.0
    th = sgn * np.interp(abs(tau), tt, ths, right=th0)
    if tau < -tt[-1]:
        th = -th0
    return PIVOT + V(np.sin(th), 0, -np.cos(th)) * L_CABLE


# Tungsten oxide smoke, carried by the first film's smoke solver on the screen clock.
SMOKE_CFG = (
    (80, 80, 112),
    0.01,
    (-0.4, -0.4, 0.42),
    24,
    8.6,
    0.08,
    2.2,
    (-0.53, 0.79, 0.46),
)
CRACK_V = 1500.0 * U  # fracture speed in soda-lime glass
AIR_T = 0.00015  # air reaches the filament
OFF_T = 0.0021  # the filament burns through and the current stops
COOL = 0.009
SMOKE0 = s_of(AIR_T)  # smoke starts the moment air reaches the filament


# ---------------------------------------------------------------- the scene
class Filament(World):
    frames = int(S_END * 24)
    cuts = [0]
    shot = None

    def __init__(self, look=False, seed=7):
        super().__init__(seed)
        self.scale = 0.3
        self.env = 0.1
        self.bounce = 0.12
        self.ambient = [0.07, 0.075, 0.085]
        self.haze = 0.0
        self.fogcol = [0.02, 0.02, 0.025]
        self.grade = [1.03, 1.0, 0.95]
        self.noise = 0.82
        self.contrast = 1.08
        self.area(
            [-3.0, 4.5, 2.6],
            [0.0, 0.0, 0.5],
            1.6,
            1.0,
            4.2,
            (0.55, 0.68, 1.0),
            hidden=True,
        )  # cool rim from behind
        self.area(
            [3.5, -2.0, 1.8], [0.0, 0.0, 0.3], 1.0, 1.0, 1.1, (0.7, 0.8, 1.0)
        )  # faint fill
        rg = self.rng
        self.set_dressing()
        self.socket_and_cap()
        self.stem_and_filament()
        self.shell()
        self.ballmesh()
        self.burn()
        self.bulb = np.zeros((3, 4), F)
        self.flow = None
        if (
            not look
            and os.path.exists("cache/bulb_fog.npy")
            and not os.getenv("NODUST")
        ):
            import vapour

            vapour.cfg["bulb"] = SMOKE_CFG
            self.flow = vapour.Plume("bulb", self)
        self.finalize()

    # ---- set
    def set_dressing(self):
        self.box([0, 0, -1.0], (14.0, 10.0, 0.1), BOARD)  # walnut bench top
        self.box([0, 7.0, 3.0], (30.0, 0.2, 12.0), DEEP)
        self.box([-6.0, 4.0, 1.2], (0.08, 0.08, 4.6), IRON)
        for k in range(5):
            self.cyl(
                V(-2.6 + k * 0.38, 2.4, -0.95 + 0.03),
                0.11,
                0.06,
                BRASS if k % 2 else DULL,
                s=32,
                bevel=0.01,
            )
        self.cyl(V(2.2, 1.9, -0.9), 0.35, 0.1, IRON, s=48, bevel=0.02)
        self.motes([0, 1.2, 0.6], [4, 2.0, 2.4], 500, 0.0007, GLIMMER)
        # Two tall strip lights out of frame: long highlights on the curved glass and every shard.
        for x, y, h in ((-2.2, -3.4, 2.2), (2.4, -3.1, 1.9), (-0.2, -4.2, 1.6)):
            d = unit(V(-x, -y, 0))
            self.box(
                V(x, y, 0.55),
                (0.14, 0.02, h),
                STRIP,
                R=np.column_stack([np.cross(Z, d), d, Z]),
            )

    def socket_and_cap(self):
        # Turned walnut base, brass socket with a key switch, then the bulb's screw cap.
        self.lathe(
            V(0, 0, -0.95),
            [
                (0, 0),
                (0.62, 0),
                (0.64, 0.03),
                (0.6, 0.07),
                (0.42, 0.1),
                (0.3, 0.16),
                (0, 0.16),
            ],
            BOARD,
            s=128,
        )
        self.lathe(
            V(0, 0, -0.79),
            [
                (0, 0),
                (0.2, 0),
                (0.215, 0.05),
                (0.205, 0.12),
                (0.21, 0.38),
                (0.2, 0.47),
                (0.175, 0.52),
                (0.17, 0.66),
                (0.16, 0.69),
                (0, 0.69),
            ],
            BRASS,
            s=128,
        )
        for z in np.linspace(-0.74, -0.48, 14):
            self.ring(V(0, 0, z), 0.212, 0.004, BRASS, s=128, tube=5)
        self.cyl(V(0.22, 0, -0.42), 0.035, 0.12, BRASS, R=ry(pi / 2), s=24, bevel=0.01)
        self.box(V(0.31, 0, -0.42), (0.05, 0.13, 0.09), BRASS, bev=0.02)
        # E26 cap: threaded brass shell (visible above the socket rim), black glass insulator, solder tip.
        prof = [(0, -0.36), (0.04, -0.36), (0.06, -0.355), (0.07, -0.33)]
        for k in range(9):
            z = -0.30 + k * 0.034
            prof += [
                (0.118, z),
                (0.129, z + 0.012),
                (0.129, z + 0.02),
                (0.118, z + 0.032),
            ]
        prof += [(0.128, 0.0), (0.12, 0.012), (0.0, 0.012)]
        self.lathe(V(0, 0, 0), prof, BRASS, s=128)
        self.lathe(
            V(0, 0, -0.33),
            [(0, -0.035), (0.06, -0.03), (0.075, 0), (0.07, 0.01), (0, 0.01)],
            BLACK,
            s=64,
        )
        self.sphere(V(0, 0, -0.365), 0.018, DULL, s=24)

    def stem_and_filament(self):
        # Flared glass stem, flat press with lead-in wires sealed in, exhaust tube, button rod, two buttons.
        self.lathe(
            V(0, 0, 0),
            [
                (0.11, 0),
                (0.112, 0.02),
                (0.08, 0.08),
                (0.05, 0.16),
                (0.045, 0.24),
                (0.0, 0.26),
            ],
            GLASS,
            s=64,
        )
        self.box(V(0, 0, 0.29), (0.11, 0.03, 0.08), GLASS, bev=0.01)
        self.cyl(V(0, 0, 0.18), 0.012, 0.2, GLASS, s=24)
        self.cyl(V(0, 0, 0.66), 0.011, 0.66, GLASS, s=24)
        for z in (0.53, 0.95):
            self.sphere(V(0, 0, z), 0.026, GLASS, s=32)
        self.cyl(V(0, 0, 0.995), 0.011, 0.02, GLASS, s=24)
        n = 8
        self.hooks = []
        top = 0.95
        bot = 0.53
        R = 0.112
        for k in range(n):
            a = k * TAU / n
            for z, da in ((top, 0.0), (bot, pi / n)):
                d = V(cos(a + da), sin(a + da), 0)
                tip = V(0, 0, z) + d * R
                self.wire(
                    np.array(
                        [
                            V(0, 0, z) + d * 0.02,
                            V(0, 0, z) + d * (R * 0.5) + Z * 0.01,
                            tip,
                        ]
                    ),
                    0.0022,
                    DULL,
                )
                self.ring(
                    tip + Z * 0.003,
                    0.006,
                    0.0013,
                    DULL,
                    R=np.column_stack([np.cross(Z, d), Z, d]) if False else E,
                    s=12,
                    tube=4,
                )
                self.hooks.append(tip)
        # The zigzag filament between the hooks, wound as a fine tungsten coil.
        pts = []
        self.runs = []
        for k in range(n):
            a = k * TAU / n
            up = V(0, 0, top) + V(cos(a), sin(a), 0) * R
            dn = V(0, 0, bot) + V(cos(a + pi / n), sin(a + pi / n), 0) * R
            nx = V(0, 0, top) + V(cos(a + TAU / n), sin(a + TAU / n), 0) * R
            self.runs += [(up, dn), (dn, nx)]
        self.fil_nodes = []
        start = len(self.nodes)
        for i, (a, b) in enumerate(self.runs[:-1]):
            b_ = self.node()
            self.fil_nodes.append(b_)
            d = b - a
            L = np.linalg.norm(d)
            t = unit(d)
            u = unit(np.cross(t, Z + V(0.01, 0, 0)))
            w_ = np.cross(t, u)
            turns = int(L / 0.0022)
            q = np.linspace(0, 1, turns * 14)
            ang = q * turns * TAU
            path = (
                a
                + np.outer(q, d)
                + np.outer(np.cos(ang), u) * 0.0026
                + np.outer(np.sin(ang), w_) * 0.0026
            )
            sag = np.sin(q * pi) * 0.006
            path[:, 2] -= sag
            self.wire(path, 0.00065, 39, b_, s=6)
        # Lead-in wires from the press up to the two filament ends.
        for end in (self.runs[0][0], self.runs[-2][1]):
            p0 = V(np.sign(end[0] + 1e-6) * 0.03, 0, 0.3)
            self.wire(
                np.array([p0, p0 + Z * 0.12, (p0 + end) * 0.5 + Z * 0.03, end]),
                0.0028,
                BRONZE,
            )
        self.fil_mid = V(0, 0, 0.74)
        rgs = np.random.default_rng(31)
        self.snap = rgs.uniform(0.0, 0.0012, len(self.fil_nodes))
        self.snap_ax = unit(rgs.normal(size=(len(self.fil_nodes), 3)) * V(1, 1, 0.2))

    def shell(self):
        """The glass envelope, pre-cut along the crack network it will follow."""
        rg = np.random.default_rng(91)
        n = int(os.getenv("SHARDS_BULB", "2600"))
        # A struck pane breaks as a spider web: radial cracks from the impact crossed by
        # concentric rings, wedges narrow near the strike and loosening further out.
        e1 = unit(np.cross(IMPACT_DIR, Z))
        e2 = np.cross(IMPACT_DIR, e1)
        spokes = int(os.getenv("SPOKES", "34"))
        phi = np.sort(rg.uniform(0, TAU, spokes))
        seeds = []
        th = 0.006
        k = 0
        while th < pi - 0.04:
            th_n = th * rg.uniform(1.16, 1.3)
            for j in range(spokes):
                if k > 3 and rg.random() < min(0.45, 0.025 * k):
                    continue  # rings and spokes break up further out
                a = (
                    phi[j] + phi[(j + 1) % spokes] + (TAU if j == spokes - 1 else 0)
                ) * 0.5 + rg.normal(0, 0.05)
                t = rg.uniform(th, th_n)
                seeds.append(cos(t) * IMPACT_DIR + sin(t) * (cos(a) * e1 + sin(a) * e2))
            if k % 3 == 2:
                # Spokes fork as the web spreads.
                extra = phi + rg.uniform(0.3, 0.7, spokes) * np.diff(
                    np.r_[phi, phi[0] + TAU]
                )
                phi = np.sort(np.r_[phi, extra[rg.random(spokes) < 0.25]] % TAU)
                spokes = len(phi)
            th = th_n
            k += 1
        pts = unit(np.array(seeds))
        sv = SphericalVoronoi(pts, 1.0, np.zeros(3))
        sv.sort_vertices_of_regions()
        self.frag = []
        self.frag_c = []
        self.frag_t = []
        self.frag_n = []
        self.collar = []
        self.rims = []
        edges = {}
        for ci, reg in enumerate(sv.regions):
            poly = sv.vertices[reg]
            c = unit(pts[ci])
            outer_c = surf(c)[0]
            if outer_c[2] < 0.07:
                continue  # the sealed neck stays on the cap
            tris = []
            for k in range(len(poly)):
                a, b = poly[k], poly[(k + 1) % len(poly)]
                for i in range(2):
                    for j in range(2 - i):
                        pass
                tris.append((c, a, b))
            V3 = []
            F3 = []
            NN = []

            # Subdivide each fan triangle once so the curved shell follows the bulb.
            def mid(p, q):
                return unit(p + q)

            sub = []
            for c_, a, b in tris:
                ab, bc, ca = mid(a, b), mid(b, c_), mid(c_, a)
                sub += [(c_, ca, bc), (ca, a, ab), (bc, ab, b), (ca, ab, bc)]
            dirs = np.array([p for t in sub for p in t])
            outer = surf(dirs)
            nrm = normal_at(outer)
            inner = outer - nrm * THICK
            m = len(dirs)
            verts = np.vstack([outer, inner])
            faces = [[3 * i, 3 * i + 1, 3 * i + 2] for i in range(len(sub))] + [
                [m + 3 * i, m + 3 * i + 2, m + 3 * i + 1] for i in range(len(sub))
            ]
            norms = np.vstack([nrm, -nrm])
            # Rim: the fresh fracture faces around the cell's boundary.
            bo = surf(np.array(poly))
            bn = normal_at(bo)
            bi = bo - bn * THICK
            k0 = len(verts)
            verts = np.vstack([verts, bo, bi])
            rn = unit(np.cross(bn, np.roll(bo, -1, 0) - bo))
            norms = np.vstack([norms, rn, rn])
            kk = len(poly)
            rim = []
            for k in range(kk):
                a, b = k0 + k, k0 + (k + 1) % kk
                rim += [[a, b, a + kk], [b, b + kk, a + kk]]
            node = self.node()
            rnode = self.node()
            self.mesh(verts, np.array(faces), GLASS, node, norms)
            # The fresh fracture faces exist only once the piece has broken free.
            self.mesh(verts, np.array(rim), GLASS, rnode, norms)
            self.rims.append(rnode)
            cen = outer.mean(0)
            geo = np.arccos(np.clip(c @ IMPACT_DIR, -1, 1)) * 0.4
            self.frag.append(node)
            self.frag_c.append(cen)
            self.frag_n.append(normal_at(cen[None])[0])
            self.frag_t.append(geo / CRACK_V)
            for k in range(kk):
                key = tuple(sorted((reg[k], reg[(k + 1) % kk])))
                edges.setdefault(key, []).append(len(self.frag) - 1)
        self.frag_c = np.array(self.frag_c)
        self.frag_n = np.array(self.frag_n)
        self.frag_t = np.array(self.frag_t)
        # Crack lines: thin bright seams that appear as the front passes, before the pieces part.
        self.seams = []
        st = []
        for (a, b), owners in edges.items():
            p, q = surf(np.array([sv.vertices[a], sv.vertices[b]]))
            n_ = normal_at(((p + q) * 0.5)[None])[0]
            node = self.node()
            self.beam(
                p + n_ * 0.0009, q + n_ * 0.0009, 0.0009, 0.0008, CHIP, node, up=n_
            )
            # Radial cracks run with the front; ring cracks link them a little later.
            m_ = unit((p + q) * 0.5 - CEN)
            r_ = unit(m_ - IMPACT_DIR * (m_ @ IMPACT_DIR))
            sd = unit(q - p)
            radial = abs(sd @ r_) > 0.6
            t0_ = min(self.frag_t[o] for o in owners)
            self.seams.append(node)
            st.append(
                t0_
                if radial
                else t0_ + 0.000012 + 0.000025 * np.random.default_rng(len(st)).random()
            )
        self.seam_t = np.array(st)

        # The sealed exhaust tip at the crown and the frosted maker's stamp on the neck ride on their shards.
        def owner(p):
            return self.frag[int(np.argmin(np.linalg.norm(self.frag_c - p, axis=1)))]

        apex = surf(Z)[0]
        self.lathe(
            apex - Z * 0.004,
            [(0.024, 0), (0.018, 0.012), (0.01, 0.024), (0.006, 0.03), (0, 0.033)],
            GLASS,
            owner(apex),
            s=32,
        )
        segs = {
            "6": "afgedc",
            "0": "abcdef",
            "W": "w",
            "1": "bc",
            "2": "abged",
            "V": "v",
        }
        x0 = -0.07
        for ch in "60W 120V":
            if ch == " ":
                x0 += 0.012
                continue
            for sg in segs[ch]:
                hw, hh = 0.007, 0.011
                if sg == "w":
                    lines = [
                        ((-hw, hh), (-hw * 0.5, -hh)),
                        ((-hw * 0.5, -hh), (0, 0)),
                        ((0, 0), (hw * 0.5, -hh)),
                        ((hw * 0.5, -hh), (hw, hh)),
                    ]
                elif sg == "v":
                    lines = [((-hw, hh), (0, -hh)), ((0, -hh), (hw, hh))]
                else:
                    lines = [
                        {
                            "a": ((-hw, hh), (hw, hh)),
                            "b": ((hw, hh), (hw, 0)),
                            "c": ((hw, 0), (hw, -hh)),
                            "d": ((-hw, -hh), (hw, -hh)),
                            "e": ((-hw, 0), (-hw, -hh)),
                            "f": ((-hw, hh), (-hw, 0)),
                            "g": ((-hw, 0), (hw, 0)),
                        }[sg]
                    ]
                for (ax, ay), (bx, by) in lines:
                    pa = surf(
                        unit(
                            V(x0 + ax + hw, -1.0, 0.0) * V(1, 1, 0)
                            + V(0, 0, (ay - 0.36 + CEN[2] * 0)) * 0
                            + V(0, 0, 0)
                        )
                        if False
                        else unit(V(x0 + ax + hw, -0.32, 0.3 + ay) - CEN)
                    )[0]
                    pb = surf(unit(V(x0 + bx + hw, -0.32, 0.3 + by) - CEN))[0]
                    nrm = normal_at(((pa + pb) * 0.5)[None])[0]
                    self.beam(
                        pa + nrm * 0.0008,
                        pb + nrm * 0.0008,
                        0.0016,
                        0.0006,
                        CHIP,
                        owner((pa + pb) * 0.5),
                        up=nrm,
                    )
            x0 += 0.02
        # The jagged collar of glass left on the cap.
        self.lathe(
            V(0, 0, 0),
            [(0.128, -0.003), (0.13, 0.06), (0.131, 0.075), (0.124, 0.075), (0.124, 0)],
            GLASS,
            s=96,
        )
        rg2 = np.random.default_rng(3)
        for k in range(36):
            a = k * TAU / 36
            h = rg2.uniform(0.0, 0.05)
            d = V(cos(a), sin(a), 0)
            self.box(
                V(0, 0, 0.075) + d * 0.129 + Z * h * 0.5,
                (0.022, 0.005, h + 0.005),
                GLASS,
                R=np.column_stack([np.cross(Z, d), d, Z]),
            )
        # Release: each shard lets go just after the crack front reaches it, and the
        # outside air throws it inward; shards struck by the ball are driven with it.
        rg3 = np.random.default_rng(17)
        N = len(self.frag)
        self.rel = self.frag_t + rg3.uniform(0.00004, 0.00012, N)
        speed = rg3.uniform(110.0, 230.0, N) * U / 10.0
        self.vel = -self.frag_n * speed[:, None]
        near = np.linalg.norm(self.frag_c - P_HIT, axis=1) < BALL_R * 1.4
        self.vel[near] = (
            unit(BALL_DIR) * V_HIT * rg3.uniform(1.0, 1.35, (near.sum(), 1))
            + rg3.normal(size=(near.sum(), 3)) * 8.0
        )
        self.spin = rg3.normal(size=(N, 3)) * rg3.uniform(800.0, 5000.0, (N, 1))
        self.drag = rg3.uniform(
            38.0, 75.0, N
        )  # thin glass flakes are stopped by the air within half a metre
        # Glass dust shaken off the crack edges.
        m = 14000
        src = rg3.integers(0, N, m)
        self.dust = Flecks(
            self,
            self.frag_c[src] + rg3.normal(size=(m, 3)) * 0.01,
            self.vel[src] * rg3.uniform(0.5, 1.1, (m, 1))
            + rg3.normal(size=(m, 3)) * 15.0,
            0.0015 + 0.004 * rg3.random(m) ** 2,
            self.rel[src],
            CHIP,
            seed=8,
            spin=900.0,
            elong=(1.0, 0.6, 0.25),
            ground=-0.948,
            g=G,
            drag=28.0,
            bounce=0.25,
        )
        print("Bulb shell", N, "shards,", len(self.seams), "crack seams", flush=True)

    def burn(self):
        """Sputter: incandescent flecks of tungsten oxide thrown off as air reaches the filament."""
        rg = np.random.default_rng(23)
        n = 2500
        runs = self.runs[:-1]
        k = rg.integers(0, len(runs), n)
        q = rg.random(n)[:, None]
        a = np.array([r[0] for r in runs])[k]
        b = np.array([r[1] for r in runs])[k]
        self.sp_x = a + (b - a) * q
        out = unit(
            np.c_[self.sp_x[:, 0], self.sp_x[:, 1], np.zeros(n)]
            + rg.normal(size=(n, 3)) * 0.08
        )
        self.sp_v = out * rg.uniform(15.0, 70.0, (n, 1)) + Z * rg.uniform(
            -5.0, 25.0, (n, 1)
        )
        self.sp_b = AIR_T + rg.power(0.6, n) * (OFF_T - AIR_T) * 1.2
        self.sp_life = rg.uniform(0.0004, 0.0025, n)
        start = len(self.nodes)
        self.sp_sl = slice(start, start + n)
        self.nodes.extend([mat()] * n)
        vtx = np.array(
            [
                [0, 0, -1.0],
                [0.5, 0, 0.3],
                [-0.25, 0.43, 0.3],
                [-0.25, -0.43, 0.3],
                [0, 0, 1.0],
            ]
        )
        tri = np.array(
            [[0, 2, 1], [0, 3, 2], [0, 1, 3], [4, 1, 2], [4, 2, 3], [4, 3, 1]]
        )
        self.mesh(
            np.tile(vtx, (n, 1)),
            np.arange(n)[:, None, None] * 5 + tri,
            WHITEHOT,
            np.repeat(np.arange(start, start + n), 5),
        )

    def ballmesh(self):
        self.ball = self.node()
        self.sphere(V(0, 0, 0), BALL_R, BALL, self.ball, s=96)
        self.cable = self.node()
        self.cyl(V(0, 0, L_CABLE * 0.5), 0.0035, L_CABLE, STEEL, self.cable, s=8)

    # ---------------------------------------------------------------- animation
    def shards(self, tau):
        dt = np.maximum(tau - self.rel, 0.0)[:, None]
        live = tau > self.rel
        # Ballistic flight with light air drag; a bounce on the bench top.
        k = self.drag[:, None]
        e = (1.0 - np.exp(-k * dt)) / k
        p = self.frag_c + self.vel * e - Z * 0.5 * G * dt * dt
        floor = -0.948
        hit = p[:, 2] < floor
        p[hit, 2] = floor + (floor - p[hit, 2]) * 0.12
        ang = self.spin * np.minimum(dt, 0.05)
        R = Rotation.from_rotvec(ang).as_matrix()
        out = compose(R, p, self.frag_c)
        out[~live] = mat()
        return out

    def update(self, tau):
        self.t = tau
        sh = self.shards(tau)
        self.nodes[self.frag] = sh
        self.nodes[self.rims] = np.where((tau > self.rel)[:, None, None], sh, 0.0)
        self.nodes[self.seams] = np.where(
            ((tau >= self.seam_t) & (tau < self.seam_t + 0.00016))[:, None, None],
            mat(),
            0.0,
        )
        self.dust.at(self, tau)
        self.nodes[self.dust.sl][(self.dust.birth > tau).ravel()] = 0.0
        a = tau - self.sp_b
        live = (a > 0) & (a < self.sp_life)
        dst = self.nodes[self.sp_sl]
        dst[:] = 0.0
        if live.any():
            v = self.sp_v[live]
            p = self.sp_x[live] + v * a[live, None]
            z = unit(v)
            x = unit(np.cross(z, np.broadcast_to(Y, z.shape)))
            y = np.cross(z, x)
            r = 0.0018 * (1.0 - a[live] / self.sp_life[live])[:, None]
            dst[live] = np.stack(
                (
                    x * r,
                    y * r,
                    z * (0.004 + np.linalg.norm(v, axis=1, keepdims=True) * 0.00008),
                    p,
                ),
                axis=-1,
            )
        b = ball_at(tau)
        self.nodes[self.ball] = mat(E, b)
        d = unit(PIVOT - b)
        R = np.column_stack([unit(np.cross(Y, d)), Y, d]) if abs(d[1]) < 0.99 else E
        self.nodes[self.cable] = mat(R, b)
        # The filament: full glow, a flash as air arrives, then the current stops and it cools.
        flash = np.clip((tau - AIR_T) / 0.0004, 0, 1) * np.exp(
            -max(tau - AIR_T, 0.0) / 0.0012
        )
        on = 1.0 if tau < OFF_T else np.exp(-(tau - OFF_T) / COOL)
        temp = on * (1.0 + 0.9 * flash)
        hue = np.clip(temp, 0, 1.3)
        col = V(1.0, 0.62 + 0.3 * min(hue, 1.0), 0.25 + 0.55 * min(hue, 1.0) ** 2) * (
            1.0 + 0.25 * flash
        )
        glow = 0.62 * temp**3.2
        self.bulb[0] = [*self.fil_mid, 3.2 * temp**3.5]
        self.bulb[1] = [*col, 0.09]
        self.bulb[2] = [*col, glow]
        # Filament runs struck by the ball are torn away with it.
        for i, nd in enumerate(self.fil_nodes):
            a, c = self.runs[i]
            mid = (a + c) * 0.5
            if np.linalg.norm(b - mid) < BALL_R + 0.03 and not hasattr(
                self, "torn_%d" % i
            ):
                setattr(self, "torn_%d" % i, (tau, b.copy()))
            tt = getattr(self, "torn_%d" % i, None)
            if tt and tau >= tt[0]:
                off = (b - tt[1]) * 0.85
                self.nodes[nd] = mat(E, off)
            elif tau > OFF_T + self.snap[i]:
                # Burnt through: each run springs back from its upper hook and droops.
                k = 1.0 - np.exp(-(tau - OFF_T - self.snap[i]) / 0.0007)
                top = a if a[2] > c[2] else c
                R = Rotation.from_rotvec(self.snap_ax[i] * 0.22 * k).as_matrix()
                self.nodes[nd] = pivot(R, top)
            else:
                self.nodes[nd] = mat()
        return False

    def dust_time(self, tau):
        return s_of(tau) - SMOKE0

    def use(self, shot):
        self.shot = shot
        self.frames = int(round(shot[1] * 24))
        return self

    PATH = [
        (0.0, (-0.2, -1.95, 1.05), (-0.36, 0.0, 0.9), 40.0, 1.0),
        (3.0, (-0.48, -1.38, 1.0), (-0.3, 0.0, 0.88), 55.0, 1.0),
        (4.6, (-0.6, -1.02, 0.98), (-0.24, 0.0, 0.88), 66.0, 1.0),
        (7.0, (-0.12, -0.88, 0.95), (-0.05, 0.0, 0.82), 50.0, 1.05),
        (9.5, (0.75, -1.4, 1.0), (0.0, 0.0, 0.74), 40.0, 1.3),
        (12.0, (1.25, -1.75, 0.15), (0.0, 0.0, -0.15), 34.0, 2.0),
        (14.5, (1.55, -1.95, -0.5), (-0.15, 0.15, -0.72), 30.0, 2.4),
    ]

    def path_cam(self, s):
        P = self.PATH
        ts = np.array([p[0] for p in P])
        i = int(np.clip(np.searchsorted(ts, s) - 1, 0, len(P) - 2))
        u = (s - ts[i]) / (ts[i + 1] - ts[i])
        u = float(np.clip(u, 0, 1))

        def cr(k):
            p0 = np.array(P[max(i - 1, 0)][k])
            p1 = np.array(P[i][k])
            p2 = np.array(P[i + 1][k])
            p3 = np.array(P[min(i + 2, len(P) - 1)][k])
            return 0.5 * (
                2 * p1
                + (-p0 + p2) * u
                + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u
                + (-p0 + 3 * p1 - 3 * p2 + p3) * u**3
            )

        w = u * u * (3 - 2 * u)
        mm = P[i][3] * (1 - w) + P[i + 1][3] * w
        ex = P[i][4] * (1 - w) + P[i + 1][4] * w
        eye = cr(1)
        look = cr(2)
        return cam(
            eye,
            look,
            float(mm),
            0.016,
            focus=float(np.linalg.norm(look - eye)),
            ex=float(ex),
        )

    def camera(self, f):
        sid, dur, s0, _, e0, e1, l0, l1, mm, fo = self.shot
        if e0 == "path":
            return self.path_cam(s0 + f / 24.0), tau_of(s0 + f / 24.0)
        u = f / max(1.0, self.frames)
        u = u * u * (3 - 2 * u) * 0.6 + 0.4 * u
        eye = lerp(V(*e0), V(*e1), u)
        look = lerp(V(*l0), V(*l1), u)
        ex = fo if isinstance(fo, (int, float)) else 1.0
        return cam(
            eye, look, float(mm), 0.02, focus=float(np.linalg.norm(look - eye)), ex=ex
        ), tau_of(s0 + f / 24.0)


if __name__ == "__main__":
    for s in (0, 2.9, 3.0, 3.3, 4.0, 6.0, 8.0, 11.0, 12.0, 13.0):
        print(f"screen {s:5.2f}s  real {tau_of(s) * 1000:9.3f} ms")
    w = Filament()


def smoke_sources():
    w = Filament(look=True)
    rg = np.random.default_rng(4)
    out = []
    runs = w.runs[:-1]
    for k in range(700):
        a, b = runs[rg.integers(len(runs))]
        p = a + (b - a) * rg.random()
        t = rg.uniform(0.0, 1.4) ** 1.4
        v = V(*(rg.normal(size=2) * 0.25), rg.uniform(0.4, 1.4))
        out.append([t, *p, *v, rg.uniform(0.012, 0.03), rg.uniform(0.4, 1.2)])
    return np.array(out)


def bake_smoke():
    import vapour

    vapour.cfg["bulb"] = SMOKE_CFG
    vapour.solve("bulb", smoke_sources())
