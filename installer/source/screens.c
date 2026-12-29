// Screens in the successor's System Settings style (dark theme): header with a rule, a left list
// whose selected row is lighter and carries the turning rainbow cursor, a vertical rule, details
// on the right, a footer rule fading at both ends with the button guide on the right. Dialogs dim
// the screen behind them. Everything is drawn in code: no Nintendo artwork.
#include <math.h>
#include <stdio.h>
#include <string.h>
#include <strings.h>
#include "screens.h"
#include "ui.h"
#include "i18n.h"

// successor palettes, NS1 pixels = successor pixels / 1.5
typedef struct { Color bg, plate, dialog, line, fg, sub, accent, bg_accent, warn, bad; float dim; } Pal;
static const Pal DARK = {RGB(28, 28, 28), RGB(46, 46, 46), RGB(52, 52, 54), RGB(78, 78, 82), RGB(242, 242, 242),
                         RGB(164, 164, 170), RGB(32, 204, 255), RGB(47, 177, 228), RGB(255, 170, 40), RGB(255, 96, 82), 0.6f};
static const Pal LIGHT = {RGB(235, 235, 235), RGB(250, 250, 250), RGB(252, 252, 252), RGB(200, 200, 205), RGB(24, 24, 26),
                          RGB(100, 100, 108), RGB(2, 102, 216), RGB(21, 114, 254), RGB(196, 108, 0), RGB(210, 44, 30), 0.45f};
static const Pal *P = &DARK;
#define BG        (P->bg)                // Bg
#define PLATE     (P->plate)             // BgPlate: the selected row, cards
#define DIALOG    (P->dialog)
#define LINE      (P->line)
#define FG        (P->fg)                // FgMain
#define SUB       (P->sub)               // FgSub
#define ACCENT    (P->accent)            // FgAccent
#define BG_ACCENT (P->bg_accent)         // BgAccent
#define WARN      (P->warn)
#define BAD       (P->bad)

#define RING_T 4                         // cursor ring: 6 successor px
#define LOOP 400                         // frames per turn (the successor's ActiveLoop)

// layout
#define HEAD_Y 88
#define FOOT_Y 646
#define LIST_X 44
#define LIST_W 352
#define LIST_Y 118
#define ROW_H 64
#define ROW_GAP 8
#define RULE_X 428
#define PANE_X 474
#define PANE_R 1236
#define DLG_W 720
#define DLG_BTN_H 78

static const TextId MAIN_ITEMS[MAIN_COUNT] = {T_MAIN_THEMES, T_MAIN_RECEIVE, T_MAIN_RESTORE, T_MAIN_REMOVE};
static const TextId MAIN_HELP[MAIN_COUNT] = {T_HELP_THEMES, T_HELP_RECEIVE, T_HELP_RESTORE, T_HELP_REMOVE};

static float phase(const View *v) { return (v->frame % LOOP) * 360.0f / LOOP; }

static void paragraph(int x, int y, int size, int lead, Color c, const char *s, bool center) {
    char line[200];
    while (*s) {
        const char *e = strchr(s, '\n');
        size_t n = e ? (size_t)(e - s) : strlen(s);
        snprintf(line, sizeof line, "%.*s", (int)n, s);
        if (center) ui_text_center(x, y, size, c, line); else ui_text(x, y, size, c, line);
        y += lead;
        s += n + (e != NULL);
    }
}

static void wrap_text(const char *s, int size, int maxw, char *out, size_t cap);
static void wrap_even(const char *s, int size, int maxw, char *out, size_t cap);
#define PANE_TEXT_W 540                  // right panes: wrap width of the help text
#define PPANE_TEXT_W 500

// Wrapped help text in a pane.
static void pane_text(int x, int y, Color c, const char *s, int maxw) {
    static char buf[2048];
    wrap_even(s, 22, maxw, buf, sizeof buf);
    paragraph(x, y, 22, 34, c, buf, false);
}

static int lines(const char *s) { int n = 1; for (; *s; s++) n += *s == '\n'; return n; }

// The selected thing: lighter plate plus the rainbow ring just outside it.
static void cursor(const View *v, int x, int y, int w, int h, int r) {
    int o = RING_T + 2;
    ui_rainbow(x - o, y - o, w + 2 * o, h + 2 * o, r + o, RING_T, phase(v));
}

// ---- frame: header, footer, guide ----
static void header(const char *title, const char *right) {
    ui_logo(58, 30, 38);
    ui_text(110, 61, 30, FG, title);
    if (right) {
        int room = UI_W - 60 - 110 - ui_text_width(30, title) - 40, w = ui_text_width(24, right);
        ui_text_fit(UI_W - 60 - (w < room ? w : room), 61, 24, SUB, right, room);
    }
    ui_hline(30, HEAD_Y, UI_W - 60, 1, LINE, 0);
}

typedef struct { char b; const char *label; } Hint;      // b 'L': L and R

// What can be touched besides rows and dialog buttons: the hints, and the pages of S_DETAILS.
static struct { int x, y, w, h; char b; } g_touch[16];
static int g_ntouch;
static void touchable(int x, int y, int w, int h, char b) {
    if (g_ntouch == (int)(sizeof g_touch / sizeof *g_touch)) return;
    g_touch[g_ntouch].x = x; g_touch[g_ntouch].y = y; g_touch[g_ntouch].w = w; g_touch[g_ntouch].h = h;
    g_touch[g_ntouch++].b = b;
}
char screens_hit_button(int x, int y) {
    for (int i = 0; i < g_ntouch; i++)
        if (x >= g_touch[i].x && x < g_touch[i].x + g_touch[i].w && y >= g_touch[i].y && y < g_touch[i].y + g_touch[i].h) return g_touch[i].b;
    return 0;
}

static void footer(const Hint *h, int n, const char *left) {
    ui_hline(30, FOOT_Y, UI_W - 60, 1, LINE, 160);
    if (left) ui_text(60, 690, 20, SUB, left);
    int x = UI_W - 60;
    for (int i = n - 1; i >= 0; i--) {
        int right = x + 12;
        x -= ui_text_width(22, h[i].label);
        ui_text(x, 690, 22, FG, h[i].label);
        x -= 8 + 26;
        ui_button_glyph(x, 690, 26, h[i].b == 'L' ? 'R' : h[i].b, FG, BG);
        touchable(x - 5, FOOT_Y + 8, right - x + 5, UI_H - FOOT_Y - 8, h[i].b == 'L' ? 'R' : h[i].b);
        if (h[i].b == 'L') {
            x -= 32;
            ui_button_glyph(x, 690, 26, 'L', FG, BG);
            touchable(x - 12, FOOT_Y + 8, 39, UI_H - FOOT_Y - 8, 'L');
        }
        x -= 34;
    }
}

// ---- list screens ----
static int row_y(int i) { return LIST_Y + i * (ROW_H + ROW_GAP); }

static void row(const View *v, int i, bool sel, bool focus, const char *label, Color c) {
    int y = row_y(i);
    if (sel) {
        ui_rect(LIST_X, y, LIST_W, ROW_H, 10, PLATE);
        if (focus) cursor(v, LIST_X, y, LIST_W, ROW_H, 10);
    }
    ui_text_fit(LIST_X + 30, y + 41, 24, sel ? ACCENT : c, label, LIST_W - 56);
}

static void table(int x, int y, int r, int n, const char *const *labels, const char *const *vals, const Color *cols) {
    ui_rect(x, y, r - x, n * 58, 14, PLATE);
    for (int i = 0; i < n; i++) {
        int ry = y + i * 58, w = ui_text_width(22, labels[i]) + 24;
        if (i) ui_hline(x + 24, ry, r - x - 48, 1, LINE, 0);
        ui_text(x + 24, ry + 37, 22, FG, labels[i]);
        int room = r - x - 48 - w, tw = ui_text_width(22, vals[i]);
        ui_text_fit(r - 24 - (tw < room ? tw : room), ry + 37, 22, cols[i], vals[i], room);
    }
}

const char *screens_installed_name(const View *v) {
    if (!v->installed || !v->installed[0]) return tr(T_TH_STANDARD);
    int i = v->lib ? library_find(v->lib, v->installed) : -1;
    return i >= 0 ? v->lib->e[i].t.name : v->installed;
}

static void status_rows(const View *v, int y) {
    const char *STATE[] = {tr(T_ST_NOT_INSTALLED), screens_installed_name(v), tr(T_ST_OTHER)};
    const char *labels[3] = {tr(T_ST_SYSTEM), tr(T_ST_GEN2), tr(T_ST_THEMES)};
    char fw[64], nb[16];
    snprintf(fw, sizeof fw, "%s%s", v->fw ? v->fw : "?", v->fw_ok ? "" : tr(T_ST_UNTESTED));
    snprintf(nb, sizeof nb, "%d", v->lib ? library_saved(v->lib) : 0);
    const char *vals[3] = {fw, STATE[v->state], nb};
    Color cols[3] = {v->fw_ok ? SUB : WARN, v->state ? ACCENT : SUB, SUB};
    table(PANE_X, y, PANE_R, 3, labels, vals, cols);
}

static void pretty_stamp(const char *s, char *out, size_t n) {   // 20261205-020207 -> 2026-12-05  02:02:07
    if (strlen(s) == 15) snprintf(out, n, "%.4s-%.2s-%.2s  %.2s:%.2s:%.2s", s, s + 4, s + 6, s + 9, s + 11, s + 13);
    else snprintf(out, n, "%s", s);
}

