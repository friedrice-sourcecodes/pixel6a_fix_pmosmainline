// SPDX-License-Identifier: GPL-2.0-or-later
// Used only by the two service managers on the private GNSS binderfs.
// Linux's permissive SELinux policy may lack Android's service_manager
// class. Limit the fallback to the manager and sensor service labels.
#include <dlfcn.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

int selinux_check_access(const char *source, const char *target,
                         const char *class_name, const char *permission,
                         void *audit)
{
    static int (*check)(const char *, const char *, const char *, const char *, void *);
    static uint16_t (*class_id)(const char *);
    static int (*enforcing)(void);
    void *lib = dlopen("libselinux.so", RTLD_NOW | RTLD_GLOBAL);
    if (!lib)
        return -1;
    if (!check) {
        check = dlsym(lib, "selinux_check_access");
        class_id = dlsym(lib, "string_to_security_class");
        enforcing = dlsym(lib, "security_getenforce");
    }
    if (!check || !class_id || !enforcing)
        return -1;
    if (class_name && target && permission &&
        !strcmp(class_name, "service_manager") &&
        (!strcmp(permission, "add") || !strcmp(permission, "find")) &&
        enforcing() == 0 && class_id(class_name) == 0) {
        if (!strcmp(target, "u:object_r:service_manager_service:s0") ||
            !strcmp(target, "u:object_r:service_manager_vndservice:s0") ||
            !strcmp(target, "u:object_r:fwk_sensor_service:s0"))
            return 0;
        return -1;
    }
    return check(source, target, class_name, permission, audit);
}
