// SPDX-License-Identifier: GPL-2.0-or-later
// File-backed property lookup for the isolated GNSS Android runtime only.
#include <sys/system_properties.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <pthread.h>
#include <ctype.h>

struct entry {
    struct entry *next;
    char name[128];
};
static struct entry *entries;
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;

static int read_value(const char *name, char value[PROP_VALUE_MAX])
{
    char path[160];
    size_t n;
    FILE *f;
    if (!name || !*name || strlen(name) >= 128 || *name == '.') return -1;
    for (const char *p = name; *p; ++p)
        if (!isalnum((unsigned char)*p) && *p != '.' && *p != '_' && *p != '-') return -1;
    snprintf(path, sizeof(path), "/data/props/%s", name);
    f = fopen(path, "re");
    if (!f) return -1;
    n = fread(value, 1, PROP_VALUE_MAX - 1, f);
    fclose(f);
    while (n && value[n - 1] == '\n') --n;
    value[n] = 0;
    return (int)n;
}

static uint32_t value_serial(const char *value)
{
    uint32_t h = 2166136261u;
    for (; *value; ++value) h = (h ^ (unsigned char)*value) * 16777619u;
    return h & ~1u;
}

const prop_info *__system_property_find(const char *name)
{
    char value[PROP_VALUE_MAX];
    struct entry *e;
    if (read_value(name, value) < 0) return NULL;
    pthread_mutex_lock(&lock);
    for (e = entries; e && strcmp(e->name, name); e = e->next) {}
    if (!e) {
        e = calloc(1, sizeof(*e));
        if (e) {
            strcpy(e->name, name);
            e->next = entries;
            entries = e;
        }
    }
    pthread_mutex_unlock(&lock);
    return (const prop_info *)e;
}

void __system_property_read_callback(const prop_info *pi,
    void (*callback)(void *, const char *, const char *, uint32_t), void *cookie)
{
    const struct entry *e = (const struct entry *)pi;
    char value[PROP_VALUE_MAX] = "";
    if (!e || !callback) return;
    read_value(e->name, value);
    callback(cookie, e->name, value, value_serial(value));
}

uint32_t __system_property_serial(const prop_info *pi)
{
    const struct entry *e = (const struct entry *)pi;
    char value[PROP_VALUE_MAX] = "";
    if (e) read_value(e->name, value);
    return value_serial(value);
}

uint32_t __system_property_area_serial(void)
{
    struct timespec now;
    clock_gettime(CLOCK_MONOTONIC, &now);
    return (uint32_t)((uint64_t)now.tv_sec * 10 + now.tv_nsec / 100000000);
}

bool __system_property_wait(const prop_info *pi, uint32_t old_serial,
    uint32_t *new_serial, const struct timespec *timeout)
{
    struct timespec delay = {0, 100000000};
    uint32_t serial;
    uint64_t limit = UINT64_MAX, elapsed = 0;
    if (timeout) {
        if (timeout->tv_sec < 0 || timeout->tv_nsec < 0) return false;
        limit = (uint64_t)timeout->tv_sec * 1000000000ULL + timeout->tv_nsec;
    }
    if (!pi) {
        // Wake periodically so the caller can retry a previously missing key.
        if (limit < 100000000) delay.tv_nsec = (long)limit;
        nanosleep(&delay, NULL);
        if (new_serial) *new_serial = __system_property_area_serial();
        return limit >= 100000000;
    }
    for (;;) {
        serial = __system_property_serial(pi);
        if (serial != old_serial) {
            if (new_serial) *new_serial = serial;
            return true;
        }
        if (elapsed >= limit) return false;
        uint64_t step = limit - elapsed < 100000000 ? limit - elapsed : 100000000;
        delay.tv_sec = 0;
        delay.tv_nsec = (long)step;
        nanosleep(&delay, NULL);
        elapsed += step;
    }
}