int screens_top(const View *v, Screen s) {
    int sel = s == S_THEMES ? v->tsel : s == S_BACKUPS ? v->backup_sel : s == S_PARTS ? v->psel : 0;
    int n = s == S_THEMES ? v->lib->n + 1 : s == S_BACKUPS ? v->nbackups : s == S_PARTS ? screens_parts_count(v) : 0;
    int top = s <= S_PARTS ? v->top[s] : 0;
    if (top > n - LIST_ROWS) top = n - LIST_ROWS;
    if (top < sel - LIST_ROWS + 1) top = sel - LIST_ROWS + 1;
    if (top > sel) top = sel;
    return top < 0 ? 0 : top;
}
static void scroll_bar(int x, int n, int first) {        // more rows above / below
    if (n <= LIST_ROWS) return;
    int top = row_y(0), h = row_y(LIST_ROWS - 1) + ROW_H - top, th = h * LIST_ROWS / n < 24 ? 24 : h * LIST_ROWS / n;
    ui_rect(x, top, 4, h, 2, LINE);
    ui_rect(x, top + (h - th) * first / (n - LIST_ROWS), 4, th, 2, SUB);
}

// ---- parts screen ----
#define PL_W 600                         // its list is wider: labels plus switches
#define PRULE_X 676
#define PPANE_X 716

#define PART_NAME(p) tr((TextId)(T_PN_BASE + (p)))
#define PART_HELP(p) tr((TextId)(T_PH_BASE + (p)))

#define PRO_ROWS 5
static const int PRO_ITEMS[PRO_ROWS] = {PART_ICONS, PART_HUD, PART_SND_HOME, PART_SND_USER, PART_SND_OVERLAY};
bool screens_has_startup(const View *v) { return v->lib && v->tsel > 0 && v->tsel <= v->lib->n && v->lib->e[v->tsel - 1].splashes; }
int screens_parts_count(const View *v) { return 12 + screens_has_startup(v) + (v->pro ? (v->pro_ok ? PRO_ROWS : 1) : 0) + 1; }
int screens_parts_item(const View *v, int row) {
    if (row < 12) return PART_HOME + row;
    row -= 12;
    if (screens_has_startup(v) && row-- == 0) return PART_STARTUP;
    if (v->pro) {
        if (!v->pro_ok) { if (row == 0) return ITEM_NS2; row--; }
        else if (row < PRO_ROWS) return PRO_ITEMS[row];
        else row -= PRO_ROWS;
    }
    return ITEM_INSTALL;
}

// successor toggle switch: accent track with the knob right when on, grey track when off
static void toggle(int x, int y, bool on) {
    ui_rect(x, y, 52, 30, 15, on ? BG_ACCENT : LINE);
    ui_circle(x + (on ? 37 : 15), y + 15, 11, RGB(255, 255, 255));
}

static void ns2_value(const View *v, int f, char *val, size_t n) {
    Ns2State st = v->ns2 ? v->ns2->state[f] : NS2_ABSENT;
    if (st == NS2_OK) snprintf(val, n, "%s", tr(T_NS2_OK));
    else if (st == NS2_INCOMPLETE)   // item names can be non-ASCII: show the count only
        snprintf(val, n, tr(f == NS2_LAYOUT ? T_NS2_TEX_MISSING : T_NS2_SND_MISSING), v->ns2->missing[f]);
    else snprintf(val, n, "%s", v->ns2 ? tr_msg(v->ns2->detail[f]) : "?");
}

// The four successor files and what the check found (Pro files present but not usable).
static void ns2_table(const View *v, int x, int y, int r) {
    const char *LABEL[NS2_NFILES] = {tr(T_NS2_HUD_FONT), tr(T_NS2_LAYOUT), tr(T_NS2_SYS_SND), tr(T_NS2_OVL_SND)};
    ui_rect(x, y, r - x, NS2_NFILES * 58, 14, PLATE);
    for (int f = 0; f < NS2_NFILES; f++) {
        int ry = y + f * 58;
        if (f) ui_hline(x + 24, ry, r - x - 48, 1, LINE, 0);
        ui_text(x + 24, ry + 37, 22, FG, LABEL[f]);
        Ns2State st = v->ns2 ? v->ns2->state[f] : NS2_ABSENT;
        char val[120];
        ns2_value(v, f, val, sizeof val);
        ui_text_right(r - 24, ry + 37, 20, st == NS2_OK ? ACCENT : WARN, val);
    }
}

void screens_ns2_text(const View *v, char *out, size_t n) {
    const char *LABEL[NS2_NFILES] = {tr(T_NS2_HUD_FONT), tr(T_NS2_LAYOUT), tr(T_NS2_SYS_SND), tr(T_NS2_OVL_SND)};
    size_t o = (size_t)snprintf(out, n, "%s", tr(T_NS2_INTRO));
    for (int f = 0; f < NS2_NFILES && o < n; f++) {
        char val[120];
        ns2_value(v, f, val, sizeof val);
        o += (size_t)snprintf(out + o, n - o, tr(T_NS2_LINE), LABEL[f], val);
    }
    if (o < n) snprintf(out + o, n - o, "%s", tr(T_NS2_OUTRO));
}

static int chosen_layouts(const View *v) { int n = 0; for (int k = PART_HOME; k <= PART_OTHER; k++) n += !!(v->parts & PART_BIT(k)); return n; }

static void parts_screen(const View *v, bool focus) {
    header(tr(T_TITLE_PARTS), v->lib ? screens_theme_name(v) : NULL);
    int n = screens_parts_count(v), first = screens_top(v, S_PARTS);
    for (int i = first; i < n && i < first + LIST_ROWS; i++) {
        int item = screens_parts_item(v, i), y = row_y(i - first);
        bool sel = v->psel == i;
        if (sel) {
            ui_rect(LIST_X, y, PL_W, ROW_H, 10, PLATE);
            if (focus) cursor(v, LIST_X, y, PL_W, ROW_H, 10);
        }
        if (item == ITEM_INSTALL) { ui_text_center(LIST_X + PL_W / 2, y + 41, 24, ACCENT, tr(T_ROW_INSTALL)); continue; }
        if (item == ITEM_NS2) {                            // status: opens the check's details
            ui_text(LIST_X + 30, y + 41, 24, sel ? ACCENT : FG, tr(T_NS2_FILES));
            ui_text_right(LIST_X + PL_W - 30, y + 41, 22, WARN, tr(T_NS2_ATTENTION));
            continue;
        }
        ui_text(LIST_X + 30, y + 41, 24, sel ? ACCENT : FG, PART_NAME(item));
        int tx = LIST_X + PL_W - 30 - 52;
        if (item >= PART_SND_HOME && item != PART_STARTUP) {                       // Pro tag
            int w = ui_text_width(16, "Pro") + 20;
            ui_rect(tx - 16 - w, y + 18, w, 28, 14, LINE);
            ui_text(tx - 16 - w + 10, y + 38, 16, FG, "Pro");
        }
        toggle(tx, y + 17, v->parts & PART_BIT(item));
    }
    scroll_bar(LIST_X + PL_W + 12, n, first);
    ui_vline(PRULE_X, HEAD_Y + 18, FOOT_Y - HEAD_Y - 36, 1, LINE);
    int item = screens_parts_item(v, v->psel);
    char t[512];
    if (item == ITEM_INSTALL) {
        int k = chosen_layouts(v), snd = !!(v->parts & PARTS_SOUND), ico = k && (v->parts & (PART_BIT(PART_ICONS) | PART_BIT(PART_HUD)));
        ui_text(PPANE_X, 152, 30, FG, tr(T_PANE_INSTALL));
        char what[128];
        const char *extra = ico && snd ? tr(T_PANE_WITH_LOOK_SOUNDS) : ico ? tr(T_PANE_WITH_LOOK) : snd ? tr(T_PANE_AND_SOUNDS) : "";
        if (k == 12) snprintf(what, sizeof what, "%s", tr(T_PANE_EVERY));
        else if (k) snprintf(what, sizeof what, tr(T_PANE_SOME), k);
        else { snprintf(what, sizeof what, "%s", tr(T_PANE_SOUNDS_ONLY)); extra = ""; }
        if (!k && !snd) snprintf(t, sizeof t, "%s", tr(T_PANE_NOTHING));
        else snprintf(t, sizeof t, tr(T_PANE_TEXT), what, extra);
        pane_text(PPANE_X, 200, SUB, t, PPANE_TEXT_W);
    } else if (item == ITEM_NS2) {
        ui_text(PPANE_X, 152, 30, FG, tr(T_NS2_FILES));
        pane_text(PPANE_X, 200, SUB, tr(T_NS2_IN_FOLDER), PPANE_TEXT_W);
        ns2_table(v, PPANE_X, 250, PANE_R);
    } else {
        ui_text(PPANE_X, 152, 30, FG, PART_NAME(item));
        pane_text(PPANE_X, 200, SUB, PART_HELP(item), PPANE_TEXT_W);
    }
    if (item == ITEM_INSTALL) { Hint h[] = {{'A', tr(T_HINT_INSTALL)}, {'B', tr(T_HINT_BACK)}}; footer(h, 2, NULL); }
    else { Hint h[] = {{'X', tr(T_HINT_INSTALL)}, {'A', tr(item == ITEM_NS2 ? T_HINT_DETAILS : T_HINT_ON_OFF)}, {'B', tr(T_HINT_BACK)}}; footer(h, 3, NULL); }
}

static void main_screen(const View *v, bool focus) {
    header(tr(T_APP), NULL);
    int item = v->sel;
    for (int i = 0; i < MAIN_COUNT; i++) row(v, i, v->sel == i, focus, tr(MAIN_ITEMS[i]), FG);
    ui_vline(RULE_X, HEAD_Y + 18, FOOT_Y - HEAD_Y - 36, 1, LINE);
    ui_text(PANE_X, 152, 30, FG, tr(MAIN_ITEMS[item]));
    pane_text(PANE_X, 200, SUB, tr(MAIN_HELP[item]), PANE_TEXT_W);
    status_rows(v, FOOT_Y - 24 - 3 * 58);
    char left[64];
    snprintf(left, sizeof left, "%s \xc2\xb7 v" APP_VERSION, tr(T_APP));
    Hint h[] = {{'-', tr(T_HINT_LANGUAGE)}, {'Y', tr(T_HINT_ABOUT)}, {'A', tr(T_HINT_OPEN)}, {'+', tr(T_HINT_EXIT)}};
    footer(h, 4, left);
}

