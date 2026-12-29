// Render every installer screen to PNG on a PC (the console uses its shared system font; pass any
// TrueType font here). usage: host_ui <font.ttf/ttc> <out dir> [Chinese font | -] [SD folder with switch/gen2/themes] [folder with the app's own themes]
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <zlib.h>
#include "../source/screens.h"
#include "../source/ui.h"
#include "../source/i18n.h"

static uint32_t px[UI_W * UI_H];

static void put32(FILE *f, uint32_t v) { unsigned char b[4] = {v >> 24, v >> 16, v >> 8, v}; fwrite(b, 1, 4, f); }
static void chunk(FILE *f, const char *type, const unsigned char *d, uint32_t n) {
    put32(f, n);
    unsigned long c = crc32(0, (const unsigned char *)type, 4);
    fwrite(type, 1, 4, f);
    if (n) { fwrite(d, 1, n, f); c = crc32(c, d, n); }
    put32(f, c);
}
static void png(const char *path) {
    size_t raw_n = (size_t)UI_H * (UI_W * 3 + 1);
    unsigned char *raw = malloc(raw_n), *z = malloc(compressBound(raw_n));
    for (int y = 0; y < UI_H; y++) {
        unsigned char *r = raw + y * (UI_W * 3 + 1);
        *r++ = 0;
        for (int x = 0; x < UI_W; x++) { uint32_t p = px[y * UI_W + x]; *r++ = p; *r++ = p >> 8; *r++ = p >> 16; }
    }
    uLongf zn = compressBound(raw_n);
    compress2(z, &zn, raw, raw_n, 6);
    FILE *f = fopen(path, "wb");
    fwrite("\x89PNG\r\n\x1a\n", 1, 8, f);
    unsigned char ihdr[13] = {0, 0, UI_W >> 8, UI_W & 255, 0, 0, UI_H >> 8, UI_H & 255, 8, 2, 0, 0, 0};
    chunk(f, "IHDR", ihdr, 13);
    chunk(f, "IDAT", z, zn);
    chunk(f, "IEND", NULL, 0);
    fclose(f);
    free(raw); free(z);
}

static void *slurp(const char *p) {
    FILE *f = fopen(p, "rb"); if (!f) return NULL;
    fseek(f, 0, SEEK_END); long n = ftell(f); fseek(f, 0, SEEK_SET);
    void *d = malloc(n); fread(d, 1, n, f); fclose(f); return d;
}

static char m_cf[1024], m_cf2[1536], m_done[512], m_del[512], m_rst[1024], ns2t[1024];

