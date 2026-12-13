/* SPDX-License-Identifier: MIT; Copyright (c) 2026 IZ0IEN. */
#include "internal.h"
#include "resample.h"
#include "hb/audio.h"
#include "hb/input.h"
static icap_resampler resampler;
static bool live_open,demo,was_tx;
static uint32_t generation,demo_start,demo_done,last_overruns;
static bool have_rx_settings;
static struct icap_compat_rx_settings previous_rx;
static void drain_live(void)
{
    int16_t discarded[240];
    for(unsigned k=0;k<70;++k) {
        int n=hb_audio_read(discarded,240);
        icc_diag.samples_12k+=(uint32_t)n;
        if(n<240)break;
    }
}

bool icap_compat_is_demo(void) {return demo;}
uint32_t icap_compat_audio_generation(void) {return generation;}
void icc_audio_change(bool use_demo)
{
    if(use_demo&&!icc_options.demo_read)return;
    if(live_open)hb_audio_close();
    live_open=false;
    demo=use_demo;was_tx=false;last_overruns=0;
    have_rx_settings=false;
    icap_resample_reset(&resampler);++generation;
    demo_start=hb_millis();demo_done=0;
    if(demo) {
        if(icc_options.demo_reset)icc_options.demo_reset(icc_options.demo_context);
    } else {
        live_open=hb_audio_open();
        if(!live_open)icc_fault("LIVE RX audio unavailable",ICAP_E_NOSYS);
    }
}
int icc_audio_start(void)
{
    icc_audio_change(icc_options.demo);
    return (demo||live_open)?0:ICAP_E_NOSYS;
}
void icc_audio_close(void) {if(live_open)hb_audio_close();live_open=false;}
int icc_audio_read(int16_t *out,int capacity)
{
    if(!out||capacity<1)return ICAP_E_ARG;
    int16_t input[240];
    int max_input=capacity>=160?240:capacity; /* never generate more outputs than capacity */
    int n=0;
    if(demo) {
        uint32_t target=(hb_millis()-demo_start)*12u;
        uint32_t due=target-demo_done;
        if(due>12000u) {demo_done=target-12000u;due=12000u;}
        if(due<(uint32_t)max_input)max_input=(int)due;
        if(max_input)n=icc_options.demo_read(input,max_input,icc_options.demo_context);
        if(n<0||n>max_input)return ICAP_E_IO;
        demo_done+=(uint32_t)n;
    } else {
        if(!live_open)return ICAP_E_NOSYS;
        uint32_t ovr=hb_audio_overruns();
        icc_diag.lost_12k=ovr;icc_diag.gap_blocks_48k=hb_audio_gaps();
        if(ovr!=last_overruns) {
            last_overruns=ovr;
            /* Consume the old queue so overflow cannot leave a permanently full
             * ring. Bound the work to one SDK ring, then restart FIR history. */
            drain_live();
            icap_resample_reset(&resampler);++generation;
            return ICAP_E_OVERRUN;
        }
        n=hb_audio_read(input,max_input);
        struct icap_radio r;
        bool tx=icc_stock_radio(&r)==0&&r.is_tx;
        if(tx!=was_tx){was_tx=tx;icap_resample_reset(&resampler);++generation;}
        icc_diag.samples_12k+=(uint32_t)n;
        if(tx)return 0; /* RX tap can contain stock CW sidetone during TX. */
        struct icap_compat_rx_settings settings;
        if(icap_compat_rx_settings(&settings)==0) {
            bool changed=have_rx_settings &&
                (settings.mode_native!=previous_rx.mode_native ||
                 settings.cw_pitch_hz!=previous_rx.cw_pitch_hz ||
                 settings.filter_width_code!=previous_rx.filter_width_code);
            previous_rx=settings;have_rx_settings=true;
            if(changed) {
                /* Discard the queue that spans two receiver configurations.
                 * This is a deliberate restart, not an overflow event. */
                drain_live();icap_resample_reset(&resampler);++generation;return 0;
            }
        }
    }
    int count=0;
    for(int i=0;i<n;++i)count+=icap_resample_push(&resampler,input[i],out+count);
    if(demo)icc_diag.samples_12k+=(uint32_t)n;
    icc_diag.samples_8k+=(uint32_t)count;
    icc_diag.resample_clipped=resampler.clipped;
    return count;
}