// ---- themes ----
// The standard look, as gen2ui/device.py writes it for a theme (its LOOK part).
static const uint8_t STANDARD[2][TC_COUNT][3] = {
    {{235, 235, 235}, {244, 244, 244}, {239, 239, 239}, {254, 254, 254}, {248, 248, 248}, {16, 16, 16}, {106, 106, 112}, {2, 102, 216}, {162, 162, 162}, {32, 176, 0}},
    {{28, 28, 28}, {46, 46, 46}, {46, 46, 46}, {68, 68, 68}, {60, 60, 60}, {224, 224, 224}, {176, 176, 176}, {32, 204, 255}, {108, 108, 108}, {24, 200, 64}}};
static const uint8_t STANDARD_CURSOR[4][3] = {{204, 247, 255}, {136, 119, 255}, {255, 204, 204}, {0, 102, 255}};
static const uint8_t STANDARD_ICONS[2][THEME_BUTTONS][3] = {
    {{230, 0, 18}, {68, 184, 48}, {230, 68, 52}, {43, 133, 217}, {8, 179, 191}, {125, 125, 131}, {125, 125, 131}, {125, 125, 131}, {125, 125, 131}},
    {{230, 0, 18}, {41, 172, 56}, {230, 68, 52}, {78, 133, 249}, {32, 174, 177}, {178, 178, 187}, {178, 178, 187}, {178, 178, 187}, {178, 178, 187}}};
#define STANDARD_DIALOG (16 / 1.5)       // corner radius, gen2ui/theme.py
static const Theme *standard(void) {
    static Theme t;
    memcpy(t.colours, STANDARD, sizeof t.colours);
    memcpy(t.cursor, STANDARD_CURSOR, sizeof t.cursor);
    memcpy(t.icon_colours, STANDARD_ICONS, sizeof t.icon_colours);
    t.shown_tiles = 12; t.dialog = STANDARD_DIALOG; t.games[TG_SIZE] = t.games[TG_OPACITY] = t.game_width = 100; t.bar_thick = 100;
    for (t.nbuttons = 0; t.nbuttons < THEME_BUTTONS; t.nbuttons++) t.button_at[t.nbuttons] = t.nbuttons;
    return &t;
}

#define SHOT_W 640                       // on the themes screen
#define SHOT_H 360
#define BIG_W 832                        // on a page of S_DETAILS
#define BIG_H 468
#define PAIR_W 566                       // two of them, light and dark
#define PAIR_H 318
#define PAIR_GAP 28
static Color rgb3(const uint8_t *c) { return RGB(c[0], c[1], c[2]); }
static Color faint(Color c, double percent) { return (c & 0xffffff) | (uint32_t)(percent * 2.55) << 24; }

// The sketches are drawn in px of a 1280 x 720 screen, y down; S() makes them as small as the picture.
static float g_scale;
static int S(double v) { return (int)(v * g_scale + 0.5); }

// The game's card with its picture as a plain square; turned and see-through when it is not the selected one.
static void game(const Theme *t, const uint8_t (*c)[3], int x, int y, double mx, double my, double size, bool selected) {
    bool look = !selected && t->has_games;
    double h = look ? size * t->games[TG_SIZE] / 100 : size, w = look ? h * t->game_width / 100 : h;
    double alpha = look ? t->games[TG_OPACITY] : 100, turn = look ? -t->games[TG_TILT] : 0;
    double r = t->side_round && t->ngames ? w / 2 : t->shown_tiles * w / 256;
    float cx = x + mx * g_scale, cy = y + (my + (look ? t->game_drop : 0)) * g_scale, k = g_scale;
    double mark = r < w / 6 ? r : w / 6;
    if (selected) {
        int side = S(size), left = x + S(mx - size / 2), top = y + S(my - size / 2), ring = S(10);
        ui_rect(left, top, side, side, S(r), rgb3(c[TC_CARD]));
        ui_rect(left + side / 3, top + side / 3, side / 3, side / 3, S(mark), rgb3(c[TC_ACCENT]));
        ui_ring(left - ring, top - ring, side + 2 * ring, side + 2 * ring, S(r) + ring, S(6), 0, t->cursor);
        return;
    }
    ui_rect_turned(cx, cy, w * k, h * k, r * k, turn, faint(rgb3(c[TC_CARD]), alpha));
    ui_rect_turned(cx, cy, w / 3 * k, h / 3 * k, mark * k, turn, faint(rgb3(c[TC_LINE]), alpha));
}

// The button bar from (left, top), w x h.
static void bar(const Theme *t, bool light, int x, int y, double left, double top, double w, double h, double opacity) {
    double thin = w < h ? w : h;
    int r = t->bar_screen ? 0 : S(thin / 2 < 46 ? thin / 2 : 46);
    ui_rect(x + S(left), y + S(top), S(w), S(h), r, faint(rgb3(t->colours[light ? 0 : 1][TC_PLATE]), opacity));
    if (!t->bar_border || opacity < 20) return;  // on the bar, as see-through as it is
    const uint8_t *e = t->border_rgb[light ? 0 : 1];
    const uint8_t all[4][3] = {{e[0], e[1], e[2]}, {e[0], e[1], e[2]}, {e[0], e[1], e[2]}, {e[0], e[1], e[2]}};
    int th = S(t->bar_border) > 1 ? S(t->bar_border) : 1;
    ui_ring(x + S(left), y + S(top), S(w), S(h), r, th, 0, all);
}

// The footer: the picture of the console where the theme moves it, and the hints.
static void draw_footer(const Theme *t, const uint8_t (*c)[3], int x, int y, int w) {
    if (t->has_footer && t->no_footer) return;
    ui_hline(x + S(30), y + S(646), w - S(60), 1, rgb3(c[TC_LINE]), S(80));
    ui_text_right(x + w - S(60), y + S(690), S(22), rgb3(c[TC_TEXT]), "OK");
    ui_text_right(x + w - S(120), y + S(690), S(22), rgb3(c[TC_SUBTEXT]), "+");
    if (t->has_footer) ui_frame(x + S(55 + t->pads_x), y + S(669 - t->pads_y), S(69), S(30), S(6), S(5) > 1 ? S(5) : 1, rgb3(c[TC_TEXT]));
}

// Every part at a place of its own (gen2ui/patches/home_stage.py).
static void draw_stage(const Theme *t, bool light, int x, int y) {
    const Stage *s = &t->stage;
    const uint8_t (*c)[3] = t->colours[light ? 0 : 1];
    double size = t->layout[TL_TILE_SIZE], step = size + t->layout[TL_TILE_GAP], half = s->turn ? size * 0.707 : size / 2, mx = 640 + s->game[0][0], my = 360 - s->game[0][1];
    for (int i = 0; i < s->backs; i++) {                         // they go over the screen's edge
        const StageBox *b = &s->back[i];
        double l = fmax(0, 640 + b->x - b->w / 2), r = fmin(1280, 640 + b->x + b->w / 2), u = fmax(0, 360 - b->y - b->h / 2), d = fmin(720, 360 - b->y + b->h / 2);
        if (r > l && d > u) ui_rect(x + S(l), y + S(u), S(r) - S(l), S(d) - S(u), 0, rgb3(b->rgb[light ? 0 : 1]));
    }
    for (int i = (s->flags & SF_SCROLL ? 6 : s->games) - 1; i >= 0; i--) {
        double gx = s->flags & SF_SCROLL ? mx + i * step : 640 + s->game[i][0], gy = s->flags & SF_SCROLL ? my : 360 - s->game[i][1];
        if (!s->turn) { if (gx - half < 1280) game(t, c, x, y, gx, gy, size, !i); continue; }
        float cx = x + gx * g_scale, cy = y + gy * g_scale, k = g_scale, r = t->shown_tiles * size / 256 * k;
        if (!i) ui_rect_turned(cx, cy, (size + 14) * k, (size + 14) * k, r + 7 * k, -s->turn, rgb3(t->cursor[3]));
        ui_rect_turned(cx, cy, size * k, size * k, r, -s->turn, rgb3(c[TC_CARD]));
        ui_rect_turned(cx, cy, size / 3 * k, size / 3 * k, r, -s->turn, rgb3(c[i ? TC_LINE : TC_ACCENT]));
    }
    if (!(s->flags & SF_SCROLL)) ui_circle(x + (640 + s->launcher.x) * g_scale, y + (360 - s->launcher.y) * g_scale, s->launcher.size * 0.4 * g_scale, rgb3(c[TC_PLATE]));
    if (!(s->flags & SF_NO_TITLE) && t->title_style != TS_HIDDEN)
        ui_text_center(x + S(mx), y + S(s->flags & SF_BELOW ? my + half + 46 : my - half - 22), S(t->layout[TL_TITLE_SIZE]), rgb3(t->title_colour ? t->title_rgb[light ? 0 : 1] : c[TC_ACCENT]), "Aa");
    for (int i = 0; i < s->plates; i++) {
        const StageBox *b = &s->plate[i];
        double l = 640 + b->x - b->w / 2, r = fmin(1280, l + b->w);
        ui_rect(x + S(l), y + S(360 - b->y - b->h / 2), S(r) - S(l), S(b->h), S(r < l + b->w ? 0 : b->h / 2), faint(rgb3(c[TC_PLATE]), t->layout[TL_BAR_OPACITY]));
    }
    for (int i = 0; i < THEME_BUTTONS; i++) {
        const StageButton *b = &s->button[i];
        int e = S(18 * b->k), bx = x + S(640 + b->x), by = y + S(360 - b->y);
        if (!b->on) continue;
        ui_rect(bx - e, by - e, 2 * e, 2 * e, S(12 * b->k), rgb3(t->icon_colours[light ? 0 : 1][i]));
        if (s->flags & SF_HELD && b->name && b->w > b->h) ui_rect(bx + S(24), by - S(4), S(b->w - 74), S(8), S(4), rgb3(c[TC_TEXT]));      // its name
    }
    for (int i = 0; s->flags & SF_FACES && i < 2; i++) {
        float fx = x + (640 + s->face[i][0]) * g_scale, fy = y + (360 - s->face[i][1]) * g_scale;
        ui_circle(fx, fy, 30 * s->face_k * g_scale, rgb3(c[TC_CARD]));
        ui_circle(fx, fy, 22 * s->face_k * g_scale, rgb3(c[TC_ACCENT]));
    }
    ui_text_right(x + S(640 + s->hud_x - 60), y + S(360 - s->hud_y) + S(10), S(28), rgb3(c[TC_TEXT]), "12:00");
    ui_rect(x + S(640 + s->hud_x - 46), y + S(360 - s->hud_y) - S(10), S(36), S(20), S(6), rgb3(c[TC_TEXT]));
}

