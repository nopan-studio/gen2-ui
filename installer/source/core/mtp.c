// See mtp.h. Written from the PTP (ISO 15740) and MTP 1.1 specifications.
#include <dirent.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/stat.h>
#include "mtp.h"

enum { COMMAND = 1, DATA = 2, RESPONSE = 3 };
enum { OK = 0x2001, GENERAL_ERROR = 0x2002, NOT_OPEN = 0x2003, NOT_SUPPORTED = 0x2005, NO_STORAGE = 0x2008, NO_OBJECT = 0x2009,
       BAD_FORMAT = 0x200b, STORE_FULL = 0x200c, DENIED = 0x200f, NO_INFO = 0x2015, NO_PARENT = 0x201a,
       BAD_PROP = 0xa801, NO_GROUPS = 0xa807, NO_DEPTH = 0xa808, TOO_LARGE = 0xa809 };
enum { FILE_FORMAT = 0x3000, FOLDER = 0x3001 };
enum { P_STORAGE = 0xdc01, P_FORMAT = 0xdc02, P_SIZE = 0xdc04, P_NAME = 0xdc07, P_PARENT = 0xdc0b, P_UID = 0xdc41 };
enum { U16 = 4, U32 = 6, U64 = 8, U128 = 10, STRING = 0xffff };

#define STORAGE 0x00010001u
#define ROOT 0xffffffffu
#define ALL 0xffffffffu
// handles: the three folders, then the theme files
enum { H_SWITCH = 1, H_GEN2, H_THEMES, H_FILES = 0x100 };
static const char *const FOLDERS[] = {"", "switch", "gen2", "themes"};

static const uint16_t OPERATIONS[] = {0x1001, 0x1002, 0x1003, 0x1004, 0x1005, 0x1006, 0x1007, 0x1008, 0x1009, 0x100b, 0x100c, 0x100d,
                                      0x9801, 0x9802, 0x9803, 0x9805};
static const uint16_t PROPS[] = {P_STORAGE, P_FORMAT, P_SIZE, P_NAME, P_PARENT, P_UID};
static const uint16_t TYPES[] = {U32, U16, U64, STRING, U32, U128};
#define COUNT(a) (sizeof(a) / sizeof *(a))
#define CHUNK 0x10000

typedef struct { char name[THEME_FILE_MAX]; uint32_t size; bool gone; } File;
typedef struct {
    const MtpHost *h;
    uint8_t *in;                                 // one transfer
    int have;                                    // a command read while its last data was expected, or 0
    Buf out;
    File *f; int nf;                             // handle H_FILES + index; deleted ones keep their place
    bool open;
    int pending;                                 // file announced by SendObjectInfo, or -1
    char pending_name[THEME_FILE_MAX];
    uint32_t code, tid, p[5];
} Mtp;

// ---- data for the computer ----
static void put(Mtp *m, uint64_t v, int bytes) {
    uint8_t b[16] = {0};
    for (int i = 0; i < bytes && i < 8; i++) b[i] = (uint8_t)(v >> 8 * i);
    buf_put(&m->out, b, bytes);
}
static void put_text(Mtp *m, const char *s) {    // plain letters: UTF-16 with its length in front
    size_t n = strlen(s);
    if (n > 254) n = 254;
    put(m, n ? n + 1 : 0, 1);
    for (size_t i = 0; i < n; i++) put(m, (uint8_t)s[i], 2);
    if (n) put(m, 0, 2);
}
static void put_list(Mtp *m, const uint16_t *v, uint32_t n) { put(m, n, 4); for (uint32_t i = 0; i < n; i++) put(m, v[i], 2); }

static void begin(Mtp *m) { m->out.n = 0; put(m, 0, 4); put(m, DATA, 2); put(m, m->code, 2); put(m, m->tid, 4); }
static bool finish(Mtp *m) {
    if (!m->out.p) return false;
    wr32le(m->out.p, (uint32_t)m->out.n);
    return m->h->send(m->h->ctx, m->out.p, m->out.n);
}
static bool respond(Mtp *m, uint32_t code, const uint32_t *p, int np) {
    m->out.n = 0;
    put(m, 12 + 4 * np, 4); put(m, RESPONSE, 2); put(m, code, 2); put(m, m->tid, 4);
    for (int i = 0; i < np; i++) put(m, p[i], 4);
    return m->out.p && m->h->send(m->h->ctx, m->out.p, m->out.n);
}

