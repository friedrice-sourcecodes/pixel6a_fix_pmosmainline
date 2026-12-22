# r335 kernel module recovery

The USB test kernel was installed with the previous root filesystem's
modules. Although the kernel release string matched, some modules did not
match the linked kernel. Panfrost initially failed to obtain its ACPM clock.
The modem service also failed to install its nftables connection-tracking
guard. A matching release string alone is insufficient for deployment.

Build and install the kernel and its modules from the same build output.
Preserve the configured BTF options when building modules. In particular,
overriding CONFIG_DEBUG_INFO_BTF_MODULES on the make command line can change
which objects are linked. Keep the full module symbol information available
for modpost when doing targeted builds.

The test device received matching clk-acpm, trusty-core,
snd-soc-cs35l41-lib, nf_conntrack and nft_ct modules. Originals are backed up
under /var/lib/bluejay-usb-r335-before/modules. A normal package build should
install the complete matching module set and regenerate the initramfs where
needed. These manual replacements are specific to the tested build.

After recovery, Panfrost registered renderD128, the modem reached ONLINE
and reported network and IMS registration, and PulseAudio exposed the speaker.
Playback was submitted successfully. Audible output and mobile data require
device-side verification. Deep suspend was not exercised during recovery.
