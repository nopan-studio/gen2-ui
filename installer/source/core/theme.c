// See theme.h. Ported from gen2ui: patches/home_layout.py, custom_icon.py, cursor.py, min_cursor.py,
// home_nav.py (icon_game), recipe/dialogs.py (dialog_radius) and formats/flyt.py, usd.py, flan.py, bntx.py.
// The system files are known here (pack.c has checked their SHA-1), so a pane that is not found means
// that the theme does not fit this data pack: nothing is written then.
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <zlib.h>
#include "theme.h"
#include "tex.h"

static bool fail(const char **why, const char *w) { *why = w; return false; }
#define NO_FIT "the theme does not fit these system files"
#ifdef THEME_DEBUG
#define NEED(c) do { if (!(c)) { fprintf(stderr, "theme.c:%d %s\n", __LINE__, #c); return false; } } while (0)
#else
#define NEED(c) do { if (!(c)) return false; } while (0)
#endif

static uint64_t rd64(const uint8_t *p) { return rd32le(p) | (uint64_t)rd32le(p + 4) << 32; }
static void wr64(uint8_t *p, uint64_t v) { wr32le(p, (uint32_t)v); wr32le(p + 4, (uint32_t)(v >> 32)); }
static void wr16(uint8_t *p, unsigned v) { p[0] = v; p[1] = v >> 8; }
static double rdf(const uint8_t *p) { uint32_t v = rd32le(p); float f; memcpy(&f, &v, 4); return f; }
static void wrf(uint8_t *p, double d) { float f = (float)d; uint32_t v; memcpy(&v, &f, 4); wr32le(p, v); }
static double rdd(const uint8_t *p) { uint64_t v = rd64(p); double d; memcpy(&d, &v, 8); return d; }

// ---- the file --------------------------------------------------------------------------------------

static bool range(double v, double lo, double hi) { return v >= lo && v <= hi; }     // false for NaN

// UTF-8 without control characters, or nothing.
static bool text(char *out, size_t cap, const uint8_t *d, uint32_t n) {
    if (n >= cap) return false;
    for (uint32_t i = 0; i < n;) {
        int k = d[i] < 0x80 ? 0 : (d[i] & 0xe0) == 0xc0 ? 1 : (d[i] & 0xf0) == 0xe0 ? 2 : (d[i] & 0xf8) == 0xf0 ? 3 : -1;
        if (k < 0 || i + k >= n || d[i] < 0x20 || d[i] == 0x7f) return false;
        for (int j = 1; j <= k; j++) if ((d[i + j] & 0xc0) != 0x80) return false;
        i += k + 1;
    }
    memcpy(out, d, n);
    out[n] = 0;
    return true;
}

#define FLVC_KEYS 73
#define FLVC_CURVE (12 + 12 * FLVC_KEYS)
#define FLVC_SIZE (8 + 4 * 12 + 12 * FLVC_CURVE)

// The FLVC block must have exactly the shape of the standard one, which it replaces in place.
static bool flvc_ok(const uint8_t *d) {
    if (memcmp(d, "FLVC", 4) || d[4] != 12) return false;
    for (int c = 0; c < 12; c++) {
        uint32_t o = 8 + 4 * 12 + c * FLVC_CURVE;
        const uint8_t *k = d + o;
        if (rd32le(d + 8 + 4 * c) != o || k[1] != 4 * (c / 3) + c % 3 || rd16le(k + 2) != 2 || rd16le(k + 4) != FLVC_KEYS ||
            rd32le(k + 8) != 12) return false;
        for (int i = 0; i < FLVC_KEYS; i++) {
            const uint8_t *v = k + 12 + 12 * i;
            if (!range(rdf(v), 0, 3601) || !range(rdf(v + 4), 0, 255) || !range(rdf(v + 8), -1000, 1000)) return false;
        }
    }
    return true;
}

// Which buttons are on HOME, and where in the bar (device.py SHOW and DOCK).
static bool chosen(Theme *t, const uint8_t *d) {
    unsigned seen = 0;
    t->nbuttons = 0;
    for (int i = 0; i < THEME_BUTTONS; i++) {
        t->button_at[i] = d[i];
        if (d[i] == 255) continue;
        if (d[i] >= THEME_BUTTONS || seen & 1u << d[i]) return false;
        seen |= 1u << d[i]; t->nbuttons++;
    }
    return seen && !(seen & (seen + 1));                             // the places are 0, 1, 2...
}

// The bar at a side, or along the top or the bottom, and fixed places of the games (device.py COLS). At a side the first and the
// last button have a game or All Software beside them, or the D-pad does not find them (home_columns.py); in a file without SHOW
// every game is beside a button. Along an edge the places are already between the bar and the other edge.
static bool columns(Theme *t, const uint8_t *d, uint32_t n) {
    if (n < 2 || d[0] > 15 || (d[0] & 12) == 12 || !d[1] || d[1] > THEME_GAMES || n != 2 + 16 + 24 * (d[1] + 1u)) return false;
    t->side_right = d[0] & 1; t->side_round = d[0] & 2; t->ngames = d[1]; t->bar_along = d[0] & 4 ? 1 : d[0] & 8 ? -1 : 0;
    const double step = t->side_step = rdd(d + 2), middle = t->side_middle = rdd(d + 10);
    if (t->bar_along ? !range(step, 40, 120) || !range(middle, -340, 340) || fabs(middle) < 150
                     : !range(step, 40, t->has_show ? 440 : 60) || !range(middle, t->has_show ? -200 : -60, t->has_show ? 200 : 20)) return false;
    const double half = (t->nbuttons - 1) / 2.0;
    int ends = 0;
    for (int i = 0; i <= t->ngames; i++) {
        const uint8_t *q = d + 18 + 24 * i;
        Place *p = &t->place[i];
        if (!range(p->x = rdd(q), -640, 640) || !range(p->y = rdd(q + 8), -340, 340) || !range(p->size = rdd(q + 16), 100, 420)) return false;
        if (t->bar_along) continue;
        double off = (p->y - middle) / step;
        if (t->has_show) ends |= (fabs(off - half) < 0.01) | (fabs(off + half) < 0.01) << 1;
        else if (fabs(off) > 4.001 || fabs(off - rint(off)) > 0.001) return false;
    }
    return t->bar_along || !t->has_show || (ends == 3 && middle + half * step < 243 && middle - half * step > -297);     // inside N_ScrollWindow
}

// Games at the bottom, chosen buttons at the top (device.py DOCK). The editor has held the places where the D-pad reaches them.
static bool dock(Theme *t, const uint8_t *d, uint32_t n) {
    static const double LOW[TD_COUNT] = {4, 40, 40, 4, -640, -300, -640, -310, 46, 50, 60, -540, -335, -480, -335};
    static const double HIGH[TD_COUNT] = {12, 190, 300, 40, 640, 60, 640, 310, 200, 100, 300, 620, 330, 620, 330};
    if (n != THEME_BUTTONS + 8 * TD_COUNT || !chosen(t, d)) return false;
    for (int i = 0; i < TD_COUNT; i++) if (!range(t->dock[i] = rdd(d + THEME_BUTTONS + 8 * i), LOW[i], HIGH[i])) return false;
    return t->has_dock = t->dock[TD_GAMES] == rint(t->dock[TD_GAMES]) && t->dock[TD_LARGE] >= t->dock[TD_SIZE];
}
double theme_dock_first(const Theme *t) {
    const double *v = t->dock, size = v[TD_SIZE];
    double wide = v[TD_GAMES] * size + (v[TD_GAMES] - 1) * v[TD_GAP] + DOCK_LAUNCHER_GAP + size * DOCK_LAUNCHER;
    return v[TD_GAMES_X] - wide / 2 + size / 2;
}

// Every part at a place of its own (device.py STAG). The editor has held the places where the D-pad reaches them; here they only
// have to be numbers that a layout can have.
static bool stage(Theme *t, const uint8_t *d, uint32_t n) {
    Stage *s = &t->stage;
    if (n < 4 || d[0] > 63) return false;
    s->flags = d[0]; s->games = d[1]; s->plates = d[2]; s->backs = d[3];
    if (!s->games || s->games > THEME_GAMES || s->plates > STAGE_PLATES || s->backs > STAGE_BACKS ||
        n != 4 + 8 * (12 + 21) + THEME_BUTTONS * (1 + 8 * 11) + 16u * s->games + 32u * s->plates + 39u * s->backs) return false;
    d += 4;
    bool ok = true;
#define READ(to, low, high) (ok &= range(to = rdd(d), low, high), d += 8)
    READ(s->left, -640, 640); READ(s->right, -640, 640); READ(s->touch_w, 0, 640); READ(s->touch_h, 0, 640);
    READ(s->launcher.x, -640, 640); READ(s->launcher.y, -360, 360); READ(s->launcher.size, 0, 420); READ(s->turn, -360, 360);
    READ(s->hud_x, -640, 640); READ(s->hud_y, -360, 360); READ(s->lock_x, -640, 640); READ(s->lock_y, -360, 360);
    READ(s->face_k, 0.2, 3); READ(s->face_w, 0, 400); READ(s->face_h, 0, 400); READ(s->face_name_x, -640, 640); READ(s->face_name_y, -360, 360);
    for (int i = 0; i < 8; i++) { READ(s->face[i][0], -640, 640); READ(s->face[i][1], -360, 360); }
    t->nbuttons = 0;
    for (int i = 0; i < THEME_BUTTONS; i++) {
        StageButton *b = &s->button[i];
        ok &= *d <= 3; b->on = *d & 1; b->name = *d & 2; d++;
        READ(b->x, -640, 640); READ(b->y, -360, 360); READ(b->k, b->on ? 0.2 : 0, 3); READ(b->dx, -640, 640); READ(b->dy, -360, 360);
        READ(b->w, 0, 1280); READ(b->h, 0, 720); READ(b->touch_w, 0, 1280); READ(b->touch_h, 0, 720); READ(b->name_x, -640, 640); READ(b->name_y, -360, 360);
        t->button_at[i] = b->on ? t->nbuttons++ : 255;
    }
    for (int i = 0; i < s->games; i++) { READ(s->game[i][0], -640, 640); READ(s->game[i][1], -360, 360); }
    for (int i = 0; i < s->plates + s->backs; i++) {
        StageBox *b = i < s->plates ? &s->plate[i] : &s->back[i - s->plates];
        READ(b->x, -1000, 1000); READ(b->y, -1000, 1000); READ(b->w, 0, 2000); READ(b->h, 0, 2000);
        if (i < s->plates) continue;
        ok &= *d > 0 && *d <= 116;
        b->id = *d++;
        memcpy(b->rgb, d, 6); d += 6;
    }
#undef READ
    return t->has_stage = ok && (s->flags & SF_SCROLL ? s->right > s->left : s->touch_w > 0 && s->touch_h > 0 && s->launcher.size > 0);
}

static bool chunk(Theme *t, const char *id, const uint8_t *d, uint32_t n) {
    static const double LOW[TL_COUNT] = {200, 8, -20, 18, 0, -200, -20, 90, 0, -20, -30};
    static const double HIGH[TL_COUNT] = {320, 60, 30, 36, 40, 200, 60, 130, 100, 20, 30};
    if (!memcmp(id, "SHOW", 4)) return t->has_show = n == THEME_BUTTONS && chosen(t, d);
    if (!memcmp(id, "COLS", 4)) return columns(t, d, n);             // it comes after SHOW and before LAYO
    if (!memcmp(id, "DOCK", 4)) return dock(t, d, n);                // so does it
    if (!memcmp(id, "STAG", 4)) return stage(t, d, n);               // and it
    if (!memcmp(id, "FOOT", 4)) {
        if (n != 17 || d[16] > 1) return false;
        t->no_footer = !d[16];
        return t->has_footer = range(t->pads_x = rdd(d), -51, 1152) && range(t->pads_y = rdd(d + 8), -17, 665);
    }
    if (!memcmp(id, "NAME", 4)) return text(t->name, sizeof t->name, d, n);
    if (!memcmp(id, "AUTH", 4)) return text(t->author, sizeof t->author, d, n);
    if (!memcmp(id, "LOOK", 4)) {
        if (n != sizeof t->colours + sizeof t->cursor + sizeof t->icon_colours + 8) return false;
        memcpy(t->colours, d, sizeof t->colours); d += sizeof t->colours;
        memcpy(t->cursor, d, sizeof t->cursor); d += sizeof t->cursor;
        memcpy(t->icon_colours, d, sizeof t->icon_colours); d += sizeof t->icon_colours;
        t->shown_tiles = rdd(d);
        return range(t->shown_tiles, 0, 40);
    }
    if (!memcmp(id, "PREV", 4)) {
        if (n != 160 * 90 * 3 + 1 || d[n - 1] > 100) return false;
        t->preview = d; t->preview_strength = d[n - 1];
        return true;
    }
    if (!memcmp(id, "GRAD", 4)) {
        if (n != sizeof t->gradient) return false;
        memcpy(t->gradient, d, n);
        return t->has_gradient = true;
    }
    if (!memcmp(id, "GRA0", 4)) {
        if (n != sizeof t->from) return false;
        memcpy(t->from, d, n);
        return t->has_from = true;
    }
    if (!memcmp(id, "PALT", 4)) {
        if (n % 5) return false;
        t->palette = d; t->npalette = n / 5;
        for (uint32_t i = 0; i < t->npalette; i++) if (d[5 * i] > 1 || !d[5 * i + 1] || d[5 * i + 1] > 116) return false;
        return true;
    }
    if (!memcmp(id, "RADT", 4)) { t->has_tiles = true; return n == 8 && range(t->tiles = rdd(d), 0, 40); }
    if (!memcmp(id, "RADD", 4)) { t->has_dialog = true; return n == 8 && range(t->dialog = rdd(d), 0, 28); }
    if (!memcmp(id, "CURS", 4)) {
        if (n != 3 + 32 + 4096 + FLVC_SIZE) return false;
        t->frames = rd16le(d); t->cursor_colours = d[2];
        t->still = d + 3; t->rainbow = d + 35; t->flvc = d + 35 + 4096; t->flvc_n = FLVC_SIZE;
        return range(t->frames, 60, 3600) && flvc_ok(t->flvc);
    }
    if (!memcmp(id, "LAYO", 4)) {
        if (n != 8 * TL_COUNT) return false;
        t->has_layout = true;
        for (int i = 0; i < TL_COUNT; i++)
            if (!range(t->layout[i] = rdd(d + 8 * i), !t->ngames && !t->has_dock && !t->has_stage ? LOW[i] : i == TL_TILE_SIZE ? (t->ngames ? 100 : 40) : i == TL_TITLE_SIZE ? 12 : i == TL_TITLE_Y ? -20 : LOW[i],
                       HIGH[i])) return t->unusable;
        return true;
    }
    if (!memcmp(id, "FREE", 4)) return t->unusable = true;       // free placement, which is gone; it comes before LAYO
    // from before gen2ui/reach.py: the angle and the first flag of GAME, the first byte of BARS; settings that are gone
    if (!memcmp(id, "GAME", 4)) {
        static const double GAME_LOW[TG_COUNT] = {-90, 40, 0, -45}, GAME_HIGH[TG_COUNT] = {90, 100, 100, 45};
        if (n != 8 * TG_COUNT + 2 || d[n - 2] > 1 || d[n - 1] >= TM_COUNT) return false;
        for (int i = 0; i < TG_COUNT; i++) if (!range(t->games[i] = rdd(d + 8 * i), GAME_LOW[i], GAME_HIGH[i])) return false;
        t->unusable |= t->games[TG_GONE] != 0 || d[n - 2]; t->game_move = d[n - 1];
        return t->has_games = true;
    }
    if (!memcmp(id, "GAM2", 4)) {
        if (n != 17 || d[16] > 1) return false;          // the last byte was: lean on the selected game
        return range(t->game_width = rdd(d), 30, 100) && range(t->game_drop = rdd(d + 8), -40, 40);
    }
    if (!memcmp(id, "BARB", 4)) {
        if (n != 14) return false;
        memcpy(t->border_rgb, d + 8, 6);
        return range(t->bar_border = rdd(d), 0, 8);
    }
    if (!memcmp(id, "BARS", 4)) {
        if (n != 10 || d[0] > 2 || d[1] > 3) return false;
        t->unusable |= d[0] != 0; t->bar_screen = d[1] & 1; t->no_names = d[1] & 2;
        return range(t->bar_thick = rdd(d + 2), 84, 300);
    }
    if (!memcmp(id, "TITL", 4)) {
        if (n != 8 || d[0] >= TS_COUNT || d[1] > 1) return false;
        t->title_style = d[0]; t->title_colour = d[1];
        memcpy(t->title_rgb, d + 2, 6);
        return true;
    }
    if (!memcmp(id, "BTNS", 4)) {
        if (n != 9 * THEME_BUTTONS) return false;
        t->has_buttons = true;
        for (int i = 0; i < THEME_BUTTONS; i++) {
            t->press[i] = d[9 * i];
            if ((t->press[i] >= THEME_MOVES && t->press[i] != 255) || !range(t->icon_size[i] = rdd(d + 9 * i + 1), 24, 60)) return false;
        }
        return true;
    }
    if (!memcmp(id, "PICT", 4)) {
        if (n < 5) return false;
        t->pic_w = rd16le(d); t->pic_h = rd16le(d + 2); t->pic_bc1 = d[4]; t->picture = d + 5;
        return t->pic_bc1 ? t->pic_w == 960 && t->pic_h == 540 && n == 5 + 960 * 540 / 2
                          : t->pic_w == 160 && t->pic_h == 90 && n == 5 + 160 * 90 * 4;
    }
    if (!memcmp(id, "ICON", 4)) {
        if (n < 2 || d[0] >= THEME_BUTTONS || !d[1] || d[1] > 3 || n != 2 + (d[1] & 1 ? 1800u : 0)) return false;
        t->icon[d[0]] = d[1] & 1 ? d + 2 : NULL;
        t->icon_colour[d[0]] = d[1] & 2;
        return true;
    }
    if (!memcmp(id, "SPLA", 4)) {                // unpacked when it is installed
        if (n < 9 || d[0] >= SPLASH_COUNT) return false;
        t->splash[d[0]] = d + 1; t->splash_n[d[0]] = n - 1;
        return true;
    }
    return true;                                 // from a newer editor, or not for the console (JSON)
}

