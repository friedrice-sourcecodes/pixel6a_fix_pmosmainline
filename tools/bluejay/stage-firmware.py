#!/usr/bin/env python3
"""Stage only the exact firmware required by Bluejay APKBUILDs."""
import argparse
import hashlib
from pathlib import Path
import re
import shutil

parser = argparse.ArgumentParser()
parser.add_argument("source", type=Path, help="directory containing extracted factory firmware")
args = parser.parse_args()
root = Path(__file__).resolve().parents[2]
source = args.source.resolve()
if not source.is_dir():
    raise SystemExit(f"Firmware directory not found: {source}")

def digest(path):
    h = hashlib.sha512()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

needed = []
for recipe in sorted((root / "device/testing").glob("firmware-google-bluejay-*/APKBUILD")):
    text = recipe.read_text()
    section = re.search(r'sha512sums="(.*?)"', text, re.S)
    if not section:
        raise SystemExit(f"Missing checksums: {recipe}")
    for checksum, name in re.findall(r'(?m)^([0-9a-f]{128})\s+([^\s]+)', section.group(1)):
        if not (name.endswith((".bin", ".wmfw", ".cal", ".blob")) or name == "BCM.hcd"):
            continue
        needed.append((recipe.parent / name, checksum))

index = {}
for path in source.rglob("*"):
    if path.is_file() and not path.is_symlink():
        index.setdefault(path.name, []).append(path)
missing = []
for target, checksum in needed:
    if target.is_file() and digest(target) == checksum:
        continue
    candidate = next((p for p in index.get(target.name, []) if digest(p) == checksum), None)
    if candidate is None:
        missing.append(target.name)
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(candidate, target)
if missing:
    raise SystemExit("Missing or mismatched firmware: " + ", ".join(sorted(set(missing))))
print(f"Verified {len(needed)} Bluejay firmware files")
