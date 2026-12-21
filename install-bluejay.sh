#!/usr/bin/env bash
set -euo pipefail
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
state="$repo/.bluejay"
mode=${1:-build}
case "$mode" in
    build|flash|install) ;;
    *) echo "Usage: $0 [build|flash|install]" >&2; exit 2 ;;
esac
mkdir -p "$state"
if [[ "$mode" != flash ]]; then
    python3 "$repo/tools/bluejay/stage-firmware.py" "${BLUEJAY_FIRMWARE_DIR:-$repo/device/testing}"
    if [[ ! -x "$state/venv/bin/pmbootstrap" ]]; then
        python3 -m venv "$state/venv"
        "$state/venv/bin/pip" install "git+https://gitlab.postmarketos.org/postmarketOS/pmbootstrap.git@c062aa7662b709139815d37ebbb5a0b35e23dc66"
    fi
fi
cfg="$state/pmbootstrap.cfg"
if [[ ! -f "$cfg" ]]; then
    cat > "$cfg" <<EOF
[pmbootstrap]
aports = $repo
work = $state/work
device = google-bluejay
hostname = bluejay
user = nura
ui = plasma-mobile
service_manager = openrc
kernel = postmarketos-gs101
jobs = ${BLUEJAY_JOBS:-4}
build_pkgs_on_install = True
sudo_timer = False
ssh_keys = False

[providers]

[mirrors]
EOF
fi
export PMB_CHANNELS_CFG="$repo/channels.cfg"
pmb=("$state/venv/bin/pmbootstrap" --config "$cfg" --aports "$repo" --work "$state/work" --jobs "${BLUEJAY_JOBS:-4}")
images="$state/images"
if [[ "$mode" != flash ]]; then
    for package in linux-postmarketos-gs101 mesa libcamera kclock kscreen plasma-camera bluejay-btloader bluejay-sensors bluejay-modem firmware-google-bluejay-aoc firmware-google-bluejay-audio firmware-google-bluejay-haptics firmware-google-bluejay-bcmdhd firmware-google-bluejay-bluetooth device-google-bluejay; do
        "${pmb[@]}" build --lax --arch aarch64 "$package"
    done
    "${pmb[@]}" install --split --no-sshd --password bluejay
    mkdir -p "$images"
    "${pmb[@]}" export "$images"
    for image in boot.img vendor_boot.img google-bluejay-root.img; do
        [[ -s "$images/$image" ]] || { echo "Missing image: $image" >&2; exit 1; }
    done
    (cd "$images" && sha256sum boot.img vendor_boot.img google-bluejay-root.img > SHA256SUMS)
    echo "Images: $images"
fi
if [[ "$mode" == flash || "$mode" == install ]]; then
    (cd "$images" && sha256sum -c SHA256SUMS)
    product=$(fastboot getvar product 2>&1)
    if ! grep -Eq '(^|[[:space:]])product:[[:space:]]*bluejay([[:space:]]|$)' <<< "$product"; then
        echo "Expected a Pixel 6a (bluejay) in fastboot mode." >&2
        exit 1
    fi
    fastboot flash boot "$images/boot.img"
    fastboot flash vendor_boot "$images/vendor_boot.img"
    fastboot flash userdata "$images/google-bluejay-root.img"
    "${pmb[@]}" flasher flash_vbmeta
    fastboot reboot
fi
