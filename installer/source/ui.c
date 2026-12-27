// Software drawing (see ui.h). Text: stb_truetype (public domain) with a glyph cache.
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include "ui.h"
#define STB_TRUETYPE_IMPLEMENTATION
#define STBTT_STATIC
#include "third_party/stb_truetype.h"

static uint32_t *g_px;
static int g_stride;
static int g_x0, g_y0, g_x1 = UI_W, g_y1 = UI_H;             // clip
static stbtt_fontinfo g_font, g_fallback, g_zh;
static bool g_have_fallback, g_have_zh, g_zh_first;

// ---- fonts ----
typedef struct { uint32_t cp; int size, w, h, xoff, yoff, adv; unsigned char *bmp; } Glyph;
#define NCACHE 1024
static Glyph g_cache[NCACHE];

bool ui_font(const void *main, const void *fallback) {
    const unsigned char *m = main, *f = fallback;
    if (!stbtt_InitFont(&g_font, m, stbtt_GetFontOffsetForIndex(m, 0))) return false;
    g_have_fallback = f && stbtt_InitFont(&g_fallback, f, stbtt_GetFontOffsetForIndex(f, 0));
    return true;
}

bool ui_font_zh(const void *zh) {
    const unsigned char *z = zh;
    g_have_zh = z && stbtt_InitFont(&g_zh, z, stbtt_GetFontOffsetForIndex(z, 0));
    return g_have_zh;
}

void ui_font_zh_first(bool on) {
    if (on == g_zh_first) return;
    g_zh_first = on;
    ui_font_free();                                        // cached glyphs may come from the other font
}

void ui_font_free(void) {
    for (int i = 0; i < NCACHE; i++) { free(g_cache[i].bmp); g_cache[i].bmp = NULL; g_cache[i].cp = 0; }
}

static Glyph *glyph(uint32_t cp, int size) {
    Glyph *g = &g_cache[(cp * 31 + size) % NCACHE];
    if (g->bmp && g->cp == cp && g->size == size) return g;
    free(g->bmp);
    stbtt_fontinfo *f = &g_font;
    int idx = 0, adv, lsb;
    bool cjk = cp >= 0x2E80;                               // CJK, kana, fullwidth forms
    uint32_t look = cp == 0xA0 ? ' ' : cp;                 // no-break space (French): drawn as a space
    if (cjk && g_zh_first && g_have_zh && (idx = stbtt_FindGlyphIndex(&g_zh, look))) f = &g_zh;
    else if ((idx = stbtt_FindGlyphIndex(&g_font, look))) f = &g_font;
    else if (g_have_fallback && (idx = stbtt_FindGlyphIndex(&g_fallback, look))) f = &g_fallback;
    else if (g_have_zh && (idx = stbtt_FindGlyphIndex(&g_zh, look))) f = &g_zh;
    else f = &g_font;
    float sc = stbtt_ScaleForMappingEmToPixels(f, size);
    stbtt_GetGlyphHMetrics(f, idx, &adv, &lsb);
    g->cp = cp; g->size = size; g->adv = (int)lroundf(adv * sc);
    g->bmp = stbtt_GetGlyphBitmap(f, sc, sc, idx, &g->w, &g->h, &g->xoff, &g->yoff);
    if (!g->bmp) g->bmp = calloc(1, 1), g->w = g->h = 0;
    return g;
}

static uint32_t next_cp(const unsigned char **pp) {
    const unsigned char *p = *pp;
    uint32_t cp = *p;
    if (cp >= 0x80) {                                      // UTF-8
        int n = cp >= 0xF0 ? 3 : cp >= 0xE0 ? 2 : 1;
        cp &= 0x3F >> n;
        while (n-- && p[1]) cp = cp << 6 | (*++p & 0x3F);
    }
    *pp = p + 1;
    return cp;
}

// ---- pixels ----
void ui_target(uint32_t *px, int stride) { g_px = px; g_stride = stride; }

