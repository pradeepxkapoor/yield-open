"""Restore this release's large files without replacing any part of a user's work."""
import argparse
import hashlib
import os
from pathlib import Path, PurePosixPath
import shutil
import tempfile
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent
VERSION = "1.0.0"
URL = (
    "https://github.com/pradeepxkapoor/yield-open/releases/download/"
    f"v{VERSION}/Yield-Open-v{VERSION}.zip"
)
MIB = 1024 * 1024


def checksum(fp):
    with fp.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def inventory(root):
    """Names come from the checkout. Archive paths never choose where files go."""
    result = {}
    for row in (root / "ASSETS.sha256").read_text(encoding="utf-8").splitlines():
        digest, rel = row.split("  ", 1)
        path = PurePosixPath(rel)
        if (
            not rel or path.is_absolute() or ".." in path.parts or "\\" in rel
            or ":" in rel or path.as_posix() != rel or rel in result
            or any(p.startswith(".") for p in path.parts)
            or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest)
        ):
            raise ValueError(f"Invalid manifest entry for {rel}")
        result[rel] = digest
    if not result:
        raise ValueError("Asset manifest is empty")
    return result


def destination(root, rel):
    dst = root / rel
    if dst.is_symlink() or dst.resolve() != dst or not dst.is_relative_to(root):
        raise ValueError(f"Unsafe destination for {rel}")
    return dst


def pending(root, files):
    missing, changed = {}, []
    for rel, digest in files.items():
        dst = destination(root, rel)
        if not dst.exists():
            missing[rel] = digest
        elif not dst.is_file() or checksum(dst) != digest:
            changed.append(rel)
    if changed:
        raise FileExistsError(
            "Existing files differ. Keep your changes or use a clean checkout. "
            "First difference: " + changed[0]
        )
    return missing


def restore(root, archive, todo):
    """Verify and install one file at a time. Interruptions are safe to resume."""
    with zipfile.ZipFile(archive) as bundle:
        items = [
            (bundle.getinfo("Yield Open/" + name), name, digest)
            for name, digest in todo.items()
        ]
        if sum(item.file_size for item, _, _ in items) > 3 * 1024**3:
            raise ValueError("Unexpected archive size")
        for index, (info, name, digest) in enumerate(items, start=1):
            dst = destination(root, name)
            dst.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=dst.parent) as tmp:
                staged = Path(tmp) / "file"
                with bundle.open(info) as src, staged.open("xb") as out:
                    shutil.copyfileobj(src, out, MIB)
                if checksum(staged) != digest:
                    raise ValueError(f"Checksum mismatch for {name}")
                try:
                    # A hard link fails if the destination appeared during extraction.
                    os.link(staged, dst)
                except FileExistsError:
                    raise
                except OSError:
                    with dst.open("xb") as out, staged.open("rb") as src:
                        shutil.copyfileobj(src, out, MIB)
            if index % 25 == 0 or index == len(items):
                print(f"Restored {index} of {len(items)} files.", flush=True)


def download(path):
    request = urllib.request.Request(URL, headers={"User-Agent": "Yield-Open/" + VERSION})
    print(f"Downloading the complete studio from {URL}", flush=True)
    with urllib.request.urlopen(request, timeout=120) as response, path.open("xb") as out:
        if not response.geturl().startswith("https://"):
            raise ValueError("Expected a secure download")
        count = 0
        while chunk := response.read(MIB):
            count += len(chunk)
            if count > 2 * 1024**3:
                raise ValueError("Unexpected download size")
            out.write(chunk)
            if count % (100 * MIB) == 0:
                print(f"Received {count // MIB} MiB.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("archive", type=Path, nargs="?", help="Local studio ZIP")
    group.add_argument("--download", action="store_true", help="Fetch from GitHub Releases")
    args = parser.parse_args()
    todo = pending(ROOT, inventory(ROOT))
    if not todo:
        print("All release assets are already installed.")
        return
    if args.download:
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            local = Path(tmp) / "studio.zip"
            download(local)
            restore(ROOT, local, todo)
    else:
        restore(ROOT, args.archive, todo)
    print("Ready. Check the result with python -B verify.py --full and open index.html.")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, ValueError, OSError, zipfile.BadZipFile) as exc:
        raise SystemExit(f"Install stopped. {exc}") from None
