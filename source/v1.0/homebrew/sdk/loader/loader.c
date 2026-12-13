/* Homebrew loader: the part of the SDK that is flashed once, appended to body.bin.
 *
 * Entry points, patched into the stock firmware by build.py:
 *
 *   hb_menu_action -- the "Homebrew Apps" row in SET > SD Card (a type-3 settings row; the
 *                     firmware calls it with no arguments on tap). Lists C:\homebrew\*.BIN and
 *                     opens the app picker: a borrowed stock list screen (see below).
 *   hb_idle_hook   -- replaces main_idle_loop's `bl civ_tx_pump`: runs civ_tx_pump as before,
 *                     puts the borrowed screen back once the picker is left, then runs the
 *                     resident app's idle_hook, if it set one (see hb/abi.h).
 *   hb_input_hook  -- replaces main_idle_loop's `bl ui_input_poll_tick`: runs it as before
 *                     unless the resident app has grabbed input (api->input_grab).
 *   hb_audio_hook  -- replaces ssif0_rx_pump_dx_rec's `bl ssif_rx0L_ring_push36` (tick ISR):
 *                     queues the RX-audio block as before, then hands it to the app's
 *                     audio_hook, if set.
 *
 *   hb_spec_gate/hb_spec_count/hb_spec_read (v5) -- replace the three calls of the DECODE
 *                     screen's audio-spectrum path (0x2002120c, 0x20020e34, 0x20020e4c): while
 *                     api->spectrum_decoder is set they feed the stock 1:8 decimator and FFT from
 *                     the DX_REC L queue through a private cursor, otherwise they tail-call the
 *                     stock functions with the registers untouched.
 *
 * The picker. The firmware has no free list screen, so we borrow PLAYER SET (screen 0x63,
 * category 0x40, one stock row, deep in the voice-recorder menus): while the picker is up, its
 * category's row list, its title and its saved cursor are ours; the idle hook restores all
 * three the first pass after the user leaves the screen. Each app is one type-3 row whose
 * catalog record lives in the confirmed-unused padding gap build.py reserves; all of them share
 * hb_app_row_action, which finds the tapped row in fw_list_cursor.
 */
#include <stdbool.h>

#include "hb/abi.h"
#include "hb/appmeta.h"
#include <stddef.h>
#include "hb/firmware.h"

#define APPS_DIR            "C:\\homebrew"
#define MAX_APPS            14          /* catalog slots build.py reserves */
#define APP_CATALOG_FIRST   0x882       /* 0x881 is the Homebrew Apps row itself */
#define PICKER_SCREEN       0x63
#define PICKER_CATEGORY     0x40
#define NAME_MAX            13          /* 8.3 + NUL */

/* SET-style list screens: the enter callback rebuilds the rows from the registry
 * (settings_list_builder(0) 0x2003e5f0) and then tail-calls 0x200175d4; notes/ui-menu.md. */
#define fw_list_screen_enter    FW_FN(0x20057010, void, (void))
#define fw_list_page_fill       FW_FN(0x20042f3c, void, (void))  /* render cb of SET lists */

static int hb_show_window(const struct hb_window *w);
static void hb_refresh_window(const struct hb_window *w);
static void hb_hide_window(void);

static struct hb_loader_api g_api = {
    .abi_version = HB_ABI_VERSION,
    .fw_build = HB_FW_142,
    .idle_hook = 0,
    .input_grab = 0,
    .audio_hook = 0,
    .spectrum_decoder = 0,
    .show_window = hb_show_window,
    .refresh_window = hb_refresh_window,
    .hide_window = hb_hide_window,
    .window_event = 0,
};

static uint32_t g_scratch[9];           /* the open RPCs' 36-byte scratch argument */

/* ---- file loading ----------------------------------------------------------------------- */

static int g_handle;
static int32_t g_read_actual;

/* Make instruction fetch see freshly written code (ARMv7 sequence, upstream correction carried
 * in MD5, CHECKPOINT_CACHE_COHERENCY_PROVENANCE): clean every D-cache line of the range to the
 * point of unification first, DSB so all cleans complete, then invalidate every I-cache line of
 * the range, invalidate the branch predictor, and DSB + ISB. The MD4 loop interleaved clean and
 * invalidate per line with no DSB in between. The L2C-310 is unified (PoU), so no outer
 * maintenance is needed for instruction fetch; the experimental PL310 framebuffer change is not
 * part of this. */
static void cache_sync(uint32_t start, uint32_t len)
{
    uint32_t a0 = start & ~31u, end = start + len;
    for (uint32_t a = a0; a < end; a += 32)
        __asm__ volatile("mcr p15, 0, %0, c7, c11, 1" :: "r"(a) : "memory");   /* DCCMVAU */
    __asm__ volatile("dsb" ::: "memory");
    for (uint32_t a = a0; a < end; a += 32)
        __asm__ volatile("mcr p15, 0, %0, c7, c5, 1" :: "r"(a) : "memory");    /* ICIMVAU */
    __asm__ volatile("mcr p15, 0, %0, c7, c5, 6\n\tdsb\n\tisb" :: "r"(0) : "memory"); /* BPIALL */
}

/* Read the whole file into HB_APP_REGION in chunks, so no single file RPC has to move up to
 * 1 MB. Returns the length, or -1 on an error or a file bigger than the region. */
#define READ_CHUNK          0x10000u

static uint8_t g_probe;

static int32_t load_file(const char *path)
{
    if (fw_rpc_wait(fw_file_open(path, 0, &g_handle, g_scratch), FW_RPC_ERR_SELECT) != 0)
        return -1;
    uint32_t total = 0;
    int32_t result = -1;
    for (;;) {
        uint32_t want = HB_APP_REGION_SIZE - total;
        if (want > READ_CHUNK)
            want = READ_CHUNK;
        if (want == 0) {                /* region full: anything left means too big */
            g_read_actual = 0;
            if (fw_rpc_wait(fw_file_read(g_handle, &g_probe, 1, &g_read_actual),
                            FW_RPC_ERR_SELECT) == 0 && g_read_actual == 0)
                result = (int32_t)total;
            break;
        }
        g_read_actual = 0;
        if (fw_rpc_wait(fw_file_read(g_handle, (void *)(HB_APP_REGION + total), want,
                                     &g_read_actual), FW_RPC_ERR_SELECT) != 0 ||
            g_read_actual < 0)          /* negative errno, per the wrapper */
            break;
        total += (uint32_t)g_read_actual;
        if ((uint32_t)g_read_actual < want) {           /* short read: end of file */
            result = (int32_t)total;
            break;
        }
    }
    fw_rpc_wait(fw_file_close(g_handle, 0), FW_RPC_ERR_SELECT);
    return result;
}

/* mode_slot: 0 = started from the Apps menu, 1..4 = decoder mode slot + 1 (ABI v6 launch_mode). */
static void run_app(const char *path, uint32_t mode_slot)
{
    if (g_api.idle_hook)
        return;                         /* an app is resident; don't load over it */
    g_api.launch_mode = mode_slot <= HB_META_MODES ? mode_slot : 0;

    int32_t len = load_file(path);
    if (len < (int32_t)sizeof(struct hb_app_header) || len > (int32_t)HB_APP_REGION_SIZE)
        return;

    const struct hb_app_header *h = (const struct hb_app_header *)HB_APP_REGION;
    if (h->magic != HB_APP_MAGIC || h->abi_version < HB_ABI_MIN_APP || h->abi_version > HB_ABI_VERSION)
        return;
    if (h->entry < HB_APP_REGION + sizeof *h || h->entry >= HB_APP_REGION + (uint32_t)len ||
        (h->entry & 3))
        return;
    if (h->image_end < HB_APP_REGION + (uint32_t)len ||
        h->image_end > HB_APP_REGION + HB_APP_REGION_SIZE)
        return;

    cache_sync(HB_APP_REGION, (uint32_t)len);
    ((hb_app_entry_fn)h->entry)(&g_api);
}

