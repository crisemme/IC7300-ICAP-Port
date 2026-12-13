/* SPDX-License-Identifier: MIT; Copyright (c) 2026 IZ0IEN.
 * App task: the SQ6EMM execution model of the IC-705, remapped on the IC-7300 1.42 RTX.
 *
 * SQ6EMM (705 v17, 0x2037c4b4 / SVC function 0x2037c1f0) runs every app as its own RTX task:
 * it counts the used os_active_TCB slots against os_maxtaskrun, then calls the kernel's
 * rt_tsk_create(entry, prio | stack_size << 8, own_stack, arg) from SVC mode, with a 16 KB
 * stack it owns (0x20845000). The supervisor ends a task that ignores STOP with
 * osThreadTerminate ("App killed (no stop)").
 *
 * Same here, with the 7300 counterparts (verified by hand on both binaries, 2026-12-11):
 *   rt_tsk_create     705 0x202d5c54  -> 7300 0x20188174 (same TCB field writes, called by
 *                                        svcThreadCreate 0x201888f4 with (prio+4)|(size<<8))
 *   free TCB slot     705 inline loop -> 7300 0x2018763c (0 = none: the caller must check, or
 *                                        rt_tsk_create stores the TCB at os_active_TCB[-1])
 *   os_active_TCB     705 0x204b9f34  -> 7300 0x204201a4
 *   osDelay           705 0x202d47e8  -> 7300 0x20186d0c (ground truth, regression)
 *   osThreadTerminate 705 0x202d4ca0  -> 7300 0x201870fc (same wrapper: ISR check, 0x82, svc)
 * Priority: raw 1 = osPriorityIdle on this kernel (svcThreadCreate maps -3..3 to 1..7), below
 * every stock task (catalog: -2..1, raw 2..5): the app only runs when the radio is idle, as
 * SQ6EMM's "lowest-priority task".
 *
  * All four kernel entry points are Thumb code: the FW_FN addresses carry bit 0 so that
 *   BLX switches state (the even addresses executed Thumb code as ARM and never returned).
 * UI ownership is unchanged: the task never draws. Window texts, popups and DECODE text are
 * handed to the UI thread (the runtime's coroutine, one pass per main_idle_loop), which does
 * every firmware UI call exactly where the stock code does them.
 */
#include "internal.h"
#include "hb/app.h"
#include "hb/heap.h"
#include "hb/input.h"
#include "hb/firmware.h"

#define RT_TSK_CREATE     FW_FN(0x20188175, uint32_t, (void (*)(void *), uint32_t, void *, void *))
#define RT_FREE_SLOT      FW_FN(0x2018763d, uint32_t, (void))
/* os_active_TCB is read through the kernel's own literal (in rt_tsk_create's pool), so the runtime
 * follows the loader's M2 A5 relocation (stock 0x204201a4 -> loader hb_rtx_active_tcb). */
#define OS_ACTIVE_TCB     (*(void *volatile *const *)0x20188344u)
#define OS_DELAY          FW_FN(0x20186d0d, int, (uint32_t))
#define OS_THREAD_TERMINATE FW_FN(0x201870fd, int, (void *))
#define APP_PRIO_RAW      1u
#define KILL_AFTER_MS     3000u                 /* STOP ignored this long: terminate */
#define STACK_PAINT       0x51ac7300u
#define RTX_STACK_MAGIC   0xE25A2EA5u          /* RTX v4 MAGIC_WORD */

static volatile uint32_t task_done, task_result;
static int (*task_entry)(const struct icap_svc *);
static uint32_t tid;
static uint32_t *stack_lo, *stack_hi;
/* Contract 7.2: explicit app lifecycle, written only here, on the UI thread (icc_task_run and
 * ui_pass). Readers: diagnostics, tests, runtime services. Never inferred from idle_hook. */