bool theme_parse(Theme *t, const uint8_t *d, size_t n, const char **why) {
    memset(t, 0, sizeof *t);
    t->games[TG_SIZE] = t->games[TG_OPACITY] = t->game_width = 100; t->bar_thick = 100;
    for (t->nbuttons = 0; t->nbuttons < THEME_BUTTONS; t->nbuttons++) t->button_at[t->nbuttons] = t->nbuttons;
    if (n < 16 || n > THEME_MAX_SIZE || memcmp(d, "G2TH", 4)) return fail(why, "not a theme file");
    if (rd16le(d + 4) < 1 || rd16le(d + 4) > 8) return fail(why, "the theme needs a newer version of this app");
    if (rd32le(d + 8) != n - 16 || crc32(crc32(0, NULL, 0), d + 16, (uInt)(n - 16)) != rd32le(d + 12)) return fail(why, "the theme file is damaged");
    size_t o = 16;
    bool look = false;
    for (unsigned i = rd16le(d + 6); i; i--) {
        if (n - o < 8 || n - o - 8 < rd32le(d + o + 4)) return fail(why, "the theme file is damaged");
        look |= !memcmp(d + o, "LOOK", 4);
        if (!chunk(t, (const char *)d + o, d + o + 8, rd32le(d + o + 4))) return fail(why, "the theme file is damaged");
        o += 8 + rd32le(d + o + 4);
    }
    if (o != n || !look || ((t->ngames || t->has_dock || t->has_stage) && !t->has_layout) || !!t->ngames + t->has_dock + t->has_stage > 1) return fail(why, "the theme file is damaged");
    if (t->unusable) return fail(why, "send this theme again from a newer Gen2 UI: the D-pad cannot reach everything");
    return true;
}

// ---- archive members -------------------------------------------------------------------------------

static const uint8_t *member(const Members *m, const char *name, size_t *n) {
    int i = sarc_find(m->s, name);
    if (i < 0) return NULL;
    *n = m->files[i] ? m->sizes[i] : m->s->e[i].end - m->s->e[i].start;
    return m->files[i] ? m->files[i] : m->s->d + m->s->e[i].start;
}

// The member's own copy, to change in place.
static uint8_t *edit(Members *m, const char *name, size_t *n) {
    int i = sarc_find(m->s, name);
    if (i < 0) return NULL;
    if (!m->files[i]) {
        m->bufs[i].n = 0;
        if (!buf_put(&m->bufs[i], m->s->d + m->s->e[i].start, m->s->e[i].end - m->s->e[i].start)) return NULL;
        m->files[i] = m->bufs[i].p; m->sizes[i] = m->bufs[i].n;
    }
    *n = m->sizes[i];
    return m->bufs[i].p;
}

// Takes b over.
static bool replace(Members *m, const char *name, Buf *b) {
    int i = sarc_find(m->s, name);
    if (i < 0 || !b->p) { buf_free(b); return false; }
    buf_free(&m->bufs[i]);
    m->bufs[i] = *b;
    m->files[i] = b->p; m->sizes[i] = b->n;
    memset(b, 0, sizeof *b);
    return true;
}

static bool ends(const char *s, const char *e) { size_t a = strlen(s), b = strlen(e); return a >= b && !strcmp(s + a - b, e); }

// ---- layouts, in place -----------------------------------------------------------------------------
// Pane payload (without the 8-byte section header): 0 flags, 2 alpha, 4 name[24], 36 translate xyz, 60 scale xy,
// 68 size wh; pic1: 76 vertex colours, 92 material index, 94 UV sets, 96 UVs.
enum { NAME = 4, POS = 36, ROT = 48, SCALE = 60, SIZE = 68, VERTEX = 76, MATERIAL = 92, UVS = 96 };

typedef struct { const char *tag; uint8_t *p; uint32_t n; } Sec;     // tag: 4 letters, not ended by 0

static bool next(uint8_t *d, size_t n, size_t *o, Sec *s) {
    if (*o + 8 > n) return false;
    uint32_t len = rd32le(d + *o + 4);
    if (len < 8 || len > n - *o) return false;
    s->tag = (const char *)d + *o; s->p = d + *o + 8; s->n = len - 8;
    *o += len;
    return true;
}
static bool tag_is(const char *tag, const char *list) {              // list: "pic1pan1..."
    for (; *list; list += 4) if (!memcmp(tag, list, 4)) return true;
    return false;
}
#define PANES "pan1pic1txt1wnd1prt1bnd1scr1ali1"
#define USD_PANES "pic1pan1txt1wnd1"

static bool named(const uint8_t *p, uint32_t n, const char *name) { return n >= 76 && !strncmp((const char *)p + NAME, name, 24); }

static uint8_t *pane(uint8_t *d, size_t n, const char *name, const char *tags) {
    Sec s;
    for (size_t o = 20; next(d, n, &o, &s);) if (tag_is(s.tag, tags) && named(s.p, s.n, name)) return s.p;
    return NULL;
}

// The data of one user data entry with this name and type (1 int, 2 float).
static uint8_t *usd_value(uint8_t *u, uint32_t n, const char *key, int type) {
    for (uint32_t i = 0; n >= 4 && i < rd16le(u) && 16 + 12 * i <= n; i++) {
        uint32_t e = 4 + 12 * i, no = e + rd32le(u + e), o = e + rd32le(u + e + 4);
        if (no < n && !strncmp((char *)u + no, key, n - no) && u[e + 10] == type && rd16le(u + e + 8) && o + 4 <= n) return u + o;
    }
    return NULL;
}

// S_RoundRadius of every pane with this name; returns how many.
static int radius(uint8_t *d, size_t n, const char *name, double r) {
    Sec s;
    int hits = 0;
    bool hit = false;
    for (size_t o = 20; next(d, n, &o, &s);) {
        uint8_t *v;
        if (hit && tag_is(s.tag, "usd1") && (v = usd_value(s.p, s.n, "S_RoundRadius", 2))) { wrf(v, r); hits++; }
        hit = tag_is(s.tag, USD_PANES) && named(s.p, s.n, name);
    }
    return hits;
}

static void move(uint8_t *p, double dx, double dy) { wrf(p + POS, rdf(p + POS) + dx); wrf(p + POS + 4, rdf(p + POS + 4) + dy); }

// The cursor's still gradient (patches/cursor.py GRADIENT, ring_glow.py HALO_COLORS) in every picture pane.
static const uint8_t STILL[32] = {14, 129, 255, 255, 165, 145, 255, 255, 225, 255, 255, 255, 255, 190, 225, 255,
                                  135, 192, 255, 255, 210, 200, 255, 255, 240, 255, 255, 255, 255, 222, 240, 255};
static int still_colour(const uint8_t *c) {
    int hit = -1;                                // the last match, as in the Python dict
    for (int i = 0; i < 4; i++) { if (!memcmp(c, STILL + 4 * i, 4)) hit = i; if (!memcmp(c, STILL + 16 + 4 * i, 4)) hit = 4 + i; }
    return hit;
}
static bool still(const Theme *t, uint8_t *d, size_t n, bool write) {
    Sec s;
    bool any = false;
    for (size_t o = 20; next(d, n, &o, &s);) {
        if (!tag_is(s.tag, "pic1") || s.n < UVS) continue;
        int hits = 0;
        for (int i = 0; i < 4; i++) hits += still_colour(s.p + VERTEX + 4 * i) >= 0;
        if (hits < 2) continue;
        any = true;
        for (int i = 0; i < 4 && write; i++) {
            int k = still_colour(s.p + VERTEX + 4 * i);
            if (k >= 0) memcpy(s.p + VERTEX + 4 * i, t->still + 4 * k, 4);
        }
    }
    return any;
}

// ---- layouts, with new parts -----------------------------------------------------------------------

typedef struct { char tag[4]; uint8_t *p; uint32_t n; } Part;
typedef struct { uint8_t head[20]; Part *s; int n; } Layout;

static void lyt_free(Layout *l) { for (int i = 0; i < l->n; i++) free(l->s[i].p); free(l->s); memset(l, 0, sizeof *l); }

static uint8_t *copy(const void *d, size_t n) { uint8_t *p = malloc(n ? n : 1); if (p) memcpy(p, d, n); return p; }

// Puts a section at place `at`; the data is copied.
static bool lyt_insert(Layout *l, int at, const char *tag, const void *d, uint32_t n) {
    Part *s = realloc(l->s, (l->n + 1) * sizeof *s);
    if (!s) return false;
    l->s = s;
    uint8_t *p = copy(d, n);
    if (!p) return false;
    memmove(s + at + 1, s + at, (l->n - at) * sizeof *s);
    memcpy(s[at].tag, tag, 4); s[at].p = p; s[at].n = n;
    l->n++;
    return true;
}

static bool lyt_open(Layout *l, const Members *m, const char *name) {
    memset(l, 0, sizeof *l);
    size_t n;
    const uint8_t *d = member(m, name, &n);
    if (!d || n < 20 || memcmp(d, "FLYT", 4) || rd16le(d + 6) != 20) return false;
    memcpy(l->head, d, 20);
    Sec s;
    size_t o = 20;
    while (o < n) if (!next((uint8_t *)d, n, &o, &s) || !lyt_insert(l, l->n, s.tag, s.p, s.n)) { lyt_free(l); return false; }
    return true;
}

static bool lyt_save(Layout *l, Members *m, const char *name) {
    Buf b = {0};
    bool ok = buf_put(&b, l->head, 20);
    for (int i = 0; ok && i < l->n; i++) {
        uint8_t h[8];
        memcpy(h, l->s[i].tag, 4); wr32le(h + 4, l->s[i].n + 8);
        ok = buf_put(&b, h, 8) && buf_put(&b, l->s[i].p, l->s[i].n);
    }
    if (!ok) { buf_free(&b); return false; }
    wr32le(b.p + 12, (uint32_t)b.n); wr16(b.p + 16, l->n);
    return replace(m, name, &b);
}

static int lyt_find(const Layout *l, const char *tag, const char *name) {
    for (int i = 0; i < l->n; i++) if (!memcmp(l->s[i].tag, tag, 4) && (!name || named(l->s[i].p, l->s[i].n, name))) return i;
    return -1;
}

static bool lyt_set(Layout *l, int i, Buf *b) {  // takes b over
    if (!b->p) return false;
    free(l->s[i].p);
    l->s[i].p = b->p; l->s[i].n = (uint32_t)b->n;
    memset(b, 0, sizeof *b);
    return true;
}

static const char *texture_name(const Layout *l, unsigned k) {
    int i = lyt_find(l, "txl1", NULL);
    if (i < 0 || k >= rd16le(l->s[i].p)) return "";
    return (const char *)l->s[i].p + 4 + rd32le(l->s[i].p + 4 + 4 * k);
}

// Index of a texture name, added to the list when it is not there.
static int add_texture(Layout *l, const char *name) {
    int i = lyt_find(l, "txl1", NULL);
    if (i < 0) return -1;
    unsigned n = rd16le(l->s[i].p);
    for (unsigned k = 0; k < n; k++) if (!strcmp(texture_name(l, k), name)) return (int)k;
    Buf b = {0};
    uint32_t at = 4 * (n + 1);
    uint8_t w[4] = {(uint8_t)(n + 1), (uint8_t)((n + 1) >> 8), 0, 0};
    bool ok = buf_put(&b, w, 4);
    for (unsigned k = 0; k <= n; k++) {
        wr32le(w, at);
        ok = ok && buf_put(&b, w, 4);
        at += strlen(k < n ? texture_name(l, k) : name) + 1;
    }
    for (unsigned k = 0; k <= n; k++) { const char *s = k < n ? texture_name(l, k) : name; ok = ok && buf_put(&b, s, strlen(s) + 1); }
    ok = ok && buf_zero(&b, -b.n & 3);
    if (!ok || !lyt_set(l, i, &b)) { buf_free(&b); return -1; }
    return (int)n;
}

