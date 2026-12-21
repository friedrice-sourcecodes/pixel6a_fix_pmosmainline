#!/bin/sh
# Build the upstream oriole-modem libprop shim for an extracted Android root.
# Usage: build-private-libprop.sh ANDROID_ROOT ORIOLE_MODEM_TOOLS_DIR
set -eu
[ "$#" -eq 2 ] || { echo "usage: $0 ANDROID_ROOT ORIOLE_MODEM_TOOLS_DIR" >&2; exit 2; }
root=$(realpath "$1")
tools=$(realpath "$2")
[ -f "$tools/libprop.c" ] && [ -f "$tools/toybox-applets.txt" ]
[ -d "$root/vendor/lib64" ] && [ -d "$root/vendor/bin" ]
[ ! -e "$root/vendor/lib64/libprop.so" ] || { echo "libprop.so already exists" >&2; exit 1; }
umask 077
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
: > "$tmp/empty.c"
clang --target=aarch64-linux-android37 -nostdlib -shared -fPIC -fuse-ld=lld \
    -Wl,-z,max-page-size=16384 -Wl,-soname,libc.so -o "$tmp/libc.so" "$tmp/empty.c"
clang --target=aarch64-linux-android37 -nostdlib -shared -fPIC -fuse-ld=lld \
    -Wl,-z,max-page-size=16384 -O2 -Wall -Wno-incompatible-library-redeclaration \
    -ffreestanding -fno-stack-protector -Wl,-soname,libprop.so \
    -Wl,--no-as-needed -L"$tmp" -lc -Wl,--unresolved-symbols=ignore-all \
    -o "$tmp/libprop.so" "$tools/libprop.c"
python3 - "$root" "$tools/toybox-applets.txt" <<'PY'
from pathlib import Path
import sys
root = Path(sys.argv[1])
names = Path(sys.argv[2]).read_text().splitlines()
if any(not n or '/' in n or n in ('.', '..') for n in names):
    raise SystemExit("Invalid applet name")
if not (root / 'vendor/bin/toybox_vendor').is_file():
    raise SystemExit("Missing vendor toybox")
for name in names:
    path = root / 'vendor/bin' / name
    if not path.exists() and not path.is_symlink():
        path.symlink_to('toybox_vendor')
path = root / 'system/bin/tar'
path.unlink(missing_ok=True)
path.symlink_to('/vendor/bin/tar')
PY
install -m 644 "$tmp/libprop.so" "$root/vendor/lib64/libprop.so"