// HOME in the theme's colours and layout: a sketch, so nothing of the system is needed for it.
static void draw_home(const Theme *t, bool light, int x, int y, int w, int h) {
    const uint8_t (*c)[3] = t->colours[light ? 0 : 1];
    double size = 256, gap = 14, row_y = 0, bar_x = 0, bar_y = 0, spacing = 92.5, opacity = 100, title = 24, title_y = 0, top_y = 0, inset = 0;
    if (t->has_layout) {
        const double *l = t->layout;
        size = l[TL_TILE_SIZE]; gap = l[TL_TILE_GAP]; row_y = l[TL_ROW_Y]; bar_x = l[TL_BAR_X]; bar_y = l[TL_BAR_Y];
        spacing = l[TL_BAR_SPACING]; opacity = l[TL_BAR_OPACITY]; title = l[TL_TITLE_SIZE]; title_y = l[TL_TITLE_Y]; top_y = l[TL_TOP_Y]; inset = l[TL_TOP_INSET];
    }
    ui_rect(x, y, w, h, 0, rgb3(c[TC_BACKGROUND]));
    if (t->preview && t->has_gradient) {
        static uint8_t mixed[160 * 90 * 3];
        const uint8_t *from = t->has_from ? t->from[light ? 0 : 1] : c[TC_BACKGROUND], *to = t->gradient[light ? 0 : 1];
        for (int i = 0; i < 160 * 90 * 3; i++) mixed[i] = (from[i % 3] * (255 - t->preview[i]) + to[i % 3] * t->preview[i] + 127) / 255;
        ui_picture(x, y, w, h, mixed, 160, 90, 1);
    } else if (t->preview) ui_picture(x, y, w, h, t->preview, 160, 90, t->preview_strength / 100.0f);

    if (t->has_stage) { draw_stage(t, light, x, y); draw_footer(t, c, x, y, w); return; }
    double mx = 100 + size / 2, my = 328 - row_y;                // of the selected game, which is the first
    if (t->ngames) {                                             // side bar: every game has its place
        const Place *p = t->place, *all = &p[t->ngames];
        mx = 640 + p->x; my = 360 - p->y; size = p->size;
        for (int i = t->ngames - 1; i; i--) game(t, c, x, y, 640 + p[i].x, 360 - p[i].y, p[i].size, false);
        double r = all->size * 0.34, ax = 640 + all->x, ay = 360 - all->y, q = r * 0.34;
        ui_circle(x + ax * g_scale, y + ay * g_scale, r * g_scale, rgb3(c[TC_PLATE]));
        for (int i = 0; i < 4; i++)
            ui_rect(x + S(ax + (i & 1 ? q * 0.12 : -q * 1.12)), y + S(ay + (i & 2 ? q * 0.12 : -q * 1.12)), S(q), S(q), 1, rgb3(c[TC_TEXT]));
    } else if (t->has_dock) {                                    // gen2ui/patches/home_dock.py; the selected game is over its neighbours
        const double *v = t->dock, low = 360 - v[TD_GAMES_Y] - v[TD_SIZE] / 2, r = v[TD_SIZE] * DOCK_LAUNCHER * 0.4;
        static Theme look;
        look = *t; look.has_games = true; look.games[TG_SIZE] = 100; look.game_drop = 0;
        mx = 640 + theme_dock_first(t); size = v[TD_LARGE]; my = 360 - v[TD_GAMES_Y] - size / 2;
        for (int i = (int)v[TD_GAMES] - 1; i; i--) game(&look, c, x, y, mx + i * (v[TD_SIZE] + v[TD_GAP]), low, v[TD_SIZE], false);
        double ax = mx + (v[TD_GAMES] - 1) * (v[TD_SIZE] + v[TD_GAP]) + v[TD_SIZE] / 2 + DOCK_LAUNCHER_GAP + v[TD_SIZE] * DOCK_LAUNCHER / 2;
        ui_circle(x + ax * g_scale, y + low * g_scale, r * g_scale, rgb3(c[TC_PLATE]));
    } else for (int i = 5; i; i--) game(t, c, x, y, mx + i * (size + gap), my, size, false);
    game(t, c, x, y, mx, my, size, true);
    if (t->title_style != TS_HIDDEN)
        ui_text_center(x + S(mx), y + S(my - size / 2 - 22 - title_y), S(title), rgb3(t->title_colour ? t->title_rgb[light ? 0 : 1] : c[TC_ACCENT]), "Aa");

    double thick = t->bar_thick ? t->bar_thick : 100, middle = (t->nbuttons - 1) / 2.0;      // the bar's middle, counted in buttons
    if (t->ngames && t->bar_along) {                             // along the top or the bottom
        double k = 0.8, by = 360 - t->side_middle, bw = (t->nbuttons - 1) * t->side_step + 100 * k, bh = thick * k, left = 640 - bw / 2, top = by - bh / 2;
        if (t->bar_screen) { left = 0; bw = 1280; if (t->bar_along > 0) { top = 0; bh = by + bh / 2; } else bh = 720 - top; }
        bar(t, light, x, y, left, top, bw, bh, opacity);
        for (int i = 0; i < THEME_BUTTONS; i++)
            if (t->button_at[i] != 255) ui_rect(x + S(640 + (t->button_at[i] - middle) * t->side_step) - S(13), y + S(by) - S(13), 2 * S(13), 2 * S(13), S(8), rgb3(t->icon_colours[light ? 0 : 1][i]));
    } else if (t->ngames) {                                      // gen2ui/patches/home_columns.py
        double k = fmin(0.62, t->side_step / 82), bx = t->side_right ? 1220 : 60, by = 360 - t->side_middle, bw = thick * k, bh = (t->nbuttons - 1) * t->side_step + 100 * k;
        double left = bx - bw / 2, top = by - bh / 2;
        if (t->bar_screen) { bw = 60 + bw / 2; bh = 720; top = 0; if (!t->side_right) left = 0; }
        bar(t, light, x, y, left, top, bw, bh, opacity);
        for (int i = 0; i < THEME_BUTTONS; i++)
            if (t->button_at[i] != 255) ui_rect(x + S(bx) - S(13), y + S(by + (t->button_at[i] - middle) * t->side_step) - S(13), 2 * S(13), 2 * S(13), S(8), rgb3(t->icon_colours[light ? 0 : 1][i]));
    } else if (t->has_dock) {
        const double *v = t->dock, k = v[TD_BAR_SIZE] / 100, bw = (t->nbuttons - 1) * v[TD_BAR_STEP] + 100 * k, bx = 640 + v[TD_BAR_X], by = 360 - v[TD_BAR_Y];
        bar(t, light, x, y, bx - bw / 2, by - thick * k / 2, bw, thick * k, opacity);
        int e = S(20 * k);
        for (int i = 0; i < THEME_BUTTONS; i++)
            if (t->button_at[i] != 255)
                ui_rect(x + S(bx + (t->button_at[i] - middle) * v[TD_BAR_STEP]) - e, y + S(by) - e, 2 * e, 2 * e, S(12 * k), rgb3(t->icon_colours[light ? 0 : 1][i]));
    } else {
        double bw = 844 + 8 * (spacing - 92.5) - (9 - t->nbuttons) * spacing, mid = 640 + bar_x, by = 570 - bar_y, bh = thick * .92;
        bar(t, light, x, y, t->bar_screen ? 0 : mid - bw / 2, by - bh / 2, t->bar_screen ? 1280 : bw, bh, opacity);
        for (int i = 0; i < THEME_BUTTONS; i++)
            if (t->button_at[i] != 255) ui_rect(x + S(mid + (t->button_at[i] - middle) * spacing) - S(18), y + S(by) - S(18), 2 * S(18), 2 * S(18), S(12), rgb3(t->icon_colours[light ? 0 : 1][i]));
    }
    // the console draws these last
    int cy = y + S(62 - top_y);
    if (t->has_dock) {
        const double *v = t->dock;
        int fy = y + S(360 - v[TD_FACES_Y]), hy = y + S(360 - v[TD_HUD_Y]);
        ui_circle(x + S(1220), fy, 22 * g_scale, rgb3(c[TC_CARD]));
        ui_circle(x + S(1220), fy, 16 * g_scale, rgb3(c[TC_ACCENT]));
        ui_text_right(x + S(640 + v[TD_CLOCK_X]), y + S(360 - v[TD_CLOCK_Y]) + S(10), S(28), rgb3(c[TC_TEXT]), "12:00");
        ui_rect(x + S(640 + v[TD_HUD_X]) - S(36), hy - S(10), S(36), S(20), S(6), rgb3(c[TC_TEXT]));
    } else {
        ui_circle(x + S(90 + inset), cy, 30 * g_scale, rgb3(c[TC_CARD]));
        ui_circle(x + S(90 + inset), cy, 22 * g_scale, rgb3(c[TC_ACCENT]));
        ui_text_right(x + w - S(130 + inset), cy + S(10), S(28), rgb3(c[TC_TEXT]), "12:00");
        ui_rect(x + w - S(116 + inset), cy - S(10), S(36), S(20), S(6), rgb3(c[TC_TEXT]));
    }
    draw_footer(t, c, x, y, w);
}