static uint8_t *material(const Layout *l, unsigned k, uint32_t *n) {
    int i = lyt_find(l, "mat1", NULL);
    if (i < 0) return NULL;
    uint8_t *p = l->s[i].p;
    unsigned cnt = rd16le(p);
    if (k >= cnt) return NULL;
    uint32_t a = rd32le(p + 4 + 4 * k) - 8, e = k + 1 < cnt ? rd32le(p + 8 + 4 * k) - 8 : l->s[i].n;
    if (a > e || e > l->s[i].n || e - a < 46) return NULL;
    *n = e - a;
    return p + a;
}

static int add_material(Layout *l, const uint8_t *e, uint32_t en) {
    int i = lyt_find(l, "mat1", NULL);
    if (i < 0) return -1;
    const uint8_t *p = l->s[i].p;
    unsigned n = rd16le(p);
    uint32_t old = 4 + 4 * n, body = l->s[i].n - old;            // the entries follow the table directly
    if (!n || rd32le(p + 4) - 8 != old) return -1;
    Buf b = {0};
    if (!buf_put(&b, p, old) || !buf_zero(&b, 4) || !buf_put(&b, p + old, body) || !buf_put(&b, e, en)) { buf_free(&b); return -1; }
    wr16(b.p, n + 1); wr16(b.p + 2, 0);
    for (unsigned k = 0; k < n; k++) wr32le(b.p + 4 + 4 * k, rd32le(p + 4 + 4 * k) + 4);
    wr32le(b.p + 4 + 4 * n, old + 4 + body + 8);
    return lyt_set(l, i, &b) ? (int)n : -1;
}

// ---- user data ---------------------------------------------------------------------------------------

#define USD_MAX 64
typedef struct { const char *name; uint8_t type; uint16_t cnt; const uint8_t *d; uint32_t n; uint8_t own[16]; bool is_own; } Entry;
typedef struct { Entry e[USD_MAX]; int n; } Usd;

static bool usd_parse(Usd *u, const uint8_t *p, uint32_t n) {
    u->n = 0;
    if (n < 4) return false;
    int cnt = rd16le(p);
    if (cnt > USD_MAX || 4 + 12 * (uint32_t)cnt > n) return false;
    for (int i = 0; i < cnt; i++) {
        uint32_t at = 4 + 12 * i, no = at + rd32le(p + at), o = at + rd32le(p + at + 4);
        if (no >= n || o > n || !memchr(p + no, 0, n - no)) return false;
        Entry *e = &u->e[i];
        e->name = (const char *)p + no; e->cnt = rd16le(p + at + 8); e->type = p[at + 10]; e->d = p + o; e->is_own = false;
        if (e->type == 0) { const uint8_t *z = memchr(p + o, 0, n - o); if (!z) return false; e->n = (uint32_t)(z - e->d) + 1; e->cnt = e->n; }
        else if (e->type < 3) e->n = 4 * e->cnt;
        else {                                       // up to the next name or value
            uint32_t end = n;
            for (int k = 0; k < cnt; k++) {
                uint32_t a = 4 + 12 * k, x = a + rd32le(p + a), y = a + rd32le(p + a + 4);
                if (x > o && x < end) end = x;
                if (y > o && y < end) end = y;
            }
            e->n = end - o;
        }
        if (e->n > n - o) return false;
    }
    u->n = cnt;
    return true;
}

static Entry *usd_own(Usd *u, const char *name, int type, int cnt) {         // this entry, with cnt zeros of its own
    Entry *e = NULL;
    for (int i = 0; i < u->n && !e; i++) if (!strcmp(u->e[i].name, name)) e = &u->e[i];
    if (!e) { if (u->n == USD_MAX) return NULL; e = &u->e[u->n++]; e->name = name; }
    e->type = type; e->cnt = cnt; e->n = 4 * cnt; e->is_own = true;
    memset(e->own, 0, sizeof e->own);
    return e;
}
static bool usd_ints(Usd *u, const char *name, int cnt, uint32_t first) {    // {first, 0, 0...}
    Entry *e = usd_own(u, name, 1, cnt);
    if (e) wr32le(e->own, first);
    return e;
}
static bool usd_floats(Usd *u, const char *name, int cnt, double all) {
    Entry *e = usd_own(u, name, 2, cnt);
    for (int i = 0; e && i < cnt; i++) wrf(e->own + 4 * i, all);
    return e;
}

// Palette binding: C_W (white channel) and C_B (black channel).
static bool usd_bind(Usd *u, uint32_t white, uint32_t black) {
    return usd_ints(u, "C_TI", 1, 0) && usd_ints(u, "C_Id", 1, 0) && usd_ints(u, "C_B", 4, black) && usd_ints(u, "C_W", 4, white);
}

static bool usd_build(const Usd *u, Buf *b) {
    uint32_t head = 4 + 12 * u->n;
    if (!buf_zero(b, head)) return false;
    wr16(b->p, u->n);
    for (int i = 0; i < u->n; i++) {
        const Entry *e = &u->e[i];
        uint32_t at = 4 + 12 * i;
        wr32le(b->p + at + 4, (uint32_t)b->n - at);
        wr16(b->p + at + 8, e->cnt); b->p[at + 10] = e->type;
        if (!buf_put(b, e->is_own ? e->own : e->d, e->n) || !buf_zero(b, -b->n & 3)) return false;
    }
    for (int i = 0; i < u->n; i++) {
        uint32_t at = 4 + 12 * i;
        wr32le(b->p + at, (uint32_t)b->n - at);
        if (!buf_put(b, u->e[i].name, strlen(u->e[i].name) + 1)) return false;
    }
    return buf_zero(b, -b->n & 3);
}

// ---- animations --------------------------------------------------------------------------------------

typedef struct { uint8_t *d; size_t n; uint32_t pai, table, count; } Anim;

static bool anim_open(Anim *a, uint8_t *d, size_t n) {
    for (uint32_t o = 16; d && o + 24 <= n; o += 4)
        if (!memcmp(d + o, "pai1", 4)) {
            *a = (Anim){d, n, o, rd32le(d + o + 16), rd16le(d + o + 14)};
            return o + rd32le(d + o + 4) == n && o + a->table + 4 * a->count <= n;
        }
    return false;
}
static uint8_t *anim_entry(const Anim *a, uint32_t i, uint32_t *n) {
    const uint8_t *t = a->d + a->pai + a->table;
    uint32_t s = a->pai + rd32le(t + 4 * i), e = i + 1 < a->count ? a->pai + rd32le(t + 4 * i + 4) : (uint32_t)a->n;
    if (s > e || e > a->n || e - s < 32) return NULL;
    *n = e - s;
    return a->d + s;
}

// Next curve of a pane's `magic` block for a target, with keys (frame, value, slope); start with *it = 0.
static uint8_t *anim_curve(const Anim *a, const char *pane_name, const char *magic, int target, uint32_t *it, int *keys) {
    uint32_t seen = 0;
    for (uint32_t i = 0; i < a->count; i++) {
        uint32_t n;
        uint8_t *e = anim_entry(a, i, &n);
        if (!e || strncmp((char *)e, pane_name, 28)) continue;
        for (int k = 0; k < e[28]; k++) {
            uint32_t o = rd32le(e + 32 + 4 * k);
            if (o + 8 > n || memcmp(e + o, magic, 4)) continue;
            for (int c = 0; c < e[o + 4]; c++) {
                uint32_t q = o + rd32le(e + o + 8 + 4 * c);
                if (q + 12 > n || e[q + 1] != target || rd16le(e + q + 2) != 2 || q + 12 + 12 * rd16le(e + q + 4) > n) continue;
                if (seen++ < *it) continue;
                *it = seen;
                *keys = rd16le(e + q + 4);
                return e + q + 12;
            }
        }
    }
    return NULL;
}

static bool anim_frames(const Anim *a, int frames) {
    wr16(a->d + a->pai + 8, frames);
    for (uint32_t o = 16; o + 0x1c <= a->n; o += 4)
        if (!memcmp(a->d + o, "pat1", 4)) { wr16(a->d + o + 0x1a, rd16le(a->d + o + 0x18) + frames); return true; }
    return false;
}

// ---- textures ----------------------------------------------------------------------------------------

typedef struct { const char *name; const uint8_t *lin; uint32_t w, h, block, bpe, bh_log2, fmt, comp; } NewTex;   // fmt, comp 0: keep
typedef struct { uint32_t o, mp, mips, size, bh; uint64_t data; } TexAt;

static size_t align_up(size_t v, size_t a) { return (v + a - 1) / a * a; }

// Rebuilds the texture data with one texture replaced (formats/bntx.py repack).
static bool bntx_replace(Members *m, const NewTex *x) {
    size_t n;
    uint8_t *b = edit(m, "timg/__Combined.bntx", &n);
    NEED(b && n > 0x40 && !memcmp(b, "BNTX", 4));
    uint32_t brtd = (uint32_t)rd64(b + 0x30), rlt = rd32le(b + 0x18), count = rd32le(b + 0x24), arr = (uint32_t)rd64(b + 0x28);
    NEED(brtd + 16 <= n && rlt + 16 <= n && !memcmp(b + brtd, "BRTD", 4) && !memcmp(b + rlt, "_RLT", 4) && count && arr + 8 * (size_t)count <= n);
    TexAt *t = malloc(count * sizeof *t);
    uint32_t wb = (x->w + x->block - 1) / x->block, hb = (x->h + x->block - 1) / x->block;
    size_t size = swizzled_size(wb, hb, x->bpe, 1u << x->bh_log2), nl = strlen(x->name);
    uint8_t *data = malloc(size);
    Buf out = {0};
    bool ok = t && data;
    if (ok) swizzle(x->lin, data, wb, hb, x->bpe, 1u << x->bh_log2);
    int hit = -1;
    for (uint32_t i = 0; ok && i < count; i++) {
        uint32_t o = (uint32_t)rd64(b + arr + 8 * i);
        if (!(ok = o + 0x78 <= n)) break;
        uint32_t nm = (uint32_t)rd64(b + o + 0x60);
        TexAt v = {o, (uint32_t)rd64(b + o + 0x70), rd16le(b + o + 0x16), rd32le(b + o + 0x50), rd32le(b + o + 0x34), 0};
        if (!(ok = nm + 2 + nl <= n && v.mp + 8 * v.mips <= n && v.mips)) break;
        v.data = rd64(b + v.mp);
        ok = v.data + v.size <= n;
        if (rd16le(b + nm) == nl && !memcmp(b + nm + 2, x->name, nl)) {
            hit = (int)o;
            wr32le(b + o + 0x24, x->w); wr32le(b + o + 0x28, x->h); wr32le(b + o + 0x34, x->bh_log2);
            if (x->fmt) wr32le(b + o + 0x1c, x->fmt);
            if (x->comp) wr32le(b + o + 0x58, x->comp);
        }
        uint32_t k = i;                              // by the place of the data
        for (; k && t[k - 1].data > v.data; k--) t[k] = t[k - 1];
        t[k] = v;
    }
    ok = ok && hit >= 0;
    size_t start = ok ? (size_t)t[0].data : 0;
    ok = ok && start <= rlt && buf_reserve(&out, n + size + 0x2000) && buf_put(&out, b, start);
    for (uint32_t i = 0; ok && i < count; i++) {
        TexAt *v = &t[i];
        bool is = v->o == (uint32_t)hit;
        uint32_t bh = is ? x->bh_log2 : v->bh & 31;
        size_t have = is ? size : v->size, sz = align_up(have, 0x200), off = align_up(out.n, (size_t)0x200 << bh);
        ok = buf_zero(&out, off - out.n) && buf_put(&out, is ? data : b + v->data, have) && buf_zero(&out, sz - have);
        if (!ok) break;
        uint64_t delta = off - v->data;
        for (uint32_t k = 0; k < v->mips; k++) wr64(out.p + v->mp + 8 * k, rd64(b + v->mp + 8 * k) + delta);
        wr32le(out.p + v->o + 0x50, (uint32_t)sz);
    }
    if (ok) {
        uint32_t end = (uint32_t)align_up(out.n, 0x1000);
        ok = buf_zero(&out, end - out.n) && buf_put(&out, b + rlt, n - rlt);
        if (ok) {
            uint8_t *p = out.p;
            wr64(p + brtd + 8, end - brtd);
            wr32le(p + 0x18, end); wr32le(p + 0x1c, (uint32_t)out.n); wr32le(p + end + 4, end);
            for (uint32_t s = 0, ns = rd32le(p + end + 8); s < ns && end + 0x28 + 0x18 * s <= out.n; s++)
                if (rd32le(p + end + 0x18 + 0x18 * s) == brtd) wr32le(p + end + 0x1c + 0x18 * s, end - brtd);
        }
    }
    free(t); free(data);
    if (!ok) { buf_free(&out); return false; }
    return replace(m, "timg/__Combined.bntx", &out);
}

// ---- the theme's parts -------------------------------------------------------------------------------

static bool dialogs(const Theme *t, Members *m) {
    static const char *const FILES[] = {"blyt/DBaseNml.bflyt", "blyt/CtrlDBase2.bflyt", "blyt/CtrlGuideStrap.bflyt",
                                        "blyt/CtrlGuideStrapForPalma.bflyt", "blyt/BtnDialogNml.bflyt"};
    static const char *const BUTTON[] = {"P_BtnBase", "P_BtnFocusKeyInv", "P_BtnDecideKey", "P_BtnTouch"};
    for (int i = 0; i < 5; i++) {
        if (sarc_find(m->s, FILES[i]) < 0) continue;
        size_t n;
        uint8_t *d = edit(m, FILES[i], &n);
        NEED(d);
        if (i < 4) NEED(radius(d, n, "P_Base", t->dialog));
        for (int k = 0; i == 4 && k < 4; k++) NEED(radius(d, n, BUTTON[k], t->dialog) || !pane(d, n, BUTTON[k], USD_PANES));
    }
    return true;
}

