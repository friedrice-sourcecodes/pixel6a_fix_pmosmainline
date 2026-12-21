#!/usr/bin/env python3
"""Extract only GNSS runtime files from a local vendor image into private storage."""
import argparse
import os
from pathlib import Path
import re
import subprocess

parser = argparse.ArgumentParser()
parser.add_argument("image", type=Path)
parser.add_argument("destination", type=Path)
args = parser.parse_args()
args.image = args.image.resolve(strict=True)
os.umask(0o077)
dest = args.destination.resolve()
if dest.exists():
    raise SystemExit("Destination already exists; choose a new private directory")
dest.mkdir(parents=True, mode=0o700)
files = {
    "/bin/vndservicemanager": "vendor/bin/vndservicemanager",
    "/lib64/hw/gps.default.so": "vendor/lib64/hw/gps.default.so",
    "/bin/hw/lhd": "vendor/bin/hw/lhd",
    "/bin/hw/gpsd": "vendor/bin/hw/gpsd",
    "/bin/hw/scd": "vendor/bin/hw/scd",
    "/etc/gnss/lhd.conf": "vendor/etc/gnss/lhd.conf",
    "/etc/gnss/gps.xml": "vendor/etc/gnss/gps.xml",
    "/etc/gnss/scd.conf": "vendor/etc/gnss/scd.conf",
    "/etc/gnss/gps.cer": "vendor/etc/gnss/gps.cer",
    "/firmware/SensorHub.patch": "vendor/firmware/SensorHub.patch",
}
for source, relative in files.items():
    target = dest / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = target.with_name(target.name + ".partial")
    temp.unlink(missing_ok=True)
    subprocess.run(
        ["debugfs", "-R", f"dump {source} {temp}", str(args.image)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )
    if not temp.is_file() or not temp.stat().st_size:
        raise SystemExit(f"Extraction failed: {source}")
    temp.chmod(0o700 if "/bin/" in relative else 0o600)
    temp.replace(target)
config = dest / "vendor/etc/gnss/lhd.conf"
text = config.read_text()
lines = text.splitlines()
if not any(line.startswith("GpioNStdbyPath=") for line in lines):
    raise SystemExit("Missing GpioNStdbyPath")
lines = [
    "GpioNStdbyPath=/sys/bus/spi/devices/spi0.0/nstandby"
    if line.startswith("GpioNStdbyPath=") else line
    for line in lines
]
config.write_text("\n".join(lines) + "\n")
gps = dest / "vendor/etc/gnss/gps.xml"
xml = gps.read_text()
for key, value in (("GpioNStdbyPath", "/sys/bus/spi/devices/spi0.0/nstandby"),
                   ("IgnoreInjectedSystemTime", "false"), ("SensorsMask", "0x0")):
    xml, count = re.subn(rf'\b{key}\s*=\s*"[^"]*"', f'{key}="{value}"', xml)
    if count != 1:
        raise SystemExit(f"Unexpected {key} count: {count}")
# The GNSS engine sends NMEA to logcat. The private log receiver
# forwards valid sentences to GeoClue without storing raw locations.
for old, new in [('LogEnabled="false"', 'LogEnabled="true"'),
                 ('Log="JAVA"', 'Log="LOGCAT"')]:
    if old not in xml:
        raise SystemExit(f"Missing GPS logging setting: {old}")
    xml = xml.replace(old, new, 1)
# Start without assistance traffic. Enable it only after the user opts in.
for key in ("SuplEnable", "RtoEnable", "RtiEnable", "HttpSyncLto"):
    xml, count = re.subn(rf'\b{key}\s*=\s*"[^"]*"', f'{key}="false"', xml)
    if count != 1:
        raise SystemExit(f"Unexpected {key} count: {count}")
xml, count = re.subn(r'\bPpsEnable\s*=\s*"[^"]*"', 'PpsEnable="false"', xml)
if count != 1:
    raise SystemExit(f"Unexpected PpsEnable count: {count}")
text = config.read_text().replace("PpsEnable=true", "PpsEnable=false")
config.write_text(text)
if '<job id="bluejay">' not in xml:
    if xml.count("</glgps>") != 1:
        raise SystemExit("Missing GNSS XML closing tag")
    xml = xml.replace("</glgps>", '  <job id="bluejay"><task><req_pos validfix="4294967295" duration_sec="4294967295"/></task></job>\n</glgps>')
gps.write_text(xml)
print(f"Extracted {len(files)} private GNSS files")
