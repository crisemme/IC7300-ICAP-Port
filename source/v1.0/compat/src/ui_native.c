/* SPDX-License-Identifier: MIT; Copyright (c) 2026 IZ0IEN.
 * Native IC-7300 UI binding of the ICAP text services (loader ABI v5). Replaces panel.c.
 *
 * Two contexts, as in SQ6EMM's 705 runtime:
 *  - the app task (task.c) calls print / set_line / clear / popup / decode_out: these only
 *    write runtime buffers and requests;
 *  - the UI thread (icc_ui_poll / icc_ui_present, once per main_idle_loop pass) performs every
 *    firmware UI call: app window (loader v5, stock list screen), the firmware's one-button
 *    message dialog, the native RTTY DECODE text buffer (stock142.c).
 * EXIT: a background app keeps running with its window hidden (shown again from Homebrew Apps);
 * any other app is stopped. STOP always stops.
 */
#include "internal.h"
#include "hb/app.h"
#include "hb/firmware.h"
#include "hb/input.h"          /* hb_millis() */

extern struct hb_loader_api *hb__runtime_api(void);

#define POPUP_LINES FW_MSG_TEXT_LINES
#define POPUP_TEXT  256
#define DECODE_Q    16
#define DECODE_TEXT 128
#define PUBLISH_MS  250u        /* redraw the window at most 4 times a second */

/* --- shared between the task (writer) and the UI thread (reader) --- */
static char lines[HB_WIN_LINES][HB_WIN_TEXT];
static volatile bool dirty;
static char popup_req[POPUP_TEXT];
static volatile bool popup_requested;
static char dq[DECODE_Q][DECODE_TEXT];
static volatile uint32_t dq_head, dq_tail;  /* task writes head, UI thread writes tail */

/* --- UI thread only --- */
static struct hb_window window;
static bool shown;
static uint32_t last_publish;
static char popup_text[POPUP_TEXT];
static bool popup_pending;
static struct fw_message_record popup_saved;

static struct hb_loader_api *api(void) {return hb__runtime_api();}

static void window_publish(void)
{
    struct hb_loader_api *a=api();
    dirty=false;
    if(!shown) {
        if(a->show_window && a->show_window(&window)==0)shown=true;
    } else if(a->refresh_window) a->refresh_window(&window);
}

void icc_ui_init(void)
{
    for(int i=0;i<HB_WIN_LINES;++i){lines[i][0]=0;window.lines[i]=lines[i];}
    window.title=icc_options.name;
    window.action="STOP";
    shown=false;popup_pending=false;popup_requested=false;dq_head=dq_tail=0;
    /* Started by a decoder mode (RTTY key): the surface is the native DECODE screen, opened by the
     * loader; the app window is not shown (it stays reachable from the Apps menu entry). */
    if(!icc_launch_slot)window_publish();
}

static int on_popup_close(uint8_t *result) {(void)result;return 2;}

static void popup_restore_if_closed(void)
{
    if(popup_pending && fw_dialog_state->active_item!=FW_DIALOG_ITEM_OK) {
        fw_message_records[FW_DIALOG_RECORD_OK]=popup_saved;
        popup_pending=false;
    }
}

static void popup_show(void)
{
    volatile struct fw_dialog_item *item=&fw_dialog_items[FW_DIALOG_ITEM_OK];
    if(item->type!=1||item->message!=FW_DIALOG_RECORD_OK){popup_requested=false;return;}
    if(popup_pending||fw_dialog_state->active_item!=0)return;     /* try again next pass */
    struct fw_message_record *rec=&fw_message_records[FW_DIALOG_RECORD_OK];
    popup_saved=*rec;
    const char *row[POPUP_LINES];int n=0,i=0;
    row[n++]=popup_text;
    for(const char *t=popup_req;*t&&i<POPUP_TEXT-1;++t) {
        if(*t=='\n'){if(n==POPUP_LINES)break;popup_text[i++]=0;row[n++]=&popup_text[i];}
        else popup_text[i++]=*t;
    }
    popup_text[i]=0;
    for(int k=0;k<9;++k) {
        const char *s=k<n?row[k]:k==FW_MSG_BUTTON_RIGHT?"CLOSE":"";
        rec->en[k]=s;rec->jp[k]=s;
    }
    rec->flags=0;
    popup_pending=true;popup_requested=false;
    fw_ui_show_message_dialog(FW_DIALOG_ITEM_OK,on_popup_close,0,0);
}