void ui_clear(Color c) {
    for (int y = 0; y < UI_H; y++) for (int x = 0; x < UI_W; x++) g_px[y * g_stride + x] = c;
}

void ui_dim(float a) {
    uint32_t k = (uint32_t)((1 - a) * 256);
    for (int y = 0; y < UI_H; y++) for (int x = 0; x < UI_W; x++) {
        uint32_t *p = &g_px[y * g_stride + x], d = *p;
        *p = 0xFF000000u | (((d >> 16 & 255) * k >> 8) << 16) | (((d >> 8 & 255) * k >> 8) << 8) | ((d & 255) * k >> 8);
    }
}

static inline void blend_rgb(int x, int y, int r, int g, int b, float a) {
    if (x < g_x0 || y < g_y0 || x >= g_x1 || y >= g_y1 || a <= 0) return;
    if (a > 1) a = 1;
    uint32_t *p = &g_px[y * g_stride + x], d = *p;
    int dr = d & 255, dg = d >> 8 & 255, db = d >> 16 & 255;
    *p = 0xFF000000u | (uint32_t)(db + (b - db) * a) << 16 | (uint32_t)(dg + (g - dg) * a) << 8 | (uint32_t)(dr + (r - dr) * a);
}

static inline void blend(int x, int y, Color c, float a) {
    blend_rgb(x, y, c & 255, c >> 8 & 255, c >> 16 & 255, a * ((c >> 24) & 255) / 255.0f);
}

// Coverage of a pixel centre by a rounded rectangle (signed distance, 1 px anti-aliasing).
static float cover(float px, float py, float x, float y, float w, float h, float r) {
    if (w <= 0 || h <= 0) return 0;
    if (r > w / 2) r = w / 2;
    if (r > h / 2) r = h / 2;
    float cx = px < x + r ? x + r : px > x + w - r ? x + w - r : px;
    float cy = py < y + r ? y + r : py > y + h - r ? y + h - r : py;
    float d;
    if (cx != px && cy != py) { float dx = px - cx, dy = py - cy; d = sqrtf(dx * dx + dy * dy) - r; }
    else if (cx != px) d = fabsf(px - cx) - r;
    else if (cy != py) d = fabsf(py - cy) - r;
    else d = -fminf(fminf(px - x, x + w - px), fminf(py - y, y + h - py));
    float a = 0.5f - d;
    return a < 0 ? 0 : a > 1 ? 1 : a;
}

void ui_rect(int x, int y, int w, int h, int r, Color c) {
    int rr = r + 1;
    for (int py = y; py < y + h; py++) for (int px = x; px < x + w; px++) {
        bool edge = px < x + rr || px >= x + w - rr || py < y + rr || py >= y + h - rr;
        blend(px, py, c, edge ? cover(px + 0.5f, py + 0.5f, x, y, w, h, r) : 1);
    }
}

void ui_rect_turned(float cx, float cy, float w, float h, float r, float deg, Color c) {
    float s = sinf(deg / 57.29578f), k = cosf(deg / 57.29578f);
    float reach = sqrtf(w * w + h * h) / 2 + 1;
    for (int py = (int)(cy - reach); py <= (int)(cy + reach); py++) for (int px = (int)(cx - reach); px <= (int)(cx + reach); px++) {
        float dx = px + 0.5f - cx, dy = py + 0.5f - cy;
        blend(px, py, c, cover(dx * k + dy * s, dy * k - dx * s, -w / 2, -h / 2, w, h, r));
    }
}

void ui_frame(int x, int y, int w, int h, int r, int t, Color c) {
    for (int py = y; py < y + h; py++) for (int px = x; px < x + w; px++) {
        if (px > x + t + r + 1 && px < x + w - t - r - 2 && py > y + t + 1 && py < y + h - t - 2) continue;
        if (py > y + t + r + 1 && py < y + h - t - r - 2 && px > x + t + 1 && px < x + w - t - 2) continue;
        float o = cover(px + 0.5f, py + 0.5f, x, y, w, h, r);
        float i = cover(px + 0.5f, py + 0.5f, x + t, y + t, w - 2 * t, h - 2 * t, r > t ? r - t : 0);
        blend(px, py, c, o - i);
    }
}

