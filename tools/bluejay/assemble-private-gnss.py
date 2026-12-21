#!/usr/bin/env python3
"""Assemble a private GNSS root from an existing Bluejay modem Android root."""
import argparse
import os
import re
from pathlib import Path
import shutil

p = argparse.ArgumentParser()
p.add_argument("modem_directory", type=Path, help="directory with android and props.default")
p.add_argument("gnss_overlay", type=Path)
p.add_argument("helpers", type=Path)
p.add_argument("destination", type=Path, help="new private directory")
a = p.parse_args()
src = a.modem_directory.resolve(strict=True)
overlay = a.gnss_overlay.resolve(strict=True)
helpers = a.helpers.resolve(strict=True)
dest = a.destination.resolve()
if dest.exists():
    raise SystemExit("Destination already exists")
for f in ("vendor/bin/vndservicemanager", "vendor/lib64/hw/gps.default.so",
          "vendor/bin/hw/lhd", "vendor/bin/hw/gpsd", "vendor/etc/gnss/gps.xml"):
    if not (overlay / f).is_file():
        raise SystemExit("Missing GNSS file: " + f)
for f in ("gnss-bridge", "fake-sensorservice", "preload-exec", "libgnss-shim.so", "libselinux-path.so", "bluejay-binderfs-create", "libbluejay-service-policy.so", "libbluejay-property-bridge.so", "libcom.android.tethering.connectivity_native.so"):
    if not (helpers / f).is_file():
        raise SystemExit("Missing helper: " + f)
if not (src / "android/system/bin/servicemanager").is_file() or not (src / "android/vendor/lib64/libprop.so").is_file() or not (src / "props.default").is_file():
    raise SystemExit("Modem Android root or properties missing")
os.umask(0o077)
dest.mkdir(parents=True, mode=0o700)
shutil.copytree(src / "android", dest / "android", symlinks=True)
shutil.copy2(src / "props.default", dest / "props.default")
for item in overlay.rglob("*"):
    if item.is_file():
        target = dest / "android" / item.relative_to(overlay)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(item, target)
# The vendor GPS configuration must use the mainline SPI sysfs path.
gps = dest / "android/vendor/etc/gnss/gps.xml"
xml = gps.read_text()
for key, value in (("GpioNStdbyPath", "/sys/bus/spi/devices/spi0.0/nstandby"),
                   ("IgnoreInjectedSystemTime", "false"),
                   ("SensorsMask", "0x0"), ("PpsEnable", "false"),
                   ("SuplEnable", "false"), ("RtoEnable", "false"),
                   ("RtiEnable", "false"), ("HttpSyncLto", "false"),
                   ("Log", "LOGCAT"), ("LogEnabled", "true")):
    xml, count = re.subn(rf'\b{key}\s*=\s*"[^"]*"', f'{key}="{value}"', xml)
    if count != 1:
        raise SystemExit(f"Unexpected {key} count: {count}")
if '<job id="bluejay">' not in xml:
    if xml.count("</glgps>") != 1:
        raise SystemExit("Missing GNSS XML closing tag")
    xml = xml.replace("</glgps>", '  <job id="bluejay"><task><req_pos validfix="4294967295" duration_sec="4294967295"/></task></job>\n</glgps>')
gps.write_text(xml)
lhd = dest / "android/vendor/etc/gnss/lhd.conf"
lhd_text = lhd.read_text()
for key, value in (("GpioNStdbyPath", "/sys/bus/spi/devices/spi0.0/nstandby"),
                   ("PpsEnable", "false")):
    lhd_text, count = re.subn(rf'(?m)^{key}=.*$', f'{key}={value}', lhd_text)
    if count != 1:
        raise SystemExit(f"Unexpected lhd {key} count: {count}")
lhd.write_text(lhd_text)
for f in ("gnss-bridge", "fake-sensorservice", "preload-exec", "libgnss-shim.so", "libselinux-path.so", "bluejay-binderfs-create", "libbluejay-service-policy.so", "libbluejay-property-bridge.so", "libcom.android.tethering.connectivity_native.so"):
    subdir = ("system/lib64" if f == "libcom.android.tethering.connectivity_native.so"
              else "vendor/lib64" if f.endswith(".so") else "vendor/bin")
    target = dest / "android" / subdir / f
    shutil.copy2(helpers / f, target)
    target.chmod(0o600 if f.endswith(".so") else 0o700)
print("Private GNSS root assembled; runtime has not been started")