volatile uint32_t icc_app_state = ICC_APP_IDLE;
static void set_state(uint32_t st)
{
    icc_app_state = st;
    icc_diag.app_state = st;
    if (st != ICC_APP_RUNNING)          /* contract 7.1: the scope only while RUNNING */
        hb__runtime_api()->spectrum_decoder = 0;
}
static uint32_t stop_since, kill_since;
/* RPC gate: one word, bit0 = the app task is inside a stock file RPC, bit1 = kill decided.
 * Changed only with LDREX/STREX (__atomic, SEQ_CST): the task enters with a compare-and-swap
 * 0 -> ACTIVE (impossible once KILL is set), the supervisor sets KILL with an atomic OR that also
 * returns whether a request is pending. "Block new requests" and "is one pending" are thus a
 * single atomic step on each side, without relying on priorities or on a single core. */
#define RPC_ACTIVE        1u
#define RPC_KILL          2u
static volatile uint32_t rpc_gate;
static bool rpc_stuck_reported;
#define RPC_DRAIN_MS      10000u                /* in-flight RPC not done after the kill deadline */
static bool stack_overflow;

/* Runs in SVC mode (dispatched by the kernel's SVC handler through ip, like every stock
 * CMSIS wrapper): check for a free slot first, as SQ6EMM does, then create. */
__attribute__((used))
uint32_t icc_svc_create(void (*task)(void *), uint32_t prio_stksz, void *stk, void *argv)
{
    if (!RT_FREE_SLOT())
        return 0;
    return RT_TSK_CREATE(task, prio_stksz, stk, argv);
}

__attribute__((naked, target("thumb")))
static uint32_t call_svc_create(void (*task)(void *), uint32_t prio_stksz, void *stk, void *argv)
{
    (void)task; (void)prio_stksz; (void)stk; (void)argv;
    __asm__ volatile(
        "push {r4, lr}\n\t"
        "ldr.w ip, 1f\n\t"
        "svc 0\n\t"
        "pop {r4, pc}\n\t"
        ".align 2\n"
        "1: .word icc_svc_create");
}

/* App task: called before every stock file RPC. Once the kill is decided the task may not post a
 * new request: it parks here, outside any RPC, and is terminated on the next UI pass. */
void icc_rpc_begin(void)
{
    uint32_t expected = 0;
    while (!__atomic_compare_exchange_n(&rpc_gate, &expected, RPC_ACTIVE, false,
                                        __ATOMIC_SEQ_CST, __ATOMIC_SEQ_CST)) {
        if (expected & RPC_KILL)
            for (;;)
                OS_DELAY(1000);
        expected = 0;
    }
}

void icc_rpc_end(void)
{
    __atomic_fetch_and(&rpc_gate, ~RPC_ACTIVE, __ATOMIC_SEQ_CST);
}

static void app_task(void *arg)
{
    (void)arg;
    task_result = (uint32_t)task_entry(icap_compat_services());
    task_done = 1;
    for (;;)
        OS_DELAY(1000);         /* parked until the UI thread terminates it */
}

uint32_t icc_task_stack_used(void)
{
    if (!stack_lo)
        return 0;
    /* rt_init_stack stores RTX's MAGIC_WORD at the bottom of every task stack (1.42: literal at
     * 0x201877b0); the paint starts above it. A clobbered magic word means the stack overflowed. */
    if (stack_lo[0] != RTX_STACK_MAGIC) {
        if (!stack_overflow) {
            stack_overflow = true;
            icc_fault("App stack overflow", ICAP_E_IO);
        }
        return (uint32_t)((char *)stack_hi - (char *)stack_lo);
    }
    uint32_t *p = stack_lo + 1;
    while (p < stack_hi && *p == STACK_PAINT)
        ++p;
    return (uint32_t)((char *)stack_hi - (char *)p);
}

void icc_task_stack_bounds(uint32_t *lo, uint32_t *hi)
{
    *lo = (uint32_t)stack_lo;
    *hi = (uint32_t)stack_hi;
}

uint32_t icc_task_id(void) {return tid;}

