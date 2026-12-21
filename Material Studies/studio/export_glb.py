"""Extract just the hero mesh. glTF 2.0 geometry, normals, authored colors and compact UV maps."""

from pathlib import Path
import json, struct, zlib
import numpy as np
import forge as f

NAMES = "Floor Black Steel Brass Iron Enamel Rubber Glass Chip Cobalt Ivory Porcelain Ash Fiber Cast Aggregate Sphere Alloy Bronze Paint Oxide Cable Rim Red Deep Board Tile Grid Brick Marble Warm Cool Strip Lamp Whitehot Streak Day Glimmer Etch Tungsten".split()
# Base colors use sRGB hex. Metalness and roughness are linear. These are portable stand-ins for the procedural shaders.
PBR = {
    f.BOARD: ("6A3922", 0.02, 0.38),
    f.BLACK: ("241C18", 0.35, 0.45),
    f.STEEL: ("B7C2C5", 0.91, 0.26),
    f.BRASS: ("C68B47", 0.82, 0.25),
    f.IRON: ("4C5056", 0.88, 0.4),
    f.RUBBER: ("201D18", 0.01, 0.65),
    f.GLASS: ("E0F3F7", 0.0, 0.075),
    f.CHIP: ("C2DFEA", 0.0, 0.13),
    f.AZURE: ("FFFFFF", 0.11, 0.17),
    f.WHITE: ("F5F0DF", 0, 0.16),
    f.BISQUE: ("DAC8AB", 0.04, 0.81),
    f.ASH: ("FFD291", 0, 0.64),
    f.CUT: ("D09C5F", 0, 0.78),
    f.CONC: ("9F9583", 0, 0.91),
    f.CORE: ("635851", 0, 0.8),
    f.BALL: ("DDE4E7", 0.96, 0.13),
    f.ALLOY: ("FFFFFF", 0.79, 0.23),
    f.BRONZE: ("8F613D", 0.82, 0.27),
    f.CABLE: ("9D988B", 0.89, 0.42),
    f.DULL: ("AAA192", 0.95, 0.32),
    f.ENAMEL: ("185346", 0.4, 0.31),
    f.RED: ("C83916", 0.2, 0.3),
    38: ("DDDACA", 0.11, 0.36),
    39: ("C69553", 0.68, 0.24),
}


def surface(w, key):
    verts = w.vert
    nodes = verts[:, 3].astype(int)

    def part(sl):
        return (nodes >= sl.start) & (nodes < sl.stop)

    base = 0.0
    if key == "glass":
        mask = part(w.piece) | part(w.side) | (nodes == w.rim)
        base = 1
    if key == "filament":
        mask = np.zeros(len(verts), bool)
        mask[w.part_begin : w.part_end] = True
        base = -0.95
    if key == "porcelain":
        mask = part(w.shell)
    if key == "concrete":
        mask = part(slice(w.sl.start, w.sl.stop - 1))
        base = 0.703
    if key == "wood":
        mask = part(w.rods)
        if hasattr(w, "thread"):
            mask |= part(w.thread)
        base = 0.142
    if key == "steel":
        mask = (nodes == w.cuff) | (nodes == w.lower)
        mask[w.skin] = True
        base = 0.216
    valid = w.tri[mask[w.tri[:, 0]]]
    idx = valid[:, :3].astype(np.int32)
    if not mask[idx].all():
        raise ValueError("Part boundary crosses a face")
    subset, inv = np.unique(idx.flatten(), return_inverse=True)
    idx = inv.reshape(-1, 3)
    src = verts[subset]
    xf = w.nodes[nodes[subset]]
    p = np.einsum("nij,nj->ni", xf[:, :, :3], src[:, :3]) + xf[:, :, 3]
    p[:, 2] -= base
    n = np.einsum("nij,nj->ni", xf[:, :, :3], src[:, 4:7])

    # Right-handed source Z up to glTF Y up.
    def gl(v):
        return np.stack([v[:, 0], v[:, 2], -v[:, 1]], axis=-1)

    return gl(p), gl(n), idx, valid[:, 3], src[:, 8:11], base