int main(int argc, char **argv) {
    void *font = slurp(argv[1]), *zh = argc > 3 && strcmp(argv[3], "-") ? slurp(argv[3]) : NULL;
    if (!font || !ui_font(font, NULL)) { puts("font?"); return 1; }
    if (zh) ui_font_zh(zh);
    if (i18n_missing()) { printf("%d texts missing\n", i18n_missing()); return 1; }
    ui_target(px, UI_W);
    static const char backups[3][32] = {"20261205-031544", "20261205-020207", "20261204-231010"};
    static const char backup_fw[3][16] = {"23.5.0", "23.1.0", ""};
    static Library lib, none;
    library_built_in = argc > 5 ? argv[5] : NULL;
    if (argc > 4) library_load(&lib, argv[4]);
    static Ns2Report ok, bad;
    for (int f = 0; f < NS2_NFILES; f++) ok.state[f] = NS2_OK;
    bad = ok;
    bad.state[NS2_LAYOUT] = NS2_ABSENT; snprintf(bad.detail[NS2_LAYOUT], 96, "Not found");
    bad.state[NS2_OVL_SND] = NS2_INCOMPLETE; bad.missing[NS2_OVL_SND] = 12;
    static const char *const DIR[LANG_COUNT] = {"", "/zh", "/ja", "/de", "/fr"};
    for (int lang = 0; lang < LANG_COUNT; lang++) {
    i18n_set((Lang)lang);
    ui_font_zh_first(lang == LANG_ZH);
    View base = {.screen = S_MAIN, .fw = "23.5.0", .fw_ok = true, .state = STATE_SHOWN_OTHER,
                 .nbackups = 3, .backups = backups, .backup_fw = backup_fw, .frame = 70, .lang_system = lang,
                 .lib = &lib, .installed = lib.n > 1 ? lib.e[1].file : "", .rx_last = "", .rx_why = "", .rx_address = "192.168.1.20", .from = S_THEMES};
    struct { const char *name; View v; } shots[] = {
        {"1-main", base},
        {"2-main-restore", base},
        {"3-confirm-install", base},
        {"4-progress", base},
        {"5-restart", base},
        {"6-backups", base},
        {"7-confirm-delete", base},
        {"8-error", base},
        {"9-about", base},
        {"L1-main-light", base},
        {"L2-confirm-light", base},
        {"L3-progress-light", base},
        {"P1-parts", base},
        {"P2-parts-pro", base},
        {"P3-parts-ns2-bad", base},
        {"P4-parts-install", base},
        {"P5-parts-confirm", base},
        {"P6-parts-light", base},
        {"B1-backup-same", base},
        {"B2-backup-unrecorded", base},
        {"B3-restore-other-version", base},
        {"P7-ns2-details", base},
        {"M2-language", base},
        {"S1-splash", base},
        {"S2-disclaimer", base},
        {"S3-disclaimer-light", base},
        {"T1-themes", base},
        {"T2-themes-standard-light", base},
        {"T3-themes-empty", base},
        {"T4-theme-delete", base},
        {"T5-themes-last", base},
        {"R1-receive", base},
        {"R2-receive-got-light", base},
        {"R3-receive-refused", base},
        {"R4-receive-failed", base},
        {"D1-contents", base}, {"D2-contents-home-light", base}, {"D3-contents-home-dark", base}, {"D4-contents-settings", base},
        {"D5-contents-dialog", base}, {"D6-contents-standard", base}, {"D7-contents-side-bar", base}, {"D8-side-bar-home-light", base},
        {"D9-contents-confirm", base}, {"T6-theme-broken", base}, {"T7-theme-too-new", base}, {"T8-themes-side-bar", base},
        {"T9-themes-round", base}, {"M3-nothing-to-remove", base},
        {"P8-startup-off", base}, {"P9-startup-on", base}, {"P10-parts-startup", base},
        {"D10-own-places-light", base}, {"D11-own-places-dark", base},
    };
    for (int i = 12; i < 18; i++) {
        shots[i].v.screen = S_PARTS; shots[i].v.parts = PARTS_LAYOUT & ~PART_BIT(PART_ALBUM) & ~PART_BIT(PART_KEYBOARD);
        shots[i].v.psel = 1; shots[i].v.frame = 120;
    }
    char build[640], what[256], quoted[200], done[320];
    snprintf(quoted, sizeof quoted, tr(T_CF_QUOTED), lib.n ? lib.e[0].t.name : "Plum");
    snprintf(what, sizeof what, tr(T_CF_SOME), quoted, 9);
    shots[13].v.pro = shots[13].v.pro_ok = true; shots[13].v.ns2 = &ok; shots[13].v.psel = 12;
    shots[13].v.parts |= PART_BIT(PART_ICONS) | PART_BIT(PART_SND_HOME) | PART_BIT(PART_SND_OVERLAY);
    shots[14].v.pro = true; shots[14].v.ns2 = &bad; shots[14].v.psel = 12;
    shots[15].v.psel = 12;
    shots[16].v.screen = S_CONFIRM_INSTALL; shots[16].v.dsel = 1; shots[16].v.psel = 12; shots[16].v.from = S_PARTS;
    snprintf(build, sizeof build, tr(T_CF_BUILD), what, tr(T_CF_WITH_LOOK_SOUNDS));
    char now[256];
    snprintf(now, sizeof now, tr(T_CF_BASIC), quoted);
    snprintf(m_cf2, sizeof m_cf2, "%s\n\n%s\n\n%s", build, now, tr(T_CF_RESTARTS));
    shots[16].v.message = m_cf2;
    shots[17].v.light = true; shots[17].v.pro = shots[17].v.pro_ok = true; shots[17].v.ns2 = &ok; shots[17].v.psel = 14;
    shots[1].v.sel = MAIN_RESTORE; shots[1].v.frame = 200;
    shots[2].v.screen = S_CONFIRM_INSTALL; shots[2].v.dsel = 1;
    snprintf(build, sizeof build, tr(T_CF_BUILD), quoted, "");
    snprintf(m_cf, sizeof m_cf, "%s\n\n%s\n\n%s", build, tr(T_CF_OTHER), tr(T_CF_RESTARTS));
    shots[2].v.message = m_cf;
    shots[3].v.screen = S_PROGRESS; shots[3].v.ptitle = tr(T_PR_INSTALLING); shots[3].v.pwhat = tr(T_PN_SETTINGS);
    shots[3].v.pdone = 31; shots[3].v.ptotal = 53;
    shots[4].v.screen = S_RESTART;
    char bk[160];
    snprintf(bk, sizeof bk, tr(T_DONE_BACKUP), "20261205-131645");
    snprintf(done, sizeof done, tr(T_DONE_INSTALL), quoted);
    snprintf(m_done, sizeof m_done, "%s\n%s%s", done, tr(T_DONE_RESTART), bk);
    shots[4].v.message = m_done;
    shots[5].v.screen = S_BACKUPS; shots[5].v.backup_sel = 1; shots[5].v.frame = 300;
    shots[6].v.screen = S_CONFIRM_DELETE; shots[6].v.backup_sel = 1;
    snprintf(m_del, sizeof m_del, tr(T_CF_DELETE), "2026-12-05  02:02:07");
    shots[6].v.message = m_del;
    shots[7].v.screen = S_ERROR; shots[7].v.message = tr(T_ERR_KEYS);
    shots[8].v.screen = S_ABOUT; shots[8].v.message = tr(T_ABOUT);
    shots[9].v.light = true;
    shots[10].v = shots[2].v; shots[10].v.light = true;
    shots[11].v = shots[3].v; shots[11].v.light = true;
    shots[18].v.screen = S_BACKUPS; shots[18].v.backup_sel = 0;
    shots[19].v.screen = S_BACKUPS; shots[19].v.backup_sel = 2;
    shots[20].v.screen = S_CONFIRM_RESTORE; shots[20].v.backup_sel = 1;
    char warn[320];
    snprintf(warn, sizeof warn, tr(T_CF_RESTORE_OTHER), "23.1.0", "23.5.0");
    snprintf(m_rst, sizeof m_rst, tr(T_CF_RESTORE), "2026-12-05  02:02:07", warn);
    shots[20].v.message = m_rst;
    shots[21].v = shots[14].v; screens_ns2_text(&shots[21].v, ns2t, sizeof ns2t);
    shots[21].v.screen = S_INFO; shots[21].v.from = S_PARTS; shots[21].v.message = ns2t;
    shots[22].v.screen = S_LANG; shots[22].v.lsel = 2; shots[22].v.lang_choice = 0;
    shots[23].v.screen = S_PROGRESS; shots[23].v.splash = true; shots[23].v.pwhat = tr(T_PR_KEYS);
    shots[24].v.screen = S_DISCLAIMER; shots[24].v.splash = true; shots[24].v.dsel = 1; shots[24].v.message = tr(T_DISCLAIMER);
    shots[25].v = shots[24].v; shots[25].v.light = true;
    for (int i = 26; i < 31; i++) shots[i].v.screen = S_THEMES;
    shots[26].v.tsel = lib.n > 1 ? 2 : lib.n;
    shots[27].v.light = true;
    shots[28].v.lib = &none; shots[28].v.installed = "";
    char rm[256];
    snprintf(rm, sizeof rm, tr(T_CF_THEME_DELETE), lib.n ? lib.e[0].t.name : "Plum");
    shots[29].v.screen = S_CONFIRM_THEME_DELETE; shots[29].v.tsel = lib.n ? 1 : 0; shots[29].v.dsel = 1; shots[29].v.message = rm;
    shots[30].v.tsel = lib.n;
    for (int i = 31; i < 35; i++) shots[i].v.screen = S_RECEIVE;
    shots[31].v.rx = RX_WAITING;
    shots[32].v.rx = RX_CONNECTED; shots[32].v.rx_got = 3; shots[32].v.rx_last = lib.n ? lib.e[0].t.name : "Plum"; shots[32].v.light = true;
    shots[33].v.rx = RX_CONNECTED; shots[33].v.rx_got = 1; shots[33].v.rx_last = "holiday.g2t"; shots[33].v.rx_why = "the theme file is damaged";
    shots[34].v.rx = RX_FAILED; shots[34].v.rx_address = "";
    shots[31].v.rx_address = "";
    // a theme with much of its own, one with a side bar, one with round games, a damaged file and one of another version
    int much = 0, side = 0, circles = 0, broken = 0, staged = 0;
    for (int i = 0; i < lib.n; i++) {
        const LibTheme *e = &lib.e[i];
        if (e->why) { broken = i + 1; continue; }
        if (e->built_in && (!much || e->shapes)) much = i + 1;
        if (e->t.ngames && !e->t.side_round) side = i + 1;
        if (e->t.ngames && e->t.side_round) circles = i + 1;
        if (e->t.has_stage) staged = i + 1;
    }
    for (int i = 0; i < 9; i++) { shots[35 + i].v.screen = S_DETAILS; shots[35 + i].v.tsel = i < 5 || i == 8 ? much : i == 5 ? 0 : side; }
    for (int i = 0; i < 5; i++) shots[35 + i].v.page = i;
    shots[42].v.page = PAGE_HOME_LIGHT; shots[42].v.light = true;
    shots[43].v.screen = S_CONFIRM_INSTALL; shots[43].v.from = S_DETAILS; shots[43].v.message = m_cf; shots[43].v.dsel = 1;
    for (int i = 44; i < 48; i++) shots[i].v.screen = S_THEMES;
    shots[44].v.tsel = shots[45].v.tsel = broken; shots[46].v.tsel = side; shots[47].v.tsel = circles;
    static LibTheme newer;
    static Library later;
    if (broken) { newer = lib.e[broken - 1]; newer.why = "the theme needs a newer version of this app"; later.e = &newer; later.n = 1; shots[45].v.lib = &later; shots[45].v.tsel = 1; }
    shots[48].v.screen = S_INFO; shots[48].v.from = S_MAIN; shots[48].v.sel = MAIN_REMOVE; shots[48].v.message = tr(T_NOT_INSTALLED);
    // a theme with start-up pictures: the switch in the install dialog, and its row among the parts
    for (int i = 49; i < 52; i++) { shots[i].v.tsel = much; shots[i].v.parts = PARTS_LAYOUT; shots[i].v.from = S_THEMES; shots[i].v.ask_startup = true; }
    static char m_off[1536], m_on[1536];
    snprintf(m_off, sizeof m_off, "%s%s\n\n%s\n\n%s", build, tr(T_CF_STARTUP_BACK), now, tr(T_CF_RESTARTS));
    snprintf(build, sizeof build, tr(T_CF_BUILD), what, tr(T_CF_WITH_LOOK_SOUNDS));             // the longest there is
    snprintf(m_on, sizeof m_on, "%s\n\n%s\n\n%s", build, tr(T_CF_OTHER), tr(T_CF_RESTARTS));
    shots[49].v.screen = shots[50].v.screen = S_CONFIRM_INSTALL; shots[49].v.message = m_off; shots[50].v.message = m_on;
    shots[50].v.parts |= PART_BIT(PART_STARTUP); shots[50].v.dsel = 1; shots[50].v.light = true;
    shots[51].v.screen = S_PARTS; shots[51].v.psel = 12;
    for (int i = 52; i < 54; i++) { shots[i].v.screen = S_DETAILS; shots[i].v.tsel = staged; shots[i].v.page = i == 52 ? PAGE_HOME_LIGHT : PAGE_HOME_LIGHT + 1; }
    char path[512];
    snprintf(path, sizeof path, "mkdir -p '%s%s'", argv[2], DIR[lang]);
    if (system(path)) return 1;
    for (size_t i = 0; i < sizeof shots / sizeof *shots; i++) {
        screens_draw(&shots[i].v);
        snprintf(path, sizeof path, "%s%s/%s.png", argv[2], DIR[lang], shots[i].name);
        png(path);
    }
    }
    puts("ok");
    return 0;
}