// ---- the files ----
static void dir_of(const Mtp *m, char *out, size_t n) { snprintf(out, n, "%s/" THEMES_DIR, m->h->root); }

static int file_index(const Mtp *m, const char *name) {
    for (int i = 0; i < m->nf; i++) if (!strcasecmp(m->f[i].name, name)) return i;
    return -1;
}
static int file_add(Mtp *m, const char *name, uint32_t size) {
    int i = file_index(m, name);
    if (i < 0) {
        File *f = realloc(m->f, (m->nf + 1) * sizeof *f);
        if (!f) return -1;
        m->f = f;
        i = m->nf++;
        snprintf(f[i].name, sizeof f[i].name, "%s", name);
    }
    m->f[i].size = size; m->f[i].gone = false;
    return i;
}
static void list_files(Mtp *m) {
    char path[512];
    m->nf = 0;
    dir_of(m, path, sizeof path);
    DIR *d = opendir(path);
    if (!d) return;
    size_t base = strlen(path);
    for (struct dirent *e; m->nf < 1000 && (e = readdir(d));) {
        struct stat st;
        if (!theme_file_ok(e->d_name)) continue;
        snprintf(path + base, sizeof path - base, "/%s", e->d_name);
        if (!stat(path, &st) && S_ISREG(st.st_mode)) file_add(m, e->d_name, (uint32_t)st.st_size);
    }
    closedir(d);
}

static File *file_of(const Mtp *m, uint32_t h) {
    return h >= H_FILES && h - H_FILES < (uint32_t)m->nf && !m->f[h - H_FILES].gone ? &m->f[h - H_FILES] : NULL;
}
static bool known(const Mtp *m, uint32_t h) { return (h >= H_SWITCH && h <= H_THEMES) || file_of(m, h); }
static const char *name_of(const Mtp *m, uint32_t h) { return h <= H_THEMES ? FOLDERS[h] : file_of(m, h)->name; }
static uint32_t parent_of(uint32_t h) { return h == H_SWITCH ? 0 : h <= H_THEMES ? h - 1 : H_THEMES; }    // 0: the root
static uint32_t format_of(uint32_t h) { return h <= H_THEMES ? FOLDER : FILE_FORMAT; }
static uint32_t size_of(const Mtp *m, uint32_t h) { return h <= H_THEMES ? 0 : file_of(m, h)->size; }

// Handles below a folder (ROOT: the storage itself; ALL with whole: everything); NULL out only counts.
static uint32_t children(const Mtp *m, uint32_t parent, bool whole, uint32_t format, uint32_t *out) {
    uint32_t n = 0;
    for (uint32_t i = H_SWITCH; i < H_FILES + (uint32_t)m->nf; i++) {
        if (i > H_THEMES && i < H_FILES) i = H_FILES;
        if (!known(m, i) || (format && format != format_of(i))) continue;
        if (whole || parent_of(i) == (parent == ROOT ? 0 : parent)) { if (out) out[n] = i; n++; }
    }
    return n;
}

// ---- operations ----
static void put_type(Mtp *m, uint32_t prop) { for (size_t i = 0; i < COUNT(PROPS); i++) if (PROPS[i] == prop) put(m, TYPES[i], 2); }
static void put_value(Mtp *m, uint32_t h, uint32_t prop) {   // h 0: the default
    switch (prop) {
    case P_STORAGE: put(m, STORAGE, 4); break;
    case P_FORMAT: put(m, h ? format_of(h) : FILE_FORMAT, 2); break;
    case P_SIZE: put(m, h ? size_of(m, h) : 0, 8); break;
    case P_NAME: put_text(m, h ? name_of(m, h) : ""); break;
    case P_PARENT: put(m, h ? parent_of(h) : 0, 4); break;
    case P_UID: put(m, h, 16); break;
    }
}
static bool is_prop(uint32_t p) { for (size_t i = 0; i < COUNT(PROPS); i++) if (PROPS[i] == p) return true; return false; }

static bool device_info(Mtp *m) {
    static const uint16_t FORMATS[] = {FILE_FORMAT, FOLDER};
    begin(m);
    put(m, 100, 2); put(m, 6, 4); put(m, 100, 2);
    put_text(m, "microsoft.com: 1.0;");
    put(m, 0, 2);
    put_list(m, OPERATIONS, COUNT(OPERATIONS));
    put_list(m, NULL, 0); put_list(m, NULL, 0); put_list(m, NULL, 0);        // events, device properties, capture formats
    put_list(m, FORMATS, COUNT(FORMATS));
    put_text(m, "Gen2 UI"); put_text(m, "Gen2 Installer (Switch)"); put_text(m, m->h->version); put_text(m, "GEN2UI0001");
    return finish(m) && respond(m, OK, NULL, 0);
}