/* ---- listing C:\homebrew ---------------------------------------------------------------- */

static char g_names[MAX_APPS][NAME_MAX];        /* file names, e.g. "HELLO.BIN" */
static char g_labels[MAX_APPS][NAME_MAX];       /* row labels, e.g. "HELLO" */
static uint32_t g_sizes[MAX_APPS];              /* file sizes from the directory */
static int g_app_count;
static char g_dirent_name[0x14];
static struct fw_dirent g_dirent;

static char upper(char c)
{
    return c >= 'a' && c <= 'z' ? (char)(c - 'a' + 'A') : c;
}

/* Is `name` "<1-8 chars>.BIN" (any case)? Returns the stem length, or 0. */
static int bin_stem_len(const char *name)
{
    int n = 0;
    while (name[n] && n < NAME_MAX)
        n++;
    if (n < 5 || n >= NAME_MAX || name[n - 4] != '.' || upper(name[n - 3]) != 'B' ||
        upper(name[n - 2]) != 'I' || upper(name[n - 1]) != 'N')
        return 0;
    return n - 4;
}

static int name_cmp(const char *a, const char *b)
{
    while (*a && upper(*a) == upper(*b))
        a++, b++;
    return upper(*a) - upper(*b);
}

static void add_app(const char *name, uint32_t size)
{
    int stem = bin_stem_len(name);
    if (!stem)
        return;
    /* Insertion sort, so the picker lists apps alphabetically. When full, keep the first
     * MAX_APPS names in that order, whatever order the directory returns them in. */
    if (g_app_count == MAX_APPS) {
        if (name_cmp(name, g_names[MAX_APPS - 1]) >= 0)
            return;
        g_app_count--;
    }
    int i = g_app_count++;
    for (; i > 0 && name_cmp(name, g_names[i - 1]) < 0; i--) {
        for (int k = 0; k < NAME_MAX; k++) {
            g_names[i][k] = g_names[i - 1][k];
            g_labels[i][k] = g_labels[i - 1][k];
        }
        g_sizes[i] = g_sizes[i - 1];
    }
    g_sizes[i] = size;
    int k = 0;
    for (; name[k]; k++)
        g_names[i][k] = name[k];
    g_names[i][k] = 0;
    for (k = 0; k < stem; k++)
        g_labels[i][k] = name[k];
    g_labels[i][k] = 0;
}

/* ---- decoder registry (M2 MODE/DECODE): optional 64-byte trailer, hb/appmeta.h ------------ */

struct hb_decoder {                     /* one registered mode; an app may own up to 4 */
    char name[6];
    uint8_t radio_mode;                 /* HB_RMODE_* */
    uint8_t app;                        /* index into g_names */
    uint8_t slot;                       /* index in the app's own mode table (icap_mode order) */
    uint8_t background;
    uint8_t rf_activate;                /* HB_RF_NONE or RF mode index (hb/appmeta.h) */
    uint16_t rf_compat;                 /* RF modes allowed while selected (bit = mode index) */
};
#define MAX_DECODERS (MAX_APPS * HB_META_MODES)
static struct hb_decoder g_dec[MAX_DECODERS] __attribute__((used));
/* v3 DECODE title per registered decoder, parallel to g_dec ("" = default "<NAME> DECODE"); kept
 * outside struct hb_decoder so its 14-byte layout (read by the tests) is unchanged. */
static char g_dec_titles[MAX_DECODERS][HB_META_TITLE_MAX + 1] __attribute__((used));
static int g_sel;                       /* selected decoder (B2), defined with the RTTY hook */
static int g_dec_count;
static struct hb_app_meta g_meta;
static struct hb_app_ext g_ext;         /* v3 titles of the trailer being read (zero for v1/v2) */
static uint32_t g_meta_seen;            /* diagnostics: valid trailers in the last scan */
static uint32_t g_meta_rejected;        /* trailers present (magic) but invalid or unknown version */
static uint32_t g_meta_unregistered;    /* valid KEEP modes without RF declarations (menu only) */

static uint32_t crc32_ieee(const uint8_t *p, uint32_t n)
{
    uint32_t c = 0xffffffffu;
    while (n--) {
        c ^= *p++;
        for (int k = 0; k < 8; k++)
            c = (c >> 1) ^ (0xedb88320u & (0u - (c & 1u)));
    }
    return ~c;
}

