// See splash.h. A picture is replaced in this order: keep what is there, note what will be ours, write. So after a
// power cut the next run still knows which of the two is on the card, and never keeps our own picture as the old one.
#include <dirent.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/stat.h>
#include <unistd.h>
#include <zlib.h>
#include "install.h"
#include "splash.h"

#define PATHMAX 512
#define SCREEN_W 720                             // the panel stands upright
#define SCREEN_H 1280
#define LOGO_W 308
#define LOGO_H 350
#define LOGO_SIZE (LOGO_W * LOGO_H * 4u)

#define KEPT DATA_DIR "/splash"
#define PATCHES "atmosphere/exefs_patches"
#define OUR_PATCH PATCHES "/gen2ui"

static void at(char *out, const char *root, const char *rel) { snprintf(out, PATHMAX, "%s/%s", root, rel); }
static bool there(const char *path) { struct stat st; return stat(path, &st) == 0; }

static uint8_t *load(const char *path, size_t *n) {
    FILE *f = fopen(path, "rb");
    if (!f) return NULL;
    fseek(f, 0, SEEK_END); long l = ftell(f); fseek(f, 0, SEEK_SET);
    uint8_t *d = l >= 0 && l <= 64 << 20 ? malloc(l ? l : 1) : NULL;
    if (d && fread(d, 1, l, f) != (size_t)l) { free(d); d = NULL; }
    fclose(f);
    *n = d ? (size_t)l : 0;
    return d;
}

// Next to it first, then renamed: a half-written file never has the real name.
static bool store(const char *path, const void *d, size_t n) {
    char part[PATHMAX + 8];
    snprintf(part, sizeof part, "%s.part", path);
    FILE *f = fopen(part, "wb");
    if (!f) return false;
    bool ok = fwrite(d, 1, n, f) == n;
    ok = fclose(f) == 0 && ok;
    if (ok) { remove(path); ok = rename(part, path) == 0; }
    if (!ok) remove(part);
    return ok;
}

static void make_kept(const char *root) {
    static const char *const DIRS[] = {"switch", DATA_DIR, KEPT};
    char path[PATHMAX];
    for (int i = 0; i < 3; i++) { at(path, root, DIRS[i]); mkdir(path, 0777); }
}

// The picture of a theme as 32-bit pixels; NULL when it is damaged.
static uint8_t *unpack(const Theme *t, int which) {
    uLongf n = which == SPLASH_LOGO ? LOGO_W * LOGO_H * 3 : SCREEN_W * SCREEN_H * 3, got = n;
    uint8_t *d = malloc(n);
    if (d && (uncompress(d, &got, t->splash[which], t->splash_n[which]) != Z_OK || got != n)) { free(d); d = NULL; }
    return d;
}

// ---- hekate: a 32-bit BMP of its own ----
#define BMP_HEAD 54
#define BMP_SIZE (BMP_HEAD + SCREEN_W * SCREEN_H * 4u)

static uint8_t *make_bmp(const uint8_t *rgb) {
    uint8_t *b = calloc(1, BMP_SIZE);
    if (!b) return NULL;
    memcpy(b, "BM", 2);
    wr32le(b + 2, BMP_SIZE); wr32le(b + 10, BMP_HEAD); wr32le(b + 14, 40);
    wr32le(b + 18, SCREEN_W); wr32le(b + 22, SCREEN_H);
    b[26] = 1; b[28] = 32;
    wr32le(b + 34, SCREEN_W * SCREEN_H * 4u);
    for (int y = 0; y < SCREEN_H; y++) {         // the last row first
        const uint8_t *s = rgb + (SCREEN_H - 1 - y) * SCREEN_W * 3;
        uint8_t *d = b + BMP_HEAD + y * SCREEN_W * 4;
        for (int x = 0; x < SCREEN_W; x++, s += 3, d += 4) { d[0] = s[2]; d[1] = s[1]; d[2] = s[0]; d[3] = 255; }
    }
    return b;
}

typedef struct { char file[PATHMAX], old[PATHMAX], note[PATHMAX]; bool noted, exists, ours; } Hekate;

