/* Create and program a wake timer for the caller over its Unix socket.
 * This executable needs only CAP_WAKE_ALARM. It accepts no arguments.
 * SPDX-License-Identifier: MIT
 */
#define _GNU_SOURCE
#include <sys/socket.h>
#include <sys/timerfd.h>
#include <stdint.h>
#include <errno.h>
#include <unistd.h>

int main(int argc, char **argv)
{
    (void)argv;
    int type = 0;
    socklen_t len = sizeof(type);
    if (argc != 1 || getsockopt(3, SOL_SOCKET, SO_TYPE, &type, &len) < 0 ||
        type != SOCK_SEQPACKET)
        return 1;

    int timer = timerfd_create(CLOCK_REALTIME_ALARM, TFD_CLOEXEC);
    if (timer < 0)
        return 1;

    char byte = 'T';
    struct iovec iov = { .iov_base = &byte, .iov_len = 1 };
    union {
        struct cmsghdr align;
        char data[CMSG_SPACE(sizeof(int))];
    } control = {0};
    struct msghdr msg = {
        .msg_iov = &iov, .msg_iovlen = 1,
        .msg_control = control.data, .msg_controllen = sizeof(control.data)
    };
    struct cmsghdr *cmsg = CMSG_FIRSTHDR(&msg);
    cmsg->cmsg_level = SOL_SOCKET;
    cmsg->cmsg_type = SCM_RIGHTS;
    cmsg->cmsg_len = CMSG_LEN(sizeof(int));
    *(int *)CMSG_DATA(cmsg) = timer;
    if (sendmsg(3, &msg, MSG_NOSIGNAL) != 1) {
        close(timer);
        return 1;
    }

    for (;;) {
        int64_t seconds;
        ssize_t n;
        do { n = recv(3, &seconds, sizeof(seconds), MSG_TRUNC); }
        while (n < 0 && errno == EINTR);
        if (n == 0)
            break;
        if (n != sizeof(seconds) || seconds < 0 || seconds > 253402300799LL)
            break;
        struct itimerspec spec = {0};
        spec.it_value.tv_sec = (time_t)seconds;
        int32_t result = 0;
        if ((int64_t)spec.it_value.tv_sec != seconds)
            result = EOVERFLOW;
        else if (timerfd_settime(timer, TFD_TIMER_ABSTIME, &spec, NULL) < 0)
            result = errno;
        if (send(3, &result, sizeof(result), MSG_NOSIGNAL) != sizeof(result))
            break;
    }
    close(timer);
    return 0;
}