static bool mode_name_valid(const char *s)
{
    unsigned n = 0;
    while (n < 4 && s[n]) {
        char c = s[n++];
        if (!((c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '_' || c == '-'))
            return false;
    }
    if (!n)
        return false;
    while (n < 6)
        if (s[n++])
            return false;               /* at most 4 chars, NUL padded */
    return true;
}

static bool meta_valid(const struct hb_app_meta *m, uint32_t size)
{
    if (m->magic != HB_META_MAGIC ||
        (m->version != HB_META_VERSION && m->version != HB_META_VERSION_V1 &&
         m->version != HB_META_VERSION_V3) ||
        m->length != sizeof *m ||
        m->image_len + sizeof *m + (m->version == HB_META_VERSION_V3 ? sizeof g_ext : 0) != size ||
        m->image_len < sizeof(struct hb_app_header) || (m->flags & ~HB_META_FLAGS) ||
        crc32_ieee((const uint8_t *)m, offsetof(struct hb_app_meta, crc32)) != m->crc32)
        return false;
    bool end = false;
    for (int i = 0; i < HB_META_MODES; i++) {
        const struct hb_mode_decl *d = &m->modes[i];
        uint16_t compat = m->rf_compat[i];
        uint8_t act = m->rf_activate[i];
        if (m->version == HB_META_VERSION_V1 && (compat || act))
            return false;               /* v1: these bytes were reserved, must be zero */
        if (!d->name[0]) {              /* unused: all zero, and no used entry after it */
            const uint8_t *z = (const uint8_t *)d;
            for (unsigned k = 0; k < sizeof *d; k++)
                if (z[k])
                    return false;
            if (compat || act)
                return false;
            end = true;
            continue;
        }
        if (m->version != HB_META_VERSION_V1) {
            if ((compat & ~HB_RF_VALID) ||
                (act != HB_RF_NONE && (act > 15 || !(compat & (1u << act)))))
                return false;           /* activation mode must be one of the compatible ones */
            if (d->radio_mode == HB_RMODE_USBD &&
                !((compat == 0 || compat == (1u << HB_RF_USBD)) &&
                  (act == HB_RF_NONE || act == HB_RF_USBD)))
                return false;           /* USB-D decoders: original semantics only */
        }
        if (end || !mode_name_valid(d->name) || d->flags ||
            (d->radio_mode != HB_RMODE_KEEP && d->radio_mode != HB_RMODE_USBD))
            return false;
        for (int j = 0; j < i; j++) {   /* names unique within the app */
            int k = 0;
            while (k < 6 && m->modes[j].name[k] == d->name[k])
                k++;
            if (k == 6)
                return false;
        }
    }
    return true;
}

/* Read len bytes at offset off of path into dst; true if all were read. */
static bool read_at(const char *path, uint32_t off, void *dst, uint32_t len)
{
    if (fw_rpc_wait(fw_file_open(path, 0, &g_handle, g_scratch), FW_RPC_ERR_SELECT) != 0)
        return false;
    bool ok = false;
    for (uint32_t b = 0; b < len; b++)
        ((uint8_t *)dst)[b] = 0;
    g_read_actual = 0;
    if (fw_rpc_wait(fw_file_seek(g_handle, off, 0, &g_read_actual), FW_RPC_ERR_SELECT) == 0) {
        g_read_actual = 0;
        ok = fw_rpc_wait(fw_file_read(g_handle, dst, len, &g_read_actual),
                         FW_RPC_ERR_SELECT) == 0 && g_read_actual == (int32_t)len;
    }
    fw_rpc_wait(fw_file_close(g_handle, 0), FW_RPC_ERR_SELECT);
    return ok;
}

/* v3 extension: crc, reserved zero, titles printable ASCII, NUL terminated and padded, set only
 * for used modes. */
static bool ext_valid(const struct hb_app_ext *e, const struct hb_app_meta *m)
{
    if (e->reserved || crc32_ieee((const uint8_t *)e, offsetof(struct hb_app_ext, crc32)) != e->crc32)
        return false;
    for (int i = 0; i < HB_META_MODES; i++) {
        const char *t = e->title[i];
        unsigned n = 0;
        while (n < HB_META_TITLE_MAX && t[n]) {
            if (t[n] < 0x20 || t[n] > 0x7e)
                return false;
            n++;
        }
        for (unsigned k = n; k < sizeof e->title[i]; k++)
            if (t[k])
                return false;           /* unterminated or not NUL padded */
        if (n && !m->modes[i].name[0])
            return false;               /* title for an unused mode */
    }
    return true;
}

/* Reads only the file tail (trailer, and the 128-byte v3 extension before it); never loads or
 * runs the app. */
static bool read_meta(int i)
{
    static char path[sizeof APPS_DIR + NAME_MAX + 1];
    uint32_t size = g_sizes[i];
    for (unsigned b = 0; b < sizeof g_ext; b++)
        ((uint8_t *)&g_ext)[b] = 0;
    if (size < sizeof(struct hb_app_header) + sizeof g_meta)
        return false;
    int k = 0;
    for (const char *p = APPS_DIR; *p; p++)
        path[k++] = *p;
    path[k++] = '\\';
    for (const char *p = g_names[i]; *p; p++)
        path[k++] = *p;
    path[k] = 0;
    /* One open/seek/read per app, as in MD4: the last 192 bytes (v3 extension + trailer) when the
     * file is big enough, else only the 64-byte trailer. */
    static uint8_t tail[sizeof(struct hb_app_ext) + sizeof(struct hb_app_meta)];
    uint32_t n = size >= sizeof(struct hb_app_header) + sizeof tail ? sizeof tail : sizeof g_meta;
    if (!read_at(path, size - n, tail, n))
        return false;
    for (unsigned b = 0; b < sizeof g_meta; b++)
        ((uint8_t *)&g_meta)[b] = tail[n - sizeof g_meta + b];
    if (g_meta.magic != HB_META_MAGIC)
        return false;                   /* no trailer: an ordinary app */
    if (!meta_valid(&g_meta, size)) {
        g_meta_rejected++;
        return false;
    }
    if (g_meta.version == HB_META_VERSION_V3) {
        if (n != sizeof tail) {         /* cannot happen for a valid v3 size; be strict anyway */
            g_meta_rejected++;
            return false;
        }
        for (unsigned b = 0; b < sizeof g_ext; b++)
            ((uint8_t *)&g_ext)[b] = tail[b];
        if (!ext_valid(&g_ext, &g_meta)) {
            for (unsigned b = 0; b < sizeof g_ext; b++)
                ((uint8_t *)&g_ext)[b] = 0;
            g_meta_rejected++;
            return false;
        }
    }
    return true;
}

static void scan_decoders(void)
{
    g_dec_count = 0;
    g_meta_seen = g_meta_rejected = g_meta_unregistered = 0;
    for (int i = 0; i < g_app_count; i++) {
        if (!read_meta(i))
            continue;
        g_meta_seen++;
        for (int m = 0; m < HB_META_MODES && g_meta.modes[m].name[0]; m++) {
            if (g_dec_count == MAX_DECODERS)
                return;
            struct hb_decoder *d = &g_dec[g_dec_count++];
            for (unsigned c = 0; c < sizeof d->name; c++)
                d->name[c] = g_meta.modes[m].name[c];
            d->radio_mode = g_meta.modes[m].radio_mode;
            d->app = (uint8_t)i;
            d->slot = (uint8_t)m;
            d->background = (g_meta.flags & HB_META_BACKGROUND) != 0;
            for (unsigned c = 0; c < sizeof g_dec_titles[0]; c++)
                g_dec_titles[g_dec_count - 1][c] = g_ext.title[m][c];
            if (d->radio_mode == HB_RMODE_USBD) {   /* SQ6EMM: switch to USB-D, stay only there */
                d->rf_compat = 1u << HB_RF_USBD;
                d->rf_activate = HB_RF_USBD;
            } else if (g_meta.version == HB_META_VERSION_V1 || !g_meta.rf_compat[m]) {
                g_dec_count--;          /* KEEP without RF declarations: Apps menu only */
                g_meta_unregistered++;
            } else {
                d->rf_compat = g_meta.rf_compat[m];
                d->rf_activate = g_meta.rf_activate[m];
            }
        }
    }
}

static void scan_apps(void)
{
    int dir;
    g_app_count = 0;
    if (fw_rpc_wait(fw_dir_open(APPS_DIR, &dir, g_scratch), FW_RPC_ERR_SELECT) != 0)
        return;
    g_dirent.name = g_dirent_name;
    g_dirent.next_pos = 0;
    for (int guard = 0; guard < 512; guard++) {     /* never trust the end marker alone */
        g_dirent.pos = g_dirent.next_pos;
        g_dirent.name_len = sizeof g_dirent_name;
        g_dirent_name[0] = 0;
        if (fw_rpc_wait(fw_dir_read(dir, &g_dirent), FW_RPC_ERR_SELECT) != 0)
            break;                                  /* end of directory (or an error) */
        g_dirent_name[sizeof g_dirent_name - 1] = 0;
        if (g_dirent.kind == FW_DIRENT_FILE && g_dirent.size >= sizeof(struct hb_app_header) &&
            g_dirent.size <= HB_APP_REGION_SIZE)
            add_app(g_dirent_name, g_dirent.size);
    }
    fw_rpc_wait(fw_dir_close(dir), FW_RPC_ERR_SELECT);
    scan_decoders();
    if (!g_api.idle_hook)
        g_sel = 0;                      /* indices changed: a pending selection is void */
}

/* ---- the picker screen ------------------------------------------------------------------ */

static uint32_t g_rows[MAX_APPS];
enum { BORROW_NONE, BORROW_PICKER, BORROW_WINDOW };
static int g_borrow;                    /* what the borrowed screen shows right now */
static struct {
    uint32_t count;
    const uint32_t *list;
    const char *title_en, *title_jp;
    uint32_t saved_cursor;
} g_stock;

static const char g_title[] = "HOMEBREW APPS";
static const char g_no_apps[] = "No apps in \\homebrew";

/* ---- native app window (v5): texts live here, never in the app ------------------------- */

#define WIN_ROWS        (HB_WIN_LINES + 1)
static bool g_win_registered;           /* the resident app has a window */
static char g_win_title[HB_WIN_TEXT];
static char g_win_text[HB_WIN_LINES][HB_WIN_TEXT];
static char g_win_action[HB_WIN_TEXT];
static const char g_blank[] = " ";

static void copy_text(char *dst, const char *src)
{
    int k = 0;
    if (src)
        for (; src[k] && k < HB_WIN_TEXT - 1; k++)
            dst[k] = src[k];
    dst[k] = 0;
}

static int decoder_from_picker(int app);    /* M2 MODE/DECODE section */

static void hb_app_row_action(void)
{
    unsigned i = fw_list_cursor;
    if (i >= (unsigned)g_app_count)
        return;
    char path[sizeof APPS_DIR + NAME_MAX];
    int k = 0;
    for (const char *s = APPS_DIR "\\"; *s; s++)
        path[k++] = *s;
    for (const char *s = g_names[i]; *s; s++)
        path[k++] = *s;
    path[k] = 0;
    if (decoder_from_picker((int)i))
        return;                         /* a registered decoder: routed like the MODE cycle */
    run_app(path, 0);
}

static void hb_window_action_row(void)
{
    if (g_win_registered)
        g_api.window_event |= HB_WIN_EV_ACTION;
}

static void set_row(int i, void (*action)(void), int (*query)(uint8_t *), const char *label)
{
    volatile struct fw_settings_item *it = &fw_settings_catalog[APP_CATALOG_FIRST + i];
    it->action = action;
    it->query = query;
    it->flags = FW_ITEM_FLAGS_PLAIN;
    it->en = label;
    it->jp = label;
    g_rows[i] = 3u | ((uint32_t)(APP_CATALOG_FIRST + i) << 16);
}

static void borrow_restore(void)
{
    volatile struct fw_settings_category *cat = &fw_settings_registry[PICKER_CATEGORY];
    volatile struct fw_screen_descriptor *d = &fw_screen_descriptors[PICKER_SCREEN - 0x13];
    cat->count = g_stock.count;
    cat->list = g_stock.list;
    d->title_en = g_stock.title_en;
    d->title_jp = g_stock.title_jp;
    fw_saved_cursor(PICKER_CATEGORY) = g_stock.saved_cursor;
    g_borrow = BORROW_NONE;
}

/* Swap our rows and title into PLAYER SET and open it (see the file comment). */
static void borrow_open(int kind, const char *title, int rows)
{
    volatile struct fw_settings_category *cat = &fw_settings_registry[PICKER_CATEGORY];
    volatile struct fw_screen_descriptor *d = &fw_screen_descriptors[PICKER_SCREEN - 0x13];
    g_stock.count = cat->count;
    g_stock.list = cat->list;
    g_stock.title_en = d->title_en;
    g_stock.title_jp = d->title_jp;
    g_stock.saved_cursor = fw_saved_cursor(PICKER_CATEGORY);

    cat->list = g_rows;
    cat->count = (uint32_t)rows;
    d->title_en = title;
    d->title_jp = title;
    fw_saved_cursor(PICKER_CATEGORY) = 0;
    g_borrow = kind;

    fw_operating_mode_change_dispatch(PICKER_SCREEN);
}

static int window_rows(void)
{
    for (int i = 0; i < HB_WIN_LINES; i++)       /* labels stay pointed at our buffers */
        set_row(i, FW_PLACEHOLDER_ACTION, FW_PLACEHOLDER_QUERY, g_win_text[i]);
    if (!g_win_action[0])
        return HB_WIN_LINES;
    set_row(HB_WIN_LINES, hb_window_action_row, 0, g_win_action);
    return WIN_ROWS;
}

static void window_store(const struct hb_window *w)
{
    copy_text(g_win_title, w->title);
    for (int i = 0; i < HB_WIN_LINES; i++) {
        copy_text(g_win_text[i], w->lines[i]);
        if (!g_win_text[i][0])
            copy_text(g_win_text[i], g_blank);  /* an empty label would not render the row */
    }
    copy_text(g_win_action, w->action);
}

/* UI thread only (app coroutine or menu action). */
static int hb_show_window(const struct hb_window *w)
{
    if (!w)
        return -1;
    window_store(w);
    g_win_registered = true;
    g_api.window_event &= ~HB_WIN_EV_HIDDEN;
    if (g_borrow != BORROW_NONE && fw_current_screen == PICKER_SCREEN) {
        /* Started from the picker (or shown again): same borrowed screen, so swap the rows
         * and title in place and rebuild the list -- no new dispatch, no extra stack level. */
        volatile struct fw_settings_category *cat = &fw_settings_registry[PICKER_CATEGORY];
        volatile struct fw_screen_descriptor *d = &fw_screen_descriptors[PICKER_SCREEN - 0x13];
        cat->count = (uint32_t)window_rows();
        cat->list = g_rows;
        d->title_en = g_win_title;
        d->title_jp = g_win_title;
        fw_list_cursor = 0;
        g_borrow = BORROW_WINDOW;
        fw_list_screen_enter();
        return 0;
    }
    if (g_borrow != BORROW_NONE)
        return -1;
    borrow_open(BORROW_WINDOW, g_win_title, window_rows());
    return 0;
}

/* Texts change in loader memory; the list reads its labels when it renders, so a redraw of
 * the current page is enough while the window is on screen. */
static void hb_refresh_window(const struct hb_window *w)
{
    if (!w || !g_win_registered)
        return;
    window_store(w);
    if (g_borrow == BORROW_WINDOW && fw_current_screen == PICKER_SCREEN) {
        /* The screen's own render callback (settings_list_page_fill, descriptor +0) refills
         * the 4 visible slots from the row labels. Neither 0x200175d4 nor the enter callback
         * redraws changed labels (emulator TICK test). Cursor and page are left alone. */
        fw_list_page_fill();
    }
}

static void hb_hide_window(void)
{
    g_win_registered = false;
    g_win_action[0] = 0;
    if (g_borrow == BORROW_WINDOW)
        window_rows();          /* no action row any more; the stock screen returns on EXIT */
}

void hb_menu_action(void)
{
    if (g_borrow != BORROW_NONE)
        return;
    if (g_api.idle_hook) {      /* resident app: tapping the menu shows its window again */
        if (g_win_registered) {
            g_api.window_event &= ~HB_WIN_EV_HIDDEN;
            borrow_open(BORROW_WINDOW, g_win_title, window_rows());
        }
        return;
    }

    scan_apps();
    int rows = g_app_count;
    for (int i = 0; i < g_app_count; i++)
        set_row(i, hb_app_row_action, 0, g_labels[i]);
    if (rows == 0) {
        set_row(0, FW_PLACEHOLDER_ACTION, FW_PLACEHOLDER_QUERY, g_no_apps);
        rows = 1;
    }
    borrow_open(BORROW_PICKER, g_title, rows);
}

/* ---- M2 MODE/DECODE: RTTY-key decoder cycle (B2) and MENU DECODE icon (B3) ------------------
 * Command-table handlers (dispatcher 0x2002ed9c, table 0x2018d9e0) whose pointers build.py
 * redirects: cmd 0x49 = every button of the MODE screen (stock 0x20031890, pointer 0x2018dc2c;
 * the tapped button group is in 0x203901f2: 0 SSB, 1 CW, 2 RTTY, 3 AM, 4 FM -- the byte SQ6EMM's
 * G 0x20374c9c tests on the 705), and cmd 55 = third MENU icon (stock 0x20034564, pointer
 * 0x2018db9c). Both run on the UI thread and fall through to stock whenever no app decoder is
 * involved: other MODE buttons, RTTY/RTTY-R toggling, the stock refusal (0x203deaac bit0), the
 * per-mode MENU icon (VOICE TX / keyer / RTTY DECODE) stay stock.
 *
 * KEEP policy (approved 2026-12-11, docs/M2_KEEP_PROPOSAL.md + owner corrections):
 *  - only decoders with RF declarations are in the cycle (USB-D ones imply {USB-D}/USB-D);
 *  - a selection sequence starts when RTTY is pressed from a non-RTTY mode with no decoder
 *    selected: that mode is the sequence's "previous mode". The sequence (and the previous mode)
 *    ends when the cycle wraps back to stock RTTY, when a decoder is deselected, or when, with no
 *    decoder selected, the radio is seen outside RTTY/RTTY-R (the user left the cycle). Starting
 *    from RTTY/RTTY-R there is no previous mode;
 *  - target RF mode of a decoder: the previous mode if compatible, else rf_activate, else the
 *    current mode if compatible; none -> the decoder is skipped;
 *  - the transition uses the stock primitives the MODE screen uses (setmode 0x200316d8 = what the
 *    message-37 handler 0x20031814 calls; DATA toggle 0x200318e0 = the DATA button's message
 *    handler), on the MODE screen, only if neither the stock refusal flag nor TX is set, and the
 *    resulting mode is read back: on mismatch the decoder is not selected, no app, no spectrum;
 *  - a selected decoder stays only while the effective RF mode is in rf_compat; leaving it
 *    deselects (the app gets a normal STOP through launch_mode). No RF mode is restored. */
#define FW_RTTY_KEY_STOCK    FW_FN(0x20031890, int, (void))
#define FW_MENU_DECODE_STOCK FW_FN(0x20034564, int, (void))
#define FW_OPEN_SCREEN       FW_FN(0x20030d44, int, (unsigned screen))  /* 705 0x20080174 */
#define FW_SETMODE           FW_FN(0x200316d8, void, (int kind, int group))
#define FW_DATA_TOGGLE       FW_FN(0x200318e0, int, (void))
#define FW_POST              FW_FN(0x2002fd44, void, (uint32_t, uint32_t, uint32_t, uint32_t))
#define FW_POST_NOP          0x2002ed94u     /* cmd-table entry 0 (mov r0,#0): stock refusal post */
#define FW_MODE_BYTE         (*(volatile uint8_t *)0x203902e8u)  /* high nibble: RF mode */
#define FW_DATA_BYTE         (*(volatile uint8_t *)0x203902e9u)  /* bit0: DATA (QEMU-verified) */
#define FW_MODE_BUTTON       (*(volatile uint8_t *)0x203901f2u)  /* tapped MODE-screen group */
#define FW_RTTY_REFUSED      ((*(volatile uint8_t *)0x203deaacu) & 1u)
#define FW_TX                ((*(volatile uint8_t *)0x203902d4u) >> 7)
#define SCREEN_MODE          2u
#define SCREEN_RTTY_DECODE   10u
#define GROUP_RTTY           2

static const uint8_t g_mode_group[8] = {0, 0, 1, 1, 2, 2, 3, 4};   /* LSB USB CW CW-R RTTY RTTY-R AM FM */

static int g_run_sel;                   /* decoder the resident app was started for; 0 = menu */
static bool g_seq;                      /* a selection sequence is open */
static uint8_t g_seq_prev = HB_RF_NONE; /* its previous RF mode (index), HB_RF_NONE = none */
static bool g_seq_in_rtty;              /* the radio has reached RTTY/RTTY-R in this sequence */
static uint32_t g_seq_t0;               /* when the sequence started (fw_tick_ms) */
#define SEQ_ENTER_MS 3000u              /* the stock RTTY switch must land within this */
static uint32_t g_sel_count, g_sel_failed, g_deselect_rf, g_picker_sel;   /* diagnostics */

static unsigned rf_now(void)
{
    unsigned n = FW_MODE_BYTE >> 4;
    return (FW_DATA_BYTE & 1u) && (n <= 1 || n >= 6) ? n + 8 : n;
}

static void seq_end(void)
{
    g_seq = false;
    g_seq_in_rtty = false;
    g_seq_prev = HB_RF_NONE;
}

static void seq_start(uint8_t prev)
{
    g_seq = true;
    g_seq_prev = prev;
    g_seq_in_rtty = (FW_MODE_BYTE >> 4) == 4 || (FW_MODE_BYTE >> 4) == 5;
    g_seq_t0 = fw_tick_ms;
}

/* Decoder name on the native DECODE screen: the title of screen 10 is the string-table entry
 * at 0x2032b040 (stock -> "RTTY DECODE" 0x2035e344, its only reference; QEMU: the title follows
 * the pointer). While an app decoder owns the DECODE the entry points at "<NAME> DECODE";
 * it is put back on deselection. The RF-mode indicator is left stock on purpose: with KEEP
 * decoders it keeps showing the real RF mode (CW/CW-R) the operator is transmitting in. */
#define FW_TITLE_RTTY_DECODE (*(const char *volatile *)0x2032b040u)
#define FW_TITLE_STOCK       0x2035e344u
#define HB_TITLE_SHOWN       11u         /* 1.42 renders at most 11 title chars (QEMU, MD5) */
static char g_dec_title[HB_META_TITLE_MAX + 1];

/* The decoder's v3 manifest title if it has one, else "<NAME> DECODE" (MD4 behaviour). */
static void title_set(const struct hb_decoder *d)
{
    if ((uint32_t)FW_TITLE_RTTY_DECODE != FW_TITLE_STOCK && FW_TITLE_RTTY_DECODE != g_dec_title)
        return;                         /* not the 1.42 table we know: leave it alone */
    unsigned k = 0;
    const char *t = g_dec_titles[d - g_dec];
    unsigned len = 0;
    while (len < HB_META_TITLE_MAX && t[len])
        len++;
    if (len && len <= HB_TITLE_SHOWN) {     /* longer: the stock renderer would truncate it */
        while (k < HB_META_TITLE_MAX && t[k]) {
            g_dec_title[k] = t[k];
            k++;
        }
    } else {
        for (int i = 0; i < 6 && d->name[i]; i++)
            g_dec_title[k++] = d->name[i];
        for (const char *s = " DECODE"; *s; s++)
            g_dec_title[k++] = *s;
    }
    g_dec_title[k] = 0;
    FW_TITLE_RTTY_DECODE = g_dec_title;
}

static void title_restore(void)
{
    if (FW_TITLE_RTTY_DECODE == g_dec_title)
        FW_TITLE_RTTY_DECODE = (const char *)FW_TITLE_STOCK;
}

static uint8_t g_saved_screen;          /* screen before the decoder's DECODE was opened */
static uint8_t g_under_mode_screen;     /* last screen seen other than MODE (UI pass), MD5 wrap */
static bool g_decode_opened;

static void decoder_deselect(void)
{
    g_sel = 0;
    g_api.launch_mode = 0;              /* a resident decoder app sees the change: normal STOP */
    seq_end();
    title_restore();
}

/* After a decoder ends: give the RTTY DECODE screen back unless it is the stock one (RTTY modes),
 * like SQ6EMM deselect() restoring the screen it saved (0x2037c35c). */
static void decode_screen_release(void)
{
    if (!g_decode_opened)
        return;
    g_decode_opened = false;
    unsigned n = FW_MODE_BYTE >> 4;
    if (fw_current_screen == SCREEN_RTTY_DECODE && n != 4 && n != 5)
        FW_OPEN_SCREEN(g_saved_screen == SCREEN_RTTY_DECODE || g_saved_screen == SCREEN_MODE ? 0 : g_saved_screen);
}

/* Drive the radio to RF mode index t with the MODE screen's own primitives; true if read back. */
static bool rf_set(unsigned t)
{
    unsigned n = t & 7u, want_data = t >> 3;
    if (rf_now() == t)
        return true;
    if (FW_RTTY_REFUSED || FW_TX || fw_current_screen != SCREEN_MODE)
        return false;                   /* stock would refuse a mode change now */
    int g = g_mode_group[n];
    if ((FW_MODE_BYTE >> 4) != n) {
        FW_SETMODE(2, g);               /* select the group (stock: last variant of it) */
        if ((FW_MODE_BYTE >> 4) != n && g_mode_group[FW_MODE_BYTE >> 4] == g && g != 3 && g != 4)
            FW_SETMODE(0, g);           /* toggle to the other variant */
    }
    if ((FW_MODE_BYTE >> 4) == n && (FW_DATA_BYTE & 1u) != want_data)
        FW_DATA_TOGGLE();
    return rf_now() == t;
}

/* Target RF mode of decoder index i (0-based) under the policy, HB_RF_NONE if none. */
static unsigned rf_target(int i)
{
    const struct hb_decoder *d = &g_dec[i];
    if (g_seq_prev != HB_RF_NONE && (d->rf_compat & (1u << g_seq_prev)))
        return g_seq_prev;
    if (d->rf_activate != HB_RF_NONE)
        return d->rf_activate;
    unsigned now = rf_now();
    return d->rf_compat & (1u << now) ? now : HB_RF_NONE;
}

/* Select the first usable decoder from index `from` (0-based): its number, 0 if none is usable,
 * -1 if the RF transition was refused or not reached (nothing selected). */
static int decoder_select_from(int from)
{
    for (int i = from; i < g_dec_count; i++) {
        unsigned t = rf_target(i);
        if (t == HB_RF_NONE)
            continue;                   /* no compatible mode reachable: skip it */
        if (!rf_set(t)) {
            g_sel_failed++;
            return -1;                  /* transition refused or not reached: no selection */
        }
        g_sel = i + 1;
        g_sel_count++;
        g_api.launch_mode = 0;          /* a resident app of the previous decoder stops */
        return g_sel;
    }
    return 0;
}

/* Homebrew Apps row of an app that owns registered decoders (RF-declared KEEP or USB-D modes):
 * the app is not started as a generic window app (launch_mode 0, borrowed list) but selected as
 * a decoder, exactly as the MODE cycle would, and decoder_supervise starts it on the native DECODE
 * with its launch_mode. First of its decoders whose RF target is reachable, with the same policy
 * as the cycle minus the sequence (no previous mode): rf_activate, else the current mode if
 * compatible. Current mode already right: back to the main screen. A mode change is made only
 * with the cycle's own path (rf_set: MODE screen, stock refusal flag, TX, read-back); if it is
 * refused or not reached nothing is selected and the key is refused as stock does.
 * Returns 0 for apps with no registered decoder (generic launch, unchanged), 1 otherwise. */
static int decoder_from_picker(int app)
{
    bool owns = false;
    for (int i = 0; i < g_dec_count; i++) {
        if (g_dec[i].app != app)
            continue;
        owns = true;
        if (g_sel)
            break;                      /* a decoder is already selected: refuse */
        unsigned t = rf_target(i);
        if (t == HB_RF_NONE)
            continue;
        if (rf_now() != t) {
            FW_OPEN_SCREEN(SCREEN_MODE);
            if (!rf_set(t)) {
                g_sel_failed++;
                break;
            }
        }
        FW_OPEN_SCREEN(0);              /* main screen: what the DECODE returns to */
        g_sel = i + 1;
        g_sel_count++;
        g_picker_sel++;
        g_api.launch_mode = 0;
        return 1;
    }
    if (!owns)
        return 0;
    FW_POST(FW_POST_NOP, 0, 0, 1);      /* no reachable RF mode / refused: stock refusal */
    return 1;
}

int hb_rtty_key(void)
{
    if (FW_MODE_BUTTON != GROUP_RTTY || !g_dec_count || FW_RTTY_REFUSED)
        return FW_RTTY_KEY_STOCK();     /* other buttons, no app decoders, stock refusal */
    if (!g_sel) {
        unsigned n = FW_MODE_BYTE >> 4;
        if (n != 4 && n != 5) {         /* from a non-RTTY mode: a new sequence starts */
            seq_start((uint8_t)rf_now());
            return FW_RTTY_KEY_STOCK(); /* stock posts the switch to RTTY (applied later) */
        }
        if (!g_seq)                     /* already in RTTY/RTTY-R: sequence without previous mode */
            seq_start(HB_RF_NONE);
        int r = n == 5 ? decoder_select_from(0) : 0;
        if (r > 0)
            return 1;                   /* RTTY-R -> first usable decoder */
        if (r < 0) {                    /* refused transition: refuse the key, as stock does */
            FW_POST(FW_POST_NOP, 0, 0, 1);
            return 2;
        }
        return FW_RTTY_KEY_STOCK();     /* RTTY -> RTTY-R (stock); no usable decoder: stock */
    }
    if (FW_TX) {                        /* while transmitting: refuse, as stock does */
        FW_POST(FW_POST_NOP, 0, 0, 1);
        return 2;
    }
    int r = decoder_select_from(g_sel); /* next decoder, whatever the current RF mode is */
    if (r > 0)
        return 1;
    if (r < 0) {                        /* refused: keep the current decoder, refuse the key */
        FW_POST(FW_POST_NOP, 0, 0, 1);
        return 2;
    }
    decoder_deselect();                 /* past the last one: back to normal RTTY */
    /* MD5: the cycle closes on RTTY, not on whatever variant the stock key would land on (from
     * CW the stock key lands on the last variant used, RTTY-R after a cycle, so RTTY was never
     * reachable again: MD4 defect). The same MODE-screen path as a decoder selection; if it is
     * refused or not reached, the stock key decides. */
    if (rf_set(4)) {                    /* leave the MODE screen as the stock key does: back to */
        FW_OPEN_SCREEN(g_under_mode_screen);    /* the screen it was opened over (the DECODE) */
        return 1;
    }
    return FW_RTTY_KEY_STOCK();
}

/* TX MEM (cmd 133, stock 0x20013fa8, pointer 0x2018de0c) on the reused RTTY DECODE opens the
 * RTTY MEMORY screen (12), whose RT1..RT8 transmit RTTY memories. While an app decoder owns the
 * DECODE the softkey is refused exactly like a stock refusal (post of entry 0, beep path);
 * nothing in the TX path, the memories or the keyer is touched, and with no app decoder the
 * stock handler runs unchanged. Not greyed out: the native softkey-disable mechanism is not
 * known (no reverse engineering for it). Other DECODE softkeys are compatible and stay stock:
 * HOLD, CLR (127), EXPD/SET (129), page <1>/<2> (125), LOG, LOG VIEW, ADJ (RTTY-only setting). */
#define FW_TX_MEM_STOCK      FW_FN(0x20013fa8, int, (void))
#define FW_DECODE_CLR        FW_FN(0x20013e5c, int, (void))  /* stock CLR softkey (cmd 127) */
/* What that softkey posts (handler 0x20013e2c: text reset 0x200136d8, counter +0x5ec, redraw
 * flag). The post is deferred, so on the first DECODE open the boot banner (0x20013718 ->
 * 0x20013704, " **** RTTY Encode/Decode Monitor ****") could still be shown, or the app's
 * first lines cleared. Run synchronously on the UI thread, with the softkey's own guard
 * (0x2039005d nonzero: CLR refused). */
#define FW_DECODE_CLR_NOW    FW_FN(0x20013e2c, int, (void))
#define FW_DECODE_CLR_BUSY   (*(volatile uint8_t *)0x2039005du)
static uint32_t g_txmem_refused;        /* diagnostics */

static bool app_owns_decode(void)
{
    return g_sel && g_run_sel == g_sel && g_api.idle_hook;
}

int hb_decode_txmem(void)
{
    if (app_owns_decode()) {
        g_txmem_refused++;
        FW_POST(FW_POST_NOP, 0, 0, 1);
        return 2;
    }
    return FW_TX_MEM_STOCK();
}

int hb_menu_decode(void)
{
    if (app_owns_decode())
        return FW_OPEN_SCREEN(SCREEN_RTTY_DECODE);     /* the app decoder's native DECODE */
    return FW_MENU_DECODE_STOCK();
}

/* Native DECODE text buffer ownership (MD5). The stock RTTY DECODE ring at 0x20397166 (1.42,
 * verified on the disassembly): chars [0, 757), attributes [757, 1514), u16 write index at +0x5ea
 * (wraps at 757), +0x5ec clear generation (stock CLR increments it), +0x5ed and +0x5ee line-state
 * bytes (stock clear zeroes both; append keeps the "last was CR" flag in +0x5ee). The UI model
 * (0x2003b298) copies exactly chars, attributes, +0x5ea and +0x5ec on every refresh, so there is
 * no other scroll or display index to keep; byte 0x203902d7 bit 6 asks for that refresh (stock
 * append and CLR set it). An app decoder owns the buffer from its start to the end of the
 * ownership (no decoder selected and none running): the snapshot is taken once, before the first
 * CLR, kept across decoder-to-decoder transitions and repeated starts, and written back (content
 * byte for byte, generation advanced: see decode_snapshot_restore) when the ownership ends (with the HOLD bit, which the stock CLR at app start clears), after the app is gone (idle_hook NULL), so no queued app text
 * can reach the restored buffer: the runtime appends only from the app's own idle hook. The
 * stock demodulator, its settings, the HOLD flag and TX memories are not touched. Concurrent
 * native RTTY decoding during an app's ownership is not supported (its text would be dropped
 * by the restore); no ICAP decoder runs in RTTY/RTTY-R. */
#define DEC_BUF             ((volatile uint8_t *)0x20397166u)
#define DEC_BUF_SNAP_LEN    0x5efu      /* chars + attributes + index + 0x5ec..0x5ee */
#define DEC_BUF_GEN         0x5ecu      /* clear generation: advanced, never restored */
#define DEC_REFRESH         (*(volatile uint8_t *)0x203902d7u)
#define DEC_FLAGS           (*(volatile uint8_t *)0x2039005cu)   /* bit1 HOLD (bit0 screen open) */
static uint8_t g_dec_snap[DEC_BUF_SNAP_LEN];
static uint8_t g_dec_snap_hold;         /* HOLD bit at snapshot time (the stock CLR clears it) */
static bool g_dec_snap_valid;
static uint32_t g_snap_taken, g_snap_restored;  /* diagnostics */

static void decode_snapshot_take(void)
{
    if (g_dec_snap_valid)
        return;                         /* ownership continues: keep the native original */
    for (uint32_t i = 0; i < DEC_BUF_SNAP_LEN; i++)
        g_dec_snap[i] = DEC_BUF[i];
    g_dec_snap_hold = DEC_FLAGS & 2u;
    g_dec_snap_valid = true;
    g_snap_taken++;
}

static void decode_snapshot_restore(void)
{
    if (!g_dec_snap_valid)
        return;
    /* Content and its append state come back byte for byte: chars, attributes, write index
     * (+0x5ea), CR/LF state (+0x5ed) and "last was CR" (+0x5ee). The clear generation (+0x5ec)
     * is never restored: the DECODE line layout (0x2009f4f4) keeps its own line table and resets
     * it when the generation changes, which the stock CLR signals by incrementing it. Putting the
     * old value back made the next CLR reproduce a value the renderer had already seen (ABA):
     * it then laid out a freshly cleared buffer with the previous session's line table and the
     * display stopped updating (MD5 RC1 defect, found by test_hb_decoder_launch). So, exactly
     * like the stock CLR: content first, then generation + 1 (uint8, wraps 255 -> 0), then the
     * stock refresh request. Everything runs on the UI thread, which is also where the stock
     * renderer and its model copy (0x2003b298) run, so no partial state can be observed; the
     * volatile accesses keep the order. */
    for (uint32_t i = 0; i < DEC_BUF_SNAP_LEN; i++)
        if (i != DEC_BUF_GEN)
            DEC_BUF[i] = g_dec_snap[i];
    DEC_FLAGS = (uint8_t)((DEC_FLAGS & ~2u) | g_dec_snap_hold);
    g_dec_snap_valid = false;
    DEC_BUF[DEC_BUF_GEN] = (uint8_t)(DEC_BUF[DEC_BUF_GEN] + 1u);   /* publish: new generation */
    DEC_REFRESH |= 0x40u;                                           /* stock refresh request */
    g_snap_restored++;
}

/* UI thread, every pass (hb_idle_hook). */
static void decoder_supervise(void)
{
    if (fw_current_screen != SCREEN_MODE)
        g_under_mode_screen = fw_current_screen;
    if (g_seq && !g_sel) {              /* validity of the open sequence (no decoder selected) */
        unsigned n = FW_MODE_BYTE >> 4;
        if (n == 4 || n == 5)
            g_seq_in_rtty = true;
        else if (g_seq_in_rtty || rf_now() != g_seq_prev ||
                 (uint32_t)(fw_tick_ms - g_seq_t0) > SEQ_ENTER_MS)
            seq_end();                  /* left RTTY/RTTY-R, changed elsewhere, or never got there */
    }
    if (g_sel && !(g_dec[g_sel - 1].rf_compat & (1u << rf_now()))) {
        g_deselect_rf++;                /* incompatible RF mode: deselect, app STOP */
        decoder_deselect();
    }
    if (g_api.idle_hook) {
        if (g_run_sel && g_run_sel != g_sel)
            g_api.launch_mode = 0;      /* deselected or switched: the runtime stops (ABI v6) */
        return;
    }
    if (g_run_sel) {                    /* the decoder app ended */
        if (g_run_sel == g_sel)
            decoder_deselect();         /* it ended by itself: the decoder goes with it */
        g_run_sel = 0;
        if (!g_sel) {
            decode_snapshot_restore();  /* ownership ended: the native buffer comes back */
            decode_screen_release();
        }
        return;
    }
    if (!g_sel || g_borrow != BORROW_NONE)
        return;
    const struct hb_decoder *d = &g_dec[g_sel - 1];
    char path[sizeof APPS_DIR + NAME_MAX];
    int k = 0;
    for (const char *s = APPS_DIR "\\"; *s; s++)
        path[k++] = *s;
    for (const char *s = g_names[d->app]; *s; s++)
        path[k++] = *s;
    path[k] = 0;
    g_run_sel = g_sel;
    /* Clean DECODE before the app starts (its runtime may append a first line, e.g. a credit,
     * during the start itself): stock CLR action, drops the boot RTTY banner and old text. */
    decode_snapshot_take();             /* before any change to the native buffer */
    if (!FW_DECODE_CLR_BUSY)
        FW_DECODE_CLR_NOW();
    run_app(path, (uint32_t)d->slot + 1);
    if (!g_api.idle_hook) {             /* load or header check failed: no decoder */
        g_run_sel = 0;
        decoder_deselect();
        decode_snapshot_restore();      /* nothing ran: give the native buffer back */
        return;
    }
    if (!g_decode_opened) {
        g_saved_screen = fw_current_screen;
        g_decode_opened = true;
    }
    title_set(d);
    FW_OPEN_SCREEN(SCREEN_RTTY_DECODE);
}

/* ---- native audio spectrum (v5) ------------------------------------------------------- */

/* DX_REC L queue (CHECKPOINT_PCM_PRODUCER: base 0x203fbdc0, 8 x 36 int16, writer u8 at +0x240,
 * stock reader at +0x241). We only read the payload and the writer. */
#define SPEC_QUEUE          ((const volatile int16_t *)0x203fbdc0u)
#define SPEC_WRITER         (*(volatile uint8_t *)0x203fc000u)
#define SPEC_BLOCK          36

static volatile uint32_t g_spec_cursor;
static volatile uint32_t g_spec_armed;
/* Diagnostics for the B4 continuity check (read with the VM stopped, so both counters belong to
 * the same instant): blocks pushed by the producer, blocks read through the private cursor, and
 * re-syncs of the cursor. Producer - reads - pending = blocks lost (overrun) since arming. */
static volatile uint32_t g_diag_blocks, g_diag_spec_reads, g_diag_spec_syncs;

/* Nonzero while the app wants the scope. The first call after it turns on syncs the private
 * cursor to the writer, so the scope starts from fresh audio and never replays old blocks. */
int hb_spec_active(void)
{
    if (!g_api.spectrum_decoder) {
        g_spec_armed = 0;
        return 0;
    }
    if (!g_spec_armed) {
        g_spec_cursor = SPEC_WRITER & 7u;
        g_spec_armed = 1;
        g_diag_spec_syncs++;
    }
    return 1;
}

uint32_t hb_spec_count_private(void)
{
    return (SPEC_WRITER - g_spec_cursor) & 7u;
}

void hb_spec_read_private(int16_t *dst)
{
    uint32_t c = g_spec_cursor & 7u;
    const volatile int16_t *src = SPEC_QUEUE + c * SPEC_BLOCK;
    for (int i = 0; i < SPEC_BLOCK; i++)
        dst[i] = src[i];
    g_spec_cursor = (c + 1u) & 7u;
    g_diag_spec_reads++;
}

/* The three wrappers keep r0-r3 for the stock tail call (signatures differ per site). */
__attribute__((naked)) void hb_spec_gate(void)
{
    __asm__ volatile(
        "push {r0-r3, ip, lr}\n\t"
        "bl hb_spec_active\n\t"
        "cmp r0, #0\n\t"
        "pop {r0-r3, ip, lr}\n\t"
        "movne r0, #2\n\t"            /* RTTY class: keep the scope running */
        "bxne lr\n\t"
        "ldr pc, =0x200130a0\n\t"       /* stock mode classifier */
        ".ltorg");
}

__attribute__((naked)) void hb_spec_count(void)
{
    __asm__ volatile(
        "push {r0-r3, ip, lr}\n\t"
        "bl hb_spec_active\n\t"
        "cmp r0, #0\n\t"
        "pop {r0-r3, ip, lr}\n\t"
        "ldreq pc, =0x2005fd10\n\t"     /* stock count(reader) */
        "b hb_spec_count_private\n\t"
        ".ltorg");
}

__attribute__((naked)) void hb_spec_read(void)
{
    __asm__ volatile(
        "push {r0-r3, ip, lr}\n\t"
        "bl hb_spec_active\n\t"
        "cmp r0, #0\n\t"
        "pop {r0-r3, ip, lr}\n\t"
        "ldreq pc, =0x2005fd60\n\t"     /* stock read(dst, reader) */
        "b hb_spec_read_private\n\t"
        ".ltorg");
}

/* RTTY mark/space marker lines of the DECODE scope (call sites 0x2009fc64/0x2009fc78, x 38 and
 * 66, line routine 0x200ad26c). Like SQ6EMM's 0x2037c400 on the 705: skipped while an app decoder
 * feeds the scope (they mark the RTTY tones, meaningless for a CW or other decoder), otherwise a
 * tail call with r0-r3 untouched, so the stock RTTY DECODE draws them as always. */
__attribute__((naked)) void hb_spec_marker(void)
{
    __asm__ volatile(
        "push {r0-r3, ip, lr}\n\t"
        "bl hb_spec_marker_skip\n\t"
        "cmp r0, #0\n\t"
        "pop {r0-r3, ip, lr}\n\t"
        "bxne lr\n\t"
        "ldr pc, =0x200ad26c\n\t"     /* stock line routine */
        ".ltorg");
}

/* Scope window (owner decision 2026-12-11 22:15: full resolution, centred on the decoder's tone).
 * The stock RTTY scope shows FFT bins 325..429 of 1024 at 6 kHz (1.90-2.52 kHz, centre 2210 Hz;
 * 705 analogue: the 2210 constant SQ6EMM replaces at 0x20063370). The two bounds are immediates
 * at 0x20020cc4 (movw r5,#325) and 0x20020d6c (movw r0,#429), each replaced by a BL to a thunk
 * that loads the same register. With an app decoder feeding the scope and the radio in CW/CW-R,
 * the 105 bins are centred on the radio's CW PITCH (0x203de73c, live: turning MULTI moves the
 * window; at 600 Hz: bins 50..154, 293-902 Hz). Otherwise exactly 325/429. */
uint32_t hb_spec_bin_lo_c(void)
{
    if (!g_api.spectrum_decoder)
        return 325;
    unsigned n = FW_MODE_BYTE >> 4;
    unsigned p = *(volatile uint16_t *)0x203de73cu;
    if ((n != 2 && n != 3) || p < 300 || p > 900)
        return 325;
    return (p * 1024u + 3000u) / 6000u - 52u;
}

__attribute__((naked)) void hb_spec_bin_lo(void)
{
    __asm__ volatile(
        "push {r0-r3, ip, lr}\n\t"
        "bl hb_spec_bin_lo_c\n\t"
        "mov r5, r0\n\t"             /* replaces movw r5,#325 */
        "pop {r0-r3, ip, lr}\n\t"
        "bx lr");
}

__attribute__((naked)) void hb_spec_bin_hi(void)
{
    __asm__ volatile(
        "push {r1-r3, ip, lr}\n\t"
        "bl hb_spec_bin_lo_c\n\t"
        "add r0, r0, #104\n\t"       /* replaces movw r0,#429 (= 325 + 104) */
        "pop {r1-r3, ip, lr}\n\t"
        "bx lr");
}

int hb_spec_marker_skip(void)
{
    return g_api.spectrum_decoder != 0;
}

/* Decoder registry at boot, like SQ6EMM: one directory scan (trailers only) once the card is
 * readable, retried every 10 s at most 6 times; the Apps menu rescans whenever it opens. */
static bool g_boot_scanned;
static uint8_t g_boot_tries;
static uint32_t g_boot_next = 5000;

void hb_idle_hook(void)
{
    fw_civ_tx_pump();
    if (!g_boot_scanned && g_borrow == BORROW_NONE && !g_api.idle_hook &&
        (int32_t)(fw_tick_ms - g_boot_next) >= 0) {
        scan_apps();
        g_boot_scanned = g_app_count > 0 || ++g_boot_tries >= 6;
        g_boot_next = fw_tick_ms + 10000;
    }
    if (g_borrow != BORROW_NONE && fw_current_screen != PICKER_SCREEN) {
        if (g_borrow == BORROW_WINDOW)
            g_api.window_event |= HB_WIN_EV_HIDDEN;
        borrow_restore();
    }
    decoder_supervise();
    void (*hook)(void) = g_api.idle_hook;
    if (hook)
        hook();
    else {
        g_api.input_grab = 0;           /* no app, no grab -- whatever the app left behind */
        g_api.audio_hook = 0;
        g_api.spectrum_decoder = 0;
        g_api.window_event = 0;
        if (g_win_registered)
            hb_hide_window();
    }
}

/* Runs in the tick ISR (see hb/abi.h). The stock push first, so the firmware's own reader
 * sees exactly what it always did. */
void hb_audio_hook(const int16_t *block)
{
    fw_ssif_rx0L_ring_push36(block);
    g_diag_blocks++;
    void (*hook)(const int16_t *, uint32_t) = g_api.audio_hook;
    if (hook)
        hook(block, 36);
}

void hb_input_hook(void)
{
    if (!g_api.input_grab) {
        fw_ui_input_poll_tick();
        return;
    }
    /* Grabbed: the firmware sees no touch or key activity. Keep the key scanner's shadow
     * equal to the live bits, so keys held or released meanwhile don't turn into presses
     * once the grab ends. */
    for (int k = FW_FP_KEYS_FIRST; k <= FW_FP_KEYS_LAST; k++)
        fw_fp_latched[k] = fw_fp_regs[k];
}

/* Checkpoint 3B: called ONLY from settings flags consumer 0x20041430, after its
 * catalog-sentinel check. r1 still points at the original {type,pad,u16 val}
 * row. Return the full val * 5 in r0 for the unchanged catalog address math.
 * No frame, flags or callee-saved registers touched. The consumer already saved
 * its caller's LR and returns with pop {...,pc}; the BL's LR is disposable. */
__attribute__((naked)) void hb_catalog_flags_index(void)
{
    __asm__ volatile("ldrh r0, [r1, #2]\n\t"
                     "add r0, r0, r0, lsl #2\n\t"
                     "bx lr");
}

/* ---- RTX task-table extension (M2 A5, approved 2026-12-11; QEMU only) -------------------------
 * The stock 1.42 kernel is configured for 11 user tasks (os_maxtaskrun, 0x2033602c) and all 11
 * slots are taken by Icom tasks, so a resident app task needs a 12th slot. build.py repoints the
 * kernel literal references to os_active_TCB (10) and to the TCB pool (3) at the two arrays below
 * and raises os_maxtaskrun 11 -> 12 and mp_tcb_size 0x248 -> 0x27c. Nothing else in the kernel
 * changes: OS_PRIVCNT, the default stack pool, the idle TCB and every stock priority stay as shipped.
 * Both arrays live in the flat loader image (loader.ld emits .bss), so they exist and are zero when
 * the body is loaded, before rt_sys_init runs; rt_sys_init itself clears the table and formats the
 * pool (rt_init_box: 12-byte header + 12 x 52-byte TCB blocks). Never touched by loader code. */
#define HB_RTX_TASKS    12u
#define HB_RTX_TCB_SIZE 52u
__attribute__((used, aligned(8))) void *hb_rtx_active_tcb[HB_RTX_TASKS];
__attribute__((used, aligned(8))) uint32_t hb_rtx_tcb_pool[(12u + HB_RTX_TASKS * HB_RTX_TCB_SIZE) / 4u];