static bool turning_cursor(const Theme *t, Members *m) {
    size_t n;
    Tex x;
    const uint8_t *b = member(m, "timg/__Combined.bntx", &n);
    NEED(b && tex_find(b, n, "CursorEff_08^w", &x));
    NewTex nt = {"CursorEff_08^w", t->rainbow, 64, 64, 4, 16, x.layout & 7, 0x1c01, 0x05040302};
    NEED(bntx_replace(m, &nt));
    Anim a;
    uint8_t *d = edit(m, "anim/Cursor3_Wait.bflan", &n);
    NEED(d && anim_open(&a, d, n));
    uint32_t it = 0;
    int keys;
    uint8_t *c = anim_curve(&a, "P_Main", "FLTS", 2, &it, &keys);
    NEED(c && keys == 2);
    double slope = -360.0 / t->frames;
    wrf(c, 0); wrf(c + 4, -90); wrf(c + 8, slope);
    wrf(c + 12, t->frames); wrf(c + 16, -450); wrf(c + 20, slope);
    return anim_frames(&a, t->frames);
}

// The overlay's cursors turn through their vertex colours: their FLVC block has the same size for every theme.
static bool overlay_cursor(const Theme *t, Members *m, const char *file, const char *pane_name) {
    if (sarc_find(m->s, file) < 0) return true;
    size_t n;
    uint8_t *d = edit(m, file, &n);
    Anim a;
    NEED(d && anim_open(&a, d, n));
    for (uint32_t i = 0; i < a.count; i++) {
        uint32_t en;
        uint8_t *e = anim_entry(&a, i, &en);
        if (!e || strncmp((char *)e, pane_name, 28) || e[28] != 1 || rd32le(e + 32) != 36 || en != 36 + t->flvc_n || memcmp(e + 36, "FLVC", 4)) continue;
        memcpy(e + 36, t->flvc, t->flvc_n);
        return anim_frames(&a, t->frames);
    }
    return false;
}

static bool tiles(const Theme *t, Members *m) {
    size_t n;
    double r = t->tiles;
    uint8_t *d = edit(m, "blyt/RdtBtnIconGame.bflyt", &n);
    NEED(d);
    static const char *const P[] = {"P_BtnBase", "P_PresentBack", "P_IconGame", "P_Blank", "P_BtnDecideKey", "P_BtnTouch"};
    for (int i = 0; i < 6; i++) NEED(radius(d, n, P[i], r) || !pane(d, n, P[i], USD_PANES));
    NEED(radius(d, n, "P_InnerCursor", r + 4.0) || !pane(d, n, "P_InnerCursor", USD_PANES));
    d = edit(m, "blyt/Cursor3.bflyt", &n);
    return d && radius(d, n, "P_Main", r + 8.0) && radius(d, n, "P_Grow", r + 8.0);
}

#define PICTURE_TEX "White1x1A128^s"
static bool picture(const Theme *t, Members *m) {
    NewTex x = {PICTURE_TEX, t->picture, t->pic_w, t->pic_h, t->pic_bc1 ? 4 : 1, t->pic_bc1 ? 8 : 4, t->pic_bc1 ? 1 : 2,
                t->pic_bc1 ? 0x1a01 : 0x0b01, 0x05040302};
    NEED(bntx_replace(m, &x));
    size_t n;
    uint8_t *b = edit(m, "timg/__Combined.bntx", &n);
    Tex at;
    NEED(b && tex_find(b, n, PICTURE_TEX, &at));
    b[at.brti + 0x10] = 1;
    wr32le(b + at.brti + 0x20, 0x20);

    Layout base, bg = {0};
    NEED(lyt_open(&base, m, "blyt/RdtBase.bflyt"));
    uint8_t mat[512];
    uint32_t mn = 0;
    int i = lyt_find(&base, "pic1", "P_NavPill");
    const uint8_t *e = i < 0 ? NULL : material(&base, rd16le(base.s[i].p + MATERIAL), &mn);
    bool ok = e && mn <= sizeof mat;
    if (ok) memcpy(mat, e, mn);
    lyt_free(&base);
    ok = ok && lyt_open(&bg, m, "blyt/BgNml.bflyt");
    if (ok) {
        memset(mat, 0, 28);
        strcpy((char *)mat, "P_ThemePicture");
        int tex = add_texture(&bg, PICTURE_TEX), mi = -1;
        wr16(mat + 44, tex);
        if (tex >= 0) mi = add_material(&bg, mat, mn);
        i = lyt_find(&bg, "pic1", "P_Bg_00");
        uint8_t *p = i >= 0 && mi >= 0 && bg.s[i].n >= UVS + 32 ? copy(bg.s[i].p, bg.s[i].n) : NULL;
        Usd u = {.n = 0};
        Buf ub = {0};
        ok = p && usd_bind(&u, 68, 66) && usd_build(&u, &ub);
        if (ok) {
            memset(p + NAME, 0, 24);
            strcpy((char *)p + NAME, "P_ThemePicture");
            wr16(p + MATERIAL, mi); wr16(p + MATERIAL + 2, 1);
            static const float UV[8] = {0, 0, 1, 0, 0, 1, 1, 1};
            for (int k = 0; k < 8; k++) wrf(p + UVS + 4 * k, UV[k]);
            int j = i + 1 < bg.n && !memcmp(bg.s[i + 1].tag, "usd1", 4) ? i + 2 : i + 1;
            ok = lyt_insert(&bg, j, "pic1", p, bg.s[i].n) && lyt_insert(&bg, j + 1, "usd1", ub.p, (uint32_t)ub.n) &&
                 lyt_save(&bg, m, "blyt/BgNml.bflyt");
        }
        free(p); buf_free(&ub);
    }
    lyt_free(&bg);
    return ok;
}

// buttons in the theme file's order: layout, main texture, the palette entry the icon has (0: its round base),
// the entry of its own (patches/custom_icon.py BUTTONS, COLOUR_IDS; nav_icon_colour.py PLAN)
static const struct { const char *layout, *texture; int standard, own; } BUTTONS[THEME_BUTTONS] = {
    {"RdtBtnLR", "RdtIcoLR_00^s", 0, 26}, {"RdtBtnNtf", "RdtIcoNews_00_Home^s", 115, 50}, {"RdtBtnShop", "RdtIcoShop^s", 4, 59},
    {"RdtBtnPvr", "RdtIcoPvr_00^s", 33, 69}, {"RdtBtnSplay", "RdtIcoHomeSplayFrame^s", 110, 108}, {"RdtBtnCtrl", "RdtIcoCtrl_00^s", 28, 114},
    {"RdtBtnVgc", "RdtIcoHomeVgc^s", 28, 10}, {"RdtBtnSet", "RdtIcoSet^s", 28, 42}, {"RdtBtnPow", "RdtIcoPwrForm^s", 28, 57}};
#define OWN_PANE "P_OwnIcon"

static const char *pane_texture(const Layout *l, const Part *p) {
    uint32_t n;
    const uint8_t *e = material(l, rd16le(p->p + MATERIAL), &n);
    return e ? texture_name(l, rd16le(e + 44)) : "";
}

// the ways an icon can move when its button is pressed: patches/custom_icon.py MOVES (tests/test_units.py compares them);
// the first nine are the buttons' own
typedef struct { int target, n; float keys[6][2]; } Curve;
static const Curve MOVES[THEME_MOVES][2] = {
    {{6, 6, {{0, 1}, {3, 0.84f}, {8, 1.14f}, {13, 0.95f}, {17, 1.06f}, {22, 1}}},
     {7, 6, {{0, 1}, {3, 0.84f}, {8, 1.14f}, {13, 0.95f}, {17, 1.06f}, {22, 1}}}},   // beat
    {{1, 6, {{0, 0}, {3, -2}, {9, 7}, {15, 0}, {18, 1.5f}, {21, 0}}},
     {7, 5, {{0, 1}, {3, 0.84f}, {9, 1.06f}, {15, 0.92f}, {21, 1}}}},   // hop
    {{5, 5, {{0, 0}, {4, -14}, {10, 10}, {16, -5}, {22, 0}}},
     {0, 5, {{0, 0}, {4, -4.1f}, {10, 3}, {16, -1.5f}, {22, 0}}}},   // swing
    {{6, 4, {{0, 1}, {3, 0.76f}, {9, 1.12f}, {15, 1}}},
     {7, 4, {{0, 1}, {3, 0.76f}, {9, 1.12f}, {15, 1}}}},   // shutter
    {{0, 5, {{0, 0}, {4, -4}, {10, 8}, {16, -2}, {21, 0}}},
     {6, 4, {{0, 1}, {4, 0.9f}, {8, 1.12f}, {16, 1}}}},   // throw
    {{5, 6, {{0, 0}, {3, 18}, {8, -15}, {13, 9}, {18, -4}, {22, 0}}}},   // shake
    {{6, 4, {{0, 1}, {6, 0.06f}, {13, 1.08f}, {19, 1}}}},   // flip
    {{5, 2, {{0, 0}, {20, -360}}}},   // turn
    {{6, 4, {{0, 1}, {4, 0.74f}, {9, 0.74f}, {19, 1}}},
     {7, 4, {{0, 1}, {4, 0.74f}, {9, 0.74f}, {19, 1}}}},   // push
    {{6, 4, {{0, 1}, {3, 0.8f}, {9, 1.1f}, {15, 1}}},
     {7, 4, {{0, 1}, {3, 0.8f}, {9, 1.1f}, {15, 1}}}},   // bounce
};

// a table value as the decimal it was written as, in double, as Python has it
#define DEC(f) (rint((double)(f) * 1000) / 1000)

// the animation entry of the icon's pane with those curves (hermite keys, slopes 0) -> its size
static uint32_t press_entry(uint8_t e[256], int move, double size) {
    int tags = MOVES[move][1].n ? 2 : 1;
    uint32_t at = 8 + 4 * tags;                  // from the tag
    memset(e, 0, 256);
    strcpy((char *)e, OWN_PANE);
    e[28] = 1; wr32le(e + 32, 36);
    memcpy(e + 36, "FLPA", 4); e[40] = tags;
    for (int c = 0; c < tags; c++) {
        const Curve *v = &MOVES[move][c];
        uint8_t *p = e + 36 + at;
        wr32le(e + 44 + 4 * c, at);
        p[1] = v->target; wr16(p + 2, 2); wr16(p + 4, v->n); wr32le(p + 8, 12);
        for (int i = 0; i < v->n; i++) {         // 0, 1: a way in px, larger with the icon
            wrf(p + 12 + 12 * i, v->keys[i][0]);
            wrf(p + 16 + 12 * i, v->target < 2 ? DEC(v->keys[i][1]) * (size / 40) : v->keys[i][1]);
        }
        at += 12 + 12 * v->n;
    }
    return 36 + at;
}

static bool icon_pane(Layout *l, const char *texture, double size) {
    int src = -1, base = lyt_find(l, "pic1", "P_PictBase"), grp = -1;
    for (int i = 0; i < l->n && src < 0; i++) if (!memcmp(l->s[i].tag, "pic1", 4) && !strcmp(pane_texture(l, &l->s[i]), texture)) src = i;
    for (int i = 0; i < l->n && grp < 0; i++)
        if (!memcmp(l->s[i].tag, "grp1", 4) && l->s[i].n >= 36 && !strncmp((char *)l->s[i].p, "G_Effect", 33)) grp = i;
    NEED(src >= 0 && base >= 0 && grp >= 0 && base + 1 < l->n && src + 1 < l->n && l->s[src].n >= UVS + 32);
    uint8_t name[24] = OWN_PANE;                 // first the group: it is behind the panes, so no index moves
    uint8_t *g = realloc(l->s[grp].p, l->s[grp].n + 24);
    NEED(g);
    memcpy(g + l->s[grp].n, name, 24);
    l->s[grp].p = g; l->s[grp].n += 24;
    wr16(g + 34, rd16le(g + 34) + 1);
    for (int i = 0; i < l->n; i++)               // the original icon
        if (!memcmp(l->s[i].tag, "pic1", 4) && !strncmp(pane_texture(l, &l->s[i]), "RdtIco", 6)) l->s[i].p[0] &= ~1;
    uint32_t pn = l->s[src].n;
    uint8_t *p = copy(l->s[src].p, pn);
    NEED(p);
    memcpy(p + NAME, name, 24);
    p[0] = l->s[base].p[0] | 1; p[1] = l->s[base].p[1]; p[2] = 255;
    static const float UV[8] = {0, 0, 1, 0, 0, 1, 1, 1};
    memset(p + POS, 0, 24);                      // position and rotation
    wrf(p + SCALE, 1); wrf(p + SCALE + 4, 1); wrf(p + SIZE, size); wrf(p + SIZE + 4, size);
    for (int k = 0; k < 8; k++) wrf(p + UVS + 4 * k, UV[k]);
    int at = !memcmp(l->s[base + 1].tag, "usd1", 4) ? base + 2 : base + 1;
    bool has = !memcmp(l->s[src + 1].tag, "usd1", 4);
    uint32_t un = has ? l->s[src + 1].n : 4;
    uint8_t *u = has ? copy(l->s[src + 1].p, un) : calloc(1, 4);
    bool ok = u && lyt_insert(l, at, "pic1", p, pn) && lyt_insert(l, at + 1, "usd1", u, un);
    free(p); free(u);
    return ok;
}

static bool set_icon(const Theme *t, Members *m, int k) {
    char lyt[64], anim[64];
    snprintf(lyt, sizeof lyt, "blyt/%s.bflyt", BUTTONS[k].layout);
    snprintf(anim, sizeof anim, "anim/%s_Effect.bflan", BUTTONS[k].layout);
    Layout l;
    NEED(lyt_open(&l, m, lyt));
    double size = t->has_buttons ? t->icon_size[k] : 40;
    int press = t->has_buttons ? t->press[k] : k;
    bool ok = icon_pane(&l, BUTTONS[k].texture, size) && lyt_save(&l, m, lyt);
    lyt_free(&l);
    NEED(ok);
    // the press animation: only the flash and the news glow stay, and the icon gets its movement
    size_t n;
    uint8_t *d = edit(m, anim, &n);
    Anim a;
    NEED(d && anim_open(&a, d, n));
    uint8_t own[256];                            // 36 + 16 + 2 curves of up to 84
    uint32_t own_n = press < THEME_MOVES ? press_entry(own, press, size) : 0, last = a.count + (own_n > 0);
    Buf b = {0}, body = {0};
    uint32_t kept = 0, offs[64];
    for (uint32_t i = 0; ok && i < last; i++) {
        uint32_t en = own_n;
        uint8_t *e = i < a.count ? anim_entry(&a, i, &en) : own;
        ok = e != NULL;
        if (!ok || (i < a.count && strncmp((char *)e, "P_Effect", 28) && strncmp((char *)e, "N_ActiveEffect", 28))) continue;
        ok = kept < 64;
        if (ok) { offs[kept++] = (uint32_t)body.n; ok = buf_put(&body, e, en); }
    }
    ok = ok && buf_put(&b, d, a.pai + a.table);
    for (uint32_t i = 0; ok && i < kept; i++) { uint8_t w[4]; wr32le(w, a.table + 4 * kept + offs[i]); ok = buf_put(&b, w, 4); }
    ok = ok && buf_put(&b, body.p, body.n);
    buf_free(&body);
    if (!ok) { buf_free(&b); return false; }
    wr32le(b.p + 12, (uint32_t)b.n); wr32le(b.p + a.pai + 4, (uint32_t)b.n - a.pai); wr16(b.p + a.pai + 14, kept);
    NewTex x = {BUTTONS[k].texture, t->icon[k], 60, 60, 4, 8, 0, 0x1d01, 0x02010101};
    return replace(m, anim, &b) && bntx_replace(m, &x);
}

