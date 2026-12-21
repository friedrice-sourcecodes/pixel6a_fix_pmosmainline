// SPDX-License-Identifier: GPL-2.0-or-later
// Allocate devices in this GNSS runtime's private binderfs mount.
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

struct binderfs_device {
    char name[256];
    uint32_t major;
    uint32_t minor;
};
#define BINDER_CTL_ADD _IOWR('b', 1, struct binderfs_device)

int main(void)
{
    static const char *names[] = { "binder", "hwbinder", "vndbinder" };
    int fd = open("/dev/binderfs/binder-control", O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        perror("binder-control");
        return 1;
    }
    for (unsigned int i = 0; i < sizeof(names) / sizeof(names[0]); i++) {
        struct binderfs_device dev = {0};
        snprintf(dev.name, sizeof(dev.name), "%s", names[i]);
        if (ioctl(fd, BINDER_CTL_ADD, &dev) < 0) {
            perror("BINDER_CTL_ADD");
            close(fd);
            return 1;
        }
    }
    close(fd);
    return 0;
}