// A list like System Settings, which has the theme's colours but not its picture.
static void draw_list(const Theme *t, bool light, int x, int y, int w, int h) {
    const uint8_t (*c)[3] = t->colours[light ? 0 : 1];
    Color text = rgb3(c[TC_TEXT]), sub = rgb3(c[TC_SUBTEXT]), line = rgb3(c[TC_LINE]), accent = rgb3(c[TC_ACCENT]);
    ui_rect(x, y, w, h, 0, rgb3(c[TC_BACKGROUND]));
    ui_text(x + S(60), y + S(62), S(32), text, tr(T_PN_SETTINGS));
    ui_hline(x + S(30), y + S(88), w - S(60), 1, line, 0);
    static const TextId LEFT[] = {T_PN_USER, T_PN_LOCK, T_PN_NOTIFY, T_PN_CONTROLLER, T_PN_KEYBOARD, T_PN_ALBUM};
    for (int i = 0; i < 6; i++) {
        int ry = y + S(120 + i * 82), rh = S(70);
        if (i == 1) {
            ui_rect(x + S(50), ry, S(390), rh, S(8), rgb3(c[TC_SELECT]));
            ui_ring(x + S(50) - S(8), ry - S(8), S(390) + 2 * S(8), rh + 2 * S(8), S(16), S(6), 0, t->cursor);
        }
        ui_text_fit(x + S(76), ry + S(45), S(28), i == 1 ? accent : text, tr(LEFT[i]), S(345));
    }
    ui_vline(x + S(480), y + S(108), S(520), 1, line);
    static const TextId RIGHT[] = {T_PN_QUICK, T_PN_ICONS, T_PN_POWER, T_PN_OTHER};
    for (int i = 0; i < 4; i++) {
        int ry = y + S(130 + i * 100);
        ui_text_fit(x + S(530), ry + S(50), S(28), text, tr(RIGHT[i]), S(530));
        if (i % 2) ui_text_right(x + w - S(80), ry + S(50), S(26), sub, "12:00");
        else {
            ui_rect(x + w - S(80) - S(64), ry + S(22), S(64), S(36), S(18), i ? line : accent);
            ui_circle(x + w - S(80) - S(i ? 46 : 18), ry + S(22) + S(36) / 2.0f, S(26) / 2.0f, RGB(255, 255, 255));
        }
        ui_hline(x + S(530), ry + S(86), w - S(610), 1, line, 0);
    }
    ui_hline(x + S(30), y + S(646), w - S(60), 1, line, S(80));
    ui_text_right(x + w - S(60), y + S(690), S(26), text, tr(T_HINT_BACK));
}

// A question over that list.
static void draw_dialog(const Theme *t, bool light, int x, int y, int w, int h) {
    const uint8_t (*c)[3] = t->colours[light ? 0 : 1];
    draw_list(t, light, x, y, w, h);
    ui_rect(x, y, w, h, 0, RGBA(0, 0, 0, light ? 115 : 153));
    int dw = S(770), dh = S(320), dx = x + (w - dw) / 2, dy = y + (h - dh) / 2, by = dy + dh - S(90);
    ui_rect(dx, dy, dw, dh, S((t->has_dialog ? t->dialog : STANDARD_DIALOG)), rgb3(c[TC_DIALOG]));
    ui_text_center(x + w / 2, dy + S(110), S(32), rgb3(c[TC_TEXT]), tr(T_BTN_INSTALL));
    ui_text_center(x + w / 2, dy + S(160), S(24), rgb3(c[TC_SUBTEXT]), "Gen2 UI");
    ui_hline(dx, by, dw, 1, rgb3(c[TC_LINE]), 0);
    ui_vline(x + w / 2, by, S(90), 1, rgb3(c[TC_LINE]));
    int bx = x + w / 2 + S(16), bw = dw / 2 - 2 * S(16), bh = S(58);
    ui_rect(bx, by + S(16), bw, bh, S(8), rgb3(c[TC_SELECT]));
    ui_ring(bx - S(8), by + S(16) - S(8), bw + 2 * S(8), bh + 2 * S(8), S(16), S(6), 0, t->cursor);
    ui_text_center(x + w / 2 - dw / 4, by + S(55), S(28), rgb3(c[TC_TEXT]), tr(T_BTN_CANCEL));
    ui_text_center(bx + bw / 2, by + S(55), S(28), rgb3(c[TC_ACCENT]), tr(T_BTN_OK));
}

typedef void (*Draw)(const Theme *t, bool light, int x, int y, int w, int h);
static void sketch(Draw draw, const Theme *t, bool light, int x, int y, int w, int h) {
    g_scale = w / 1280.0f;
    ui_clip(x, y, w, h);
    draw(t, light, x, y, w, h);
    ui_clip(0, 0, 0, 0);
    ui_frame(x - 1, y - 1, w + 2, h + 2, 0, 1, LINE);
}

// Drawn once for each theme and page, then copied: the pictures are the slow part of a screen.
#define THEME_TOO_NEW "the theme needs a newer version of this app"      // theme_parse
#define PAGE_NONE -1                     // the themes screen
static void shot(const View *v, const Theme *t, int page, int x, int y) {
    static uint32_t kept[(BIG_W + 2) * (BIG_H + 2)];
    static struct { const Library *lib; unsigned serial; int row, page; bool light; Lang lang; } was = {.row = -1};
    bool two = page == PAGE_SETTINGS || page == PAGE_DIALOG, big = page != PAGE_NONE && !two;
    int w = two ? 2 * PAIR_W + PAIR_GAP : big ? BIG_W : SHOT_W, h = two ? PAIR_H : big ? BIG_H : SHOT_H;
    _Static_assert((2 * PAIR_W + PAIR_GAP + 2) * (PAIR_H + 2) <= sizeof kept / sizeof *kept, "kept is too small");
    if (was.row != v->tsel || was.page != page || was.light != v->light || was.lib != v->lib || was.serial != v->lib->serial || was.lang != i18n_get()) {
        if (two) for (int i = 0; i < 2; i++) sketch(page == PAGE_SETTINGS ? draw_list : draw_dialog, t, !i, x + i * (PAIR_W + PAIR_GAP), y, PAIR_W, PAIR_H);
        else sketch(draw_home, t, big ? page == PAGE_HOME_LIGHT : v->light, x, y, w, h);
        ui_grab(x - 1, y - 1, w + 2, h + 2, kept);
        was.lib = v->lib; was.serial = v->lib->serial; was.row = v->tsel; was.page = page; was.light = v->light; was.lang = i18n_get();
    }
    ui_put(x - 1, y - 1, w + 2, h + 2, kept);
}

const char *screens_theme_name(const View *v) { return v->tsel ? v->lib->e[v->tsel - 1].t.name : tr(T_TH_STANDARD); }

static bool is_installed(const View *v, int row) {
    if (v->state != STATE_SHOWN_BASIC || !v->installed) return false;
    return row ? !strcasecmp(v->lib->e[row - 1].file, v->installed) : !v->installed[0];
}

static void themes_screen(const View *v, bool focus) {
    int n = v->lib->n + 1, first = screens_top(v, S_THEMES);
    char at[32];
    snprintf(at, sizeof at, "%d / %d", v->tsel + 1, n);
    header(tr(T_TITLE_THEMES), at);
    for (int i = first; i < n && i < first + LIST_ROWS; i++) {
        const LibTheme *e = i ? &v->lib->e[i - 1] : NULL;
        row(v, i - first, v->tsel == i, focus, e ? e->t.name : tr(T_TH_STANDARD), e && e->why ? SUB : FG);
        if (is_installed(v, i)) ui_circle(LIST_X + LIST_W - 18, row_y(i - first) + ROW_H / 2, 5, ACCENT);
    }
    scroll_bar(LIST_X + LIST_W + 12, n, first);
    ui_vline(RULE_X, HEAD_Y + 18, FOOT_Y - HEAD_Y - 36, 1, LINE);
    const LibTheme *e = v->tsel ? &v->lib->e[v->tsel - 1] : NULL;
    int x = PANE_X + (PANE_R - PANE_X - SHOT_W) / 2, y = 118;
    bool good = !e || !e->why;
    if (good) shot(v, e ? &e->t : standard(), PAGE_NONE, x, y);
    else {
        ui_text_fit(PANE_X, 152, 30, FG, e->file, PANE_R - PANE_X);
        pane_text(PANE_X, 200, WARN, tr_msg(e->why), PANE_TEXT_W);
        pane_text(PANE_X, 300, SUB, tr(!strcmp(e->why, THEME_TOO_NEW) ? T_TH_TOO_NEW_HELP : T_TH_BROKEN_HELP), PANE_TEXT_W);
    }
    if (good) {
        const char *now = is_installed(v, v->tsel) ? tr(T_TH_NOW) : "";
        ui_text_fit(x, y + SHOT_H + 52, 30, FG, screens_theme_name(v), SHOT_W - ui_text_width(22, now) - 24);
        ui_text_right(x + SHOT_W, y + SHOT_H + 50, 22, ACCENT, now);
        char by[160] = "";
        if (!e && v->lib->n) snprintf(by, sizeof by, "%s", tr(T_TH_STANDARD_ABOUT));
        else if (e && e->built_in) snprintf(by, sizeof by, "%s", tr(T_TH_BUILT_IN));
        else if (e && e->t.author[0]) snprintf(by, sizeof by, tr(T_TH_BY), e->t.author);
        ui_text_fit(x, y + SHOT_H + 88, 22, SUB, by, SHOT_W);
        if (!v->lib->n) pane_text(x, y + SHOT_H + 90, SUB, tr(T_TH_EMPTY), SHOT_W);
    }
    Hint h[5];
    int k = 0;
    if (e && !e->built_in) h[k++] = (Hint){'X', tr(T_HINT_DELETE)};
    if (good) { h[k++] = (Hint){'-', tr(T_HINT_PARTS)}; h[k++] = (Hint){'Y', tr(T_TITLE_CONTENTS)}; h[k++] = (Hint){'A', tr(T_HINT_INSTALL)}; }
    h[k++] = (Hint){'B', tr(T_HINT_BACK)};
    footer(h, k, NULL);
}

// ---- what is in a theme ----
static void also(char *out, size_t cap, const char *fmt, int n) {      // "a", then "a · b"
    char one[96];
    snprintf(one, sizeof one, fmt, n);
    size_t o = strlen(out);
    snprintf(out + o, cap - o, "%s%s", o ? " \xc2\xb7 " : "", one);
}