static bool set_colour(Members *m, int k) {
    char lyt[64];
    snprintf(lyt, sizeof lyt, "blyt/%s.bflyt", BUTTONS[k].layout);
    Layout l;
    NEED(lyt_open(&l, m, lyt));
    char chosen[16][25];
    int nc = 0;
    memcpy(chosen[nc++], "P_Effect", 9);
    if (!BUTTONS[k].standard) memcpy(chosen[nc++], "P_PictBase", 11);
    for (int i = 0; BUTTONS[k].standard && i + 1 < l.n && nc < 16; i++) {
        if (memcmp(l.s[i].tag, "pic1", 4) || memcmp(l.s[i + 1].tag, "usd1", 4)) continue;
        const uint8_t *v = usd_value(l.s[i + 1].p, l.s[i + 1].n, "C_W", 1);
        if (v && rd32le(v) == (uint32_t)BUTTONS[k].standard) snprintf(chosen[nc++], 25, "%.24s", (char *)l.s[i].p + NAME);
    }
    bool ok = nc < 16;
    for (int i = 0; ok && i < l.n; i++) {
        bool hit = false;
        for (int c = 0; c < nc && !hit; c++) hit = tag_is(l.s[i].tag, USD_PANES) && named(l.s[i].p, l.s[i].n, chosen[c]);
        // Part.tag has no closing 0, but tag_is compares 4 letters only
        if (!hit) continue;
        if (!memcmp(l.s[i].tag, "pic1", 4)) for (int c = 0; c < 4; c++) memset(l.s[i].p + VERTEX + 4 * c, 255, 3);
        bool has = i + 1 < l.n && !memcmp(l.s[i + 1].tag, "usd1", 4);
        static const uint8_t NONE[4] = {0};
        Usd u;
        Buf b = {0};
        ok = (has || lyt_insert(&l, i + 1, "usd1", NONE, 4)) && usd_parse(&u, l.s[i + 1].p, l.s[i + 1].n) &&
             usd_bind(&u, BUTTONS[k].own, BUTTONS[k].own) && usd_build(&u, &b) && lyt_set(&l, i + 1, &b);
        buf_free(&b);
    }
    ok = ok && lyt_save(&l, m, lyt);
    lyt_free(&l);
    return ok;
}

// patches/home_layout.py arrange: the same arithmetic, in double
static bool scaled_keys(Members *m, const char *file, const char *pane_name, double mul, double add) {
    size_t n;
    uint8_t *d = edit(m, file, &n), *c;
    Anim a;
    NEED(d && anim_open(&a, d, n));
    uint32_t it = 0;
    int keys, found = 0;
    while ((c = anim_curve(&a, pane_name, "FLPA", 0, &it, &keys)))
        for (int i = 0; i < keys; i++, found++) wrf(c + 12 * i + 4, rdf(c + 12 * i + 4) * mul + add);
    return found > 0;
}

// Puts the pane `inside` into a new one.
static int any_pane(const Layout *l, const char *name) {
    for (int i = 0; i < l->n; i++) if (tag_is(l->s[i].tag, PANES) && named(l->s[i].p, l->s[i].n, name)) return i;
    return -1;
}
static bool wrap(Layout *l, const char *inside, const char *name, double turn, double wide, double high, int alpha, double up) {
    int i = any_pane(l, inside), j = i + 1, depth = 0;
    NEED(i >= 0);
    for (; j < l->n && (depth || tag_is(l->s[j].tag, "usd1pas1")); j++) depth += tag_is(l->s[j].tag, "pas1") - tag_is(l->s[j].tag, "pae1");
    uint8_t p[76] = {3, 0, (uint8_t)alpha};
    strcpy((char *)p + NAME, name);
    wrf(p + ROT + 8, turn);
    wrf(p + POS + 4, up); wrf(p + SCALE, wide); wrf(p + SCALE + 4, high); wrf(p + SIZE, 10); wrf(p + SIZE + 4, 10);
    return lyt_insert(l, j, "pae1", "", 0) && lyt_insert(l, i, "pas1", "", 0) && lyt_insert(l, i, "pan1", p, sizeof p);
}

// patches/home_layout.py pick
#define PICK "N_ThemePick"
static uint8_t *pick_curve(uint8_t *p, int target, int n, const double (*keys)[2]) {
    p[1] = target; wr16(p + 2, 2); wr16(p + 4, n); wr32le(p + 8, 12);
    for (int i = 0; i < n; i++) { wrf(p + 12 + 12 * i, keys[i][0]); wrf(p + 16 + 12 * i, keys[i][1]); }
    return p + 12 + 12 * n;
}
// what a selected game does on its way, MOVE_CURVES there: turn, width, height, up; keys (frame, value), up to frame 0
typedef struct { double k[3][2]; } Way;
#define OVER {{{6, 0.05}, {13, 1.06}}}
#define BOUNCE {{{8, 1.12}, {13, 0.97}}}
static const Way GAME_CURVES[TM_COUNT][4] = {
    [TM_FLIP] = {[1] = OVER}, [TM_TUMBLE] = {[2] = OVER}, [TM_BOUNCE] = {[1] = BOUNCE, [2] = BOUNCE},
    [TM_HOP] = {[3] = {{{7, 26}, {13, -4}}}}, [TM_SWING] = {[0] = {{{5, -9}, {10, 6}, {14, -3}}}},
    [TM_STRETCH] = {[1] = {{{6, 0.84}, {12, 1.07}}}, [2] = {{{6, 1.16}, {12, 0.95}}}}};
static bool pick_anim(const Theme *t, Members *m, const char *file, bool on, int alpha) {
    int move = on ? t->game_move : TM_NONE, frames = !on ? 6 : move ? 18 : 8;
    int curves = t->game_drop != 0 || GAME_CURVES[move][3].k[0][0] ? 4 : 3;
    uint8_t e[480] = PICK, *q = e + 40 + 8 + 4 * curves;     // the entry: two tags, the first with these curves
    e[28] = 2; wr32le(e + 32, 40); memcpy(e + 40, "FLPA", 4); e[44] = curves;
    const double high = t->games[TG_SIZE] / 100;
    double rest[4] = {t->games[TG_TILT] + (move == TM_SPIN ? 360 : 0), high * t->game_width / 100, high, 0 - t->game_drop};
    for (int c = 0; c < curves; c++) {           // turn, width, height, up
        double k[5][2] = {{0, 0}}, chosen = c == 1 || c == 2 ? 1 : 0;
        int n = 0;
        k[n++][1] = on ? rest[c] : chosen;
        for (int i = 0; i < 3 && GAME_CURVES[move][c].k[i][0]; i++, n++) memcpy(k[n], GAME_CURVES[move][c].k[i], sizeof k[n]);
        k[n][0] = frames; k[n++][1] = on ? chosen : rest[c];
        wr32le(e + 48 + 4 * c, (uint32_t)(q - e) - 40);
        q = pick_curve(q, c == 3 ? 1 : 5 + c, n, k);
    }
    wr32le(e + 36, (uint32_t)(q - e));
    memcpy(q, "FLVC", 4); q[4] = 1; wr32le(q + 8, 12);
    const double fade[2][2] = {{0, on ? alpha : 255}, {frames, on ? 255 : alpha}};
    q = pick_curve(q + 12, 16, 2, fade);

    size_t n;
    uint8_t *d = edit(m, file, &n);
    Anim a;
    NEED(d && anim_open(&a, d, n) && a.count);
    uint32_t from = a.pai + a.table;
    NEED(rd32le(d + from) == a.table + 4 * a.count);         // the entries follow the table directly
    Buf b = {0};
    uint8_t w[4] = {0};
    bool ok = buf_put(&b, d, from + 4 * a.count) && buf_put(&b, w, 4) && buf_put(&b, d + from + 4 * a.count, n - from - 4 * a.count) && buf_put(&b, e, q - e);
    if (!ok) { buf_free(&b); return false; }
    for (uint32_t i = 0; i < a.count; i++) wr32le(b.p + from + 4 * i, rd32le(d + from + 4 * i) + 4);
    wr32le(b.p + from + 4 * a.count, (uint32_t)(n - a.pai) + 4);
    wr32le(b.p + 12, (uint32_t)b.n); wr32le(b.p + a.pai + 4, (uint32_t)b.n - a.pai); wr16(b.p + a.pai + 14, a.count + 1);
    if (!anim_open(&a, b.p, b.n) || !anim_frames(&a, frames)) { buf_free(&b); return false; }
    return replace(m, file, &b);
}
static bool pick(const Theme *t, Members *m, int parts) {   // parts 1: only the games, not All Software
    static const char *const P[2][4] = {{"blyt/RdtBtnIconGame.bflyt", "N_Delete", "anim/RdtBtnIconGame_FocusKey.bflan", "anim/RdtBtnIconGame_UnfocusKey.bflan"},
        {"blyt/RdtBtnFullLauncher.bflyt", "N_DecideKey", "anim/RdtBtnFullLauncher_FocusKey.bflan", "anim/RdtBtnFullLauncher_UnFocusKey.bflan"}};
    const double *g = t->games;
    if (g[TG_SIZE] == 100 && g[TG_OPACITY] == 100 && !g[TG_TILT] && t->game_width == 100 && !t->game_drop && !t->game_move) return true;
    int alpha = (int)rint(255 * g[TG_OPACITY] / 100);
    for (int k = 0; k < parts; k++) {
        Layout l;
        NEED(lyt_open(&l, m, P[k][0]));
        int grp = -1;
        for (int i = 0; i < l.n && grp < 0; i++) if (!memcmp(l.s[i].tag, "grp1", 4) && l.s[i].n >= 36 && !strncmp((char *)l.s[i].p, "G_BtnKey", 33)) grp = i;
        uint8_t *q = grp < 0 ? NULL : realloc(l.s[grp].p, l.s[grp].n + 24);
        if (q) {
            memset(q + l.s[grp].n, 0, 24);
            strcpy((char *)q + l.s[grp].n, PICK);
            l.s[grp].p = q; l.s[grp].n += 24;
            wr16(q + 34, rd16le(q + 34) + 1);
        }
        bool ok = q && wrap(&l, P[k][1], PICK, g[TG_TILT], g[TG_SIZE] / 100 * t->game_width / 100, g[TG_SIZE] / 100, alpha, 0 - t->game_drop) && lyt_save(&l, m, P[k][0]);
        lyt_free(&l);
        NEED(ok && pick_anim(t, m, P[k][2], true, alpha) && pick_anim(t, m, P[k][3], false, alpha));
    }
    return true;
}

// patches/home_layout.py border
static bool bar_border(const Theme *t, Members *m) {
    Layout l;
    NEED(lyt_open(&l, m, "blyt/RdtBase.bflyt"));
    int i = lyt_find(&l, "pic1", "P_NavPill");
    Usd u;
    Buf b = {0};
    bool ok = i >= 0 && i + 1 < l.n && !memcmp(l.s[i + 1].tag, "usd1", 4) && usd_parse(&u, l.s[i + 1].p, l.s[i + 1].n) &&
              usd_ints(&u, "S_BorderDrawMode", 1, 1) && usd_floats(&u, "S_BorderVolume", 1, 1) && usd_floats(&u, "S_BorderSize", 1, t->bar_border) &&
              usd_ints(&u, "S_BorderColorSelect0", 1, 23) && usd_floats(&u, "S_BorderColor0", 4, 1) &&
              usd_build(&u, &b) && lyt_set(&l, i + 1, &b) && lyt_save(&l, m, "blyt/RdtBase.bflyt");
    buf_free(&b);
    lyt_free(&l);
    return ok;
}

static void put(uint8_t *p, double x, double y) { wrf(p + POS, x); wrf(p + POS + 4, y); wrf(p + POS + 8, 0); }
static void put_scale(uint8_t *p, double x, double y) { wrf(p + SCALE, x); wrf(p + SCALE + 4, y); }
static void put_size(uint8_t *p, double w, double h) { wrf(p + SIZE, w); wrf(p + SIZE + 4, h); }

// The HOME buttons' parts of RdtBase, `along` px apart from left to right at the height y, or `down` px apart from top to bottom, in a bar
// drawn at the scale k. Those that are not on HOME are switched off and far off the screen, where the cursor never goes (patches/home_layout.py show).
static bool show(const Theme *t, uint8_t *d, size_t n, double along, double down, double k, double y) {
    static const char *const NAV[] = {"L_BtnLR", "L_BtnNoti", "L_BtnShop", "L_BtnPvr", "L_BtnSplay", "L_BtnCtrl", "L_BtnVgc", "L_BtnSet", "L_BtnPow"};
    for (int i = 0; i < THEME_BUTTONS; i++) {
        uint8_t *p = pane(d, n, NAV[i], PANES);
        double slot = t->button_at[i] - (t->nbuttons - 1) / 2.0;
        NEED(p);
        if (t->button_at[i] == 255) { put(p, 1, 9999); p[0] &= ~1; }
        else put(p, along ? slot * along / k : 0, down ? -slot * down / k : y);
    }
    return true;
}