// False when a file that is there cannot be read: then nobody knows whose picture it is, and what is kept must stay.
static bool hekate_look(Hekate *h, const char *root, Sha1Fn sha1) {
    size_t n;
    uint8_t sha[20], *d;
    memset(h, 0, sizeof *h);
    at(h->file, root, "bootloader/bootlogo.bmp"); at(h->old, root, KEPT "/bootlogo.bmp"); at(h->note, root, KEPT "/hekate.bin");
    uint8_t *note = load(h->note, &n);
    h->noted = note && n == 20;
    h->exists = there(h->file);
    bool ok = note || !there(h->note);
    if (h->noted && (d = load(h->file, &n))) {
        sha1(sha, d, n);
        h->ours = !memcmp(sha, note, 20);
        free(d);
    } else if (h->noted && h->exists) ok = false;
    free(note);
    return ok;
}

static bool hekate_set(const char *root, const uint8_t *rgb, Sha1Fn sha1) {
    Hekate h;
    char dir[PATHMAX];
    size_t n;
    uint8_t sha[20], *d;
    at(dir, root, "bootloader");
    if (!there(dir)) return false;               // no hekate on this card
    if (!hekate_look(&h, root, sha1)) return false;
    uint8_t *bmp = make_bmp(rgb);
    bool ok = bmp;
    if (ok && h.exists && !h.ours) {
        ok = (d = load(h.file, &n)) != NULL;
        ok = ok && store(h.old, d, n);
        free(d);
    } else if (ok && !h.noted) remove(h.old);    // there was none
    if (ok) sha1(sha, bmp, BMP_SIZE);
    ok = ok && store(h.note, sha, 20) && store(h.file, bmp, BMP_SIZE);
    free(bmp);
    return ok;
}

static bool hekate_back(const char *root, Sha1Fn sha1) {
    Hekate h;
    if (!hekate_look(&h, root, sha1)) return false;
    if (h.noted && (h.ours || !h.exists)) {
        if (h.exists && remove(h.file)) return false;
        if (there(h.old) && rename(h.old, h.file)) return false;
    }
    remove(h.old);                               // someone else's picture is there now: it stays
    remove(h.note);
    return true;
}

// ---- Atmosphère: a part of package3 (fusee_external_package.hpp), changed in place ----
// Nothing checks this part, and the rest of the file is not touched: a write that stops halfway only spoils the picture.
// Atmosphère keeps package3 open for reading while the console runs (ams_mitm, amsmitm_initialization.cpp), so there it
// can be read and not written: what is on the card already counts as written, or a removal could never end.
#define PACKAGE_SIZE 0x800000L
#define PACKAGE_HEAD 0x800
#define SPLASH_AT 0x400000L
#define SPLASH_SIZE 0x3C0000u
#define SPLASH_STRIDE 768

// note: SHA-1 of package3's head (its version and the hashes of its parts), SHA-1 of our picture, 1 while it is written
typedef struct { char file[PATHMAX], old[PATHMAX], note[PATHMAX]; uint8_t head[20], *now; bool ours; } Package;

// False when package3 or the note cannot be read, or it is no package3: then nobody knows whose picture it is.
static bool package_look(Package *p, const char *root, Sha1Fn sha1) {
    memset(p, 0, sizeof *p);
    at(p->file, root, "atmosphere/package3"); at(p->old, root, KEPT "/package3-splash.bin"); at(p->note, root, KEPT "/atmosphere.bin");
    FILE *f = fopen(p->file, "rb");
    if (!f) return false;
    uint8_t *head = malloc(PACKAGE_HEAD);
    p->now = malloc(SPLASH_SIZE);
    bool ok = head && p->now && !fseek(f, 0, SEEK_END) && ftell(f) == PACKAGE_SIZE && !fseek(f, 0, SEEK_SET) &&
              fread(head, 1, PACKAGE_HEAD, f) == PACKAGE_HEAD && !memcmp(head, "PK31", 4) &&
              !fseek(f, SPLASH_AT, SEEK_SET) && fread(p->now, 1, SPLASH_SIZE, f) == SPLASH_SIZE;
    fclose(f);
    if (ok) {
        size_t n;
        uint8_t sha[20], *note = load(p->note, &n);
        sha1(p->head, head, PACKAGE_HEAD);
        sha1(sha, p->now, SPLASH_SIZE);
        p->ours = note && n == 41 && !memcmp(note, p->head, 20) && (note[40] || !memcmp(note + 20, sha, 20));
        ok = note || !there(p->note);
        free(note);
    }
    if (!ok) { free(p->now); p->now = NULL; }
    free(head);
    return ok;
}

