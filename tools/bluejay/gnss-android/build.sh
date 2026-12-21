#!/bin/sh
# Build bionic helpers for the private Android GNSS runtime.
set -eu
[ "$#" -eq 2 ] || { echo "usage: $0 NDK_DIRECTORY NEW_OUTPUT_DIRECTORY" >&2; exit 2; }
ndk=$(realpath "$1")
src=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
out=$2
[ ! -e "$out" ] || { echo "Output already exists" >&2; exit 1; }
cc="$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android30-clang"
[ -x "$cc" ]
umask 077
mkdir -p "$out"
"$cc" -O2 -Wall -o "$out/gnss-bridge" "$src/gnss-bridge.c"
"$cc" -O2 -Wall -o "$out/fake-sensorservice" "$src/fake-sensorservice.c"
"$cc" -O2 -Wall -o "$out/preload-exec" "$src/preload-exec.c"
"$cc" -O2 -Wall -shared -fPIC -o "$out/libgnss-shim.so" "$src/gnss-shim.c"
"$cc" -O2 -Wall -shared -fPIC -o "$out/libselinux-path.so" "$src/selinux-path.c" -ldl
"$cc" -O2 -Wall -o "$out/bluejay-binderfs-create" "$src/binderfs-create.c"
"$cc" -O2 -Wall -shared -fPIC -o "$out/libbluejay-service-policy.so" "$src/service-policy.c" -ldl
"$cc" -O2 -Wall -shared -fPIC -o "$out/libbluejay-property-bridge.so" "$src/property-bridge.c"
"$cc" -O2 -Wall -shared -fPIC -Wl,-soname,libcom.android.tethering.connectivity_native.so \
    -Wl,--version-script="$src/connectivity-native-stub.map" \
    -o "$out/libcom.android.tethering.connectivity_native.so" "$src/connectivity-native-stub.c"
