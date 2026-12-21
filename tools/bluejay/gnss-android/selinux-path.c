// SPDX-License-Identifier: GPL-2.0-or-later
// Android init normally sets this path when it loads SELinux policy.
// The private GNSS runtime uses the host's existing, read-only selinuxfs.
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>

__attribute__((constructor)) static void configure_selinux_path(void)
{
    void *lib = dlopen("libselinux.so", RTLD_NOW | RTLD_GLOBAL);
    void (*set_mount)(const char *);

    if (!lib || !(set_mount = dlsym(lib, "set_selinuxmnt"))) {
        fprintf(stderr, "bluejay: cannot configure SELinux mount path\n");
        _Exit(1);
    }
    set_mount("/sys/fs/selinux");
}
