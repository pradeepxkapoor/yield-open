"""Validate a freshly extracted Material Studies kit with the Python standard library."""

from pathlib import Path
import hashlib, json, zipfile, struct, math, ast

root = Path(__file__).resolve().parent


def check(v, msg):
    if not v:
        raise ValueError(msg)


for rec in (root / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
    digest, name = rec.split("  ", 1)
    fp = root / name
    check(fp.resolve().is_relative_to(root) and fp.is_file(), name)
    check(
        hashlib.sha256(fp.read_bytes()).hexdigest() == digest,
        "Checksum failed for " + name,
    )
models = sorted((root / "models").glob("*.glb"))
check(len(models) == 12, "Expected six pairs")
for fp in models:
    meta = json.loads(fp.with_suffix(".json").read_text(encoding="utf-8"))
    with fp.open("rb") as handle:
        magic, v, n, size, typ = struct.unpack("<4sIIII", handle.read(20))
        check(
            magic == b"glTF"
            and v == 2
            and typ == 0x4E4F534A
            and n == fp.stat().st_size,
            fp,
        )
        doc = json.loads(handle.read(size))
        length, typ = struct.unpack("<II", handle.read(8))
        check(
            length == n - size - 28
            and typ == 0x004E4942
            and length == doc["buffers"][0]["byteLength"],
            fp,
        )
        check(
            not any("uri" in item for item in doc.get("images", []) + doc["buffers"]),
            fp,
        )
        check(
            all(
                0 <= x.get("byteOffset", 0) <= length - x["byteLength"]
                for x in doc["bufferViews"]
            ),
            fp,
        )
        check(doc["extras"]["triangles"] == meta["triangles"] > 1000, fp)
        check(len(doc["meshes"]) == len(meta["groups"]), fp)
        triangles = 0
        for mesh in doc["meshes"]:
            for prim in mesh["primitives"]:
                att = prim["attributes"]
                count = doc["accessors"][att["POSITION"]]["count"]
                check(
                    all(doc["accessors"][j]["count"] == count for j in att.values()), fp
                )
                triangles += (
                    doc["accessors"][prim["indices"]]["count"]
                    if "indices" in prim
                    else count
                ) // 3
        check(triangles == meta["triangles"], fp)
for fp in (root / "studio/cache").glob("*.npy"):
    with fp.open("rb") as f:
        check(f.read(6) == b"\x93NUMPY", fp)
with zipfile.ZipFile(root / "studio/cache/plate.npz") as z:
    check(z.testzip() == None, "Damaged plate data")
for fp in root.rglob("*.py"):
    ast.parse(fp.read_text(encoding="utf-8"))
print(
    "Verified source checksums, code, motion tables and twelve self-contained GLB objects."
)
