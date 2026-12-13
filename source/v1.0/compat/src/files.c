/* SPDX-License-Identifier: MIT; Copyright (c) 2026 IZ0IEN.
 * SD RPC wrappers, AAPCS ARM, UI/app coroutine only. Stock 1.42 evidence:
 * 20023eac writes via 200bc6fc(handle,src,n,&actual), then wait(req,0x46).
 * 20023198 deletes via 200bc4ec(path,scratch36), same wait.
 * 20023f44 creates with 0x8601. Existing files are explicitly removed before
 * creation to implement ICAP truncate semantics without guessing flag bits.
 */
#include "internal.h"
#include "hb/firmware.h"
#define stock_write FW_FN(0x200bc6fc,int,(int,const void *,uint32_t,int32_t *))
#define stock_remove FW_FN(0x200bc4ec,int,(const char *,void *))
static struct {
    int handle;bool used,write,virtual_file;
    unsigned position,length;
    char text[48];
} files[4];

/* Kill safety (M2, demonstrated by tests/test_kill_io.py): a posted stock file RPC keeps pointers
 * to app memory (path, buffer, &actual on the app stack, scratch) until the SD dispatch task (stock
 * task 6) completes it, whether or not the caller still exists. So the app task is never
 * terminated between posting a request and the end of its wait: icc_rpc_begin() sets
 * the RPC gate (task.c) atomically before the post, or parks the task if the kill is already
 * decided; wait_request() clears it after the wait. The supervisor terminates only when clear. */
static int wait_request(int req)
{
    int rc = fw_rpc_wait(req, FW_RPC_ERR_SELECT);
    icc_rpc_end();
    return rc;
}
#define RPC(post) (icc_rpc_begin(), wait_request(post))
static int fail(int e) { ++icc_diag.io_errors;icc_diag.last_error=e;return e; }
static int path(char out[96],const char *name,int flags)
{
    if (!name || !*name || *name=='@') return ICAP_E_NAME;
    unsigned n=0,dot=0,base=0,ext=0;
    while(name[n]) {
        unsigned char c=(unsigned char)name[n++];
        if (n>12) return ICAP_E_NAME;
        if (c=='.') { if(dot || !base)return ICAP_E_NAME;dot=1;continue; }
        if (!((c>='A'&&c<='Z')||(c>='a'&&c<='z')||(c>='0'&&c<='9')||c=='_'||c=='-')) return ICAP_E_NAME;
        if(dot)++ext;else ++base;
    }
    if(base>8 || ext>3 || (dot&&!ext))return ICAP_E_NAME;
    const char *prefix=(flags&ICAP_O_ROOT) ? "C:" : (flags&ICAP_O_RADIO) ? "C:\\IC-7300" : icc_options.app_directory;
    unsigned at=0;while(prefix[at]&&at<80){out[at]=prefix[at];++at;}
    if(prefix[at])return ICAP_E_NAME;
    out[at++]='\\';for(unsigned i=0;i<n;++i)out[at++]=name[i];out[at]=0;
    return 0;
}
static bool eq(const char *a,const char *b) {while(*a&&*a==*b){++a;++b;}return *a==*b;}