#define FACTS 11
static void overview(const View *v, const LibTheme *e, const Theme *t) {
    const TextId label[FACTS] = {T_F_AUTHOR, T_F_FILE, T_F_BACKGROUND, T_F_CORNERS, T_F_CURSOR, T_F_ICONS, T_F_TITLES, T_F_GAMES, T_F_BAR, T_F_PLACES, T_F_STARTUP};
    char val[FACTS][160] = {""};
    bool own[FACTS] = {false};                   // not the standard look
    snprintf(val[0], sizeof *val, "%s", t->author[0] ? t->author : "\xe2\x80\x93");
    if (!e) snprintf(val[1], sizeof *val, "\xe2\x80\x93");
    else if (e->built_in) snprintf(val[1], sizeof *val, "%s", tr(T_TH_BUILT_IN));
    else snprintf(val[1], sizeof *val, "%s \xc2\xb7 %u KB", e->file, (unsigned)((e->size + 1023) / 1024));
    snprintf(val[2], sizeof *val, "%s", tr(t->has_gradient ? T_V_GRADIENT : t->preview ? T_V_PICTURE : T_V_ONE_COLOUR));
    own[2] = t->preview != NULL;
    double dialog = t->has_dialog ? t->dialog : STANDARD_DIALOG;
    snprintf(val[3], sizeof *val, tr(T_V_CORNERS), (int)(t->shown_tiles + 0.5), (int)(dialog + 0.5));
    own[3] = t->has_tiles || t->has_dialog;
    if ((own[4] = e && e->own_cursor)) snprintf(val[4], sizeof *val, "%s", tr(T_V_OWN_COLOURS));
    int shapes = 0, colours = 0, moves = 0, any = 0;
    for (int i = 0; i < THEME_BUTTONS; i++) {    // a button's own movement is the one with its number (custom_icon.PRESS)
        bool s = e && (e->shapes & 1 << i), c = t->icon_colour[i], m = t->has_buttons && t->press[i] != i;
        shapes += s; colours += c; moves += m; any += s || c || m || (t->has_buttons && t->icon_size[i] != 40);
    }
    if ((own[5] = any)) {
        also(val[5], sizeof *val, tr(T_V_ICONS), any);
        if (shapes) also(val[5], sizeof *val, tr(T_V_SHAPES), shapes);
        if (colours) also(val[5], sizeof *val, tr(T_V_COLOURS), colours);
        if (moves) also(val[5], sizeof *val, tr(T_V_MOVES), moves);
    }
    static const TextId STYLE[TS_COUNT] = {T_TH_STANDARD, T_V_BOLD, T_V_SLANTED, T_V_WIDE, T_V_NARROW, T_V_SPACED, T_V_HIDDEN};
    if (t->title_style) snprintf(val[6], sizeof *val, "%s", tr(STYLE[t->title_style]));
    if (t->title_colour && t->title_style != TS_HIDDEN) also(val[6], sizeof *val, tr(T_V_OWN_COLOUR), 0);
    own[6] = val[6][0];
    if (t->has_games) {
        if (t->games[TG_SIZE] != 100) also(val[7], sizeof *val, tr(T_V_SIZE), (int)(t->games[TG_SIZE] + 0.5));
        if (t->game_width != 100) also(val[7], sizeof *val, tr(T_V_NARROWER), 0);
        if (t->games[TG_OPACITY] != 100) also(val[7], sizeof *val, tr(T_V_SEE_THROUGH), 100 - (int)(t->games[TG_OPACITY] + 0.5));
        if (t->games[TG_TILT]) also(val[7], sizeof *val, tr(T_V_TILTED), 0);
        if (t->game_move) also(val[7], sizeof *val, tr(T_V_ANIMATED), 0);
    }
    own[7] = val[7][0];
    if (t->bar_screen) also(val[8], sizeof *val, tr(T_V_BAR_SCREEN), 0);
    if (t->bar_thick && t->bar_thick != 100) also(val[8], sizeof *val, tr(t->bar_thick > 100 ? T_V_THICKER : T_V_THINNER), 0);
    if (t->bar_border) also(val[8], sizeof *val, tr(T_V_BORDER), 0);
    if (t->no_names) also(val[8], sizeof *val, tr(T_V_NO_NAMES), 0);
    if (t->has_layout && t->layout[TL_BAR_OPACITY] < 100) also(val[8], sizeof *val, tr(T_V_SEE_THROUGH), 100 - (int)(t->layout[TL_BAR_OPACITY] + 0.5));
    own[8] = val[8][0];
    if ((own[9] = t->ngames)) snprintf(val[9], sizeof *val, tr(t->bar_along > 0 ? T_V_BAR_TOP : t->bar_along < 0 ? T_V_BAR_BOTTOM : t->side_right ? T_V_SIDE_RIGHT : T_V_SIDE_LEFT), t->ngames);
    else if ((own[9] = t->has_dock)) snprintf(val[9], sizeof *val, "Dock");
    else if ((own[9] = t->has_layout || t->has_footer)) snprintf(val[9], sizeof *val, "%s", tr(T_V_MOVED));
    static const TextId SPLASH[SPLASH_COUNT] = {T_SP_HEKATE, T_SP_ATMOSPHERE, T_SP_LOGO};
    for (int i = 0; i < SPLASH_COUNT; i++) if (e && e->splashes & 1 << i) also(val[10], sizeof *val, tr(SPLASH[i]), 0);
    own[10] = val[10][0];

    int x = LIST_X, r = 772, y = 160, step = 42;
    ui_rect(x, y, r - x, FACTS * step, 14, PLATE);
    for (int i = 0; i < FACTS; i++) {
        int ry = y + i * step, w = ui_text_width(20, tr(label[i])) + 24, room = r - x - 48 - w;
        const char *s = val[i][0] ? val[i] : tr(T_TH_STANDARD);
        int tw = ui_text_width(20, s);
        if (i) ui_hline(x + 24, ry, r - x - 48, 1, LINE, 0);
        ui_text(x + 24, ry + 29, 20, FG, tr(label[i]));
        ui_text_fit(r - 24 - (tw < room ? tw : room), ry + 29, 20, own[i] ? ACCENT : SUB, s, room);
    }

    // the ten colours, and the icons' in the cursor's ring; light, then dark
    int cx = 808, cw = PANE_R - cx;
    for (int b = 0; b < 2; b++) {
        int by = 160 + b * 236;
        ui_text(cx, by + 20, 20, FG, tr(b ? T_DARK : T_LIGHT));
        ui_rect(cx, by + 36, cw, 100, 14, rgb3(t->colours[b][TC_BACKGROUND]));
        ui_frame(cx, by + 36, cw, 100, 14, 1, LINE);
        for (int i = 1; i < TC_COUNT; i++) {     // the background is what they are on
            int k = i - 1, sx = cx + 22 + k * (cw - 44 - 34) / 8;
            ui_circle(sx + 17, by + 86, 18, LINE);
            ui_circle(sx + 17, by + 86, 17, rgb3(t->colours[b][i]));
        }
        ui_rect(cx + 6, by + 160, cw - 12, 48, 12, rgb3(t->colours[b][TC_PLATE]));
        ui_ring(cx, by + 154, cw, 60, 18, 4, 0, t->cursor);
        for (int i = 0; i < THEME_BUTTONS; i++) ui_rect(cx + 28 + i * (cw - 56 - 22) / 8, by + 173, 22, 22, 7, rgb3(t->icon_colours[b][i]));
    }
}

static void details_screen(const View *v) {
    const LibTheme *e = v->tsel ? &v->lib->e[v->tsel - 1] : NULL;
    const Theme *t = e ? &e->t : standard();
    header(tr(T_TITLE_CONTENTS), screens_theme_name(v));
    static const TextId NAME[DETAIL_PAGES] = {T_PAGE_OVERVIEW, T_PAGE_HOME_LIGHT, T_PAGE_HOME_DARK, T_PN_SETTINGS, T_PAGE_DIALOG};
    int total = 36 * (DETAIL_PAGES - 1);
    for (int i = 0; i < DETAIL_PAGES; i++) total += ui_text_width(22, tr(NAME[i]));
    for (int i = 0, x = (UI_W - total) / 2; i < DETAIL_PAGES; i++) {
        int w = ui_text_width(22, tr(NAME[i]));
        ui_text(x, 126, 22, i == v->page ? ACCENT : SUB, tr(NAME[i]));
        if (i == v->page) ui_rect(x, 136, w, 3, 1, ACCENT);
        touchable(x - 18, 92, w + 36, 56, '1' + i);
        x += w + 36;
    }
    if (v->page == PAGE_OVERVIEW) overview(v, e, t);
    else if (v->page <= PAGE_HOME_DARK) shot(v, t, v->page, (UI_W - BIG_W) / 2, 160);
    else {
        int x = (UI_W - 2 * PAIR_W - PAIR_GAP) / 2, y = 210;
        shot(v, t, v->page, x, y);
        for (int i = 0; i < 2; i++) ui_text_center(x + PAIR_W / 2 + i * (PAIR_W + PAIR_GAP), y + PAIR_H + 40, 22, SUB, tr(i ? T_DARK : T_LIGHT));
    }
    Hint h[] = {{'L', tr(T_HINT_PAGE)}, {'-', tr(T_HINT_PARTS)}, {'A', tr(T_HINT_INSTALL)}, {'B', tr(T_HINT_BACK)}};
    footer(h, 4, NULL);
}

