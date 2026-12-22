# Bluejay camera and GNSS

## Camera

The Bluejay stock DTS identifies the rear IMX363, ultrawide IMX386 and
front IMX355. Oriole has a different main sensor.

Patches 0009 through 0011 add the front sensor and candidate CSIS link,
SLG51000 voltage initialization from the Bluejay DTS, and the Bluejay
IMX355 power sequence. The regulator and sensor objects and Bluejay DTB
compiled incrementally. The CSI link, electrical behavior, sensor probe,
streaming and image quality still need verification on the device.
Rear cameras remain disabled. The libcamera package uses the public GS101
fork with the simple CSIS pipeline and software ISP. The IMX355 tuning file
is provisional. The app launches with the CPU software ISP in the Plasma
Wayland session. Direct and desktop launches remained running during short
observations, but the reported intermittent exit remains unresolved.

Sources:
https://android.googlesource.com/kernel/devices/google/bluejay/+/eaeadd8bebb00615ddf305d4423d9c459cff36bf/dts/gs101-bluejay-camera.dtsi
https://github.com/Rocho-EL-Locho/libcamera-gs101

## GNSS

The connected device exposes the Broadcom and BBD device nodes. The
optional bluejay-gnss package provides the NMEA to GeoClue bridge and
an Android runtime launcher. Proprietary files must be extracted from
the device's own factory image and assembled privately with
tools/bluejay/prepare-private-gnss.py and assemble-private-gnss.py.
The Android helper binaries are built with gnss-android/build.sh.

The device test confirmed that the SELinux status page can be mapped.
Android libselinux needs set_selinuxmnt called explicitly in this
environment. The next startup stage failed with 'Unknown class
service_manager': the host policy lacks that Android class and deny_unknown
is 1. The sensor hub did not report ready; no position was confirmed.

The experimental runtime uses private binderfs when available. On kernels
without binderfs it can bind the existing Binder devices after checking
that no process has them open. These devices share the host Binder contexts.
It starts its own system and vendor service managers. Its private policy
helper handles a narrow set of Android service labels when the host is
permissive and lacks the service_manager class. It does not change host
SELinux policy. The kernel now enables CONFIG_ANDROID_BINDERFS.
The file-backed property bridge helper compiled and was exercised on the
device. servicemanager.ready was found through the bridge, but lhd did
not report ready. Missing Android properties include apex.all.ready and
servicemanager.installed. Further service initialization diagnosis is
required. The runtime is not enabled by default.

Verify a standalone outdoor fix and GeoClue output without logging
coordinates. Android apps also need an Android runtime and location
provider bridge; their own integrity and network policies can affect
operation.

## Fingerprint

Deferred until the other hardware work is complete.

## Rear camera candidates

IMX363 driver candidate in patch 0013 is from sdm670-mainline/linux
commit bf8fe98229dfe9964b56a4420818c1ae03c910c7. Two unused V4L2
client-info parameters were removed for the GS101 kernel API and the
clock-enable error is propagated. The candidate and the existing IMX386
driver compile as modules against the r342 build tree.

The IMX363 driver only supports 24 MHz input. Google's Bluejay DTS
specifies 26 MHz for the main camera. Its mode tables, power sequencing,
CSI link and clock settings need validation before enabling the sensor.
No rear sensor is enabled in the device tree yet. The IMX386 reference
driver assumes a different MCLK from Bluejay and also requires review.

The system DMA heap permission rule allows the video group to access
/dev/dma_heap/system. A front-camera test received three 820x616 frames
at about 30 fps with this permission. PipeWire exposed the front camera
after starting the OpenRC user services pipewire and wireplumber.

The experimental files in tools/bluejay/camera contain a disabled
IMX386 wiring candidate and a Bluejay power-sequence patch. The candidate
uses the Oriole CSIS link 1 as a hypothesis. Its DTB compiled, and the
modified driver compiled as a module. Neither has been installed.
Bluejay stock specifies 24 MHz for IMX386, while the Oriole driver tables
were derived for 24.576 MHz. PLL, link frequency and lane routing require
validation. The IMX363 CSI routing and regulator mapping remain unresolved.

The current device reports 128 MiB CMA after the vendor_boot change.
The device command-line configuration also requests cma=128M for future
images. The previous 16 MiB allocation caused camera buffer failures.

The next source package includes imx363.yaml and enables the IMX363
module. The candidate DTS keeps both rear sensors disabled. Patch 0015
adds the stock Bluejay IMX363 regulator sequence. The 26 MHz mode tables,
CSI routing and actual sensor output still need work. The new package
versions and the rear power sequence have not been built or installed.

The experimental GNSS property helper must be included when rebuilding
the private runtime with assemble-private-gnss.py.

### 부팅 시 전체 카메라가 사라지는 경우

2026-12-22 r335에서 부팅 초 IMX363 칩 ID 읽기가 `-ENXIO`로 실패했습니다. IMX355와 IMX386은 바인딩됐지만 CSIS 비동기 notifier가 모든 센서의 바인딩을 기다려 서브디바이스 노드를 만들지 못했습니다. 이 부팅에는 suspend 이벤트가 없었습니다. IMX363만 재바인딩하자 세 카메라가 libcamera에 다시 열거됐습니다.

`0030-media-gs101-csis-expose-bound-sensors.patch`는 각 센서가 바인딩될 때 이미 준비된 서브디바이스 노드를 등록합니다. r335 모듈 증분 컴파일은 성공했습니다. 실패한 센서의 최초 I²C 오류 원인과 일부 센서만 연결된 상태의 실제 프레임 캡처는 추가 검증이 필요합니다.

재부팅 후에도 IMX363만 동일한 `-ENXIO`로 실패했습니다. 재바인딩은 성공했습니다. `0031-media-imx363-bluejay-retry-identification.patch`는 Bluejay에서 해당 I²C 오류가 발생하면 20ms 전원 차단 후 ID를 한 번 재시도합니다. r335 모듈을 증분 빌드하고 기존 모듈을 백업한 뒤 설치했습니다. 냉간 부팅에서 재시도 성공 여부는 아직 검증하지 않았습니다.
