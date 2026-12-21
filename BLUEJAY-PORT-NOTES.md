# Bluejay port notes

Base: bluejay-experimental-full at 4ac197b3bf72e889cac2c9497e6183f672320d13.
Kernel: Rocho-EL-Locho/linux-gs101 v7.3.9-r329
(6128a6d38e88848ea4b3d9ce2ece221c9b46de50).
No device has been flashed.

## Applied

- Kernel package uses the reference GS101 GPU, DVFS, power-domain and
  suspend code with matching bcmdhd and cpif v1.1 sources.
- Bluejay DTS includes the shared GS101 CPIF description. Google's
  gs101-cp-s5200-sit.dtsi calls the modem s5123 and uses SEC_S5100.
  The reserved memory addresses and GPIOs match the reference.
  CPIF remains blacklisted for automatic loading. Modem startup, data,
  voice and IMS still need hardware and userspace validation.
- Bluejay AoC board identity and CS35L41 routing use the Raviole reference.
  The OpenRC service loads AoC firmware, locates the sound card and sets
  the microphone route. PulseAudio profiles expose microphone input by
  default. Speaker output is exposed after the optional Bluejay factory
  calibration passes the two-amplifier checks. The calibration format and
  actual protection firmware behavior must be checked on the device.
  No Oriole calibration or proprietary Waves coefficients are reused.
- The LM3644 torch node uses the Bluejay Google address and enable GPIO,
  with a conservative 50 mA initial limit. Hardware testing remains.
- Battery design capacity comes from Google's Bluejay DTS (4306 mAh).
  No unverified charge-current or voltage tables are installed.
- Kernel GNSS BCM47765 and PPS drivers and shared DTS are present.
  A Bluejay-compatible proprietary Android GNSS userspace and firmware
  still need provisioning for actual fixes.
- Kernel thermal drivers and governors are enabled. The existing
  bluejay-thermal-control OpenRC service remains enabled. Validate its
  behavior and thermal limits on the device.
- The reference GS101 SYS_SLEEP implementation is present and opt-in
  through exynos_pmu.gs101_deep. Its default rejects deep sleep. No
  automatic deep-sleep activation is installed. Check suspend/resume,
  wake sources, battery charge_counter and current on Bluejay before
  enabling it. Oriole's reported ~12 mA is a reference measurement.
- Bluejay CS40L26A replaces the inherited CS40L25A node. The Google
  driver is adapted to Linux 7.3 and built as external modules.
  Automatic I2C module loading is blacklisted until Bluejay firmware
  is provisioned. cs40l26.wmfw, cs40l26.bin and relevant tuning
  files are still needed. Codec audio routing is not connected.
- USB DWC3 already uses otg and the Type-C connector supports dual
  data and power roles. bluejay-usb-host port0 requests a data-role
  swap while the phone is a sink. It requires a suitable PD partner
  or powered dock and root access. The Google Bluejay DTS disables
  MAX20339, so the Oriole external boost regulator is disabled here.
  Phone-sourced 5 V OTG still requires verified Bluejay power
  sequencing. Test charging and host data with a powered dock.
- Camera: Bluejay has IMX363, IMX386 and IMX355. The reference
  kernel includes CSIS, IMX355 and IMX386 modules. Bluejay sensor
  power and a candidate front endpoint are in patch 0009. Hardware
  verification and rear sensor support remain outstanding. See
  docs/bluejay-camera-gnss.md.
- GNSS: BCM47765 and BBD nodes are present on the connected phone.
  A GeoClue NMEA bridge is staged as an optional package; vendor
  runtime startup and a real position fix remain unverified.
- Fingerprint is deferred until the other hardware work is complete.

## Verification

- Kernel and external source archive SHA-512 values match the package.
- Bluejay DTS patches apply and dtc compiles the resulting DTB.
- Kernel olddefconfig and modules_prepare pass with a local Clang 19
  toolchain. AoC, AoC ALSA and CS35L41 objects compile for ARM64.
- Shell syntax, package checksums, package staging and audio fixture
  tests pass. The audio fixtures mock all hardware commands.
- Full kernel Image, modules and DTBs built successfully with Clang 19.
  The updated kernel also built with patches 0004 and 0005 applied.
- bcmdhd, CPIF and CS40L26 external modules rebuilt successfully against
  the full Module.symvers without modpost warnings.
- make all Image.lz4 produced vmlinuz.efi and Image.lz4. Kernel,
  DTBs and external modules staged successfully under kernel-package-stage.
- Kernel modpost reports missing MODULE_DESCRIPTION on some AoC modules.
  Runtime and hardware validation remain outstanding.

## Sources

- https://android.googlesource.com/kernel/devices/google/bluejay/+/refs/heads/android-gs-akita-android16/dts/
- https://android.googlesource.com/kernel/devices/google/gs101/+/refs/heads/android-gs-akita-android16/dts/
- https://github.com/Rocho-EL-Locho/oriole-audio/tree/v1.0.0

- https://android.googlesource.com/kernel/devices/google/bluejay/+/refs/heads/android-gs-akita-android16/dts/gs101-bluejay-typec.dtsi

## LTE and rotation

- The physical SIM on the tested Bluejay was on modem slot 1. Slot 2 reported no SIM.
- The Bluejay modem service replaces the stock ModemManager D-Bus activation when its private runtime is provisioned. Its OpenRC services and the sensor service are included in the device dependencies.
- The mobile profile helper uses the registered home PLMN and the system mobile-broadband-provider-info database. It creates a profile only when there is a single distinct Internet APN and no existing GSM profile. MVNOs and ambiguous APNs may need a manually supplied profile.
- LTE data was verified through rmnet0 and IMS reported registered. Voice calls have not been tested.
- The AoC sensor service uses the Bluejay vendor registry and device-specific calibration from persist. Extract the private registry from your own vendor image with `tools/bluejay/prepare-private-sensors.py` in the source tree, then provision it at `/var/lib/bluejay-sensors/registry` with root-only access. The registry and calibration are not distributed in the source tree.
- The current boot framebuffer reports Unknown-1, so KWin cannot expose its native rotation policy. The user-session Bluejay rotation service applies sensor orientation to that single output. The application menu entry “Bluejay 자동회전 전환” toggles it. Native KWin rotation remains responsible for real internal DRM outputs.
- Use polkit-elogind on OpenRC so local graphical sessions can claim sensors. The noelogind build denies the active-session policy.

After provisioning the private modem runtime and sensor registry on a new installation, run the respective package post-install hooks or enable the OpenRC services and apply the documented ModemManager override. Private modem runtime provisioning is still required.


## Private runtime preparation and source audit

The source trees include the modem, audio, Wi-Fi, display, rotation,
brightness and call-audio changes. The connected phone can still have
older installed versions of the audio and call-audio scripts. The
GNSS bridge is optional and is not installed on the phone.

tools/bluejay/prepare-private-modem.py extracts from local system-b.img
and vendor-b.img into a new android directory alongside the images and
writes props.default. Build the upstream oriole-modem tools/libprop.c
shim with tools/bluejay/build-private-libprop.sh ANDROID_ROOT
ORIOLE_MODEM_TOOLS_DIR using an Android-targeting clang and lld.
These helpers do not install or activate the runtime. Provision the
private files separately at /usr/lib/oriole-modem with root-only access.
The GNSS helper likewise extracts private files only. See
docs/bluejay-camera-gnss.md for remaining GNSS integration.
