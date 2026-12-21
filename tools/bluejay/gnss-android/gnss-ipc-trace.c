// SPDX-License-Identifier: GPL-2.0-or-later
// Diagnostic interposer for Broadcom's named pipes. Never records buffer contents.
#include <errno.h>
#include <fcntl.h>
#include <stdarg.h>
#include <stdatomic.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>

static _Atomic int pipe_fd[4096];
static _Atomic int io_count[4096];

static void report(const char *op, const char *path, long result, int error)
{
    if (path && (strstr(path, ".pipe") || strstr(path, "glgpsctrl"))) {
        char line[320];
        int n = snprintf(line, sizeof(line), "gnss-ipc: %s %.220s result=%ld errno=%d\n",
                         op, path, result, result < 0 ? error : 0);
        if (n > 0) syscall(SYS_write, STDERR_FILENO, line,
                           (size_t)n < sizeof(line) ? (size_t)n : sizeof(line) - 1);
    }
}

static int traced_open(int dir, const char *path, int flags, mode_t mode)
{
    int result = syscall(SYS_openat, dir, path, flags, mode);
    int saved = errno;
    char op[40];
    snprintf(op, sizeof(op), "open flags=%x", flags);
    report(op, path, result, saved);
    if (result >= 0 && result < 4096 && path && strstr(path, ".gps.interface.pipe")) {
        atomic_store(&io_count[result], 0);
        atomic_store(&pipe_fd[result], strstr(path, "to_jni") ? 2 : 1);
    }
    errno = saved;
    return result;
}

int open(const char *path, int flags, ...)
{
    mode_t mode = 0;
    if (flags & O_CREAT) {
        va_list args;
        va_start(args, flags);
        mode = va_arg(args, int);
        va_end(args);
    }
    return traced_open(AT_FDCWD, path, flags, mode);
}

int openat(int dir, const char *path, int flags, ...)
{
    mode_t mode = 0;
    if (flags & O_CREAT) {
        va_list args;
        va_start(args, flags);
        mode = va_arg(args, int);
        va_end(args);
    }
    return traced_open(dir, path, flags, mode);
}

int __open_2(const char *path, int flags) { return traced_open(AT_FDCWD, path, flags, 0); }
int __openat_2(int dir, const char *path, int flags) { return traced_open(dir, path, flags, 0); }

int mkfifo(const char *path, mode_t mode)
{
    int result = syscall(SYS_mknodat, AT_FDCWD, path, S_IFIFO | mode, 0);
    int saved = errno;
    report("mkfifo", path, result, saved);
    errno = saved;
    return result;
}

static void report_io(const char *op, int fd, long result, int error)
{
    if (fd < 0 || fd >= 4096 || !atomic_load(&pipe_fd[fd]) ||
        atomic_fetch_add(&io_count[fd], 1) >= 8) return;
    char line[160];
    int n = snprintf(line, sizeof(line),
                     "gnss-ipc: %s fd=%d pipe=%d result=%ld errno=%d\n",
                     op, fd, atomic_load(&pipe_fd[fd]), result, result < 0 ? error : 0);
    if (n > 0) syscall(SYS_write, STDERR_FILENO, line, (size_t)n);
}

ssize_t read(int fd, void *buf, size_t size)
{
    ssize_t result = syscall(SYS_read, fd, buf, size);
    int saved = errno;
    report_io("read", fd, result, saved);
    errno = saved;
    return result;
}

ssize_t write(int fd, const void *buf, size_t size)
{
    ssize_t result = syscall(SYS_write, fd, buf, size);
    int saved = errno;
    report_io("write", fd, result, saved);
    errno = saved;
    return result;
}

int close(int fd)
{
    if (fd >= 0 && fd < 4096) atomic_store(&pipe_fd[fd], 0);
    return syscall(SYS_close, fd);
}
