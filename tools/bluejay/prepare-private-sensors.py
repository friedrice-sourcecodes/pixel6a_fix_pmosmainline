#!/usr/bin/env python3
"""Extract Bluejay vendor sensor registry into private storage from a local vendor image."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

parser = argparse.ArgumentParser()
parser.add_argument("vendor_image", type=Path)
parser.add_argument("destination", type=Path)
args = parser.parse_args()
image = args.vendor_image.resolve(strict=True)
dest = args.destination.resolve()
os.umask(0o077)
dest.mkdir(parents=True, exist_ok=True, mode=0o700)
if (dest / "registry").exists():
    raise SystemExit("Destination registry already exists")
with tempfile.TemporaryDirectory(dir=dest) as temp:
    subprocess.run(["debugfs", "-R", f"rdump /etc/sensors/registry {temp}", str(image)],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    registry = Path(temp) / "registry"
    if not (registry / "bluejay_evt.reg").is_file():
        raise SystemExit("Bluejay registry was not found")
    shutil.move(str(registry), dest / "registry")
print("Private Bluejay registry extracted")