static bool package_has(const Package *p, const uint8_t *px) {
    FILE *f = fopen(p->file, "rb");
    uint8_t *check = malloc(SPLASH_SIZE);
    bool ok = f && check && !fseek(f, SPLASH_AT, SEEK_SET) && fread(check, 1, SPLASH_SIZE, f) == SPLASH_SIZE &&
              !memcmp(check, px, SPLASH_SIZE);
    if (f) fclose(f);
    free(check);
    return ok;
}

static bool package_write(const Package *p, const uint8_t *px) {
    if (package_has(p, px)) return true;
    FILE *f = fopen(p->file, "r+b");
    if (!f) return false;
    bool ok = !fseek(f, SPLASH_AT, SEEK_SET) && fwrite(px, 1, SPLASH_SIZE, f) == SPLASH_SIZE;
    ok = fclose(f) == 0 && ok;
    return ok && package_has(p, px);
}

static bool package_set(const char *root, const uint8_t *rgb, Sha1Fn sha1) {
    Package p;
    if (!package_look(&p, root, sha1)) return false;
    uint8_t note[41], *px = calloc(1, SPLASH_SIZE);
    bool ok = px && ((p.ours && there(p.old)) || store(p.old, p.now, SPLASH_SIZE));
    for (int y = 0; ok && y < SCREEN_H; y++) {
        uint8_t *d = px + y * SPLASH_STRIDE * 4;
        for (int x = 0; x < SCREEN_W; x++, rgb += 3, d += 4) { d[0] = rgb[2]; d[1] = rgb[1]; d[2] = rgb[0]; d[3] = 255; }
    }
    if (ok) {
        memcpy(note, p.head, 20);
        sha1(note + 20, px, SPLASH_SIZE);
        note[40] = 1;
        ok = store(p.note, note, 41);
    }
    if (ok && !(ok = package_write(&p, px))) {   // back to the old one, as far as the card lets us
        size_t n;
        uint8_t *old = load(p.old, &n);
        if (old && n == SPLASH_SIZE && package_write(&p, old)) { remove(p.note); remove(p.old); }
        free(old);
    }
    note[40] = 0;
    if (ok) store(p.note, note, 41);             // still marked as unfinished: only means that it is ours
    free(px); free(p.now);
    return ok;
}

static bool package_back(const char *root, Sha1Fn sha1) {
    Package p;
    char note[PATHMAX];
    at(note, root, KEPT "/atmosphere.bin");
    if (!there(note)) return true;
    bool ok = true;
    if (!package_look(&p, root, sha1)) ok = !there(p.old);       // what is kept stays, for the next try
    else if (p.ours) {
        size_t n;
        uint8_t *old = load(p.old, &n), busy[41] = {0};
        ok = old && n == SPLASH_SIZE;
        memcpy(busy, p.head, 20);
        busy[40] = 1;
        ok = ok && store(p.note, busy, 41) && package_write(&p, old);
        free(old);
    }                                            // else a new Atmosphère is there, with its own picture
    free(p.now);
    if (ok) { remove(p.note); remove(p.old); }
    return ok;
}

// ---- the Switch logo: an IPS patch for the vi sysmodule, in a folder of our own ----
#define IPS_END 0x454F46u                        // an offset that reads as the end mark "EOF"

static bool logo_back(const char *root) {
    char dir[PATHMAX], path[PATHMAX + 300];
    at(dir, root, OUR_PATCH);
    DIR *d = opendir(dir);
    if (!d) return true;
    bool ok = true;
    for (struct dirent *de; (de = readdir(d));) {
        if (!strcmp(de->d_name, ".") || !strcmp(de->d_name, "..")) continue;
        snprintf(path, sizeof path, "%s/%s", dir, de->d_name);
        ok = remove(path) == 0 && ok;
    }
    closedir(d);
    rmdir(dir);
    at(dir, root, PATCHES);
    rmdir(dir);                                  // only when it is empty
    return ok;
}

