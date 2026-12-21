"""Rebuild the zero-server parts inspector from the original models. No network access."""

from pathlib import Path
from io import BytesIO
import base64, json, struct, zlib, re, hashlib
import numpy as np
from PIL import Image

here = Path(__file__).resolve().parent
root = here.parent
out = here / "packed"
out.mkdir(exist_ok=True)
sets = [
    ("First Strike", "first-strike", "Opening"),
    ("Drive Belt", "drive-belt", "Drive belt"),
    ("Pressure Gauge", "pressure-gauge", "Gauge"),
    ("Oil Line", "oil-line", "Oil line"),
    ("Cascade", "cascade", "Collapse"),
    ("Material Studies", "material", "Objects"),
]
display = {
    "flywheel": "Flywheel",
    "pendulum": "Pendulum",
    "guard": "Glass guard",
    "suspension": "Safety sling",
    "bolt": "Stud",
    "spoke": "Isolated spoke",
    "pulley": "Pulley",
    "clamp": "Single clip",
    "splice": "Clip assembly",
    "journal": "Journal bearing",
    "belt": "Rubber belt",
    "rupture": "Torn belt",
    "scale": "Ivory dial",
    "nut": "Compression nut",
    "olive": "Copper olive",
    "threads": "Threaded union",
    "sector": "Sector gear",
    "pointer": "Needle",
    "housing": "Gauge bezel",
    "valve": "Gate valve",
    "feed": "Feed pipe",
    "wheel": "Pump wheel",
    "hub": "Center hub",
    "bearing": "Trunnion",
    "sling-a": "Sling A",
    "sling-b": "Sling B",
    "gallery": "Window gallery",
    "stairs": "Broken stairs",
    "landing": "Stair landing",
}
aliases = {
    "glass": "Glass plate",
    "filament": "Bulb",
    "porcelain": "Porcelain",
    "concrete": "Beam",
    "steel": "Can",
    "wood": "Ash",
}


def glb(fp):
    blob = fp.read_bytes()
    magic, ver, size, n, kind = struct.unpack_from("<4s4I", blob)
    assert magic == b"glTF" and ver == 2 and size == len(blob)
    doc = json.loads(blob[20 : 20 + n])
    assert all(
        "mesh" in o
        and not any(
            x in o for x in ("translation", "rotation", "scale", "matrix", "children")
        )
        for o in doc["nodes"]
    )
    start = 28 + n

    def array(i):
        a = doc["accessors"][i]
        v = doc["bufferViews"][a["bufferView"]]
        assert "byteStride" not in v and "sparse" not in a
        typ = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]]
        count = {"VEC2": 2, "VEC3": 3, "VEC4": 4, "SCALAR": 1}[a["type"]]
        return np.frombuffer(
            blob,
            typ,
            a["count"] * count,
            start + v.get("byteOffset", 0) + a.get("byteOffset", 0),
        ).reshape(-1, count)

    for ob in doc["nodes"]:
        for group in doc["meshes"][ob["mesh"]]["primitives"]:
            attr = group["attributes"]
            xyz = array(attr["POSITION"])
            nor = array(attr["NORMAL"])
            faces = array(group["indices"]).flatten() if "indices" in group else None
            mat = doc["materials"][group["material"]]
            prop = mat["pbrMetallicRoughness"]
            factor = np.array(prop.get("baseColorFactor", [1, 1, 1, 1])[:3], dtype="f")
            rgb = np.broadcast_to(factor, xyz.shape).copy()
            if "COLOR_0" in attr:
                rgb *= array(attr["COLOR_0"])[:, :3]
            if "baseColorTexture" in prop:
                tex = doc["textures"][prop["baseColorTexture"]["index"]]
                v = doc["bufferViews"][doc["images"][tex["source"]]["bufferView"]]
                a = start + v.get("byteOffset", 0)
                pix = np.asarray(
                    Image.open(BytesIO(blob[a : a + v["byteLength"]])).convert("RGB")
                )
                u, v = (
                    ((array(attr["TEXCOORD_0"]) % 1) * [pix.shape[1], pix.shape[0]])
                    .astype("i")
                    .T
                )
                rgb *= np.power(pix[v % pix.shape[0], u % pix.shape[1]] / 255.0, 2.2)
            rgb += np.array(mat.get("emissiveFactor", [0, 0, 0]))
            glass = (
                "transmission" in str(mat).lower()
                or "glass" in mat.get("name", "").lower()
            )
            yield (
                xyz,
                nor,
                faces,
                rgb,
                [
                    prop.get("metallicFactor", 1),
                    prop.get("roughnessFactor", 1),
                    int(glass),
                ],
            )