// The successor's cursor colours (gen2ui/patches/cursor.py ANCHORS): 90 degrees apart,
// clockwise from +x (y down), linear in between; the angle is taken in the square-normalised
// rect and the gradient turns once per 400 frames.
void ui_rainbow(int x, int y, int w, int h, int r, int t, float phase) {
    static const uint8_t STOPS[4][3] = {{0xCC, 0xF7, 0xFF}, {0x88, 0x77, 0xFF}, {0xFF, 0xCC, 0xCC}, {0x00, 0x66, 0xFF}};
    ui_ring(x, y, w, h, r, t, phase, STOPS);
}

void ui_ring(int x, int y, int w, int h, int r, int t, float phase, const uint8_t stops[4][3]) {
    float cx = x + w / 2.0f, cy = y + h / 2.0f;
    for (int py = y; py < y + h; py++) for (int px = x; px < x + w; px++) {
        if (px > x + t + r + 1 && px < x + w - t - r - 2 && py > y + t + 1 && py < y + h - t - 2) continue;
        if (py > y + t + r + 1 && py < y + h - t - r - 2 && px > x + t + 1 && px < x + w - t - 2) continue;
        float o = cover(px + 0.5f, py + 0.5f, x, y, w, h, r);
        float i = cover(px + 0.5f, py + 0.5f, x + t, y + t, w - 2 * t, h - 2 * t, r > t ? r - t : 0);
        float a = o - i;
        if (a <= 0) continue;
        float deg = atan2f((py + 0.5f - cy) / (h / 2.0f), (px + 0.5f - cx) / (w / 2.0f)) * 57.29578f - phase;
        deg = fmodf(deg, 360); if (deg < 0) deg += 360;
        int k = (int)(deg / 90) & 3; float f = deg / 90 - k;
        const uint8_t *p = stops[k], *q = stops[(k + 1) & 3];
        blend_rgb(px, py, p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f, p[2] + (q[2] - p[2]) * f, a);
    }
}

void ui_hline(int x, int y, int w, int t, Color c, int fade) {
    for (int px = x; px < x + w; px++) {
        float a = 1;
        if (fade) { float e = fminf(px - x + 0.5f, x + w - px - 0.5f) / fade; if (e < 1) a = e; }
        for (int k = 0; k < t; k++) blend(px, y + k, c, a);
    }
}

void ui_vline(int x, int y, int h, int t, Color c) {
    for (int py = y; py < y + h; py++) for (int k = 0; k < t; k++) blend(x + k, py, c, 1);
}

void ui_circle(float cx, float cy, float r, Color c) {
    for (int py = (int)(cy - r - 1); py <= (int)(cy + r + 1); py++)
        for (int px = (int)(cx - r - 1); px <= (int)(cx + r + 1); px++) {
            float dx = px + 0.5f - cx, dy = py + 0.5f - cy;
            float a = r + 0.5f - sqrtf(dx * dx + dy * dy);
            if (a > 0) blend(px, py, c, a > 1 ? 1 : a);
        }
}

void ui_clip(int x, int y, int w, int h) {
    g_x0 = w ? x : 0; g_y0 = w ? y : 0; g_x1 = w ? x + w : UI_W; g_y1 = w ? y + h : UI_H;
}

void ui_grab(int x, int y, int w, int h, uint32_t *px) { for (int i = 0; i < h; i++) memcpy(px + i * w, g_px + (y + i) * g_stride + x, w * 4); }
void ui_put(int x, int y, int w, int h, const uint32_t *px) { for (int i = 0; i < h; i++) memcpy(g_px + (y + i) * g_stride + x, px + i * w, w * 4); }

