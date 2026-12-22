# Bluejay USB host and alarms

## USB host

The 0032 charger OTG experiment was reverted on the test device and in the
source package. The host did not enumerate a mouse or a second phone.
The experiment is retained in the local backup directory for reference.


The Bluejay DTS disables the Oriole MAX20339 external boost regulator.
Patch 0032 connects TCPC source VBUS to the MAX77759 charger OTG regulator
and bypasses the external-boost control sequence for this board. The
TCPC object and DTB compile with the r335 toolchain. Actual 5 V sourcing,
USB enumeration, disconnect and charging still require an OTG adapter
and a physical test. Do not force VBUS while connected to a USB power
source. The existing bluejay-usb-host helper requests a data-role swap
for a powered dock while retaining the sink power role.

## KClock

Plasma, PowerDevil and the KClock GUI loaded the Wayland Qt plugin on the
tested device. KClock's daemon became blocked connecting to the X11 Unix
socket. The package patch starts the windowless daemon with Qt offscreen
and removes DISPLAY and XAUTHORITY. User D-Bus and autostart overrides on
the test device provide the same environment until the package is rebuilt.

A temporary alarm was scheduled through D-Bus and removed after expiry.
With the headless environment, a PulseAudio stream appeared at expiry.
Audible output and alarm wake from deep suspend require separate physical
verification. Existing user alarms were preserved.

The KClock GUI patch removes X11 environment variables in a Wayland
session and uses the Qt Quick file dialog for sound selection. This avoids
the native dialog path. Qt documents the option in its
[FileDialog reference](https://doc.qt.io/qt-6/qml-qtquick-dialogs-filedialog.html).
A separate Wayland-only test window was opened on the device. The packaged
QML change still requires a rebuild to verify it on the device.