static bool arrange(const Theme *t, Members *m) {
    const double *v = t->layout, TILE = 256, GAP = 14, WINDOW_LEFT = -540;
    size_t n;
    uint8_t *d = edit(m, "blyt/RdtBase.bflyt", &n), *p;
    NEED(d);
    double pitch = v[TL_TILE_SIZE] + v[TL_TILE_GAP], first = WINDOW_LEFT + pitch / 2;
    char name[32];
    for (int i = 0; i <= 12; i++) {
        snprintf(name, sizeof name, "N_Icon_%02d", i);
        NEED((p = pane(d, n, name, PANES)));
        if (i < 12) { wrf(p + POS, first + i * pitch); wrf(p + SIZE, pitch); }
        else wrf(p + POS, first + (12 - 0.5) * pitch + 214.0 / 2);          // All Software
    }
    NEED((p = pane(d, n, "L_BtnChangeUser", PANES)));
    move(p, 0, -(v[TL_TILE_SIZE] - TILE) / 2);
    static const char *const ROWS[] = {"N_ScrollArea", "N_ScrollWindow", "T_Blank", "N_GameRoot"};
    for (int i = 0; i < 4; i++) { NEED((p = pane(d, n, ROWS[i], PANES))); move(p, 0, v[TL_ROW_Y]); }
    double bar = 844.0 + 8 * (v[TL_BAR_SPACING] - 92.5), room = 620.0 - bar / 2, x = v[TL_BAR_X];
    if (room < 0) room = 0;
    x = x > room ? room : x < -room ? -room : x;
    uint8_t *pill;
    NEED((p = pane(d, n, "N_System", PANES)) && (pill = pane(d, n, "P_NavPill", PANES)));
    move(p, x, v[TL_BAR_Y]);
    x = rdf(p + POS);
    static const char *const NAV[] = {"L_BtnLR", "L_BtnNoti", "L_BtnShop", "L_BtnPvr", "L_BtnSplay", "L_BtnCtrl", "L_BtnVgc", "L_BtnSet", "L_BtnPow"};
    for (int i = 0; i < 9; i++) {
        NEED((p = pane(d, n, NAV[i], PANES)));
        wrf(p + POS, (i - 4) * v[TL_BAR_SPACING]);
    }
    if (t->has_show) { NEED(show(t, d, n, v[TL_BAR_SPACING], 0, 1, -15)); bar -= (9 - t->nbuttons) * v[TL_BAR_SPACING]; }      // home_nav.ROW_Y
    if (t->bar_screen) { bar = 1280.0 + 240.0; move(pill, -x, 0); }      // over the whole width, wherever the bar is
    wrf(pill + SIZE, bar); wrf(pill + SIZE + 4, t->bar_thick);
    if (t->bar_thick < 100) NEED(radius(d, n, "P_NavPill", t->bar_thick / 2));
    p = pill;
    p[2] = (uint8_t)rint(255 * v[TL_BAR_OPACITY] / 100);
    double faces = v[TL_TOP_INSET];
    NEED((p = pane(d, n, "N_MyPage", PANES))); move(p, faces, v[TL_TOP_Y]);
    NEED((p = pane(d, n, "L_ChildLock", PANES))); move(p, faces, v[TL_TOP_Y]);
    NEED((p = pane(d, n, "L_Hud", PANES))); move(p, -v[TL_TOP_INSET], v[TL_TOP_Y]);

    double ratio = pitch / (TILE + GAP);
    if (ratio != 1) NEED(scaled_keys(m, "anim/RdtBase_BtnChangeUserPos.bflan", "N_BtnChangeUser", ratio, 0));
    if (faces != 0) NEED(scaled_keys(m, "anim/RdtBase_MyPage.bflan", "L_ChildLock", 1, faces));

    NEED((d = edit(m, "blyt/RdtBtnIconGame.bflyt", &n)));
    double k = v[TL_TILE_SIZE] / TILE;
    NEED((p = pane(d, n, "N_Root", "pan1")));
    wrf(p + SCALE, k); wrf(p + SCALE + 4, k);
    NEED((p = pane(d, n, "B_Hit", "bnd1")));
    wrf(p + SIZE, rdf(p + SIZE) * k); wrf(p + SIZE + 4, rdf(p + SIZE + 4) * k);
    NEED((p = pane(d, n, "N_Tip", "pan1")));
    move(p, 0, (v[TL_TILE_SIZE] - TILE) / 2 + v[TL_TITLE_Y]);

    NEED((d = edit(m, "blyt/RdtBalloon.bflyt", &n)));
    double font = v[TL_TITLE_SIZE], h = font * 1.5 > 42.0 ? font * 1.5 : 42.0;
    static const char *const BOX[] = {"T_Main", "T_Sub", "N_Size", "N_Scissor", "N_Offset", "P_Reset", "N_Scroll", "P_Color"};
    for (int i = 0; i < 2; i++) { NEED((p = pane(d, n, BOX[i], "txt1"))); wrf(p + 104, font); wrf(p + 108, font * 1.5); }
    if (h != 42.0) {
        for (int i = 0; i < 8; i++) { NEED((p = pane(d, n, BOX[i], PANES))); wrf(p + SIZE + 4, h); }
        NEED((p = pane(d, n, "W_Fade", "wnd1")));
        wrf(p + SCALE + 4, h);
    }
    if (t->bar_border) NEED(bar_border(t, m));
    if (t->has_games && !t->has_dock) NEED(pick(t, m, 2));
    for (int i = 0; t->no_names && i < THEME_BUTTONS; i++) {
        snprintf(name, sizeof name, "blyt/%s.bflyt", BUTTONS[i].layout);
        NEED((d = edit(m, name, &n)) && (p = pane(d, n, "N_Tip", "pan1")));
        p[0] &= ~1;
    }
    for (int i = 0; v[TL_BAR_OPACITY] < 100 && i < THEME_BUTTONS; i++) {     // this ring only suits a solid bar
        snprintf(name, sizeof name, "blyt/%s.bflyt", BUTTONS[i].layout);
        NEED((d = edit(m, name, &n)) && (p = pane(d, n, "P_NavMask", "pic1")));
        p[0] &= ~1;
    }
    return true;
}

// patches/home_columns.py
// S_RoundRadius of every pane with this name, also of one without user data (usd.edit_layout writes it anew).
static bool round_pane(Layout *l, const char *name, double r) {
    static const uint8_t NONE[4] = {0};
    for (int i = 0; i < l->n; i++) {
        if (!tag_is(l->s[i].tag, USD_PANES) || !named(l->s[i].p, l->s[i].n, name)) continue;
        bool has = i + 1 < l->n && !memcmp(l->s[i + 1].tag, "usd1", 4);
        Usd u;
        Buf b = {0};
        bool ok = (has || lyt_insert(l, i + 1, "usd1", NONE, 4)) && usd_parse(&u, l->s[i + 1].p, l->s[i + 1].n) &&
                  usd_floats(&u, "S_RoundRadius", 1, r) && usd_build(&u, &b) && lyt_set(l, i + 1, &b);
        buf_free(&b);
        NEED(ok);
    }
    return true;
}

// A touch area of w x h px on the screen, in parts drawn at the scale k: the cursor goes by its size as written, a finger by the scaled one.
static void hit(uint8_t *p, double w, double h, double k) { put(p, 0, 0); put_size(p, w, h); put_scale(p, 1 / k, 1 / k); }

static bool launcher(Members *m, double size) {
    size_t n;
    uint8_t *d, *p;
    NEED((d = edit(m, "blyt/RdtBtnFullLauncher.bflyt", &n)) && (p = pane(d, n, "B_Hit", "bnd1")));
    double k = size / rdf(p + SIZE);
    put_size(p, size, size);
    NEED((p = pane(d, n, "N_Root", "pan1"))); put_scale(p, k, k);
    NEED((p = pane(d, n, "N_Tip", "pan1"))); put_scale(p, 0.75 / k, 0.75 / k); put(p, 0, (size / 2 + 14.0) / k);
    return true;
}

// The games as circles, the cursor's ring too (patches/home_columns.py round_cards).
static bool round_games(Members *m) {
    Layout l;
    NEED(lyt_open(&l, m, "blyt/RdtBtnIconGame.bflyt"));
    int ring = lyt_find(&l, "pan1", "N_BtnFocusKey");
    double r = ring < 0 ? 0 : rdf(l.s[ring].p + SIZE) / 2 + 5;
    static const char *const P[] = {"P_BtnBase", "P_PresentBack", "P_IconGame", "P_Blank", "P_BtnDecideKey", "P_BtnTouch"};
    bool ok = ring >= 0;
    for (int i = 0; ok && i < 6; i++) ok = round_pane(&l, P[i], 128);
    ok = ok && round_pane(&l, "P_InnerCursor", 132) && round_pane(&l, "N_BtnFocusKey", r) && lyt_save(&l, m, "blyt/RdtBtnIconGame.bflyt");
    lyt_free(&l);
    return ok;
}

// The bar along the top or the bottom, buttons from left to right (patches/home_columns.py _along and buttons). `d` is RdtBase.
static bool along_bar(const Theme *t, Members *m, uint8_t *d, size_t n) {
    const double K = 0.8, step = t->side_step, sign = t->bar_along, y = t->side_middle;     // step: from button to button; y: the bar's height
    double thick = t->bar_thick, len = (t->nbuttons - 1) * step / K + 100;
    uint8_t *p;
    char name[32];
    NEED((p = pane(d, n, "N_System", PANES))); put(p, 0, y); put_scale(p, K, K);
    NEED(show(t, d, n, step, 0, K, 0));
    NEED((p = pane(d, n, "P_NavPill", PANES)));
    put(p, 0, 0);
    if (t->bar_screen) {                         // the whole width, out to the edge of the screen
        double inner = y - sign * thick * K / 2, outer = sign * (720.0 + 240) / 2;
        len = (1280.0 + 240) / K; thick = fabs(outer - inner) / K;
        put(p, 0, ((outer + inner) / 2 - y) / K);
    }
    put_size(p, len, thick);
    for (int i = 0; i < THEME_BUTTONS; i++) {    // touch areas that do not overlap, and the names under the bar, over it at the bottom
        if (t->button_at[i] == 255) continue;
        snprintf(name, sizeof name, "blyt/%s.bflyt", BUTTONS[i].layout);
        NEED((d = edit(m, name, &n)) && (p = pane(d, n, "B_Hit", "bnd1")));
        hit(p, step - 2, 56, K);
        NEED((p = pane(d, n, "N_Tip", "pan1")));
        double ty = rdf(p + POS + 4);
        wrf(p + POS + 4, sign > 0 ? -fabs(ty) : fabs(ty)); put_scale(p, 0.88 / K, 0.88 / K);
    }
    return launcher(m, t->place[t->ngames].size) && (!t->side_round || round_games(m));
}

static bool side_bar(const Theme *t, Members *m) {
    const double K = fmin(0.62, t->side_step / 82.0), BAR_X = 580, WIDE = 100000, SQUEEZE = 1e-5, step = t->side_step, middle = t->side_middle;
    const Place *g = t->place, *last = &g[t->ngames];
    size_t n;
    char name[32];
    uint8_t *d = edit(m, "blyt/RdtBase.bflyt", &n), *p;
    NEED(d);
    double left = 1e9, right = -1e9, bottom = 1e9, top = -1e9;
    for (const Place *q = g; q <= last; q++) {
        left = fmin(left, q->x - q->size / 2); right = fmax(right, q->x + q->size / 2);
        bottom = fmin(bottom, q->y - q->size / 2); top = fmax(top, q->y + q->size / 2);
    }
    // the games stay where they are
    const int along = t->bar_along;
    NEED((p = pane(d, n, "N_ScrollWindow", PANES))); put(p, 0, along ? 0 : -27); put_size(p, WIDE, along ? 720 : 540);
    NEED((p = pane(d, n, "N_ScrollArea", PANES))); put(p, (left + right) / 2, (top + bottom) / 2); put_size(p, right - left, top - bottom);
    NEED((p = pane(d, n, "N_GameRoot", PANES))); put(p, g->x, g->y); put_scale(p, SQUEEZE, 1);
    NEED((p = pane(d, n, "N_Game", PANES))); put_scale(p, 1 / SQUEEZE, 1);
    for (int i = 0; i <= THEME_GAMES; i++) {
        snprintf(name, sizeof name, "N_Icon_%02d", i);
        NEED((p = pane(d, n, name, PANES)));
        if (i == THEME_GAMES) put(p, last->x - g->x, last->y - g->y);
        else if (i < t->ngames) { double k = g[i].size / t->layout[TL_TILE_SIZE]; put(p, g[i].x - g->x, g[i].y - g->y); put_scale(p, k, k); }
        else { put(p, 1, 9999); p[0] &= ~1; }
    }
    NEED((p = pane(d, n, "L_BtnFlc", PANES))); put(p, 0, 0);
    NEED((p = pane(d, n, "L_BtnChangeUser", PANES))); p[0] &= ~1;
    // the bar
    if (along) return along_bar(t, m, d, n);
    double side = t->side_right ? 1 : -1, thick = t->bar_thick, len = (t->nbuttons - 1) * step / K + 100;
    NEED((p = pane(d, n, "N_System", PANES))); put(p, side * BAR_X, middle); put_scale(p, K, K);
    NEED(show(t, d, n, 0, step, K, 0));
    NEED((p = pane(d, n, "P_NavPill", PANES)));
    put(p, 0, 0);
    if (t->bar_screen) {                         // the whole height, out to the edge of the screen
        double inner = BAR_X - thick * K / 2, outer = (1280.0 + 240) / 2;
        len = (720.0 + 240) / K; thick = (outer - inner) / K;
        put(p, side * ((outer + inner) / 2 - BAR_X) / K, -middle / K);
    }
    put_size(p, thick, len);
    // touch areas that do not overlap, and the names beside the bar
    for (int i = 0; i < THEME_BUTTONS; i++) {
        if (t->button_at[i] == 255) continue;
        snprintf(name, sizeof name, "blyt/%s.bflyt", BUTTONS[i].layout);
        NEED((d = edit(m, name, &n)) && (p = pane(d, n, "B_Hit", "bnd1")));
        hit(p, 56, fmin(step, 90) - 2, K);
        NEED((p = pane(d, n, "N_Tip", "pan1")));
        put(p, -side * 185 / K, 0); put_scale(p, 0.88 / K, 0.88 / K);
    }
    // All Software
    NEED(launcher(m, last->size));
    return !t->side_round || round_games(m);
}