void ui_picture(int x, int y, int w, int h, const uint8_t *rgb, int pw, int ph, float a) {
    for (int py = 0; py < h; py++) {
        float v = (py + 0.5f) * ph / h - 0.5f;
        if (v < 0) v = 0;
        int v0 = (int)v, v1 = v0 + 1 < ph ? v0 + 1 : v0;
        float fv = v - v0;
        for (int px = 0; px < w; px++) {
            float u = (px + 0.5f) * pw / w - 0.5f, c[3];
            if (u < 0) u = 0;
            int u0 = (int)u, u1 = u0 + 1 < pw ? u0 + 1 : u0;
            float fu = u - u0;
            for (int k = 0; k < 3; k++) {
                float t = rgb[3 * (v0 * pw + u0) + k] * (1 - fu) + rgb[3 * (v0 * pw + u1) + k] * fu;
                float b = rgb[3 * (v1 * pw + u0) + k] * (1 - fu) + rgb[3 * (v1 * pw + u1) + k] * fu;
                c[k] = t * (1 - fv) + b * fv;
            }
            blend_rgb(x + px, y + py, (int)c[0], (int)c[1], (int)c[2], a);
        }
    }
}

// The logo: icon.svg of the editor (gen2ui/assets/editor), in hundredths of its units. The mark is one petal
// and its three mirror images; each has eight curves, written as control point, control point, end.
static const short PETAL[] = {3280, 533, 4742, 608, 5859, 1880, 5750, 3339, 5644, 4753, 4422, 5827, 3006, 5753,
                              1545, 5677, 427, 4406, 536, 2947, 642, 1533, 1864, 459, 3280, 533};
static const short TILE[] = {3744, 0, 5856, 0, 5856, 0, 5856, 0, 8552, 0, 9600, 1048, 9600, 3744, 9600, 3744, 9600, 5856, 9600, 5856,
                             9600, 8552, 8552, 9600, 5856, 9600, 5856, 9600, 3744, 9600, 3744, 9600, 1048, 9600, 0, 8552, 0, 5856,
                             0, 5856, 0, 3744, 0, 3744, 0, 1048, 1048, 0, 3744, 0};
#define LOGO_MAX 256
static void shape(stbtt_vertex *v, int *n, const short *p, int count, float k, int sx, int sy, int add) {
    for (int i = 0; i < count; i += i ? 6 : 2) {
        stbtt_vertex *o = &v[(*n)++];
        memset(o, 0, sizeof *o);
        short q[6] = {0};
        for (int j = 0; j < (i ? 6 : 2); j++) q[j] = (short)lroundf(p[i + j] * k * (j & 1 ? sy : sx)) + add;
        o->type = i ? STBTT_vcubic : STBTT_vmove;
        o->x = q[i ? 4 : 0]; o->y = q[i ? 5 : 1];
        o->cx = q[0]; o->cy = q[1]; o->cx1 = q[2]; o->cy1 = q[3];
    }
}
void ui_logo(int x, int y, int size) {
    static unsigned char a[LOGO_MAX * LOGO_MAX];
    if (size > LOGO_MAX) return;
    for (int part = 0; part < 2; part++) {                   // the tile, then the mark
        stbtt_vertex v[24];
        int n = 0;
        if (!part) shape(v, &n, TILE, sizeof TILE / sizeof *TILE, 1, 1, 1, 0);
        else for (int i = 0; i < 4; i++) shape(v, &n, PETAL, sizeof PETAL / sizeof *PETAL, 0.5669f, i & 1 ? -1 : 1, i & 2 ? -1 : 1, 4800);
        stbtt__bitmap b = {size, size, size, a};
        memset(a, 0, size * size);
        float k = size / 9600.0f;
        if (!part) stbtt_Rasterize(&b, 0.35f, v, n, k, k, 0, 0, 0, 0, 0, NULL);
        else for (int i = 0; i < 4; i++) {                   // one by one: mirrored outlines run the other way
            stbtt_Rasterize(&b, 0.35f, v + i * (n / 4), n / 4, k, k, 0, 0, 0, 0, 0, NULL);
            for (int q = 0; q < size * size; q++) if (a[q]) blend(x + q % size, y + q / size, 0xFFDAE9F1u, a[q] / 255.0f);
            memset(a, 0, size * size);
        }
        for (int q = 0; !part && q < size * size; q++) if (a[q]) blend(x + q % size, y + q / size, 0xFF0F0D0Du, a[q] / 255.0f);
    }
}

