# Bluejay playback sample rate

During the device test, PulseAudio and the AoC playback PCM were both
running at 44,100 Hz. The AoC backend defaults to 48,000 Hz. The device
package installs a PulseAudio drop-in that sets both default and alternate
rates to 48,000 Hz and leaves resampling enabled for other input rates.

After installing the package, restart the user's PulseAudio daemon and
check `pactl list sinks` and `/proc/asound/card0/pcm0p/sub0/hw_params`
while playing audio. The test device reported 48,000 Hz in both after
the change. Listening verification is still required. The setting applies
to this device's PulseAudio daemon, including other PulseAudio outputs.
