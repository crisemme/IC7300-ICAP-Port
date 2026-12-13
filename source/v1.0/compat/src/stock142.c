/* SPDX-License-Identifier: MIT; Copyright (c) 2026 IZ0IEN.
 * Version-specific, read-only radio queries and RX text append.
 * Evidence: docs/checkpoint5b/stock_{targeted,getters,followup,live_state}.txt
 * and independently decoded A32 in stock_*disassembly*.log. No 705 addresses.
 */
#include "internal.h"
#include "hb/firmware.h"
#define R8(a) (*(volatile const uint8_t *)(a))
#define R16(a) (*(volatile const uint16_t *)(a))
#define R32(a) (*(volatile const uint32_t *)(a))
#define get_frequency FW_FN(0x200623bc, uint32_t, (void))
#define get_rtc FW_FN(0x20047754, void, (void *))
#define append_rx FW_FN(0x200144b0, void, (void *,const char *,int,uint32_t))

bool icc_stock_verify(void)
{
    /* A32 prologues and literal-pool targets, verified against stock 1.42.
     * Fail closed on a different firmware, rather than call guessed addresses. */
    return R32(0x20047754)==0xf10c0080 && R32(0x20062ba8)==0x203deaac &&
           R32(0x20062bd0)==0x203deeb8 && R32(0x2000ff9c)==0x203de6cc &&
           R32(0x20013d14)==0x20397166 && R32(0x200bc6fc)==0xe92d4030;
}

int icc_stock_radio(struct icap_radio *rs)
{
    if (!rs) return ICAP_E_ARG;
    /* CIV 1C 00 reads this bit (2000b478); 20062140 maintains separate
     * effective RX/TX mode records, also used by CIV 1A03 (2000fc50). */
    uint8_t tx=R8(0x203902d4)>>7;
    uint8_t native=R8(0x203deeb8+(tx ? 11 : 6));
    uint8_t type=native>>4;
    if (type>7) return ICAP_E_IO;
    rs->freq_hz=get_frequency();
    rs->sub_freq_hz=0; /* IC-7300 has one receiver, not an unavailable measurement. */
    rs->mode=((type==2 || type==3) ? 0x20 : (type==4 || type==5) ? 0x30 : native&0xf0) | (native&15);
    rs->is_tx=tx;
    rs->reserved[0]=rs->reserved[1]=0;
    return 0;
}

int icap_compat_rx_settings(struct icap_compat_rx_settings *s)
{
    if (!s) return ICAP_E_ARG;
    uint8_t native=R8(0x203deebe),type=native>>4, filter=native&15;
    if (type>7 || filter>2) return ICAP_E_IO;
    s->mode_native=native;
    s->cw_pitch_hz=R16(0x203de73c); /* CIV 1409, 2000f7d4: native Hz before scaling. */
    s->cw_reverse=type==3;
    s->filter_number=filter+1;
    unsigned data=R8(0x203deebf)&3;
    unsigned cls=FW_FN(0x200130b0,unsigned,(unsigned,unsigned))(type,data);
    if (cls>7) return ICAP_E_IO;
    s->filter_width_code=R8(0x203de174+0x6c+cls*3+filter);
    return s->cw_pitch_hz>=300 && s->cw_pitch_hz<=900 ? 0 : ICAP_E_IO;
}

int icc_stock_clock(struct icap_time *t)
{
    if (!t) return ICAP_E_ARG;
    /* 20047754 copies seven bytes with IRQ bracketing. RTTY date formatting
     * 20028518 and date-folder formatting 20016ae0 confirm YY/MM/DD first;
     * call record 2004777c skips weekday[3] before the time [4..6]. */
    uint32_t aligned[2]={0,0};
    get_rtc(aligned);
    const uint8_t *b=(const uint8_t *)aligned;
    if (b[0]>99 || b[1]<1 || b[1]>12 || b[2]<1 || b[2]>31 ||
        b[4]>23 || b[5]>59 || b[6]>59) return ICAP_E_IO;
    t->year=2000+b[0];t->mon=b[1];t->day=b[2];t->wday=b[3];
    t->hour=b[4];t->min=b[5];t->sec=b[6];
    return 0;
}

/* The radio's CW PITCH in Hz (0x203de73c, CI-V 1409), 0 if outside the radio's 300..900 range. */
unsigned icc_stock_cw_pitch(void)
{
    unsigned p=R16(0x203de73c);
    return p>=300 && p<=900 ? p : 0;
}

bool icc_stock_decode_held(void) {return (R8(0x2039005c)&2u)!=0;}

void icc_stock_decode(const char *text)
{
    /* Stock RTTY DECODE text buffer 0x20397166 (append 0x200144b0 = 705 0x2003e018, same
     * (buf,text,len,attr) contract). Framing as SQ6EMM: CR, text, CR; attribute 2 = RX colour.
     * Does not arm RTTY, change mode or write logs. */
    if (R16(0x20397166+0x5ea)>=0x2f5) {
        icc_fault("Native DECODE buffer unavailable",ICAP_E_IO);return;
    }
    int n=0;while(text[n] && n<255)++n;
    if(R16(0x20397166+0x5ea))       /* empty buffer (just cleared): no blank first line */
        append_rx((void *)0x20397166,"\r",1,2);
    append_rx((void *)0x20397166,text,n,2);
    append_rx((void *)0x20397166,"\r",1,2);
}