static bool storage_info(Mtp *m) {
    if (m->p[0] != STORAGE) return respond(m, NO_STORAGE, NULL, 0);
    begin(m);
    put(m, 3, 2); put(m, 2, 2); put(m, 0, 2);                                // fixed, folders, read and write
    put(m, m->h->space(m->h->ctx, true), 8); put(m, m->h->space(m->h->ctx, false), 8); put(m, 0xffffffffu, 4);
    put_text(m, "SD Card"); put_text(m, "");
    return finish(m) && respond(m, OK, NULL, 0);
}

static bool object_info(Mtp *m) {
    uint32_t h = m->p[0];
    if (!known(m, h)) return respond(m, NO_OBJECT, NULL, 0);
    begin(m);
    put(m, STORAGE, 4); put(m, format_of(h), 2); put(m, 0, 2); put(m, size_of(m, h), 4);
    put(m, 0, 2); put(m, 0, 4); put(m, 0, 4); put(m, 0, 4); put(m, 0, 4); put(m, 0, 4); put(m, 0, 4);
    put(m, parent_of(h), 4); put(m, format_of(h) == FOLDER, 2); put(m, 0, 4); put(m, 0, 4);
    put_text(m, name_of(m, h)); put_text(m, ""); put_text(m, ""); put_text(m, "");
    return finish(m) && respond(m, OK, NULL, 0);
}

static bool get_object(Mtp *m) {
    File *f = file_of(m, m->p[0]);
    if (!f) return respond(m, known(m, m->p[0]) ? DENIED : NO_OBJECT, NULL, 0);
    char path[512];
    dir_of(m, path, sizeof path);
    snprintf(path + strlen(path), sizeof path - strlen(path), "/%s", f->name);
    FILE *s = fopen(path, "rb");
    if (!s) return respond(m, GENERAL_ERROR, NULL, 0);
    begin(m);
    bool ok = f->size <= THEME_MAX_SIZE && buf_reserve(&m->out, 12 + f->size) && fread(m->out.p + 12, 1, f->size, s) == f->size;
    fclose(s);
    if (!ok) return respond(m, GENERAL_ERROR, NULL, 0);
    m->out.n = 12 + f->size;
    return finish(m) && respond(m, OK, NULL, 0);
}

static bool delete_object(Mtp *m) {
    File *f = file_of(m, m->p[0]);
    if (!f) return respond(m, known(m, m->p[0]) || m->p[0] == ALL ? DENIED : NO_OBJECT, NULL, 0);
    if (!library_delete(m->h->root, f->name)) return respond(m, GENERAL_ERROR, NULL, 0);
    f->gone = true;
    if (m->h->removed) m->h->removed(m->h->ctx, f->name);
    return respond(m, OK, NULL, 0);
}

static bool prop_list(Mtp *m) {                  // handle, format, property, group, depth
    uint32_t h = m->p[0], format = m->p[1], prop = m->p[2], depth = m->p[4];
    if (!prop) return respond(m, NO_GROUPS, NULL, 0);
    if (prop != ALL && !is_prop(prop)) return respond(m, BAD_PROP, NULL, 0);
    if (depth > 1 && depth != ALL) return respond(m, NO_DEPTH, NULL, 0);
    bool whole = (h == ALL && depth != 1) || (h == 0 && depth == ALL);
    if (!whole && h && h != ALL && !known(m, h)) return respond(m, NO_OBJECT, NULL, 0);
    uint32_t *list = malloc((m->nf + 4) * sizeof *list), n;
    if (!list) return respond(m, GENERAL_ERROR, NULL, 0);
    if (depth == 0 && !whole) { n = h != 0; list[0] = h; }
    else if (depth == ALL && !whole) { free(list); return respond(m, NO_DEPTH, NULL, 0); }
    else n = children(m, h ? h : ROOT, whole, format, list);
    begin(m);
    put(m, n * (prop == ALL ? COUNT(PROPS) : 1), 4);
    for (uint32_t i = 0; i < n; i++)
        for (size_t k = 0; k < COUNT(PROPS); k++)
            if (prop == ALL || prop == PROPS[k]) { put(m, list[i], 4); put(m, PROPS[k], 2); put_type(m, PROPS[k]); put_value(m, list[i], PROPS[k]); }
    free(list);
    return finish(m) && respond(m, OK, NULL, 0);
}

