# Bluejay r335 kernel build

The kernel package targets `7.3.9-gs101-r335`. Its source is the pinned
upstream r329 tag plus the patches and configuration listed in
`device/testing/linux-postmarketos-gs101/APKBUILD`. The r335 suffix identifies
the target release string. It does not guarantee byte identity with the
previously hand-built test kernel.

Build with pmbootstrap for aarch64:

```sh
pmbootstrap build --force --arch aarch64 linux-postmarketos-gs101
```

The package builds the kernel, DTBs and in-tree and external modules together.
Use the resulting kernel, DTB and matching module tree as a set. Do not install
modules from the old hand-built r335 or r342 solely because a release string
matches. A fresh image or explicit replacement of all matching boot components
is required when switching builds. Back up the active boot and vendor_boot
partitions before flashing.

The test device previously used a manually assembled r335 boot image with
Clang 23.1.7. The package selects Clang 23 and checks the major version.
Alpine edge may supply a newer 23.x release, so check `clang --version`
when exact compiler matching is required. The repository retains the current Bluejay fixes and configuration,
which may differ from that binary. Record the compiler version and verify
`uname -r`, module loading, display, camera, modem and suspend after installation.
The package is not yet verified by a clean build and boot from this revision.