// ---- receiving over the network or USB ----
static void receive_screen(const View *v) {
    header(tr(T_TITLE_RECEIVE), NULL);
    int x = 200, r = UI_W - 200;
    char got[16], last[256] = "\xe2\x80\x93";
    snprintf(got, sizeof got, "%d", v->rx_got);
    bool net = !v->rx_net_failed && v->rx_address && v->rx_address[0], usb = v->rx != RX_FAILED;
    pane_text(x, 180, FG, tr(net || usb ? T_RX_STEPS : T_RX_FAILED_HELP), r - x);
    bool refused = v->rx_why && v->rx_why[0];
    if (v->rx_last && v->rx_last[0]) snprintf(last, sizeof last, refused ? "%s: %s" : "%s", v->rx_last, refused ? tr_msg(v->rx_why) : "");
    const char *labels[] = {tr(T_RX_NET), tr(T_RX_USB), tr(T_RX_GOT), tr(T_RX_LAST)};
    const char *vals[] = {net ? v->rx_address : tr(v->rx_net_failed ? T_RX_FAILED : T_RX_NO_NET),
                          tr(!usb ? T_RX_FAILED : v->rx == RX_CONNECTED ? T_RX_CONNECTED : T_RX_WAITING), got, last};
    Color cols[] = {v->rx_net_failed ? WARN : net ? ACCENT : SUB, !usb ? WARN : v->rx == RX_CONNECTED ? ACCENT : SUB,
                    v->rx_got ? ACCENT : SUB, refused ? WARN : SUB};
    table(x, 286, r, 4, labels, vals, cols);
    pane_text(x, 560, SUB, tr(T_RX_FOLDER), r - x);
    Hint h[] = {{'A', tr(v->rx_got ? T_HINT_SHOW : T_HINT_THEMES)}, {'B', tr(T_HINT_BACK)}};
    footer(h, 2, NULL);
}

static void backups_screen(const View *v, bool focus) {
    char at[32];
    snprintf(at, sizeof at, "%d / %d", v->backup_sel + 1, v->nbackups);
    header(tr(T_TITLE_BACKUPS), v->nbackups > LIST_ROWS ? at : NULL);
    int first = screens_top(v, S_BACKUPS);
    char s[40];
    for (int i = first; i < v->nbackups && i < first + LIST_ROWS; i++) {
        pretty_stamp(v->backups[i], s, sizeof s);
        row(v, i - first, v->backup_sel == i, focus, s, FG);
    }
    scroll_bar(LIST_X + LIST_W + 12, v->nbackups, first);
    ui_vline(RULE_X, HEAD_Y + 18, FOOT_Y - HEAD_Y - 36, 1, LINE);
    if (!v->nbackups) {
        ui_text(PANE_X, 152, 30, FG, tr(T_BK_NONE));
        pane_text(PANE_X, 200, SUB, tr(T_BK_NONE_HELP), PANE_TEXT_W);
        Hint h[] = {{'B', tr(T_HINT_BACK)}};
        footer(h, 1, NULL);
        return;
    }
    pretty_stamp(v->backups[v->backup_sel], s, sizeof s);
    ui_text(PANE_X, 152, 30, FG, s);
    pane_text(PANE_X, 200, SUB, tr(T_BK_HELP), PANE_R - PANE_X);
    const char *bfw = v->backup_fw ? v->backup_fw[v->backup_sel] : "";
    bool same = bfw[0] && v->fw && !strcmp(bfw, v->fw);
    int y = 448;
    ui_rect(PANE_X, y, PANE_R - PANE_X, 58, 14, PLATE);
    ui_text(PANE_X + 24, y + 37, 22, FG, tr(T_BK_MADE_ON));
    ui_text_right(PANE_R - 24, y + 37, 22, same ? SUB : WARN, bfw[0] ? bfw : tr(T_BK_NOT_RECORDED));
    if (!same) {
        char note[160];
        if (bfw[0]) snprintf(note, sizeof note, tr(T_BK_NOW_RUNS), v->fw ? v->fw : "?");
        else snprintf(note, sizeof note, "%s", tr(T_BK_OLDER_APP));
        ui_text(PANE_X + 24, y + 96, 20, SUB, note);
    }
    Hint h[] = {{'X', tr(T_HINT_DELETE)}, {'A', tr(T_HINT_RESTORE)}, {'B', tr(T_HINT_BACK)}};
    footer(h, 3, NULL);
}

// ---- dialogs ----
#define DLG_TEXT_W (DLG_W - 80)

// The text with extra line breaks so no line is wider than maxw. Breaks go at spaces, and between
// CJK characters (kana, kanji, fullwidth forms) except before closing punctuation or after opening
// punctuation; a single piece wider than maxw stays on its own line.
static uint32_t utf8_next(const char **pp) {
    const unsigned char *p = (const unsigned char *)*pp;
    uint32_t cp = *p++;
    int n = cp >= 0xF0 ? 3 : cp >= 0xE0 ? 2 : cp >= 0xC0 ? 1 : 0;
    if (n) cp &= 0x3F >> n;
    while (n-- && (*p & 0xC0) == 0x80) cp = cp << 6 | (*p++ & 0x3F);
    *pp = (const char *)p;
    return cp;
}
static bool is_cjk(uint32_t cp) { return cp >= 0x2E80 && !(cp >= 0xE000 && cp <= 0xF8FF); }   // not the button glyphs
static bool no_line_start(uint32_t cp) {
    static const uint32_t L[] = {0x3001, 0x3002, 0xFF0C, 0xFF0E, 0xFF1A, 0xFF1B, 0xFF01, 0xFF1F, 0xFF09, 0x300D, 0x300F,
                                 0x300B, 0x3009, 0x3011, 0x30FC, 0x2026, 0x30FB, 0xFF5E, 0x3041, 0x3043, 0x3045, 0x3047,
                                 0x3049, 0x3063, 0x3083, 0x3085, 0x3087, 0x30A1, 0x30A3, 0x30A5, 0x30A7, 0x30A9, 0x30C3,
                                 0x30E3, 0x30E5, 0x30E7, '.', ',', ':', ';', '!', '?', ')', ']', '%', '/'};
    for (size_t i = 0; i < sizeof L / sizeof *L; i++) if (L[i] == cp) return true;
    return false;
}
static bool no_line_end(uint32_t cp) {
    return cp == 0xFF08 || cp == 0x300C || cp == 0x300E || cp == 0x300A || cp == 0x3008 || cp == 0x3010 || cp == '(';
}

// Names that stay on one line: no break at the space inside "Gen2 UI" or "Switch 2".
static bool glued(const char *start, const char *at) {
    const char *t = at;
    while (t > start && t[-1] == ' ') t--;
    static const char *const W[] = {"Gen2", "Switch"};
    for (int i = 0; i < 2; i++) {
        size_t n = strlen(W[i]);
        if ((size_t)(t - start) >= n && !memcmp(t - n, W[i], n) && (t - n == start || t[-n - 1] == ' ' || (unsigned char)t[-n - 1] >= 0x80))
            return (!strncmp(at, "UI", 2) && i == 0) || (at[0] == '2' && i == 1);
    }
    return false;
}

static void wrap_text(const char *s, int size, int maxw, char *out, size_t cap) {
    size_t o = 0;
    while (*s && o + 1 < cap) {
        const char *e = strchr(s, '\n'), *end = e ? e : s + strlen(s);
        const char *start = s, *brk = NULL, *brk_next = NULL, *p = s;
        int w = 0, w_at_brk = 0;
        uint32_t prev = 0;
        while (p < end) {
            const char *at = p;
            uint32_t cp = utf8_next(&p);
            // a break before cp?
            if (at > start && cp != ' ' && ((prev == ' ' && !glued(start, at)) ||
                ((is_cjk(cp) || is_cjk(prev)) && !no_line_start(cp) && !no_line_end(prev) && prev != ' '))) {
                brk = at; w_at_brk = w;
                const char *t = at;                              // the line ends before the spaces
                while (t > start && t[-1] == ' ') t--;
                brk_next = at; brk = t;
            }
            char one[5] = {0};
            memcpy(one, at, (size_t)(p - at));
            w += ui_text_width(size, one);
            if (w > maxw && brk && brk > start) {               // wrap at the last break
                o += (size_t)snprintf(out + o, cap - o, "%.*s\n", (int)(brk - start), start);
                if (o >= cap) break;
                start = brk_next; w -= w_at_brk; brk = NULL;
            }
            prev = cp;
        }
        if (o < cap) o += (size_t)snprintf(out + o, cap - o, "%.*s%s", (int)(end - start), start, e ? "\n" : "");
        if (o >= cap) { o = cap - 1; break; }
        s = e ? e + 1 : end;
    }
    out[o < cap ? o : cap - 1] = 0;
}
// wrap each paragraph at the narrowest width that keeps its line count, so lines come out even
// (no single word left alone on the last line)
static void wrap_even(const char *s, int size, int maxw, char *out, size_t cap) {
    size_t o = 0;
    char para[1024], tmp[2048];
    while (*s && o + 1 < cap) {
        const char *e = strchr(s, '\n');
        size_t n = e ? (size_t)(e - s) : strlen(s);
        if (n >= sizeof para) n = sizeof para - 1;
        memcpy(para, s, n); para[n] = 0;
        wrap_text(para, size, maxw, tmp, sizeof tmp);
        int want = lines(tmp), lo = maxw / 3, hi = maxw;
        while (want > 1 && lo < hi) {                    // smallest width with the same line count
            int mid = (lo + hi) / 2;
            wrap_text(para, size, mid, tmp, sizeof tmp);
            if (lines(tmp) == want) hi = mid; else lo = mid + 1;
        }
        wrap_text(para, size, hi, tmp, sizeof tmp);
        o += (size_t)snprintf(out + o, cap - o, "%s%s", tmp, e ? "\n" : "");
        if (o >= cap) { o = cap - 1; break; }
        s += (e ? (size_t)(e - s) : strlen(s)) + (e != NULL);
    }
    out[o < cap ? o : cap - 1] = 0;
}
static const char *dlg_text(const View *v) {
    static char buf[2048];
    wrap_even(v->message ? v->message : "", 24, DLG_TEXT_W, buf, sizeof buf);
    return buf;
}
// The install dialog can have a switch between its text and its buttons (Y).
#define DLG_SWITCH_H 80
static bool dlg_switch(const View *v) { return v->screen == S_CONFIRM_INSTALL && v->ask_startup; }
static int dlg_h(const View *v) { return 64 + lines(dlg_text(v)) * 36 + 40 + (dlg_switch(v) ? DLG_SWITCH_H : 0) + DLG_BTN_H; }
static int dlg_y(const View *v) { return (UI_H - dlg_h(v)) / 2; }
static bool two_buttons(Screen s) { return (s >= S_CONFIRM_INSTALL && s <= S_CONFIRM_THEME_DELETE) || s == S_DISCLAIMER; }