// ---- data from the computer ----
// Reads the data that belongs to the command into out (at most max bytes are kept). False when the cable
// went; *n is the data's whole length. A command in its place (the computer gave up) is kept for later.
static bool take_data(Mtp *m, Buf *out, size_t max, size_t *n, bool *is_data) {
    out->n = 0; *n = 0; *is_data = false;
    int r;
    do r = m->h->recv(m->h->ctx, m->in, CHUNK); while (r == 0);
    if (r < 0) return false;
    if (r < 12 || rd16le(m->in + 4) != DATA) { m->have = r; return true; }
    uint32_t len = rd32le(m->in);
    *is_data = true;
    size_t got = r - 12, want = len == 0xffffffffu ? SIZE_MAX : len < 12 ? 0 : len - 12;
    if (got > want) got = want;
    if (got <= max) buf_put(out, m->in + 12, got);
    bool short_end = false;                      // of unknown length: a packet that is not full ends it
    while (got < want && !short_end) {
        r = m->h->recv(m->h->ctx, m->in, CHUNK);
        if (r < 0) return false;
        size_t k = (size_t)r < want - got ? (size_t)r : want - got;
        if (got + k <= max) buf_put(out, m->in, k);
        got += k;
        short_end = want == SIZE_MAX && r % 512;
        if (want != SIZE_MAX && r == 0) continue;            // an empty packet after the header
        if (want == SIZE_MAX && r == 0) break;
    }
    *n = got;
    return true;
}

static bool send_info(Mtp *m) {
    Buf d = {0};
    size_t n;
    bool data;
    if (!take_data(m, &d, 4096, &n, &data)) { buf_free(&d); return false; }
    if (!data) { buf_free(&d); return true; }
    m->pending = -1;
    char name[THEME_FILE_MAX] = "";
    uint32_t format = n >= 53 && d.n == n ? rd16le(d.p + 4) : 0, size = format ? rd32le(d.p + 8) : 0;
    uint32_t chars = format ? d.p[52] : 0;
    bool ok = format && chars && chars <= sizeof name && 53 + 2 * chars <= n;
    for (uint32_t i = 0; ok && i < chars; i++) {
        uint16_t c = rd16le(d.p + 53 + 2 * i);
        name[i] = c < 0x80 ? (char)c : '?';                  // theme_file_ok refuses it
    }
    if (ok) name[chars - 1] = 0;
    buf_free(&d);
    uint32_t parent = m->p[1];
    if (m->p[0] && m->p[0] != STORAGE) return respond(m, NO_STORAGE, NULL, 0);
    if (ok && format == FOLDER) {                            // the folders are there already
        for (uint32_t h = H_SWITCH; h <= H_THEMES; h++)
            if (!strcasecmp(name, FOLDERS[h]) && (parent == parent_of(h) || (h == H_SWITCH && parent == ROOT)))
                return respond(m, OK, (uint32_t[]){STORAGE, parent, h}, 3);
        return respond(m, DENIED, NULL, 0);
    }
    if (parent != H_THEMES) return respond(m, parent && parent != ROOT && !known(m, parent) ? NO_PARENT : DENIED, NULL, 0);
    if (!ok || !theme_file_ok(name)) return respond(m, BAD_FORMAT, NULL, 0);
    if (size > THEME_MAX_SIZE) return respond(m, TOO_LARGE, NULL, 0);
    if (m->h->space(m->h->ctx, false) < size + 0x10000ull) return respond(m, STORE_FULL, NULL, 0);
    int i = file_index(m, name);
    bool had = i >= 0 && !m->f[i].gone;
    if (i < 0) i = file_add(m, name, 0);
    if (i < 0) return respond(m, GENERAL_ERROR, NULL, 0);
    if (!had) m->f[i].gone = true;                           // not there until its data is
    m->pending = i;
    snprintf(m->pending_name, sizeof m->pending_name, "%s", name);
    return respond(m, OK, (uint32_t[]){STORAGE, H_THEMES, H_FILES + (uint32_t)i}, 3);
}

