/* SPDX-License-Identifier: MIT; Copyright (c) 2026 IZ0IEN.
 * Generic entry point of every ICAP app on the IC-7300 homebrew loader (ABI v5).
 * The app's own sources stay unchanged: they provide app_main(svc) as on the IC-705, and
 * app_main runs in its own RTX task as there (task.c); this coroutine stays on the UI thread.
 * The per-app options (name, folder, background, decoder mode) come from the build manifest
 * (build_icap_app.py generates icap_app_options). */
#include "icap_compat.h"
#include "hb/app.h"
int icc_app_task(int (*entry)(const struct icap_svc *));

extern const struct icap_compat_options icap_app_options;
extern int app_main(const struct icap_svc *svc);

int main(void)
{
    int result=icap_compat_start(&icap_app_options);
    if(result) {
        ui_message_box("ICAP runtime unavailable\nNeeds IC-7300 1.42 and\nhomebrew loader ABI v5");
        return result;
    }
    result=icc_app_task(app_main);
    icap_compat_finish();
    return result;
}