static void dialog(const View *v) {
    int x = (UI_W - DLG_W) / 2, y = dlg_y(v), h = dlg_h(v);
    ui_rect(x, y, DLG_W, h, 21, DIALOG);
    paragraph(UI_W / 2, y + 64 + 10, 24, 36, v->screen == S_ERROR ? BAD : FG, dlg_text(v), true);
    int by = y + h - DLG_BTN_H;
    if (dlg_switch(v)) {
        int sx = x + 40, sy = by - DLG_SWITCH_H - 8, sw = DLG_W - 80, sh = 64;
        ui_rect(sx, sy, sw, sh, 14, PLATE);
        static const TextId NAME[SPLASH_COUNT] = {T_SP_HEKATE, T_SP_ATMOSPHERE, T_SP_LOGO};
        char names[128] = "";
        for (int i = 0; i < SPLASH_COUNT; i++) if (v->lib->e[v->tsel - 1].splashes & 1 << i) also(names, sizeof names, tr(NAME[i]), 0);
        ui_button_glyph(sx + 22, sy + 41, 26, 'Y', FG, PLATE);
        ui_text(sx + 62, sy + 29, 22, FG, tr(T_PN_STARTUP));
        ui_text(sx + 62, sy + 52, 18, SUB, names);
        toggle(sx + sw - 24 - 52, sy + 17, v->parts & PART_BIT(PART_STARTUP));
        touchable(sx, sy, sw, sh, 'Y');
    }
    ui_hline(x, by, DLG_W, 1, LINE, 0);
    if (two_buttons(v->screen)) {
        const char *ok[] = {tr(T_BTN_INSTALL), tr(T_BTN_REMOVE), tr(T_BTN_RESTORE), tr(T_BTN_DELETE), tr(T_BTN_DELETE)};
        ui_vline(UI_W / 2, by, DLG_BTN_H, 1, LINE);
        const char *labels[2] = {tr(T_BTN_CANCEL), v->screen == S_DISCLAIMER ? tr(T_BTN_AGREE) : ok[v->screen - S_CONFIRM_INSTALL]};
        if (v->screen == S_DISCLAIMER) labels[0] = tr(T_BTN_QUIT);
        for (int i = 0; i < 2; i++) {
            int bx = x + i * DLG_W / 2;
            if (v->dsel == i) {
                ui_rect(bx + 16, by + 14, DLG_W / 2 - 32, DLG_BTN_H - 28, 10, PLATE);
                cursor(v, bx + 16, by + 14, DLG_W / 2 - 32, DLG_BTN_H - 28, 10);
            }
            ui_text_center(bx + DLG_W / 4, by + 48, 26, i ? ACCENT : FG, labels[i]);
        }
    } else {
        ui_rect(x + 16, by + 14, DLG_W - 32, DLG_BTN_H - 28, 10, PLATE);
        cursor(v, x + 16, by + 14, DLG_W - 32, DLG_BTN_H - 28, 10);
        ui_text_center(UI_W / 2, by + 48, 26, ACCENT, tr(v->screen == S_RESTART ? T_BTN_RESTART : v->fatal && v->screen == S_ERROR ? T_BTN_CLOSE : T_BTN_OK));
    }
}

// ---- language picker: a dialog with one row per choice ----
#define LANG_ROW_H 64
static int lang_h(void) { return 76 + LANG_ROWS * (LANG_ROW_H + 8) + 16; }
static int lang_row_y(int i) { return (UI_H - lang_h()) / 2 + 76 + i * (LANG_ROW_H + 8); }

static void lang_dialog(const View *v) {
    int x = (UI_W - DLG_W) / 2, y = (UI_H - lang_h()) / 2;
    ui_rect(x, y, DLG_W, lang_h(), 21, DIALOG);
    ui_text_center(UI_W / 2, y + 50, 26, FG, tr(T_LANG_TITLE));
    for (int i = 0; i < LANG_ROWS; i++) {
        int ry = lang_row_y(i), rx = x + 24, rw = DLG_W - 48;
        bool sel = v->lsel == i, cur = v->lang_choice == i;
        if (sel) { ui_rect(rx, ry, rw, LANG_ROW_H, 10, PLATE); cursor(v, rx, ry, rw, LANG_ROW_H, 10); }
        char label[96];
        if (i == 0) snprintf(label, sizeof label, tr(T_LANG_AUTO), i18n_name((Lang)v->lang_system));
        else snprintf(label, sizeof label, "%s", i18n_name((Lang)(i - 1)));
        ui_text(rx + 30, ry + 41, 24, sel ? ACCENT : FG, label);
        if (cur) ui_circle(rx + rw - 34, ry + LANG_ROW_H / 2, 6, ACCENT);      // the current choice
    }
}

// ---- progress ----
// Start-up: the mark, the name and the version in the middle, the current step below.
static void splash_screen(const View *v) {
    int w = 136, o = 16;
    ui_rainbow((UI_W - w) / 2 - o, 196 - o, w + 2 * o, w + 2 * o, w * 3 / 10 + o, 5, phase(v));
    ui_logo((UI_W - w) / 2, 196, w);
    ui_text_center(UI_W / 2, 430, 40, FG, tr(T_APP));
    ui_text_center(UI_W / 2, 470, 22, SUB, "v" APP_VERSION);
    if (v->pwhat) ui_text_center(UI_W / 2, 600, 20, SUB, v->pwhat);
}

static void progress_screen(const View *v) {
    if (v->splash) { splash_screen(v); return; }
    header(tr(T_APP), NULL);
    int w = 640, x = (UI_W - w) / 2, y = 344;
    ui_text_center(UI_W / 2, 300, 28, FG, v->ptitle ? v->ptitle : "");
    // successor meter: rounded frame (border 3 successor px), accent track inside
    ui_frame(x, y, w, 20, 10, 2, FG);
    if (v->ptotal > 0 && v->pdone > 0) {
        int fw = (w - 8) * v->pdone / v->ptotal;
        if (fw < 12) fw = 12;
        ui_rect(x + 4, y + 4, fw, 12, 6, BG_ACCENT);
    }
    char pct[16] = "";
    if (v->ptotal > 0) snprintf(pct, sizeof pct, "%d%%", 100 * v->pdone / v->ptotal);
    ui_text_right(x + w, 396, 22, SUB, pct);
    ui_text(x, 396, 22, SUB, v->pwhat ? v->pwhat : "");
    footer(NULL, 0, tr(T_PR_WAIT));
}

Screen screens_under(const View *v, Screen s) {
    switch (s) {
    case S_CONFIRM_RESTORE: case S_CONFIRM_DELETE: return S_BACKUPS;
    case S_CONFIRM_THEME_DELETE: return S_THEMES;
    case S_CONFIRM_INSTALL: case S_INFO: return v->from;
    case S_RESTART: case S_ERROR: case S_DISCLAIMER: return S_PROGRESS;
    default: return S_MAIN;
    }
}

void screens_draw(const View *v) {
    P = v->light ? &LIGHT : &DARK;
    ui_text_background(BG);
    ui_clear(BG);
    g_ntouch = 0;
    switch (v->screen) {
    case S_MAIN: main_screen(v, true); break;
    case S_THEMES: themes_screen(v, true); break;
    case S_RECEIVE: receive_screen(v); break;
    case S_BACKUPS: backups_screen(v, true); break;
    case S_PARTS: parts_screen(v, true); break;
    case S_DETAILS: details_screen(v); break;
    case S_PROGRESS: progress_screen(v); break;
    default: {                                                // dialogs
        Screen u = screens_under(v, v->screen);
        if (u == S_MAIN) main_screen(v, false);
        else if (u == S_THEMES) themes_screen(v, false);
        else if (u == S_BACKUPS) backups_screen(v, false);
        else if (u == S_PARTS) parts_screen(v, false);
        else if (u == S_DETAILS) details_screen(v);
        else if (v->splash) splash_screen(v);
        else header(tr(T_APP), NULL);
        ui_dim(P->dim);
        g_ntouch = 0;                                         // the hints below are covered
        if (v->screen == S_LANG) lang_dialog(v); else dialog(v);
    }
    }
}

int screens_hit(const View *v, int x, int y) {
    if (v->screen == S_MAIN || v->screen == S_THEMES || v->screen == S_BACKUPS || v->screen == S_PARTS) {
        int first = screens_top(v, v->screen);
        int total = v->screen == S_MAIN ? MAIN_COUNT : v->screen == S_THEMES ? v->lib->n + 1 : v->screen == S_BACKUPS ? v->nbackups : screens_parts_count(v);
        int w = v->screen == S_PARTS ? PL_W : LIST_W;
        for (int i = 0; i < LIST_ROWS && first + i < total; i++)
            if (x >= LIST_X && x < LIST_X + w && y >= row_y(i) && y < row_y(i) + ROW_H) return first + i;
        return -1;
    }
    if (v->screen == S_PROGRESS || v->screen == S_RECEIVE || v->screen == S_DETAILS) return -1;
    if (v->screen == S_LANG) {
        int x0 = (UI_W - DLG_W) / 2 + 24;
        for (int i = 0; i < LANG_ROWS; i++)
            if (x >= x0 && x < x0 + DLG_W - 48 && y >= lang_row_y(i) && y < lang_row_y(i) + LANG_ROW_H) return i;
        return -1;
    }
    int dx = (UI_W - DLG_W) / 2, by = dlg_y(v) + dlg_h(v) - DLG_BTN_H;
    if (x < dx || x >= dx + DLG_W || y < by || y >= by + DLG_BTN_H) return -1;
    return two_buttons(v->screen) ? (x >= UI_W / 2) : 0;
}