static bool send_object(Mtp *m) {
    Buf d = {0};
    size_t n;
    bool data;
    if (!take_data(m, &d, THEME_MAX_SIZE, &n, &data)) { buf_free(&d); return false; }
    if (!data) { buf_free(&d); return true; }
    int i = m->pending;
    m->pending = -1;
    if (i < 0) { buf_free(&d); return respond(m, NO_INFO, NULL, 0); }
    const char *why = "the theme file is damaged";
    Theme t;
    bool ok = d.p && d.n == n && library_store(m->h->root, m->pending_name, d.p, d.n, &why);
    if (ok) file_add(m, m->pending_name, (uint32_t)n);
    ok = ok && theme_parse(&t, d.p, d.n, &why);              // for its name
    if (m->h->received) m->h->received(m->h->ctx, m->pending_name, ok ? t.name : "", ok ? NULL : why);
    buf_free(&d);
    return respond(m, ok ? OK : GENERAL_ERROR, NULL, 0);
}

static bool command(Mtp *m) {
    if (m->code == 0x1001) return device_info(m);
    if (m->code == 0x1002) {
        m->open = true;                                      // again: the program before did not close its own
        m->pending = -1;
        list_files(m);
        return respond(m, OK, NULL, 0);
    }
    if (!m->open) return respond(m, NOT_OPEN, NULL, 0);
    switch (m->code) {
    case 0x1003: m->open = false; return respond(m, OK, NULL, 0);
    case 0x1004: begin(m); put(m, 1, 4); put(m, STORAGE, 4); return finish(m) && respond(m, OK, NULL, 0);
    case 0x1005: return storage_info(m);
    case 0x1006: case 0x1007: {                              // number of objects, their handles: storage, format, parent
        if (m->p[0] != STORAGE && m->p[0] != ALL) return respond(m, NO_STORAGE, NULL, 0);
        uint32_t parent = m->p[2];
        if (parent && parent != ROOT && !known(m, parent)) return respond(m, NO_PARENT, NULL, 0);
        uint32_t *list = malloc((m->nf + 4) * sizeof *list);
        uint32_t n = list ? children(m, parent, !parent, m->p[1], list) : 0;
        bool ok = true;
        if (m->code == 0x1007) {
            begin(m); put(m, n, 4);
            for (uint32_t i = 0; i < n; i++) put(m, list[i], 4);
            ok = finish(m);
        }
        free(list);
        return ok && respond(m, OK, &n, m->code == 0x1006);
    }
    case 0x1008: return object_info(m);
    case 0x1009: return get_object(m);
    case 0x100b: return delete_object(m);
    case 0x100c: return send_info(m);
    case 0x100d: return send_object(m);
    case 0x9801: begin(m); put_list(m, PROPS, COUNT(PROPS)); return finish(m) && respond(m, OK, NULL, 0);
    case 0x9802:
        if (!is_prop(m->p[0])) return respond(m, BAD_PROP, NULL, 0);
        begin(m);
        put(m, m->p[0], 2);
        put_type(m, m->p[0]);
        put(m, 0, 1);                                        // read only
        put_value(m, 0, m->p[0]);
        put(m, 0, 4); put(m, 0, 1);
        return finish(m) && respond(m, OK, NULL, 0);
    case 0x9803:
        if (!known(m, m->p[0])) return respond(m, NO_OBJECT, NULL, 0);
        if (!is_prop(m->p[1])) return respond(m, BAD_PROP, NULL, 0);
        begin(m); put_value(m, m->p[0], m->p[1]);
        return finish(m) && respond(m, OK, NULL, 0);
    case 0x9805: return prop_list(m);
    default: return respond(m, NOT_SUPPORTED, NULL, 0);
    }
}

void mtp_serve(const MtpHost *h) {
    Mtp m = {.h = h, .pending = -1, .in = aligned_alloc(0x1000, CHUNK)};
    bool go = m.in != NULL;
    while (go) {
        int r = m.have ? m.have : h->recv(h->ctx, m.in, CHUNK);
        m.have = 0;
        if (r < 0) break;
        if (r < 12 || rd16le(m.in + 4) != COMMAND) continue;             // an empty packet, or data nobody asked for
        m.code = rd16le(m.in + 6); m.tid = rd32le(m.in + 8);
        memset(m.p, 0, sizeof m.p);
        for (int i = 0; i < 5 && 16 + 4 * i <= r; i++) m.p[i] = rd32le(m.in + 12 + 4 * i);
        go = command(&m);
    }
    free(m.in); free(m.f); buf_free(&m.out);
}