static bool logo_set(const char *root, const uint8_t *rgb, LogoFinder find, void *ctx) {
    uint8_t id[32];
    uint32_t to;
    if (!find || !find(ctx, id, &to) || to + LOGO_SIZE >= IPS_END || !logo_back(root)) return false;
    Buf b = {0};
    uint8_t *px = malloc(LOGO_SIZE);
    bool ok = px && buf_put(&b, "PATCH", 5);
    for (uint32_t i = 0; ok && i < LOGO_SIZE / 4; i++) { memcpy(px + 4 * i, rgb + 3 * i, 3); px[4 * i + 3] = 255; }
    for (uint32_t o = 0; ok && o < LOGO_SIZE;) {
        uint32_t k = LOGO_SIZE - o < 0xFFFF ? LOGO_SIZE - o : 0xFFFF, w = to + o;
        uint8_t h[5] = {w >> 16, w >> 8, w, k >> 8, k};
        ok = buf_put(&b, h, 5) && buf_put(&b, px + o, k);
        o += k;
    }
    ok = ok && buf_put(&b, "EOF", 3);
    int len = 32;
    while (len > 1 && !id[len - 1]) len--;       // the loader fills up with zeros
    char path[PATHMAX], name[65];
    for (int i = 0; i < len; i++) sprintf(name + 2 * i, "%02X", id[i]);
    static const char *const DIRS[] = {"atmosphere", PATCHES, OUR_PATCH};
    for (int i = 0; i < 3; i++) { at(path, root, DIRS[i]); mkdir(path, 0777); }
    snprintf(path, sizeof path, "%s/" OUR_PATCH "/%s.ips", root, name);
    ok = ok && store(path, b.p, b.n);
    free(px); buf_free(&b);
    return ok;
}