def png(rgb):
    height, width, channels = rgb.shape

    def chunk(tag, data):
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data))
        )

    buf = b"".join(b"\x00" + x.tobytes() for x in rgb)
    head = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", head)
        + chunk(b"IDAT", zlib.compress(buf, 7))
        + chunk(b"IEND", b"")
    )


def enamel(m):
    if m == f.ALLOY:
        y = np.arange(1024)[:, None] * 1.6 / 1024
        r = (np.abs(y - 0.83) < 0.0328) | (np.abs(y - 0.881) < 0.0044)
        rgb = np.where(r[..., None], [208, 90, 38], [193, 203, 209])
        return png(np.tile(rgb.astype("uint8"), (1, 8, 1)))
    y, x = np.mgrid[0:1024, 0:1536]
    x = x / 1536
    z = y / 1024
    u = np.mod(22 * x + 0.5, 1) - 0.5
    a = np.hypot(1.96 * u, (z - 0.474) / 0.264)
    blue = (z > 0.111) & (z < 0.855)
    gold = ((abs(a - 0.811) < 0.009) & blue) | (
        (abs(z - 0.224) < 0.012) & (np.cos(88 * np.pi * x) > 0.65)
    )
    for hh in [0.089, 0.11, 0.135, 0.798, 0.841, 0.86, 0.913, 0.928]:
        gold |= abs(z - hh) < 0.0034
    v = (
        0.875
        + 0.14 * np.sin(12 * z + 22 * x)
        + 0.25 * (a < 0.969)
        + 0.08 * np.cos(31 * a)
    )
    rgb = np.where(
        blue[..., None],
        np.array([23.0, 60.0, 95.0]) * v[..., None],
        [241.0, 232.0, 213.0],
    )
    rgb[np.logical_and(blue, abs(a - 0.977) < 0.007)] = [168.0, 183.0, 172.0]
    rgb[gold] = [215.0, 167.0, 85.0]
    return png(np.clip(rgb, 0, 255).astype("uint8"))


def normalize(n):
    return n / np.maximum(1.0e-24, np.linalg.norm(n, axis=1, keepdims=True))