void icc_ui_poll(void)
{
    struct hb_loader_api *a=api();
    uint32_t ev=a->window_event;
    if(ev) {
        a->window_event=0;
        if(ev&HB_WIN_EV_ACTION)icc_stopping=true;
        if(ev&HB_WIN_EV_HIDDEN) {
            shown=false;            /* the loader restored the stock screen */
            if(!icc_options.background)icc_stopping=true;
        }
    }
    /* ABI v6: launch_mode is loader-owned and live. A different value than the one we started
     * with means the decoder was deselected (0) or another mode was selected: a normal STOP. */
    if(icc_launch_slot && a->launch_mode!=icc_launch_slot)icc_stopping=true;
    popup_restore_if_closed();
    if(popup_requested)popup_show();
    /* DECODE text, SQ6EMM consumer semantics (705 0x2037db4c, on the main loop): one entry per
     * UI pass, nothing while the stock DECODE HOLD is on (7300 0x2039005c bit1, verified in QEMU:
     * bit0 = DECODE screen open, bit1 = HOLD). Held entries stay queued; a full queue drops new
     * text at the producer (decode_dropped). Appended on the UI thread only. */
    if(dq_tail!=dq_head && !icc_stock_decode_held()) {
        icc_stock_decode(dq[dq_tail%DECODE_Q]);
        dq_tail=dq_tail+1;
    }
}

void icc_ui_present(void)
{
    if(!dirty||!shown)return;
    uint32_t now=hb_millis();
    if((uint32_t)(now-last_publish)<PUBLISH_MS)return;
    last_publish=now;window_publish();
}

static bool our_popup_gone(void *arg) {(void)arg;return fw_dialog_state->active_item!=FW_DIALOG_ITEM_OK;}

void icc_ui_close(void)
{
    if(popup_pending) {             /* the record points into app memory: never leave it */
        hb_wait_until(our_popup_gone,0);
        popup_restore_if_closed();
    }
    struct hb_loader_api *a=api();
    if(a->hide_window)a->hide_window();
    shown=false;
}

/* ---- app task side: buffers and requests only ---- */

void icc_set_line(int row,const char *s)
{
    if(row<0||row>=HB_WIN_LINES)return;
    icc_copy(lines[row],s,HB_WIN_TEXT);dirty=true;
}
void icc_clear(void) {for(int i=0;i<HB_WIN_LINES;++i)lines[i][0]=0;dirty=true;}
void icc_print(const char *s)
{
    for(int i=0;i<HB_WIN_LINES-1;++i)icc_copy(lines[i],lines[i+1],HB_WIN_TEXT);
    icc_copy(lines[HB_WIN_LINES-1],s,HB_WIN_TEXT);dirty=true;
}
void icc_decode(const char *s)
{
    if(!s)return;
    /* MD5: the native DECODE buffer belongs to a decoder start only (the loader snapshots it at
     * the start and restores it when the ownership ends). An app started from the Apps menu
     * owns no DECODE: its decode output is dropped instead of reaching the native buffer. */
    if(!icc_launch_slot){++icc_diag.decode_dropped;return;}
    if(dq_head-dq_tail>=DECODE_Q){++icc_diag.decode_dropped;return;}   /* UI behind or HOLD: drop */
    icc_copy(dq[dq_head%DECODE_Q],s,DECODE_TEXT);
    dq_head=dq_head+1;
}

/* ICAP contract: the radio's own message window; ICAP_E_BUSY while one is pending. */
int icc_popup(const char *text)
{
    if(!text)return ICAP_E_ARG;
    if(popup_requested||popup_pending||fw_dialog_state->active_item!=0)return ICAP_E_BUSY;
    icc_copy(popup_req,text,POPUP_TEXT);
    popup_requested=true;
    return 0;
}

void icc_fault(const char *s,int error)
{
    icc_diag.last_error=error;
    if(icc_popup(s)==ICAP_E_BUSY)icc_print(s);
}