// ---- where the logo is ----
// Known places, by the first 20 bytes of the build id: friedkeenan/switch-logo-patcher and its forks.
static const struct { uint8_t id[20]; uint32_t offset; } KNOWN[] = {
    {{0x7B, 0x41, 0x23, 0x29, 0x0D, 0xE2, 0xA6, 0xF5, 0x2D, 0xE4, 0xAB, 0x72, 0xBE, 0xA1, 0xA8, 0x3D, 0x11, 0x21, 0x4C, 0x71}, 0x1BF100},
    {{0x72, 0x3D, 0xF0, 0x2F, 0x69, 0x55, 0xD9, 0x03, 0xDF, 0x71, 0x34, 0x10, 0x5A, 0x16, 0xD4, 0x8F, 0x06, 0x01, 0x2D, 0xB1}, 0x1C0100},
    {{0x96, 0x7F, 0x4C, 0x3D, 0xFC, 0x7B, 0x16, 0x5E, 0x4F, 0x79, 0x81, 0x37, 0x3E, 0xC1, 0x79, 0x8A, 0xCA, 0x23, 0x4A, 0x45}, 0x180100},
    {{0x98, 0x44, 0x6A, 0x07, 0xBC, 0x66, 0x45, 0x73, 0xF1, 0x57, 0x8F, 0x37, 0x45, 0xC9, 0x28, 0xD0, 0x5A, 0xB7, 0x33, 0x49}, 0x184100},
    {{0x07, 0x67, 0x30, 0x2E, 0x18, 0x81, 0x70, 0x06, 0x08, 0x34, 0x4A, 0x38, 0x59, 0xBC, 0x57, 0x01, 0x31, 0x50, 0xA3, 0x75}, 0x185100},
    {{0x7C, 0x58, 0x94, 0x68, 0x8E, 0xDA, 0x24, 0x90, 0x7B, 0xC9, 0xCE, 0x70, 0x13, 0x63, 0x0F, 0x36, 0x5B, 0x36, 0x6E, 0x4A}, 0x185100},
    {{0x74, 0x21, 0xEC, 0x60, 0x21, 0xAC, 0x73, 0xDD, 0x60, 0xA6, 0x35, 0xBC, 0x2B, 0x3A, 0xD6, 0xFC, 0xAE, 0x2A, 0x64, 0x81}, 0x177100},
    {{0x96, 0x52, 0x9C, 0x32, 0x26, 0xBE, 0xE9, 0x06, 0xEE, 0x65, 0x17, 0x54, 0xC3, 0x3F, 0xE3, 0xE2, 0x4E, 0xCA, 0xE8, 0x32}, 0x179100},
    {{0xD6, 0x89, 0xE9, 0xFA, 0xE7, 0xCA, 0xA4, 0xEC, 0x30, 0xB0, 0xCD, 0x9B, 0x41, 0x97, 0x79, 0xF7, 0x3E, 0xD3, 0xF8, 0x8B}, 0x194100},
    {{0x65, 0xA2, 0x3B, 0x52, 0xFC, 0xF9, 0x71, 0x40, 0x0C, 0xAA, 0x41, 0x98, 0x65, 0x6D, 0x73, 0x86, 0x7D, 0x7F, 0x1F, 0x1D}, 0x194100},
    {{0xB2, 0x95, 0xD3, 0xA8, 0xF8, 0xAC, 0xF8, 0x8C, 0xB0, 0xC5, 0xCE, 0x7C, 0x04, 0x88, 0xCC, 0x55, 0x11, 0xB9, 0xC3, 0x89}, 0x19E100},
    {{0x82, 0xEE, 0x58, 0xBE, 0xAB, 0x54, 0xC1, 0xA9, 0xD4, 0xB3, 0xD9, 0xED, 0x41, 0x4E, 0x84, 0xE3, 0x15, 0x02, 0xFA, 0xC6}, 0x1A1100},
    {{0xAF, 0xEA, 0xAC, 0xF3, 0xE8, 0x8A, 0xB5, 0x39, 0x57, 0x46, 0x89, 0xD1, 0x45, 0x80, 0x60, 0x65, 0x7E, 0x81, 0xE0, 0x88}, 0x1A3100},
    {{0x7E, 0x9B, 0xB5, 0x52, 0xAA, 0xEF, 0xF8, 0x23, 0x63, 0xD1, 0xE8, 0xC9, 0x7B, 0x5C, 0x6B, 0x95, 0xE3, 0x98, 0x9E, 0x1A}, 0x1A0100},
    {{0xBA, 0x15, 0xB4, 0x07, 0x57, 0x3B, 0x8C, 0xEC, 0xF0, 0xFA, 0xE2, 0xB3, 0x67, 0xD3, 0x10, 0x3A, 0x2A, 0x1E, 0x82, 0x1C}, 0x217100},
    {{0x34, 0xD1, 0x53, 0x83, 0x76, 0x7E, 0x31, 0x3E, 0xE7, 0x6F, 0x1E, 0xE9, 0x91, 0xCD, 0x00, 0xAD, 0x2B, 0xF8, 0xC6, 0x2A}, 0x1EE100},
    {{0x9D, 0x8D, 0x6E, 0xFE, 0xE0, 0x1E, 0x97, 0xE9, 0x5E, 0x00, 0xD5, 0x73, 0x53, 0x0C, 0x09, 0xCB, 0x5A, 0xB5, 0xB8, 0xA0}, 0x1F0100},
    {{0xD9, 0x45, 0x08, 0x59, 0x55, 0x98, 0x71, 0x3D, 0xD2, 0xC3, 0x39, 0x0B, 0xD0, 0x51, 0x8C, 0x9A, 0x74, 0x8D, 0x27, 0x3F}, 0x1F0100},
    {{0xB4, 0xCC, 0x8E, 0x35, 0xD5, 0x01, 0x19, 0x01, 0x55, 0x41, 0x07, 0xEF, 0xC8, 0x83, 0xEE, 0xAF, 0xC7, 0x45, 0xFB, 0xEF}, 0x1EA100},
    {{0xAF, 0xC9, 0x3F, 0x0B, 0x66, 0x74, 0x4F, 0x3F, 0xDE, 0x73, 0xC0, 0x2D, 0x24, 0x4B, 0x9E, 0x30, 0x9B, 0x87, 0x38, 0xDE}, 0x1EA100},
    {{0xCB, 0xF3, 0x50, 0x5D, 0x9F, 0x07, 0x5C, 0xD7, 0x71, 0xB1, 0xF7, 0xA2, 0xD7, 0x20, 0x2D, 0x2C, 0x0D, 0x3C, 0xEE, 0x62}, 0x1E6100},
    {{0x95, 0x27, 0xBE, 0x3A, 0x3B, 0xAA, 0xFB, 0xFB, 0x98, 0x7A, 0x6D, 0xE1, 0xB6, 0x2E, 0xF4, 0x79, 0x2C, 0x01, 0xA1, 0x9E}, 0x1E1100},
    {{0xB2, 0x59, 0xCA, 0xB3, 0xBE, 0x7C, 0xD0, 0xDD, 0xEF, 0xB2, 0xB5, 0x01, 0x50, 0xEB, 0x4A, 0xA8, 0x18, 0xB4, 0xAE, 0x72}, 0x1E2100},
};