def write(path, key, w, scale, frame):
    pos, nrm, idx, mids, texcoords, anchor = surface(w, key)
    pos *= scale
    data = bytearray()
    doc = {
        "asset": {"version": "2.0", "generator": "Yield Studio | Material Studies"},
        "scene": 0,
        "scenes": [{"nodes": []}],
        "nodes": [],
        "meshes": [],
        "materials": [],
        "bufferViews": [],
        "accessors": [],
    }

    def block(buf, target=None):
        off = len(data)
        data.extend(buf)
        view = {"buffer": 0, "byteOffset": off, "byteLength": len(data) - off}
        if target:
            view["target"] = target
        doc["bufferViews"].append(view)
        data.extend(b"\0" * (-len(data) % 4))
        return len(doc["bufferViews"]) - 1

    def accessor(arr, typ, element=5126, limits=False):
        b = block(
            np.ascontiguousarray(
                arr, dtype="<f4" if element == 5126 else "<u4"
            ).tobytes(),
            34963 if typ == "SCALAR" else 34962,
        )
        a = {"bufferView": b, "componentType": element, "type": typ, "count": len(arr)}
        if limits:
            a.update(min=arr.min(axis=0).tolist(), max=arr.max(axis=0).tolist())
        doc["accessors"].append(a)
        return len(doc["accessors"]) - 1

    total = 0
    lo = []
    hi = []
    parts = []
    for mid in np.unique(mids):
        m = int(mid)
        faces = idx[mids == m]
        a, b, c = pos[faces].transpose(1, 0, 2)
        cross = np.cross(b - a, c - a)
        keep = (cross * cross).sum(axis=1) > 1.0e-28
        if not np.any(keep):
            continue
        tri = faces[keep]
        cross = cross[keep]
        used, local = np.unique(tri.flatten(), return_inverse=True)
        xyz = pos[used]
        n = nrm[used]
        uv = texcoords[used]
        # Split unshaded corners into true flat faces to retain cut edges.
        if (np.linalg.norm(n, axis=1) < 1.0e-7).any():
            xyz = xyz[local]
            uv = uv[local]
            n = n[local]
            miss = np.linalg.norm(n, axis=1) < 1.0e-7
            n[miss] = np.repeat(cross, 3, axis=0)[miss]
            local = None
        n = normalize(n)
        att = {
            "POSITION": accessor(xyz, "VEC3", limits=True),
            "NORMAL": accessor(n, "VEC3"),
        }
        lo.append(xyz.min(axis=0))
        hi.append(xyz.max(axis=0))
        total += len(tri)
        rgb, metal, rough = PBR.get(m, ("D8CEBE", 0.2, 0.5))
        linear = [(v / 255) ** 2.2 for v in bytes.fromhex(rgb)]
        mat = {
            "name": NAMES[m] if m < len(NAMES) else str(m),
            "doubleSided": True,
            "pbrMetallicRoughness": {
                "baseColorFactor": linear + [1.0],
                "metallicFactor": metal,
                "roughnessFactor": rough,
            },
        }
        if m in (f.ALLOY, f.AZURE):
            coords = (
                uv[:, :2].copy()
                if m == f.AZURE
                else np.column_stack((np.zeros(len(uv)), uv[:, 2] / 1.6))
            )
            tile = block(enamel(m))
            doc["images"] = [{"bufferView": tile, "mimeType": "image/png"}]
            doc["textures"] = [{"source": 0}]
            mat["pbrMetallicRoughness"]["baseColorTexture"] = {"index": 0}
            att["TEXCOORD_0"] = accessor(coords, "VEC2")
        if m in (f.CONC, f.CORE, f.CUT, f.ASH):
            if m in (f.CONC, f.CORE):
                val = 0.8 + 0.17 * np.sin(
                    (uv @ [413, 831, 918]) + np.sin(uv[:, 2] * 88)
                )
            else:
                val = (
                    0.76
                    + 0.12
                    * np.sin(uv[:, 1] * 248 + uv[:, 0] * 103 + np.cos(uv[:, 2] * 8))
                    + 0.1 * np.sin(uv[:, 0] * 461)
                )
            att["COLOR_0"] = accessor(
                np.repeat(val.astype("f")[:, None], 3, axis=1), "VEC3"
            )
        if m in (f.GLASS, f.CHIP):
            doc["extensionsUsed"] = ["KHR_materials_transmission", "KHR_materials_ior"]
            mat["extensions"] = {
                "KHR_materials_transmission": {"transmissionFactor": 0.965},
                "KHR_materials_ior": {"ior": 1.51},
            }
        if m == 39:
            mat["emissiveFactor"] = np.clip(w.bulb[2, :3] * w.bulb[2, 3], 0, 1).tolist()
        i = len(doc["materials"])
        doc["materials"].append(mat)
        primitive = {"attributes": att, "material": i}
        if local is not None:
            primitive["indices"] = accessor(local, "SCALAR", 5125)
        title = key + " | " + mat["name"]
        doc["scenes"][0]["nodes"].append(i)
        doc["nodes"].append({"name": title, "mesh": i})
        doc["meshes"].append({"name": title, "primitives": [primitive]})
        parts.append({"name": mat["name"], "triangles": len(tri)})
    if total == 0:
        raise ValueError("No faces selected")
    info = {
        "study": key,
        "frame": frame,
        "metres_per_unit": scale,
        "source_height_subtracted": anchor,
        "bounds_m_y_up": [np.min(lo, axis=0).tolist(), np.max(hi, axis=0).tolist()],
        "triangles": total,
        "groups": parts,
    }
    doc["extras"] = info.copy()
    doc["buffers"] = [{"byteLength": len(data)}]
    meta = json.dumps(
        doc, ensure_ascii=True, allow_nan=False, separators=(",", ":")
    ).encode()
    meta += b" " * (-len(meta) % 4)
    with open(path, "wb") as handle:
        handle.write(
            struct.pack(
                "<4sIIII", b"glTF", 2, 28 + len(meta) + len(data), len(meta), 0x4E4F534A
            )
        )
        handle.write(meta + struct.pack("<II", len(data), 0x004E4942))
        handle.write(data)
    return info
