/* SPDX-License-Identifier: MIT; Copyright (c) 2026 IZ0IEN. */
#include "internal.h"
#include "hb/app.h"
#include "hb/heap.h"
#include "hb/input.h"
#include "hb/firmware.h"
extern char __hb_load_end[],__bss_end[],__hb_image_end[];
struct icap_compat_options icc_options;
struct icap_compat_diagnostics icc_diag;
bool icc_stopping;
static struct icap_svc services;
static void *heap;
static uint32_t last_stack_check;
static bool polling;

void icc_copy(char *out,const char *in,unsigned max)
{
    if(!max)return;
    unsigned n=0;if(in)while(in[n]&&n+1<max){out[n]=in[n];++n;}out[n]=0;
}
const struct icap_compat_diagnostics *icap_compat_stats(void) {return &icc_diag;}
void icap_compat_measure(uint32_t samples,uint32_t ms,unsigned active)
{
    (void)samples;icc_diag.busy_ms+=ms;
    if(ms>icc_diag.longest_block_ms)icc_diag.longest_block_ms=ms;
    icc_diag.active_decoders=active;
}
static void stack_check(void)
{
    uint32_t used=icc_task_stack_used();
    if(used>icc_diag.stack_used)icc_diag.stack_used=used;
}
/* UI thread only: called once per main_idle_loop pass by the app task's supervisor
 * (task.c). Window, popups and DECODE text are drawn here, never from the app task. */
void icc_poll(void)
{
    if(polling)return;
    polling=true;
    icc_ui_poll();
    uint32_t now=hb_millis();
    if(now-last_stack_check>=1000){last_stack_check=now;stack_check();}
    icc_ui_present();
    polling=false;
}
/* App task context (task.c): plain RTX waits, no UI work. */
#define OS_DELAY FW_FN(0x20186d0d, int, (uint32_t))
static void yield_app(void) {OS_DELAY(1);}
static void sleep_app(uint32_t ms) {OS_DELAY(ms?ms:1);}
static int should_stop(void) {return icc_stopping;}
static uint32_t tick_ms(void) {return hb_millis();}
static int mem_info(struct icap_meminfo *m)
{
    if(!m)return ICAP_E_ARG;
    m->app_base=HB_APP_REGION;m->app_limit=HB_APP_REGION+HB_APP_REGION_SIZE;
    m->image_end=(uint32_t)__hb_load_end;
    m->bss_end=(uint32_t)__bss_end;
    icc_task_stack_bounds(&m->stack_lo,&m->stack_hi);
    m->free_lo=(uint32_t)__hb_image_end;m->free_hi=HB_APP_REGION+HB_APP_REGION_SIZE;
    return 0;
}
static int rate(void) {return 8000;}
static int radio_state(struct icap_radio *r)
{
    if(icap_compat_is_demo()) {
        /* Explicit diagnostic source: no RF dial assigned to generated tones.
         * The panel marks DEMO; real radio settings remain untouched. */
        if(!r)return ICAP_E_ARG;
        *r=(struct icap_radio){.mode=0x20};return 0;
    }
    return icc_stock_radio(r);
}
/* The ICAP contract calls task_id() without ICAP_HAS: it must exist. The app is an RTX
 * task (task.c); this is its os_active_TCB slot number, as rt_tsk_create returned it. */
static uint32_t task_id(void) {return icc_task_id();}
/* icap_mode(): the registered mode that started the app (ABI v6 launch_mode, set by the loader
 * from the RTTY-key selection; slot order = icc_options.modes = BIN trailer, same builder table).
 * 0 = started from the Apps menu, or a v5 loader (no launch_mode field). */
uint32_t icc_launch_slot;   /* 0 = Apps menu / v5 loader; 1..4 = decoder mode that started the app */
static int launch_mode(char *s,int max)
{
    if(!s||max<1)return ICAP_E_ARG;
    s[0]=0;
    if(!icc_launch_slot)return 0;
    const char *n=icc_options.modes[icc_launch_slot-1].name;
    int k=0;while(n[k]&&k<max-1){s[k]=n[k];++k;}
    s[k]=0;return k;
}

int icap_compat_start(const struct icap_compat_options *options)
{
    if(!options||!options->app_directory)return ICAP_E_ARG;
    icc_options=*options;
    {   /* ABI v6: the decoder mode the loader started us with, validated once (v5 loader: none) */
        struct hb_loader_api *a=hb__runtime_api();
        uint32_t slot=a->abi_version>=6 ? a->launch_mode : 0;
        icc_launch_slot=slot<=icc_options.mode_count ? slot : 0;
        if(slot && !icc_launch_slot) {  /* BIN metadata and app mode table disagree: refuse */
            icc_fault("Decoder mode not registered by this app",ICAP_E_ARG);
            icc_stopping=true;
        }
    }
    if(!icc_stock_verify())return ICAP_E_NOSYS;
    heap=hb_malloc(384u*1024u);
    if(!heap)return ICAP_E_IO;
    services=(struct icap_svc){
        .abi_version=ICAP_ABI_VERSION,.radio_id=0x7300,.fw_build=HB_FW_142,.size=sizeof services,
        .print=icc_print,.set_line=icc_set_line,.clear=icc_clear,
        .f_open=icc_file_open,.f_read=icc_file_read,.f_write=icc_file_write,.f_close=icc_file_close,
        .sleep_ms=sleep_app,.yield=yield_app,.tick_ms=tick_ms,
        .mem_info=mem_info,.radio_state=radio_state,.should_stop=should_stop,.task_id=task_id,
        .heap_base=(uint32_t)heap,.heap_size=384u*1024u,
        .clock_now=icc_stock_clock,.audio_read=icc_audio_read,.audio_rate=rate,
        .decode_out=icc_decode,.popup=icc_popup,.remove=icc_file_remove,.mode=launch_mode
        /* TX and network slots NULL: the SDK wrappers return ICAP_E_NOSYS
         * (icap_net_error() 0, icap_tx_end() no-op, icap_tx_available() 0). */
    };
    icap_use(&services);
    icc_ui_init();
    /* MD5: no credit line any more. The native DECODE buffer holds decoded text only; the
     * decoder's identification is the DECODE window title (manifest decoder_title, loader). */
    /* Contract 7.1: the native DECODE scope runs only for an app started by a selected decoder
     * mode (the runtime is its single owner; cleared at finish). From the Apps menu: off. */
    if(icc_launch_slot)hb__runtime_api()->spectrum_decoder=1;
    int rc=icc_audio_start();
    if(rc)icc_fault("LIVE RX unavailable; choose DEMO",rc);
    return 0; /* usable diagnostic UI even if live audio open failed */
}
const struct icap_svc *icap_compat_services(void) {return &services;}
int icc_app_task(int (*entry)(const struct icap_svc *))
{
    return icc_task_run(entry,icc_options.stack_bytes?icc_options.stack_bytes:16384u);
}
void icap_compat_finish(void)
{
    hb__runtime_api()->spectrum_decoder=0;
    icc_audio_close();icc_files_close();stack_check();icc_ui_close();
    hb_free(heap);heap=0;
    icc_app_state=ICC_APP_IDLE;icc_diag.app_state=ICC_APP_IDLE;   /* RELEASED -> IDLE (7.2) */
}