// patches/home_dock.py
static bool dock_home(const Theme *t, Members *m) {
    const double *v = t->dock, WIDE = 100000, SQUEEZE = 1e-5, FACE_K = 0.72, FACE_STEP = 60;
    const double size = v[TD_SIZE], large = v[TD_LARGE], step = size + v[TD_GAP], y = v[TD_GAMES_Y] + large / 2, low = v[TD_GAMES_Y] + size / 2;
    const double x0 = theme_dock_first(t), all = size * DOCK_LAUNCHER, left = x0 - size / 2, k = v[TD_BAR_SIZE] / 100;
    const int games = (int)v[TD_GAMES], own = t->nbuttons;
    const double end = (games - 1) * step + size / 2 + DOCK_LAUNCHER_GAP + all;      // of the row, from the first game's middle
    size_t n;
    char name[32];
    uint8_t *d = edit(m, "blyt/RdtBase.bflyt", &n), *p;
    NEED(d);
    NEED((p = pane(d, n, "N_ScrollWindow", PANES))); put(p, 0, low); put_size(p, WIDE, 322);
    NEED((p = pane(d, n, "N_ScrollArea", PANES))); put(p, (left + x0 + end) / 2, low); put_size(p, x0 + end - left, size);
    NEED((p = pane(d, n, "N_GameRoot", PANES))); put(p, x0, y); put_scale(p, SQUEEZE, 1);
    NEED((p = pane(d, n, "N_Game", PANES))); put_scale(p, 1 / SQUEEZE, 1);
    for (int i = 0; i <= THEME_GAMES; i++) {
        snprintf(name, sizeof name, "N_Icon_%02d", i);
        NEED((p = pane(d, n, name, PANES)));
        if (i == THEME_GAMES) put(p, end - all / 2, low - y);
        else if (i < games) put(p, i * step, 0);
        else { put(p, 1, 9999); p[0] &= ~1; }
    }
    NEED((p = pane(d, n, "L_BtnFlc", PANES))); put(p, 0, 0);
    NEED((p = pane(d, n, "L_BtnChangeUser", PANES))); p[0] &= ~1;
    // the bar
    NEED((p = pane(d, n, "N_System", PANES))); put(p, v[TD_BAR_X], v[TD_BAR_Y]); put_scale(p, k, k);
    NEED(show(t, d, n, v[TD_BAR_STEP], 0, k, 0));
    NEED((p = pane(d, n, "P_NavPill", PANES))); put(p, 0, 0); put_size(p, (own - 1) * v[TD_BAR_STEP] / k + 100, t->bar_thick);
    // profiles, parental controls, signal and battery
    NEED((p = pane(d, n, "N_MyPage", PANES))); put(p, 580, v[TD_FACES_Y]); put_scale(p, FACE_K, FACE_K);
    for (int i = 0; i < 8; i++) {
        snprintf(name, sizeof name, "L_BtnAccount_%02d", i);
        NEED((p = pane(d, n, name, PANES))); put(p, 0, -i * FACE_STEP / FACE_K);
    }
    NEED((p = pane(d, n, "L_ChildLock", PANES))); put(p, v[TD_BAR_X], v[TD_BAR_Y] + (v[TD_BAR_Y] < v[TD_GAMES_Y] ? 90 : -90));      // away from the games
    NEED((p = pane(d, n, "L_Hud", PANES))); put(p, v[TD_HUD_X], v[TD_HUD_Y]);
    // the games
    NEED((d = edit(m, "blyt/RdtBtnIconGame.bflyt", &n)) && (p = pane(d, n, "B_Hit", "bnd1")));
    put(p, 0, (size - large) / 2); put_size(p, size + v[TD_GAP] - 2, size);
    Theme *look = malloc(sizeof *look);          // the others are smaller, and stand on the same line
    NEED(look);
    *look = *t;
    look->games[TG_SIZE] = 100 * size / large; look->game_drop = (large - size) / 2 * 256 / large;
    bool ok = pick(look, m, 1);
    free(look);
    NEED(ok && launcher(m, all));
    for (int i = 0; i < THEME_BUTTONS; i++) {
        if (t->button_at[i] == 255) continue;
        snprintf(name, sizeof name, "blyt/%s.bflyt", BUTTONS[i].layout);
        NEED((d = edit(m, name, &n)) && (p = pane(d, n, "B_Hit", "bnd1"))); hit(p, v[TD_BAR_STEP] - 2, 96 * k, k);
        NEED((p = pane(d, n, "N_Tip", "pan1"))); put_scale(p, 0.88 / k, 0.88 / k);
    }
    NEED((d = edit(m, "blyt/RdtBtnMyPage.bflyt", &n)) && (p = pane(d, n, "B_Hit", "bnd1"))); hit(p, FACE_STEP - 2, FACE_STEP - 2, FACE_K);
    NEED((p = pane(d, n, "N_Tip", PANES))); put(p, -132 / FACE_K, 0);
    NEED((d = edit(m, "blyt/Hud.bflyt", &n)) && (p = pane(d, n, "L_Time", PANES)));
    double right = v[TD_CLOCK_X] + 492 - (v[TD_HUD_X] + 340);
    put(p, rdf(p + POS) + 18 + right, rdf(p + POS + 4) + v[TD_CLOCK_Y] - v[TD_HUD_Y]);
    return true;
}

// patches/home_stage.py
// A band or a panel at `at`: `p`, a copy of a pane of `n` bytes, with the colour of the back (_back).
static bool add_back(Layout *l, int at, const StageBox *b, const char *name, uint8_t *p, uint32_t n, int material) {
    static const float UV[8] = {0, 0, 1, 0, 0, 1, 1, 1};
    if (n < UVS + 32) return false;
    p[2] = 255;
    memset(p + NAME, 0, 24);
    snprintf((char *)p + NAME, 24, "%s", name);
    put(p, b->x, b->y); put_size(p, b->w, b->h);
    memset(p + VERTEX, 255, 16);
    wr16(p + MATERIAL, material); wr16(p + MATERIAL + 2, 1);
    for (int k = 0; k < 8; k++) wrf(p + UVS + 4 * k, UV[k]);
    Usd u = {.n = 0};
    Buf ub = {0};
    bool ok = usd_bind(&u, b->id, 0) && usd_build(&u, &ub) && lyt_insert(l, at, "pic1", p, n) && lyt_insert(l, at + 1, "usd1", ub.p, (uint32_t)ub.n);
    buf_free(&ub);
    return ok;
}

// The band and the panel, in BgNml over the plain background and the theme's picture (_behind).
static bool stage_backs(const Stage *s, Members *m) {
    Layout base, bg;
    NEED(lyt_open(&base, m, "blyt/RdtBase.bflyt"));
    uint8_t mat[512];
    char texture[128] = "";
    uint32_t mn = 0;
    int i = lyt_find(&base, "pic1", "P_NavPill");
    const uint8_t *e = i < 0 ? NULL : material(&base, rd16le(base.s[i].p + MATERIAL), &mn);
    bool ok = e && mn <= sizeof mat && strlen(texture_name(&base, rd16le(e + 44))) < sizeof texture;
    if (ok) { memcpy(mat, e, mn); strcpy(texture, texture_name(&base, rd16le(e + 44))); }
    lyt_free(&base);
    NEED(ok && *texture && lyt_open(&bg, m, "blyt/BgNml.bflyt"));
    memset(mat, 0, 28);
    strcpy((char *)mat, "P_ThemeBack");
    int tex = add_texture(&bg, texture), mi = -1;
    wr16(mat + 44, tex);
    if (tex >= 0) mi = add_material(&bg, mat, mn);
    i = lyt_find(&bg, "pic1", "P_Bg_00");
    const uint32_t size = i < 0 ? 0 : bg.s[i].n;
    uint8_t *p = mi >= 0 && size >= UVS + 32 ? copy(bg.s[i].p, size) : NULL;
    if (p) {
        int over = lyt_find(&bg, "pic1", "P_ThemePicture");
        if (over >= 0) i = over;
        i += i + 1 < bg.n && !memcmp(bg.s[i + 1].tag, "usd1", 4) ? 2 : 1;
    }
    ok = p;
    for (int k = 0; ok && k < s->backs; k++, i += 2) {
        char name[24];
        snprintf(name, sizeof name, "P_ThemeBack_%02d", k);
        ok = add_back(&bg, i, &s->back[k], name, p, size, mi);
    }
    ok = ok && lyt_save(&bg, m, "blyt/BgNml.bflyt");
    free(p);
    lyt_free(&bg);
    return ok;
}

// HOME's parts that fade one by one over a panel that stands still, and its animations of everything (FADES, ROOT_ANIMS)
static const char *const FADES[] = {"N_GameRoot", "N_System", "L_ChildLock", "N_Balloon", "N_MyPage", "L_Hud", "L_BalloonCtrl"};
static const char *const ROOT_ANIMS[] = {"Enter", "GameIn", "GameOut", "GameOutHideCnt", "StarterEnter", "SystemAppletIn", "SystemAppletOut"};
enum { N_FADES = sizeof FADES / sizeof *FADES, N_ROOT_ANIMS = sizeof ROOT_ANIMS / sizeof *ROOT_ANIMS, FADE_KEYS = 16 };

// N_Root neither fades nor zooms: its parts fade instead, and the panels over the games do what the background does (steady).
static bool steady(Members *m, const char *way, int panels) {
    char file[64];
    snprintf(file, sizeof file, "anim/RdtBase_%s.bflan", way);
    size_t n;
    uint8_t *d = edit(m, file, &n), *c;
    Anim a;
    NEED(d && anim_open(&a, d, n) && a.count);
    uint32_t from = a.pai + a.table, more = N_FADES + panels, old = 4 * a.count, it = 0;
    NEED(rd32le(d + from) == a.table + old);                 // the entries follow the table directly
    uint8_t fade[2][12 * FADE_KEYS];                         // of N_Root, of the background
    int keys[2], k;
    for (int i = 0; i < 2; i++) {
        it = 0;
        NEED((c = anim_curve(&a, i ? "L_BgNml" : "N_Root", "FLVC", 16, &it, &keys[i])) && keys[i] <= FADE_KEYS);
        memcpy(fade[i], c, 12 * keys[i]);
    }
    for (int target = 6; target < 8; target++) {
        it = 0;
        while ((c = anim_curve(&a, "N_Root", "FLPA", target, &it, &k))) for (int i = 0; i < k; i++) { wrf(c + 12 * i + 4, 1); wrf(c + 12 * i + 8, 0); }
    }
    it = 0;
    while ((c = anim_curve(&a, "N_Root", "FLVC", 16, &it, &k))) for (int i = 0; i < k; i++) { wrf(c + 12 * i + 4, 255); wrf(c + 12 * i + 8, 0); }
    Buf b = {0};
    bool ok = buf_put(&b, d, from + old) && buf_zero(&b, 4 * more) && buf_put(&b, d + from + old, n - from - old);
    for (uint32_t i = 0; ok && i < a.count; i++) wr32le(b.p + from + 4 * i, rd32le(d + from + 4 * i) + 4 * more);
    for (uint32_t i = 0; ok && i < more; i++) {
        const int like = i >= N_FADES;
        uint8_t e[60] = {0};                                 // the pane, one block, one curve
        if (like) snprintf((char *)e, 28, "P_ThemeOver_%02d", (int)i - N_FADES);
        else snprintf((char *)e, 28, "%s", FADES[i]);
        e[28] = 1; wr32le(e + 32, 36);
        memcpy(e + 36, "FLVC", 4); e[40] = 1; wr32le(e + 44, 12);
        e[49] = 16; wr16(e + 50, 2); wr16(e + 52, keys[like]); wr32le(e + 56, 12);
        wr32le(b.p + from + old + 4 * i, (uint32_t)b.n - a.pai);
        ok = buf_put(&b, e, sizeof e) && buf_put(&b, fade[like], 12 * keys[like]);
    }
    if (!ok) { buf_free(&b); return false; }
    wr32le(b.p + 12, (uint32_t)b.n); wr32le(b.p + a.pai + 4, (uint32_t)b.n - a.pai); wr16(b.p + a.pai + 14, a.count + more);
    return replace(m, file, &b);
}

// The parts that fade and the panels join the group of those animations.
static bool fade_group(Layout *l, int panels) {
    for (int i = 0; i < l->n; i++) {
        Part *g = &l->s[i];
        if (memcmp(g->tag, "grp1", 4) || g->n < 36 || strncmp((char *)g->p, "G_Root", 33)) continue;
        uint8_t *q = realloc(g->p, g->n + 24 * (N_FADES + panels));
        if (!q) return false;
        g->p = q;
        for (int k = 0; k < N_FADES + panels; k++, g->n += 24) {
            memset(q + g->n, 0, 24);
            if (k < N_FADES) snprintf((char *)q + g->n, 24, "%s", FADES[k]);
            else snprintf((char *)q + g->n, 24, "P_ThemeOver_%02d", k - N_FADES);
        }
        wr16(q + 34, rd16le(q + 34) + N_FADES + panels);
        return true;
    }
    return false;
}

// The backgrounds of the buttons and of the clock: copies of the bar's own, which is not shown. A panel beside the row of
// games that scrolls is there once more, between the games and the buttons, so that the games go under it (over).
static bool stage_plates(const Stage *s, Members *m) {
    Layout l;
    NEED(lyt_open(&l, m, "blyt/RdtBase.bflyt"));
    int i = lyt_find(&l, "pic1", "P_NavPill");
    bool has = i >= 0 && i + 1 < l.n && !memcmp(l.s[i + 1].tag, "usd1", 4), ok = i >= 0;
    uint8_t *p = ok ? copy(l.s[i].p, l.s[i].n) : NULL;
    ok = p;
    int at = i + 1 + has;
    for (int k = 0; ok && k < s->plates; k++, at += 2) {
        const StageBox *b = &s->plate[k];
        Usd u = {.n = 0};
        Buf ub = {0};
        memset(p + NAME, 0, 24);
        snprintf((char *)p + NAME, 24, "P_ThemePlate_%02d", k);
        put(p, b->x, b->y); put_size(p, b->w, b->h);
        ok = (!has || usd_parse(&u, l.s[i + 1].p, l.s[i + 1].n)) && usd_floats(&u, "S_RoundRadius", 1, b->h / 2) && usd_build(&u, &ub) &&
             lyt_insert(&l, at, "pic1", p, l.s[i].n) && lyt_insert(&l, at + 1, "usd1", ub.p, (uint32_t)ub.n);
        buf_free(&ub);
    }
    const uint32_t size = ok ? l.s[i].n : 0;
    if (ok) l.s[i].p[0] &= ~1;
    int panels = 0;
    at = lyt_find(&l, "pan1", "N_System");
    for (int k = 0; ok && (s->flags & SF_SCROLL) && k < s->backs; k++) {
        const StageBox *b = &s->back[k];
        if (b->x + b->w / 2 > s->left && b->x - b->w / 2 < s->right) continue;
        char name[24];
        snprintf(name, sizeof name, "P_ThemeOver_%02d", panels);
        ok = at >= 0 && add_back(&l, at + 2 * panels++, b, name, p, size, rd16le(p + MATERIAL));
    }
    free(p);
    ok = ok && (!panels || fade_group(&l, panels)) && lyt_save(&l, m, "blyt/RdtBase.bflyt");
    lyt_free(&l);
    for (int k = 0; ok && panels && k < N_ROOT_ANIMS; k++) ok = steady(m, ROOT_ANIMS[k], panels);
    return ok;
}

// A button: its touch area, its cursor around its background, its name (button).
static bool stage_button(const StageButton *b, Members *m, const char *name) {
    size_t n;
    uint8_t *d = edit(m, name, &n), *p;
    const double k = b->k;
    NEED(d && (p = pane(d, n, "B_Hit", "bnd1")));
    hit(p, b->touch_w, b->touch_h, k); put(p, b->dx / k, b->dy / k);
    NEED((p = pane(d, n, "P_NavMask", "pic1"))); p[0] &= ~1;                 // this ring suits the standard bar only
    NEED((p = pane(d, n, "N_Tip", "pan1")));
    if (b->name) { put(p, b->name_x / k, b->name_y / k); put_scale(p, 0.88 / k, 0.88 / k); }
    else p[0] &= ~1;
    if (!(b->w > 0)) return true;
    NEED((p = pane(d, n, "P_NavRing", "pic1"))); p[0] &= ~1;                 // and this one a round cursor of the standard size
    NEED((p = pane(d, n, "N_BtnFocusKey", "pan1")));
    put(p, b->dx / k, b->dy / k); put_size(p, (b->w + 8) / k, (b->h + 8) / k);
    Layout l;
    NEED(lyt_open(&l, m, name));
    bool ok = round_pane(&l, "N_BtnFocusKey", (b->h + 8) / 2 / k) && lyt_save(&l, m, name);
    lyt_free(&l);
    return ok;
}

