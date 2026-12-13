/* Optional app metadata trailer (M2, approved 2026-12-11): the last 64 bytes of an APP.BIN.
 *
 * Lets the loader learn, without loading or running an app, which decoder modes it registers for
 * the native MODE/DECODE integration (RTTY key: RTTY -> RTTY-R -> registered modes -> RTTY). The
 * mode table mirrors the original ICAP v1rc header extension (struct icap_mode_decl x 4: name of
 * up to 4 chars, radio mode keep/USB-D). The 16-byte hb_app_header and ABI v5 are unchanged: the
 * trailer is appended after the linked image, is loaded with the file into HB_APP_REGION where it
 * falls into the app's .bss (crt0 zeroes it before main), and the builder checks image_end covers
 * it. A file without a valid trailer is an ordinary app: it runs from the Apps menu and is never
 * registered as a decoder.
 *
 * Validation (all must hold, else the trailer is ignored and counted as rejected):
 *   magic == HB_META_MAGIC; version 1 or 2 (an unknown version is ignored);
 *   length == 64; image_len + 64 == file size; crc32 (IEEE, zlib.crc32) of bytes 0..59 == crc32;
 *   flags has no unknown bit; reserved all zero; modes[] used from index 0 without gaps, at most
 *   4; each used name is 1..4 chars of [A-Z0-9_-] followed by NULs, radio_mode is KEEP or USBD,
 *   mode flags 0; unused entries all zero.
 *
 * v3 (MD5): optional per-mode DECODE titles. The file is image | hb_app_ext (128) | hb_app_meta
 * (64); the trailer itself keeps the v2 layout, with version 3 and image_len + 64 + 128 == file
 * size. The extension carries its own crc32 over its bytes 0..123. Each title is printable ASCII
 * (0x20..0x7e), at most HB_META_TITLE_MAX chars, NUL terminated and NUL padded; an empty title
 * (or an unused mode) means the default "<NAME> DECODE". Builders emit v3 only when a title is
 * set, so apps without titles stay v2 and readable by MD4. */
#ifndef HB_APPMETA_H
#define HB_APPMETA_H
#include <stdint.h>

#define HB_META_MAGIC       0x314d4248u     /* "HBM1" */
#define HB_META_VERSION     2u              /* v2: rf_compat/rf_activate; v1 still read */
#define HB_META_VERSION_V1  1u
#define HB_META_VERSION_V3  3u              /* v3: v2 + hb_app_ext (DECODE titles) before it */
#define HB_META_TITLE_MAX   29u             /* chars, plus NUL = 30-byte slot */
#define HB_META_BACKGROUND  4u              /* = ICAP_FLAG_BACKGROUND */
#define HB_META_FLAGS       HB_META_BACKGROUND
#define HB_META_MODES       4               /* ICAP: up to 4 decoder modes per app */
#define HB_RMODE_KEEP       0u              /* = ICAP_RMODE_KEEP: leave the radio mode alone */
#define HB_RMODE_USBD       1u              /* = ICAP_RMODE_USBD: switch to USB-D */
#define HB_RF_NONE          0xffu
#define HB_RF_USBD          9u              /* USB + DATA */
#define HB_RF_VALID         0xc3ffu         /* modes 0..7, LSB-D, USB-D, AM-D, FM-D */

struct hb_mode_decl {                       /* = struct icap_mode_decl */
    char    name[6];                        /* 1..4 chars, NUL padded */
    uint8_t radio_mode;                     /* HB_RMODE_* */
    uint8_t flags;                          /* 0 */
};

struct hb_app_meta {
    uint32_t magic;
    uint16_t version;
    uint16_t length;                        /* 64 */
    uint32_t flags;                         /* HB_META_* */
    struct hb_mode_decl modes[HB_META_MODES];
    uint32_t image_len;                     /* file size without the trailer */
    /* v2 (v1: all zero). RF-mode rules per decoder, M2 KEEP policy (docs/M2_KEEP_PROPOSAL.md):
     * bit i of rf_compat = RF mode i allowed while the decoder stays selected, with i = stock mode
     * nibble 0..7 (LSB USB CW CW-R RTTY RTTY-R AM FM) and 8 + nibble for the DATA variants
     * (LSB-D 8, USB-D 9, AM-D 14, FM-D 15). rf_activate = mode set at selection when the
     * pre-sequence mode is not compatible, HB_RF_NONE = none. A KEEP decoder with rf_compat 0 is
     * not registered in the MODE cycle (Apps menu only); a USB-D decoder implies USB-D/USB-D. */
    uint16_t rf_compat[HB_META_MODES];
    uint8_t  rf_activate[HB_META_MODES];
    uint32_t crc32;                         /* over bytes 0..59 */
};
_Static_assert(sizeof(struct hb_app_meta) == 64, "hb_app_meta is 64 bytes");

struct hb_app_ext {                         /* v3 only: just before the trailer */
    char     title[HB_META_MODES][HB_META_TITLE_MAX + 1];
    uint32_t reserved;                      /* 0 */
    uint32_t crc32;                         /* over bytes 0..123 */
};
_Static_assert(sizeof(struct hb_app_ext) == 128, "hb_app_ext is 128 bytes");
#endif
