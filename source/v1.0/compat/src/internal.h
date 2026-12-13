/* SPDX-License-Identifier: MIT; Copyright (c) 2026 IZ0IEN. */
#ifndef ICAP_COMPAT_INTERNAL_H
#define ICAP_COMPAT_INTERNAL_H
#include "icap_compat.h"
#include "hb/abi.h"
extern struct icap_compat_diagnostics icc_diag;
extern bool icc_stopping;
enum { ICC_APP_IDLE, ICC_APP_STARTING, ICC_APP_RUNNING, ICC_APP_STOPPING, ICC_APP_EXITED,
       ICC_APP_KILLED, ICC_APP_RELEASED };     /* contract 7.2 */
extern volatile uint32_t icc_app_state;
extern struct hb_loader_api *hb__runtime_api(void);
extern uint32_t icc_launch_slot;          /* compat.c: decoder mode slot that started the app, 0 = none */
void icc_rpc_begin(void);                  /* task.c RPC gate: enter, or park if the kill is decided */
void icc_rpc_end(void);
extern struct icap_compat_options icc_options;
void icc_copy(char *out, const char *in, unsigned capacity);
void icc_ui_init(void);
void icc_ui_poll(void);
void icc_ui_present(void);
void icc_ui_close(void);
void icc_clear(void);
void icc_print(const char *text);
void icc_set_line(int row,const char *text);
void icc_decode(const char *text);
bool icc_stock_decode_held(void);
unsigned icc_stock_cw_pitch(void);
int icc_popup(const char *text);
void icc_fault(const char *text,int error);
void icc_audio_change(bool demo);
int icc_audio_start(void);
void icc_audio_close(void);
int icc_audio_read(int16_t *out,int capacity);
void icc_poll(void);
int icc_task_run(int (*entry)(const struct icap_svc *), uint32_t stack_bytes);
uint32_t icc_task_stack_used(void);
void icc_task_stack_bounds(uint32_t *lo, uint32_t *hi);
uint32_t icc_task_id(void);
bool icc_stock_verify(void);
int icc_stock_radio(struct icap_radio *rs);
int icc_stock_clock(struct icap_time *t);
void icc_stock_decode(const char *text);
int icc_file_open(const char *name,int mode);
int icc_file_read(int fd,void *buf,uint32_t len);
int icc_file_write(int fd,const void *buf,uint32_t len);
int icc_file_close(int fd);
int icc_file_remove(const char *name,int flags);
void icc_files_close(void);
#endif