// ---- text ----
// Nintendo extension-font code points for controller buttons, drawn as our own glyphs.
static char button_of(uint32_t cp) {
    switch (cp) {
    case 0xE0E0: return 'A'; case 0xE0E1: return 'B'; case 0xE0E2: return 'X'; case 0xE0E3: return 'Y';
    case 0xE0EF: return '+'; case 0xE0F0: return '-';
    }
    return 0;
}

static uint32_t g_text_bg = 0xFF1C1C1Cu;
void ui_text_background(Color c) { g_text_bg = c; }

void ui_text(int x, int y, int size, Color c, const char *s) {
    int pen = x;
    for (const unsigned char *p = (const unsigned char *)s; *p;) {
        uint32_t cp = next_cp(&p);
        char b = button_of(cp);
        if (b) { pen += ui_button_glyph(pen, y, size + 2, b, c, g_text_bg) + size / 6; continue; }
        Glyph *g = glyph(cp, size);
        for (int row = 0; row < g->h; row++)
            for (int col = 0; col < g->w; col++)
                blend(pen + g->xoff + col, y + g->yoff + row, c, g->bmp[row * g->w + col] / 255.0f);
        pen += g->adv;
    }
}

int ui_text_width(int size, const char *s) {
    int w = 0;
    for (const unsigned char *p = (const unsigned char *)s; *p;) {
        uint32_t cp = next_cp(&p);
        w += button_of(cp) ? size + 2 + size / 6 : glyph(cp, size)->adv;
    }
    return w;
}

void ui_text_fit(int x, int y, int size, Color c, const char *s, int maxw) {
    if (ui_text_width(size, s) <= maxw) { ui_text(x, y, size, c, s); return; }
    char t[200];
    int w = ui_text_width(size, "...");
    size_t n = 0;
    for (const unsigned char *p = (const unsigned char *)s; *p && n + 8 < sizeof t;) {
        const unsigned char *at = p;
        uint32_t cp = next_cp(&p);
        w += glyph(cp, size)->adv;
        if (w > maxw) break;
        memcpy(t + n, at, p - at); n += p - at;
    }
    while (n && t[n - 1] == ' ') n--;
    memcpy(t + n, "...", 4);
    ui_text(x, y, size, c, t);
}

void ui_text_center(int cx, int y, int size, Color c, const char *s) { ui_text(cx - ui_text_width(size, s) / 2, y, size, c, s); }
void ui_text_right(int rx, int y, int size, Color c, const char *s) { ui_text(rx - ui_text_width(size, s), y, size, c, s); }

int ui_button_glyph(int x, int y, int size, char b, Color disc, Color letter) {
    float r = size / 2.0f, cx = x + r, cy = y - r * 0.72f;          // y = text baseline
    ui_circle(cx, cy, r, disc);
    if (b == '+' || b == '-') {
        float l = r * 0.95f, th = r * 0.24f;
        ui_rect((int)lroundf(cx - l / 2), (int)lroundf(cy - th / 2), (int)lroundf(l), (int)lroundf(th), 0, letter);
        if (b == '+') ui_rect((int)lroundf(cx - th / 2), (int)lroundf(cy - l / 2), (int)lroundf(th), (int)lroundf(l), 0, letter);
    } else {
        char s[2] = {b, 0};
        int fs = (int)(size * 0.66f);
        Glyph *g = glyph((unsigned char)b, fs);
        int gx = (int)lroundf(cx - g->w / 2.0f), gy = (int)lroundf(cy - g->h / 2.0f);
        (void)s;
        for (int row = 0; row < g->h; row++)
            for (int col = 0; col < g->w; col++)
                blend(gx + col, gy + row, letter, g->bmp[row * g->w + col] / 255.0f);
    }
    return size;
}