static void terminate(void)
{
    if (!tid)
        return;
    void *tcb = OS_ACTIVE_TCB[tid - 1];
    if (tcb)
        OS_THREAD_TERMINATE(tcb);
    tid = 0;
}

/* One UI-thread pass: everything that touches the firmware UI happens here. */
static bool ui_pass(void *arg)
{
    (void)arg;
    icc_poll();
    if (task_done) {
        set_state(ICC_APP_EXITED);
        return true;
    }
    if (icc_stopping) {
        if (icc_app_state == ICC_APP_RUNNING)
            set_state(ICC_APP_STOPPING);
        uint32_t now = hb_millis();
        if (!stop_since)
            stop_since = now ? now : 1;
        else if ((uint32_t)(now - stop_since) >= KILL_AFTER_MS) {
            /* atomic: block new requests and learn whether one is still pending */
            if (__atomic_fetch_or(&rpc_gate, RPC_KILL, __ATOMIC_SEQ_CST) & RPC_ACTIVE) {
                /* a request still points into app memory: let it end */
                if (!kill_since)
                    kill_since = now ? now : 1;
                else if ((uint32_t)(now - kill_since) >= RPC_DRAIN_MS && !rpc_stuck_reported) {
                    rpc_stuck_reported = true;      /* never release memory under a live request */
                    icc_fault("App stuck in file I/O", ICAP_E_IO);
                }
                return false;
            }
            icc_fault("App killed (no stop)", ICAP_E_IO);
            set_state(ICC_APP_KILLED);
            task_result = (uint32_t)ICAP_E_IO;
            return true;
        }
    }
    return false;
}

int icc_task_run(int (*entry)(const struct icap_svc *), uint32_t stack_bytes)
{
    stack_bytes = (stack_bytes + 7u) & ~7u;
    if (stack_bytes < 4096u || stack_bytes > 0xfff8u)  /* TCB stack size is a u16 (TCB+38) */
        return ICAP_E_ARG;
    uint8_t *mem = hb_malloc(stack_bytes + 8u);
    if (!mem)
        return ICAP_E_IO;
    stack_lo = (uint32_t *)(((uintptr_t)mem + 7u) & ~(uintptr_t)7u);
    stack_hi = stack_lo + stack_bytes / 4u;
    for (uint32_t *p = stack_lo; p < stack_hi; ++p)
        *p = STACK_PAINT;
    task_entry = entry;
    task_done = 0;
    stop_since = kill_since = 0;
    __atomic_store_n(&rpc_gate, 0, __ATOMIC_SEQ_CST);
    rpc_stuck_reported = false;
    stack_overflow = false;
    set_state(ICC_APP_STARTING);
    tid = call_svc_create(app_task, APP_PRIO_RAW | (stack_bytes << 8), stack_lo, 0);
    if (!tid) {
        icc_fault("No free RTX task slot", ICAP_E_IO);
        hb_free(mem);
        stack_lo = stack_hi = 0;
        set_state(ICC_APP_RELEASED);
        set_state(ICC_APP_IDLE);
        return ICAP_E_IO;
    }
    {   /* RUNNING; a decoder start re-enables the scope that set_state(STARTING) cleared */
        bool scope = hb__runtime_api()->spectrum_decoder || icc_launch_slot;
        set_state(ICC_APP_RUNNING);
        if (scope && !icc_stopping)
            hb__runtime_api()->spectrum_decoder = 1;
    }
    hb_wait_until(ui_pass, 0);
    terminate();                /* parked or runaway: the TCB and the stack go back */
    __atomic_store_n(&rpc_gate, 0, __ATOMIC_SEQ_CST);   /* UI thread may use the RPC again */
    icc_poll();                 /* last UI work (texts, popup restore) on the UI thread */
    icc_diag.stack_used = icc_task_stack_used();
    hb_free(mem);
    stack_lo = stack_hi = 0;
    set_state(ICC_APP_RELEASED);        /* TCB, stack, RPC gate released; files/audio/UI next */
    return (int)task_result;
}