// LZ4 block; true when it fills out exactly.
static bool lz4(const uint8_t *s, size_t n, uint8_t *out, size_t cap) {
    size_t i = 0, o = 0;
    while (i < n) {
        uint8_t token = s[i++];
        size_t len = token >> 4;
        if (len == 15) for (uint8_t b = 255; b == 255; len += b) { if (i >= n) return false; b = s[i++]; }
        if (len > n - i || len > cap - o) return false;
        memcpy(out + o, s + i, len);
        i += len; o += len;
        if (i == n) break;                       // the last one has no match
        if (n - i < 2) return false;
        size_t back = rd16le(s + i);
        i += 2;
        len = token & 15;
        if (len == 15) for (uint8_t b = 255; b == 255; len += b) { if (i >= n) return false; b = s[i++]; }
        len += 4;
        if (!back || back > o || len > cap - o) return false;
        for (; len; len--, o++) out[o] = out[o - back];
    }
    return o == cap;
}

// Is this block a grey picture with both dark and bright parts, like the white logo? Code or text never is, over 100 000 pixels.
static bool like_logo(const uint8_t *p) {
    uint32_t bright = 0, dark = 0;
    for (uint32_t i = 0; i < LOGO_SIZE / 4; i++, p += 4) {
        if (abs(p[0] - p[1]) > 2 || abs(p[1] - p[2]) > 2) return false;
        int v = p[1] * p[3] / 255;
        bright += v > 200; dark += v < 16;
    }
    return bright > LOGO_SIZE / 4 / 20 && dark > LOGO_SIZE / 4 / 5;
}

bool splash_find_logo(const uint8_t *d, size_t n, uint8_t id[32], uint32_t *offset) {
    if (n < 0x100 || memcmp(d, "NSO0", 4)) return false;
    memcpy(id, d + 0x40, 32);
    for (size_t i = 0; i < sizeof KNOWN / sizeof *KNOWN; i++)
        if (!memcmp(KNOWN[i].id, id, 20)) { *offset = KNOWN[i].offset; return true; }
    int found = 0;
    for (int s = 1; s < 3; s++) {                // read-only data, data
        const uint8_t *h = d + 0x10 + 0x10 * s;
        uint32_t from = rd32le(h), mem = rd32le(h + 4), size = rd32le(h + 8), stored = rd32le(d + 0x60 + 4 * s);
        bool packed = rd32le(d + 0xC) & 1 << s;
        if (!packed) stored = size;
        if (size > 32u << 20 || from > n || stored > n - from) return false;
        uint8_t *seg = malloc(size ? size : 1);
        bool ok = seg && (!packed || lz4(d + from, stored, seg, size));
        if (ok && !packed) memcpy(seg, d + from, size);
        for (uint32_t o = 0; ok && size >= LOGO_SIZE && o <= size - LOGO_SIZE; o += 0x1000)       // it starts a page
            if (like_logo(seg + o)) { found++; *offset = mem + o + 0x100; }                       // patches count the file's head
        free(seg);
        if (!ok) return false;
    }
    return found == 1;                           // a wrong place could keep the console from starting
}

// ---- all three ----
static void tidy(const char *root) { char path[PATHMAX]; at(path, root, KEPT); rmdir(path); }

uint32_t splash_apply(const char *root, const Theme *t, Sha1Fn sha1, LogoFinder logo, void *ctx) {
    uint32_t failed = 0;
    for (int i = 0; i < SPLASH_COUNT; i++) {
        bool ok;
        if (t && t->splash[i]) {
            uint8_t *rgb = unpack(t, i);
            if (rgb && i != SPLASH_LOGO) make_kept(root);
            ok = rgb && (i == SPLASH_HEKATE ? hekate_set(root, rgb, sha1) : i == SPLASH_ATMOSPHERE ? package_set(root, rgb, sha1)
                                                                          : logo_set(root, rgb, logo, ctx));
            free(rgb);
        } else ok = i == SPLASH_HEKATE ? hekate_back(root, sha1) : i == SPLASH_ATMOSPHERE ? package_back(root, sha1) : logo_back(root);
        if (!ok) failed |= 1u << i;
    }
    tidy(root);
    return failed;
}