def pack(fp, name):
    raw = list(glb(fp))
    low = np.min([a.min(0) for a, *_ in raw], 0)
    high = np.max([a.max(0) for a, *_ in raw], 0)
    cen = (low + high) / 2
    half = np.maximum((high - low) / 2, 1e-8)
    chunks = bytearray()
    groups = []
    count = 0
    for xyz, nor, faces, color, mat in raw:
        v = np.zeros((len(xyz), 12), dtype=np.uint8)
        v[:, :6] = (
            np.rint(np.clip((xyz - cen) / half, -1, 1) * 32767)
            .astype("<i2")
            .view("u1")
            .reshape(-1, 6)
        )
        v[:, 6:9] = np.rint(nor.clip(-1, 1) * 127).astype("i1").view("u1")
        v[:, 9:] = np.rint(color.clip(0, 1) ** (1.0 / 2.2) * 255).astype("u1")
        info = [len(chunks), len(xyz), 0, 0, mat]
        chunks.extend(v.tobytes())
        if faces is not None:
            assert faces.max() < len(xyz)
            info[2] = len(faces)
            info[3] = 2 if len(xyz) < 65536 else 4
            chunks.extend(faces.astype("<u" + str(info[3])).tobytes())
            chunks.extend(b"\0" * (-len(chunks) % 4))
        groups.append(info)
        count += (len(xyz) if faces is None else len(faces)) // 3
    head = dict(
        center=cen.tolist(), half=half.tolist(), groups=groups, byteLength=len(chunks)
    )
    payload = base64.b64encode(zlib.compress(chunks, 3)).decode("ascii")
    script = (
        "YIELD.receive("
        + json.dumps(name)
        + ","
        + json.dumps(head, separators=(",", ":"))
        + ',"'
        + payload
        + '");\n'
    )
    packet = out / (name + ".js")
    packet.write_text(script, encoding="ascii", newline="\n")
    return dict(
        size=(high - low).tolist(),
        triangles=count,
        materials=len(raw),
        bytes=fp.stat().st_size,
        packet=packet.name,
    )


rows = []
for j, (folder, tag, title) in enumerate(sets):
    d = root / folder
    if j < 5:
        cat = json.loads((d / "props" / "catalog.json").read_text(encoding="utf-8"))
        for k, v in cat.items():
            id = tag + "-" + k
            fp = d / "props" / v["file"]
            short = display.get(k, k.title().replace("-", " "))
            if k.startswith("rim-"):
                short = "Rim " + k[-2:]
            if k.startswith("rib-"):
                short = "Spoke " + k[-2:]
            item = pack(fp, id)
            assert item["triangles"] == v["triangles"], (
                fp,
                item["triangles"],
                v["triangles"],
            )
            rows.append(
                dict(
                    id=id,
                    category=j,
                    name=short,
                    detail=v["source_object"].split("•")[0].strip(),
                    origin=v["origin"],
                    file=fp.relative_to(root).as_posix(),
                    **item,
                )
            )
    else:
        for fp in sorted((d / "models").glob("*.glb")):
            key, frame = fp.stem.split("-")
            nm = aliases[key] + (
                " • intact"
                if frame == "001"
                else (
                    " • fractured" if key in ("filament", "porcelain") else " • broken"
                )
                if key != "steel"
                else " • crushed"
            )
            item = pack(fp, fp.stem)
            rows.append(
                dict(
                    id=fp.stem,
                    category=j,
                    name=nm,
                    detail="Source frame " + str(int(frame)),
                    origin="Study datum",
                    file=fp.relative_to(root).as_posix(),
                    **item,
                )
            )
assert len(rows) == 77
# The cinematic shot has further deformation, lighting, particles, architecture and sound.
m = json.loads((root / "Cascade/props/motion.json").read_text(encoding="utf-8"))
ix = [
    i
    for i, k in enumerate(m["nodes"])
    if k["asset"].startswith(("rim-", "rib-", "hub.", "bearing."))
]
wheel = dict(
    ids=["cascade-" + m["nodes"][i]["asset"][:-4] for i in ix],
    frames=[[frame[j] for j in ix] for frame in m["frames"]],
    fps=m["fps"],
)
assert len(wheel["ids"]) == 26 and len(wheel["frames"]) == 312
cut = json.loads((root / "Montage/cut.json").read_text(encoding="utf-8"))["clips"]
catalog = dict(rows=rows, sets=sets, wheel=wheel, cut=cut)
(here / "catalog.js").write_text(
    "const library="
    + json.dumps(catalog, separators=(",", ":"), ensure_ascii=True)
    + ";\n",
    encoding="utf-8",
    newline="\n",
)
print(
    "Built",
    len(rows),
    "interactive models and",
    len(wheel["frames"]),
    "assembly poses.",
)