static bool stage_home(const Theme *t, Members *m) {
    static const char *const NAV[] = {"L_BtnLR", "L_BtnNoti", "L_BtnShop", "L_BtnPvr", "L_BtnSplay", "L_BtnCtrl", "L_BtnVgc", "L_BtnSet", "L_BtnPow"};
    const Stage *s = &t->stage;
    const Place *all = &s->launcher;
    const double WIDE = 100000, SQUEEZE = 1e-5, x0 = s->game[0][0], y0 = s->game[0][1];
    size_t n;
    char name[64];
    uint8_t *d = edit(m, "blyt/RdtBase.bflyt", &n), *p;
    NEED(d);
    if (s->flags & SF_SCROLL) {
        const double shift = s->left + 540;
        NEED((p = pane(d, n, "N_ScrollWindow", PANES))); put(p, (s->left + s->right) / 2, y0); wrf(p + SIZE, s->right - s->left);
        NEED((p = pane(d, n, "N_ScrollArea", PANES))); put(p, (s->left + 640) / 2, y0); wrf(p + SIZE, 640 - s->left);
        NEED((p = pane(d, n, "N_GameRoot", PANES))); put(p, rdf(p + POS) + shift, y0);
        NEED((p = pane(d, n, "T_Blank", PANES))); move(p, shift, y0 - 38);
        NEED((p = pane(d, n, "L_BtnChangeUser", PANES))); if (s->flags & SF_BELOW) p[0] &= ~1;       // it is where the title goes
    } else {                                     // the games stay where they are
        double left = all->x - all->size / 2, right = all->x + all->size / 2, low = all->y - all->size / 2, high = all->y + all->size / 2;
        for (int i = 0; i < s->games; i++) {
            left = fmin(left, s->game[i][0] - s->touch_w / 2); right = fmax(right, s->game[i][0] + s->touch_w / 2);
            low = fmin(low, s->game[i][1] - s->touch_h / 2); high = fmax(high, s->game[i][1] + s->touch_h / 2);
        }
        NEED((p = pane(d, n, "N_ScrollWindow", PANES))); put(p, 0, 0); put_size(p, WIDE, 720);
        NEED((p = pane(d, n, "N_ScrollArea", PANES))); put(p, (left + right) / 2, (low + high) / 2); put_size(p, right - left, high - low);
        NEED((p = pane(d, n, "N_GameRoot", PANES))); put(p, x0, y0); put_scale(p, SQUEEZE, 1);
        NEED((p = pane(d, n, "N_Game", PANES))); put_scale(p, 1 / SQUEEZE, 1);
        for (int i = 0; i <= THEME_GAMES; i++) {
            snprintf(name, sizeof name, "N_Icon_%02d", i);
            NEED((p = pane(d, n, name, PANES)));
            if (i == THEME_GAMES) put(p, all->x - x0, all->y - y0);
            else if (i < s->games) put(p, s->game[i][0] - x0, s->game[i][1] - y0);
            else { put(p, 1, 9999); p[0] &= ~1; }
        }
        NEED((p = pane(d, n, "L_BtnFlc", PANES))); put(p, 0, 0);
        NEED((p = pane(d, n, "L_BtnChangeUser", PANES))); p[0] &= ~1;
    }
    NEED((p = pane(d, n, "N_System", PANES))); put(p, 0, 0);
    for (int i = 0; i < THEME_BUTTONS; i++) {
        const StageButton *b = &s->button[i];
        NEED((p = pane(d, n, NAV[i], PANES)));
        if (b->on) { put(p, b->x, b->y); put_scale(p, b->k, b->k); }
        else { put(p, 1, 9999); p[0] &= ~1; }
    }
    NEED((p = pane(d, n, "N_MyPage", PANES))); put(p, 0, 0);
    for (int i = 0; i < 8; i++) {
        snprintf(name, sizeof name, "L_BtnAccount_%02d", i);
        NEED((p = pane(d, n, name, PANES)));
        if (s->flags & SF_FACES) { put(p, s->face[i][0], s->face[i][1]); put_scale(p, s->face_k, s->face_k); }
        else { put(p, 1, 9999); p[0] &= ~1; }
    }
    NEED((p = pane(d, n, "L_ChildLock", PANES))); put(p, s->lock_x, s->lock_y);
    NEED((p = pane(d, n, "L_Hud", PANES))); put(p, s->hud_x, s->hud_y);
    NEED(stage_plates(s, m) && (!s->backs || stage_backs(s, m)));
    for (int i = 0; i < THEME_BUTTONS; i++) {
        snprintf(name, sizeof name, "blyt/%s.bflyt", BUTTONS[i].layout);
        if (s->button[i].on) NEED(stage_button(&s->button[i], m, name));
    }
    // the games, All Software and the profiles
    NEED((d = edit(m, "blyt/RdtBtnIconGame.bflyt", &n)));
    if (!(s->flags & SF_SCROLL)) { NEED((p = pane(d, n, "B_Hit", "bnd1"))); put_size(p, s->touch_w, s->touch_h); }
    if (s->turn != 0) { NEED((p = pane(d, n, "N_Root", "pan1"))); wrf(p + ROT + 8, s->turn); }
    NEED((p = pane(d, n, "N_Tip", "pan1")));
    if (s->flags & SF_NO_TITLE) p[0] &= ~1;
    else if (s->flags & SF_BELOW) move(p, 0, -(t->layout[TL_TILE_SIZE] + 68));
    if (!(s->flags & SF_SCROLL)) {
        NEED(launcher(m, all->size));
        if (s->turn != 0) {                      // its four squares on their corners, without the circle
            NEED((d = edit(m, "blyt/RdtBtnFullLauncher.bflyt", &n)) && (p = pane(d, n, "N_Root", "pan1"))); wrf(p + ROT + 8, s->turn);
            NEED((p = pane(d, n, "P_PictBase", "pic1"))); p[0] &= ~1;
        }
    }
    if (s->flags & SF_FACES) {
        NEED((d = edit(m, "blyt/RdtBtnMyPage.bflyt", &n)) && (p = pane(d, n, "B_Hit", "bnd1"))); hit(p, s->face_w, s->face_h, s->face_k);
        NEED((p = pane(d, n, "N_Tip", "pan1")));
        if (s->flags & SF_FACE_NAMES) put(p, s->face_name_x / s->face_k, s->face_name_y / s->face_k);
        else p[0] &= ~1;
    }
    if (!(s->flags & SF_HELD)) return true;
    // the names in the pills stay: every key of their transparency 255 (_hold)
    NEED((d = edit(m, "blyt/RdtBalloonSystemApplet.bflyt", &n)) && (p = pane(d, n, "N_Root", "pan1")));
    p[2] = 255;
    static const char *const WAYS[] = {"anim/RdtBalloonSystemApplet_In.bflan", "anim/RdtBalloonSystemApplet_Out.bflan"};
    for (int i = 0; i < 2; i++) {
        Anim a;
        uint8_t *c;
        uint32_t it = 0;
        int keys;
        NEED((d = edit(m, WAYS[i], &n)) && anim_open(&a, d, n));
        while ((c = anim_curve(&a, "N_Root", "FLVC", 16, &it, &keys))) for (int k = 0; k < keys; k++) { wrf(c + 12 * k + 4, 255); wrf(c + 12 * k + 8, 0); }
    }
    return true;
}

// patches/home_layout.py title_look
static bool title_look(const Theme *t, Members *m) {
    size_t n;
    uint8_t *d, *p;
    if (t->title_style == TS_HIDDEN) {
        NEED((d = edit(m, "blyt/RdtBtnIconGame.bflyt", &n)) && (p = pane(d, n, "N_Tip", "pan1")));
        p[0] &= ~1;
    }
    const char *file = "blyt/RdtBalloon.bflyt";
    Layout l;
    NEED(lyt_open(&l, m, file));
    static const char *const TEXT[] = {"T_Main", "T_Sub"};
    int s = t->title_style, mat = lyt_find(&l, "mat1", NULL), fill = lyt_find(&l, "pic1", "P_Color");
    bool ok = mat >= 0 && fill >= 0 && fill + 1 < l.n && !memcmp(l.s[fill + 1].tag, "usd1", 4);
    for (int i = 0; ok && i < 2; i++) {
        int k = lyt_find(&l, "txt1", TEXT[i]);
        if (!(ok = k >= 0 && l.s[k].n >= 148)) break;
        p = l.s[k].p;
        double w = rdf(p + 104);
        if (s == TS_WIDE || s == TS_NARROW) wrf(p + 104, w * (s == TS_WIDE ? 1.2 : 0.82));
        if (s == TS_SPACED) wrf(p + 112, w * 0.12);
        if (s == TS_SLANTED) wrf(p + 88, 0.2);
        if (s == TS_BOLD) {
            p[86] |= 1;
            wrf(p + 124, w * (1.0 / 24)); wrf(p + 128, 0); wrf(p + 132, 1); wrf(p + 136, 1);
            memset(p + 140, 255, 8);
        }
        if (s != TS_BOLD && s != TS_SLANTED) continue;
        ok = false;                              // the material of the same name: its mask adds up, does not replace
        for (uint32_t j = 0; !ok && j < rd16le(l.s[mat].p); j++) {
            uint32_t mn;
            uint8_t *e = (uint8_t *)material(&l, j, &mn);
            if (!e || mn < 52 || strncmp((char *)e, TEXT[i], 28) || memcmp(e + 48, "\1\1\0", 4)) continue;
            e[50] = 1;
            ok = true;
        }
    }
    if (ok && t->title_colour) {
        Usd u;
        Buf b = {0};
        ok = usd_parse(&u, l.s[fill + 1].p, l.s[fill + 1].n) && usd_bind(&u, 15, 0) && usd_build(&u, &b) && lyt_set(&l, fill + 1, &b);
        buf_free(&b);
    }
    ok = ok && lyt_save(&l, m, file);
    lyt_free(&l);
    return ok;
}

// ---- the footer of every screen of the HOME program (patches/footer.py) ----

static bool footer(const Theme *t, Members *m) {
    size_t n;
    uint8_t *d = edit(m, "blyt/FooterAll.bflyt", &n), *icon, *hints, *root;
    NEED(d && (icon = pane(d, n, "L_Ctrl", PANES)) && (hints = pane(d, n, "N_Right", PANES)) && (root = pane(d, n, "N_Root_00", PANES)));
    if (!t->no_footer) { move(icon, t->pads_x, t->pads_y); return true; }
    root[0] &= ~1;                               // and off the screen, for an animation that shows it again
    move(icon, 0, -2000); move(hints, 0, -2000);
    return true;
}

// ---- files -------------------------------------------------------------------------------------------

bool theme_archive(const Theme *t, const char *path, Members *m, const char **why) {
    *why = NO_FIT;
    size_t n;
    if (t->has_dialog) NEED(dialogs(t, m));
    if (!strcmp(path, "0100000000001000/romfs/lyt/ResidentMenu.szs")) {
        if (t->has_tiles) NEED(tiles(t, m));
        if (t->rainbow) NEED(turning_cursor(t, m));
        if (t->picture) NEED(picture(t, m));
        if (t->has_layout) NEED(arrange(t, m));
        if (t->ngames) NEED(side_bar(t, m));
        if (t->has_dock) NEED(dock_home(t, m));
        if (t->has_stage) NEED(stage_home(t, m));
        if (t->title_style || t->title_colour) NEED(title_look(t, m));
        for (int k = 0; k < THEME_BUTTONS; k++) {
            if (t->icon[k]) NEED(set_icon(t, m, k));
            if (t->icon_colour[k]) NEED(set_colour(m, k));
        }
    } else if (t->has_footer && !strcmp(path, "0100000000001000/romfs/lyt/common.szs")) NEED(footer(t, m));
    if (strcmp(path, "0100000000001000/romfs/lyt/ResidentMenu.szs") && t->rainbow && sarc_find(m->s, "blyt/Cursor3.bflyt") >= 0) NEED(turning_cursor(t, m));
    if (t->rainbow && (!strcmp(path, "010000000000100C/romfs/lyt/MiniSet.szs") || !strcmp(path, "010000000000100C/romfs/lyt/SleepMenu.szs") ||
                       !strcmp(path, "010000000000100C/romfs/lyt/Curtain.szs")))
        NEED(overlay_cursor(t, m, "anim/MinCursor_Wait.bflan", "P_T") && overlay_cursor(t, m, "anim/MinSliderCursor_Wait.bflan", "P_Cursor"));
    for (int i = 0; t->still && t->cursor_colours && i < m->s->count; i++) {
        const char *name = m->s->e[i].name;
        const uint8_t *d = ends(name, ".bflyt") ? member(m, name, &n) : NULL;
        if (!d || !still(t, (uint8_t *)d, n, false)) continue;               // only looks: no copy of the others
        uint8_t *e = edit(m, name, &n);
        NEED(e);
        still(t, e, n, true);
    }
    *why = "";
    return true;
}

bool theme_color_table(const Theme *t, uint8_t *d, size_t n, const char **why) {
    if (n < 4 || d[0] != 1 || d[2] < 2 || d[3] != 116 || 4 + 4 * 2 * 116 > n) return fail(why, NO_FIT);
    for (uint32_t i = 0; i < t->npalette; i++) {
        const uint8_t *c = t->palette + 5 * i;
        uint8_t *e = d + 4 + 4 * (c[0] * 116 + c[1] - 1);
        e[0] = 255; e[1] = c[4]; e[2] = c[3]; e[3] = c[2];
    }
    return true;
}

bool theme_mii(const Theme *t, uint8_t *d, size_t n, const char **why) {
    if (n < 12 || memcmp(d, "ME01", 4)) return fail(why, NO_FIT);
    uint32_t cnt = rd32le(d + 4), base = rd32le(d + 8);
    if (cnt > 4096 || 12 + 8 * (size_t)cnt > n) return fail(why, NO_FIT);
    for (uint32_t i = 0; t->still && t->cursor_colours && i < cnt; i++) {
        size_t o = (size_t)base + rd32le(d + 12 + 4 * i), len = rd32le(d + 12 + 4 * (cnt + i));
        Sarc s;
        if (o + len > n || !sarc_open(&s, d + o, len)) return fail(why, NO_FIT);
        int k = sarc_find(&s, "blyt/Cursor3.bflyt");
        if (k >= 0) still(t, d + o + s.e[k].start, s.e[k].end - s.e[k].start, true);
        sarc_close(&s);
    }
    return true;
}