int icc_file_open(const char *name,int mode)
{
    if (!name || mode&~(ICAP_O_WRITE|ICAP_O_ROOT|ICAP_O_RADIO))return fail(ICAP_E_ARG);
    int fd=-1;for(int i=0;i<4;++i)if(!files[i].used){fd=i;break;}
    if(fd<0)return fail(ICAP_E_NOFD);
    /* Virtual files (ICAP README). Only data verified on the 7300 is exposed:
     *  @FREQ   f=<Hz> rx=main trv=0   (get_frequency 0x200623bc; one receiver, no transverter)
     *  @MYCALL the radio's MY CALL (g_my_call_text 0x203de53c, 10 bytes, space padded)
     *  @MYLOC  empty line: the 7300 has no position source ("empty = no valid position")
     *  @MODECFG mode=<NAME> sub=- pskr=0 [pitch=<Hz>] gen=<n>, decoder-mode start only
 * Everything else (@MODECFG outside a decoder-mode start, @CLOCK, @TX, @SPOT, ...) is
     * rejected with ICAP_E_NAME, exactly as firmware without the feature does. */
    if (*name=='@') {
        if(mode!=ICAP_O_READ)return fail(ICAP_E_NAME);
        char *t=files[fd].text;unsigned at=0;
        if(eq(name,"@FREQ") && !icap_compat_is_demo()) {
            struct icap_radio r;
            int rc=icc_stock_radio(&r);if(rc)return fail(rc);
            char reversed[10];unsigned n=0;uint32_t hz=r.freq_hz;
            do {reversed[n++]=(char)('0'+hz%10);hz/=10;}while(hz);
            t[at++]='f';t[at++]='=';
            while(n)t[at++]=reversed[--n];
            for(const char *q=" rx=main trv=0";*q;)t[at++]=*q++;
        } else if(eq(name,"@MYCALL")) {
            const volatile char *call=(const volatile char *)0x203de53cu;
            unsigned n=10;while(n&&(call[n-1]==' '||call[n-1]==0))--n;
            for(unsigned i=0;i<n;++i){char c=call[i];if(c<0x21||c>0x7e)return fail(ICAP_E_IO);t[at++]=c;}
        } else if(eq(name,"@MYLOC")) {
            /* no position on this radio: empty line by contract */
        } else if(eq(name,"@MODECFG") && icc_launch_slot) {
            /* Only for an app started by a decoder mode (ICAP README). The 7300 has no
             * DECODE > SET per mode: sub=-, pskr=0 (no network for PSKReporter on this radio).
             * pitch=<Hz> is an extra field of this port: the radio's CW PITCH (0x203de73c,
             * the value the MULTI knob sets), read at every open; gen changes with it. Apps
             * that do not know the field ignore it (parse by name, README). */
            static uint32_t gen=1,last_pitch;
            unsigned pitch=icc_stock_cw_pitch();
            if(pitch!=last_pitch){if(last_pitch)++gen;last_pitch=pitch;}
            const char *m=icc_options.modes[icc_launch_slot-1].name;
            for(const char *q="mode=";*q;)t[at++]=*q++;
            for(unsigned i=0;m[i]&&i<4;++i)t[at++]=m[i];
            for(const char *q=" sub=- pskr=0";*q;)t[at++]=*q++;
            if(pitch) {
                for(const char *q=" pitch=";*q;)t[at++]=*q++;
                t[at++]=(char)('0'+pitch/100);t[at++]=(char)('0'+pitch/10%10);t[at++]=(char)('0'+pitch%10);
            }
            for(const char *q=" gen=";*q;)t[at++]=*q++;
            char r[10];unsigned n=0;uint32_t g=gen;
            do{r[n++]=(char)('0'+g%10);g/=10;}while(g);
            while(n)t[at++]=r[--n];
        } else return fail(ICAP_E_NAME);
        t[at++]='\n';t[at]=0;
        files[fd].length=at;files[fd].position=0;
        files[fd].used=files[fd].virtual_file=true;files[fd].write=false;
        return fd;
    }
    char full[96];int rc=path(full,name,mode);if(rc)return fail(rc);
    uint32_t scratch[9]={0};int handle=-1;
    if(mode&ICAP_O_WRITE) {
        int existing=-1;
        if(RPC(fw_file_open(full,0,&existing,scratch))==0) {
            if(RPC(fw_file_close(existing,0)))return fail(ICAP_E_IO);
            if(RPC(stock_remove(full,scratch)))return fail(ICAP_E_IO);
        }
    }
    rc=RPC(fw_file_open(full,(mode&ICAP_O_WRITE)?0x8601:0,&handle,scratch));
    if(rc || handle<0)return fail(ICAP_E_IO);
    files[fd].handle=handle;files[fd].used=true;files[fd].virtual_file=false;
    files[fd].write=(mode&ICAP_O_WRITE)!=0;
    return fd;
}
int icc_file_read(int fd,void *buf,uint32_t len)
{
    if(fd<0||fd>=4||!files[fd].used||files[fd].write||(!buf&&len))return fail(ICAP_E_ARG);
    if(!len)return 0;
    if(files[fd].virtual_file) {
        unsigned left=files[fd].length-files[fd].position;
        if(len>left)len=left;
        for(unsigned i=0;i<len;++i)((char *)buf)[i]=files[fd].text[files[fd].position++];
        return (int)len;
    }
    int32_t actual=0;
    int rc=RPC(fw_file_read(files[fd].handle,buf,len,&actual));
    if(rc||actual<0||(uint32_t)actual>len)return fail(ICAP_E_IO);
    return actual;
}
int icc_file_write(int fd,const void *buf,uint32_t len)
{
    if(fd<0||fd>=4||!files[fd].used||!files[fd].write||(!buf&&len))return fail(ICAP_E_ARG);
    if(!len)return 0;
    int32_t actual=0;
    int rc=RPC(stock_write(files[fd].handle,buf,len,&actual));
    if(rc||actual<0||(uint32_t)actual>len)return fail(ICAP_E_IO);
    return actual;
}
int icc_file_close(int fd)
{
    if(fd<0||fd>=4||!files[fd].used)return fail(ICAP_E_ARG);
    int handle=files[fd].handle;files[fd].used=false;
    if(files[fd].virtual_file)return 0;
    return RPC(fw_file_close(handle,0)) ? fail(ICAP_E_IO) : 0;
}
int icc_file_remove(const char *name,int flags)
{
    if(flags&~(ICAP_O_ROOT|ICAP_O_RADIO))return fail(ICAP_E_ARG);
    char full[96];int rc=path(full,name,flags);if(rc)return fail(rc);
    uint32_t scratch[9]={0};
    return RPC(stock_remove(full,scratch)) ? fail(ICAP_E_IO) : 0;
}
void icc_files_close(void) {for(int i=0;i<4;++i)if(files[i].used)icc_file_close(i);}
