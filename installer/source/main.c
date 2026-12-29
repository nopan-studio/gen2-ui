// Gen2 Installer: keeps Gen2 UI themes on the SD card (received over the network or USB from the app on a computer), builds
// the chosen one from this console's own system files and installs it; restores a backup, or removes it all.
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <time.h>
#include <sys/stat.h>
#include <unistd.h>
#include <switch.h>
#include "keys.h"
#include "nca.h"
#include "derive.h"
#include "ui.h"
#include "ui_nx.h"
#include <zlib.h>
#include "screens.h"
#include "i18n.h"
#include "audio.h"
#include "core/install.h"
#include "core/ns2.h"
#include "core/ns2art.h"
#include "core/ns2hud.h"
#include "core/library.h"
#include "net_lan.h"
#include "usb_mtp.h"

#define DATA "sdmc:/" DATA_DIR                // this app's folder (core/install.h)
#define NS2_DIR DATA "/ns2"

#define DATA_MIN 0x0100000000000800ULL
#define DATA_MAX 0x0100000000000FFFULL

static Keys g_keys;
static Pack g_pack;
static uint8_t *g_pack_data;
static NcmContentMetaDatabase g_db;
static NcmContentStorage g_cs;
static Romfs g_rom;
static u64 g_rom_tid;
static char g_fw[32], g_message[1536], g_backups[16][32], g_backup_fw[16][16];
static View g_v;
static Library g_lib;
static char g_installed[THEME_FILE_MAX];         // file of the installed theme
static char g_new[THEME_FILE_MAX];               // file of the theme received last, until the themes screen shows it
static Screen g_parts_from;                      // where the parts screen was opened
static UsbMtpInfo g_usb;
static LanInfo g_lan;
static Ns2Report g_ns2;
static ProInputs g_snd;                          // made when a Pro part is installed
static char (*g_stock)[160];                     // stock files of the whole_title() titles (core/install.h)
static uint32_t g_nstock;

static void sha1_fn(void *d, const void *s, size_t n) { sha1CalculateHash(d, s, n); }

// ---- reading stock files from the system NCAs ----
static bool open_title(u64 tid, const char **why) {
    if (tid == g_rom_tid) return true;
    if (g_rom_tid) romfs_close(&g_rom);
    g_rom_tid = 0;
    NcmContentMetaKey key;
    NcmContentId cid;
    if (R_FAILED(ncmContentMetaDatabaseGetLatestContentMetaKey(&g_db, &key, tid)) ||
        R_FAILED(ncmContentMetaDatabaseGetContentIdByType(&g_db, &cid, &key,
                 tid >= DATA_MIN && tid <= DATA_MAX ? NcmContentType_Data : NcmContentType_Program))) {
        *why = "system title not found"; return false;
    }
    if (R_FAILED(romfs_open(&g_rom, &g_cs, &cid, &g_keys, why))) return false;
    g_rom_tid = tid;
    return true;
}

// The Switch logo is a picture inside the vi sysmodule (core/splash.h).
static bool find_logo(void *ctx, uint8_t id[32], uint32_t *offset) {
    (void)ctx;
    NcmContentMetaKey key;
    NcmContentId cid;
    const u64 VI = 0x010000000000002DULL;
    const char *stage;
    u8 *nso; u64 n;
    if (R_FAILED(ncmContentMetaDatabaseGetLatestContentMetaKey(&g_db, &key, VI)) ||
        R_FAILED(ncmContentMetaDatabaseGetContentIdByType(&g_db, &cid, &key, NcmContentType_Program)) ||
        R_FAILED(exefs_read(&g_cs, &cid, &g_keys, "main", &nso, &n, &stage))) return false;
    bool ok = splash_find_logo(nso, n, id, offset);
    free(nso);
    return ok;
}

static bool g_stock_failed;                      // a file of the title being listed was left out

static void add_stock(void *ctx, const char *path) {
    char full[160];
    char (*s)[160] = NULL;
    if (snprintf(full, sizeof full, "%016llX/romfs%s", (unsigned long long)*(const u64 *)ctx, path) >= (int)sizeof full ||
        !(s = realloc(g_stock, (g_nstock + 1) * sizeof *s))) { g_stock_failed = true; return; }
    g_stock = s;
    if (!pack_add_managed(&g_pack, full)) { g_stock_failed = true; return; }
    memcpy(g_stock[g_nstock++], full, sizeof full);
}

// Every stock file of the titles install_parts writes whole (whole_title), into g_stock and the
// pack's managed paths. A title that cannot be listed completely gets none, so install_parts refuses it.
static void list_stock(void) {
    g_stock = calloc(1, sizeof *g_stock);       // not NULL: install_parts writes titles whole
    uint32_t n = g_pack.nmanaged;
    for (uint32_t i = 0; i < n; i++) {
        u64 tid = strtoull(g_pack.managed[i], NULL, 16);
        bool seen = false;
        for (uint32_t k = 0; k < i && !seen; k++) seen = strtoull(g_pack.managed[k], NULL, 16) == tid;
        const char *why;
        if (seen || !whole_title(g_pack.managed[i]) || !open_title(tid, &why)) continue;
        uint32_t first = g_nstock;
        g_stock_failed = false;
        romfs_list(&g_rom, add_stock, &tid);
        if (g_stock_failed) g_nstock = first;
    }
}

static bool read_stock(void *ctx, const PackTarget *t, uint8_t **data, size_t *n, const char **why) {
    (void)ctx;
    if (!open_title(t->tid, why)) return false;
    u64 sz;
    if (R_FAILED(romfs_read(&g_rom, strstr(t->path, "/romfs/") + 6, data, &sz))) { *why = "system file not found"; return false; }
    *n = sz;
    return true;
}

static void draw(void) {
    ui_nx_begin();
    screens_draw(&g_v);
    ui_nx_end();
}

static void progress(void *ctx, int done, int total, const char *what) {
    g_v.screen = S_PROGRESS;
    g_v.ptitle = ctx; g_v.pwhat = tr_msg(what);
    if (!strncmp(what, "0100", 4) && strstr(what, "/romfs/")) {      // a file: the screen it belongs to says more
        int part = part_of(what);
        g_v.pwhat = tr(part < 0 ? T_PN_OTHER : (TextId)(T_PN_BASE + part));
    }
    g_v.pdone = done; g_v.ptotal = total;
    g_v.frame++;
    draw();
}

// ---- language: the console's, unless one is chosen here (sdmc:/switch/gen2/settings.txt, only then) ----
#define SETTINGS DATA "/settings.txt"
#define SPLASH_MS 1500                   // shortest time the start-up splash is shown
#define DISCLAIMER_VERSION 1             // raise when the disclaimer changes: it is shown again
static int g_agreed;                     // disclaimer version the user agreed to (0 = none)
static const char *const LANG_CODE[LANG_COUNT] = {"en", "zh", "ja", "de", "fr"};
static void apply_lang(void) {
    Lang l = g_v.lang_choice ? (Lang)(g_v.lang_choice - 1) : (Lang)g_v.lang_system;
    i18n_set(l);
    ui_font_zh_first(l == LANG_ZH);
}

static void load_lang(void) {
    u64 code = 0; SetLanguage sl = SetLanguage_ENUS;
    if (R_SUCCEEDED(setInitialize())) {
        if (R_SUCCEEDED(setGetSystemLanguage(&code))) setMakeLanguage(code, &sl);
        setExit();
    }
    g_v.lang_system = i18n_from_system((int)sl);
    g_v.lang_choice = 0;
    FILE *f = fopen(SETTINGS, "r");
    if (f) {
        char line[64];
        while (fgets(line, sizeof line, f)) {
            for (int l = 0; l < LANG_COUNT; l++)
                if (!strncmp(line, "lang ", 5) && !strncmp(line + 5, LANG_CODE[l], 2)) g_v.lang_choice = l + 1;
            if (!strncmp(line, "agreed ", 7)) g_agreed = atoi(line + 7);
        }
        fclose(f);
    }
    apply_lang();
}

// Only what differs from the defaults is written; nothing to write, no file (and no empty folder).
static void save_settings(void) {
    if (!g_v.lang_choice && !g_agreed) { remove(SETTINGS); rmdir(DATA); return; }
    mkdir("sdmc:/switch", 0777);
    mkdir(DATA, 0777);
    FILE *f = fopen(SETTINGS ".new", "w");       // next to it first: a card pulled out leaves the old ones
    if (!f) return;
    if (g_v.lang_choice) fprintf(f, "lang %s\n", LANG_CODE[g_v.lang_choice - 1]);
    if (g_agreed) fprintf(f, "agreed %d\n", g_agreed);
    bool ok = !ferror(f);
    if (fclose(f) || !ok) { remove(SETTINGS ".new"); return; }
    remove(SETTINGS);
    rename(SETTINGS ".new", SETTINGS);
}

static void save_lang(int choice) {
    g_v.lang_choice = choice;
    apply_lang();
    save_settings();
}

// The saved themes, again from the SD card. The chosen row stays on the same theme.
static void load_themes(void) {
    char on[THEME_FILE_MAX] = "";
    if (g_v.tsel > 0 && g_v.tsel <= g_lib.n) snprintf(on, sizeof on, "%s", g_lib.e[g_v.tsel - 1].file);
    library_load(&g_lib, "sdmc:");
    int i = on[0] ? library_find(&g_lib, on) : -1;
    if (on[0]) g_v.tsel = i >= 0 ? i + 1 : g_v.tsel > g_lib.n ? g_lib.n : g_v.tsel;
}

static void refresh_state(void) {
    Env e = {"sdmc:"};
    installed_theme(&e, g_installed, sizeof g_installed);
    g_v.state = install_state(&e, &g_pack);
    g_v.nbackups = list_backups(&e, g_backups, 16);
    for (int i = 0; i < g_v.nbackups; i++) backup_system(&e, g_backups[i], g_backup_fw[i], sizeof g_backup_fw[i]);
    if (g_v.backup_sel >= g_v.nbackups) g_v.backup_sel = g_v.nbackups ? g_v.nbackups - 1 : 0;
}

static void stamp(char *out) {
    time_t t = time(NULL);
    struct tm *tm = localtime(&t);
    strftime(out, 32, "%Y%m%d-%H%M%S", tm);
}

static void show(Screen s, const char *fmt, ...) __attribute__((format(printf, 2, 3)));
static void show(Screen s, const char *fmt, ...) {
    va_list ap;
    va_start(ap, fmt);
    vsnprintf(g_message, sizeof g_message, fmt, ap);
    va_end(ap);
    g_v.screen = s;
    g_v.dsel = 0;                                // dialogs open on Cancel
}

// The two successor sound archives from sdmc:/switch/gen2/ns2, decompressed (once).
static bool load_successor_sounds(const char **why) {
    for (int k = 0; k < 2; k++) {
        const uint8_t **d = k ? &g_snd.ovl : &g_snd.sys;
        size_t *n = k ? &g_snd.ovl_n : &g_snd.sys_n;
        if (*d) continue;
        char path[256];
        snprintf(path, sizeof path, NS2_DIR "/%s", NS2_FILE_NAMES[k ? NS2_OVL_SND : NS2_SYS_SND]);
        FILE *f = fopen(path, "rb");
        if (!f) { *why = tr(T_ERR_SOUNDS); return false; }
        fseek(f, 0, SEEK_END); size_t rn = ftell(f); fseek(f, 0, SEEK_SET);
        uint8_t *raw = malloc(rn ? rn : 1);
        bool ok = raw && fread(raw, 1, rn, f) == rn;
        fclose(f);
        uint8_t *out = NULL;
        ok = ok && ns2_unzstd(raw, rn, &out, n);
        free(raw);
        if (!ok) { *why = tr(T_ERR_SOUNDS); return false; }
        *d = out;
    }
    return true;
}

// The pictures drawn from the successor's icons (once): from the HOME layout archive in sdmc:/switch/gen2/ns2.
static bool load_successor_icons(const char **why) {
    static Ns2Art *art;
    if (art) { g_snd.art = art; return true; }
    char path[256];
    snprintf(path, sizeof path, NS2_DIR "/%s", NS2_FILE_NAMES[NS2_LAYOUT]);
    FILE *f = fopen(path, "rb");
    if (!f) { *why = tr(T_ERR_LAYOUT); return false; }
    fseek(f, 0, SEEK_END); size_t rn = ftell(f); fseek(f, 0, SEEK_SET);
    uint8_t *raw = malloc(rn ? rn : 1), *lay = NULL;
    size_t ln = 0, bn = 0;
    bool ok = raw && fread(raw, 1, rn, f) == rn;
    fclose(f);
    ok = ok && ns2_unzstd(raw, rn, &lay, &ln);
    free(raw);
    const uint8_t *b = ok ? ns2_member(lay, ln, "__Combined.bntx", &bn) : NULL;
    Ns2Art *a = b ? malloc(sizeof *a) : NULL;
    const char *w = tr(T_ERR_LAYOUT);
    ok = a && ns2art_make(a, b, bn, &w);
    free(lay);
    if (!ok) { free(a); *why = w; return false; }
    art = a;
    g_snd.art = art;
    return true;
}

// The successor's HUD font, ready to draw digits (once).
static bool load_successor_font(const char **why) {
    static Ns2Hud *hud;
    if (hud) { g_snd.hud = hud; return true; }
    char path[256];
    snprintf(path, sizeof path, NS2_DIR "/%s", NS2_FILE_NAMES[NS2_FONT]);
    FILE *f = fopen(path, "rb");
    *why = tr(T_ERR_FONT);
    if (!f) return false;
    fseek(f, 0, SEEK_END); size_t rn = ftell(f); fseek(f, 0, SEEK_SET);
    uint8_t *raw = malloc(rn ? rn : 1), *arc = NULL, *ttf = NULL;
    size_t an = 0, tn = 0;
    bool ok = raw && fread(raw, 1, rn, f) == rn;
    fclose(f);
    ok = ok && ns2_unzstd(raw, rn, &arc, &an) && ns2_font_ttf(arc, an, &ttf, &tn);
    free(raw); free(arc);
    if (ok) hud = ns2hud_open(ttf, tn);
    free(ttf);
    if (!hud) return false;
    g_snd.hud = hud;
    return true;
}

// The parts installed last (all screens the first time): what a theme goes on, until changed on the parts screen.
static void last_parts(void) {
    Env e = {"sdmc:"};
    uint32_t last = g_v.state == STATE_BASIC ? installed_parts(&e) : 0;
    g_v.parts = last ? last : PARTS_LAYOUT | (g_v.pro_ok ? PARTS_PRO : 0);
    if (!g_v.pro_ok) g_v.parts &= ~PARTS_PRO;
    g_v.parts &= ~PART_BIT(PART_BASE);           // goes with the screens, not a choice
}

// The start-up pictures are off for every theme, until switched on for that one; again on when it is installed again.
static int g_startup_for = -1;                   // the row of the themes screen it was decided for
static void startup_choice(void) {
    if (g_startup_for == g_v.tsel) return;
    g_startup_for = g_v.tsel;
    Env e = {"sdmc:"};
    g_v.parts &= ~PART_BIT(PART_STARTUP);
    if (screens_has_startup(&g_v) && g_v.state == STATE_BASIC && !strcasecmp(g_installed, g_lib.e[g_v.tsel - 1].file))
        g_v.parts |= installed_parts(&e) & PART_BIT(PART_STARTUP);
}

// On the theme that just came, else where the list was left; the first time on the installed one.
static void open_themes(void) {
    static bool again;
    refresh_state();
    last_parts();
    int i = g_new[0] ? library_find(&g_lib, g_new) : -1;
    if (i >= 0) g_v.tsel = i + 1;
    else if (!again) g_v.tsel = g_v.state == STATE_BASIC && g_installed[0] ? library_find(&g_lib, g_installed) + 1 : 0;
    again = true;
    g_new[0] = 0;
    g_startup_for = -1;
    startup_choice();
    g_v.screen = S_THEMES;
}

static bool usable(void) { return !g_v.tsel || !g_lib.e[g_v.tsel - 1].why; }

static const Theme *chosen(void) { return g_v.tsel ? &g_lib.e[g_v.tsel - 1].t : NULL; }

// "hekate, Atmosphère" for a mask of start-up pictures.
static void splash_names(uint32_t mask, char *out, size_t n) {
    static const TextId NAME[SPLASH_COUNT] = {T_SP_HEKATE, T_SP_ATMOSPHERE, T_SP_LOGO};
    size_t o = 0;
    out[0] = 0;
    for (int i = 0; i < SPLASH_COUNT; i++)
        if (mask & 1u << i && o < n) o += snprintf(out + o, n - o, "%s%s", o ? ", " : "", tr(NAME[i]));
}

static int count_bits(uint32_t m) { int n = 0; for (; m; m &= m - 1) n++; return n; }

static void confirm_install(void) {
    if (g_v.screen != S_CONFIRM_INSTALL) g_v.from = g_v.screen;      // else its switch was used
    startup_choice();
    if (!(g_v.parts & (PARTS_LAYOUT | PARTS_SOUND))) {
        show(S_INFO, "%s", tr(g_v.parts & (PART_BIT(PART_ICONS) | PART_BIT(PART_HUD)) ? T_CHOOSE_SCREEN_PRO : T_CHOOSE_SCREEN));
        return;
    }
    int k = count_bits(g_v.parts & PARTS_LAYOUT);
    bool ico = k && (g_v.parts & (PART_BIT(PART_ICONS) | PART_BIT(PART_HUD))), snd = g_v.parts & PARTS_SOUND;
    char name[200], what[256], build[640];
    if (chosen()) snprintf(name, sizeof name, tr(T_CF_QUOTED), chosen()->name);
    else snprintf(name, sizeof name, "%s", tr(T_CF_ALL));
    if (k == 12) snprintf(what, sizeof what, "%s", name);
    else if (k) snprintf(what, sizeof what, tr(T_CF_SOME), name, k);
    else snprintf(what, sizeof what, "%s", tr(T_CF_SOUNDS));
    snprintf(build, sizeof build, tr(T_CF_BUILD), what,
             ico && snd && k ? tr(T_CF_WITH_LOOK_SOUNDS) : ico ? tr(T_CF_WITH_LOOK) : k && snd ? tr(T_CF_AND_SOUNDS) : "");
    char now[720];                               // what happens to what is there
    if (g_v.state == STATE_BASIC && !strcasecmp(g_installed, g_v.tsel ? g_lib.e[g_v.tsel - 1].file : "")) snprintf(now, sizeof now, "%s", tr(T_CF_AGAIN));
    else if (g_v.state == STATE_BASIC) {
        snprintf(name, sizeof name, tr(T_CF_QUOTED), screens_installed_name(&g_v));
        snprintf(now, sizeof now, tr(T_CF_BASIC), name);
    } else snprintf(now, sizeof now, "%s", tr(g_v.state == STATE_NONE ? T_CF_NONE : T_CF_OTHER));
    char start[256] = "";                        // the pictures shown while the console starts
    Env e = {"sdmc:"};
    g_v.ask_startup = k && screens_has_startup(&g_v);
    if (!(g_v.ask_startup && g_v.parts & PART_BIT(PART_STARTUP)) && g_v.state == STATE_BASIC && installed_parts(&e) & PART_BIT(PART_STARTUP))
        snprintf(start, sizeof start, "%s", tr(T_CF_STARTUP_BACK));
    show(S_CONFIRM_INSTALL, "%s%s\n\n%s\n\n%s", build, start, now, tr(T_CF_RESTARTS));
}

// After the stock check stopped an install: how many system files differ from the data pack, and
// the first few by name ("1000 Entrance.szs"), so a new system version can be reported.
static int stock_mismatches(char *list, size_t cap) {
    size_t o = 0;
    int cnt = 0;
    list[0] = 0;
    for (uint32_t i = 0; i < g_pack.count; i++) {
        const PackTarget *t = &g_pack.t[i];
        uint8_t *d = NULL, h[20];
        size_t n = 0;
        const char *why = "";
        progress((void *)tr(T_PR_INSTALLING), (int)i, (int)g_pack.count, tr(T_PR_PREPARING));
        bool same = read_stock(NULL, t, &d, &n, &why);
        if (same) { sha1_fn(h, d, n); same = !memcmp(h, t->stock_sha1, 20); }
        free(d);
        if (same) continue;
        if (cnt++ < 4) {
            const char *base = strrchr(t->path, '/');
            o += snprintf(list + o, o < cap ? cap - o : 0, "%s%.4s %s", cnt > 1 ? "\n" : "",
                          t->path + 12, base ? base + 1 : t->path);
        }
    }
    if (cnt > 4 && o < cap) snprintf(list + o, cap - o, "\n\xe2\x80\xa6");
    return cnt;
}

static void run(Screen what) {
    const char *titles[] = {tr(T_PR_INSTALLING), tr(T_PR_REMOVING), tr(T_PR_RESTORING)};
    int k = what == S_CONFIRM_INSTALL ? 0 : what == S_CONFIRM_REMOVE ? 1 : 2;
    char st[32];
    stamp(st);
    Env e = {"sdmc:", sha1_fn, read_stock, NULL, progress, (void *)titles[k], st, false, g_fw, g_stock, g_nstock};
    uint32_t failed = 0;                         // start-up pictures left as they were
    e.logo = find_logo; e.splash_failed = &failed;
    const char *why = "";
    char name[32];
    snprintf(name, sizeof name, "%s", g_backups[g_v.backup_sel]);
    if (k == 0 && (g_v.parts & PARTS_SOUND) && !load_successor_sounds(&why)) { show(S_ERROR, "%s", tr_msg(why)); return; }
    if (k == 0 && (g_v.parts & PART_BIT(PART_ICONS)) && (g_v.parts & PARTS_LAYOUT)) {
        progress((void *)titles[0], 0, 1, tr(T_PR_ICONS));
        if (!load_successor_icons(&why)) { show(S_ERROR, "%s", tr_msg(why)); return; }
    }
    if (k == 0 && (g_v.parts & PART_BIT(PART_HUD)) && (g_v.parts & PARTS_LAYOUT) && !load_successor_font(&why)) {
        show(S_ERROR, "%s", tr_msg(why)); return;
    }
    Theme theme;                                 // points into data
    uint8_t *data = NULL;
    char theme_name[200];
    snprintf(theme_name, sizeof theme_name, "%s", tr(T_CF_ALL));
    if (k == 0 && g_v.tsel) {
        const LibTheme *t = &g_lib.e[g_v.tsel - 1];
        if (!library_read("sdmc:", t->file, &theme, &data, &why)) { show(S_ERROR, "%s", tr_msg(why)); return; }
        e.theme = &theme; e.theme_file = t->file;
        snprintf(theme_name, sizeof theme_name, tr(T_CF_QUOTED), t->t.name);
    }
    bool ok = k == 0 ? install_parts(&e, &g_pack, g_v.parts, &g_snd, &why) : k == 1 ? uninstall_all(&e, &g_pack, &why)
                     : restore_backup(&e, &g_pack, name, &why);
    free(data);
    char bk[160] = "", done[320], path[96];
    struct stat sb;
    snprintf(path, sizeof path, DATA "/backups/%s", st);
    if (k != 2 && !stat(path, &sb)) snprintf(bk, sizeof bk, tr(T_DONE_BACKUP), st);      // a switch makes none
    if (k == 0) snprintf(done, sizeof done, tr(T_DONE_INSTALL), theme_name);
    else snprintf(done, sizeof done, "%s", tr(k == 1 ? T_DONE_REMOVE : T_DONE_RESTORE));
    char left[320] = "", names[128];
    splash_names(failed, names, sizeof names);
    if (failed) snprintf(left, sizeof left, tr(T_DONE_STARTUP), names);
    if (ok) show(S_RESTART, "%s\n%s%s%s", done, tr(T_DONE_RESTART), left, bk);
    else if (k == 0 && !strcmp(why, "stock file differs (firmware?)")) {
        char list[200];
        int cnt = stock_mismatches(list, sizeof list);
        show(S_ERROR, tr(T_ERR_STOCK), g_fw, cnt, list);
    }
    else if (k == 0 && tr_msg(why) == why) show(S_ERROR, tr(T_ERR_BUILD), why);    // a detail of the build, before any change
    else show(S_ERROR, "%s", tr_msg(why));
}

static void open_receive(void) {
    memset(&g_usb, 0, sizeof g_usb);
    memset(&g_lan, 0, sizeof g_lan);
    g_lan.failed = R_FAILED(lan_start("sdmc:", APP_VERSION));
    g_v.rx_address = g_lan.address; g_v.rx_net_failed = g_lan.failed;
    g_v.rx = R_SUCCEEDED(usb_mtp_start("sdmc:", APP_VERSION)) ? RX_WAITING : RX_FAILED;
    appletSetAutoSleepDisabled(true);
    g_v.rx_got = 0; g_v.rx_last = g_v.rx_why = "";
    g_v.screen = S_RECEIVE;
}

// Every frame on the receive screen: what the USB and network threads did.
static void poll_receive(void) {
    UsbMtpInfo usb = g_usb;
    LanInfo lan = g_lan;
    if (g_v.rx != RX_FAILED) {
        usb_mtp_info(&usb);
        g_v.rx = usb.state == USB_CONNECTED ? RX_CONNECTED : RX_WAITING;
    }
    lan_info(&lan);
    bool by_usb = usb.received != g_usb.received || usb.refused != g_usb.refused;
    bool by_lan = lan.received != g_lan.received || lan.refused != g_lan.refused;
    bool more = usb.received != g_usb.received || lan.received != g_lan.received, fewer = usb.removed != g_usb.removed;
    if (usb.received != g_usb.received) snprintf(g_new, sizeof g_new, "%s", usb.file);
    if (lan.received != g_lan.received) snprintf(g_new, sizeof g_new, "%s", lan.file);
    g_usb = usb; g_lan = lan;
    if (more || fewer) load_themes();
    if (more) audio_play(SND_FOCUS);
    g_v.rx_net_failed = lan.failed;
    g_v.rx_got = usb.received + lan.received;
    if (by_usb) { g_v.rx_last = g_usb.last; g_v.rx_why = g_usb.why; }
    if (by_lan) { g_v.rx_last = g_lan.last; g_v.rx_why = g_lan.why; }
}

static void close_receive(void) {
    usb_mtp_stop();
    lan_stop();
    poll_receive();                              // what came until the very end
    appletSetAutoSleepDisabled(false);
}

static void delete_theme(void) {
    bool ok = g_v.tsel && library_delete("sdmc:", g_lib.e[g_v.tsel - 1].file);
    load_themes();
    g_startup_for = -1;                          // the row is another theme's now
    startup_choice();
    g_v.screen = S_THEMES;
    if (!ok) show(S_ERROR, "%s", tr(T_THEME_DELETE_FAILED));
}

static void delete_selected(void) {
    Env e = {"sdmc:"};
    const char *why = NULL;
    if (!delete_backup(&e, g_backups[g_v.backup_sel], &why)) { show(S_ERROR, tr(T_DELETE_FAILED), tr_msg(why)); return; }
    refresh_state();
    g_v.screen = S_BACKUPS;
}

static void pretty(const char *s, char *out, size_t n) {
    snprintf(out, n, "%.4s-%.2s-%.2s  %.2s:%.2s:%.2s", s, s + 4, s + 6, s + 9, s + 11, s + 13);
}

static bool prepare(char *err, size_t n) {
    u32 v = hosversionGet();
    snprintf(g_fw, sizeof g_fw, "%u.%u.%u", HOSVER_MAJOR(v), HOSVER_MINOR(v), HOSVER_MICRO(v));
    g_v.fw = g_fw;
    // The data pack made for this system version (romfs:/basic-<version>.pack.z), else the default
    // one (romfs:/basic.pack.z, made for 23.5.0; 23.6.0's system files are identical to 23.5.0's).
    // Each pack checks every system file it reads.
    // Packs are stored compressed (tools/zpack.py: '2OZ1', u32 pack size, zlib stream).
    char pack[64];
    snprintf(pack, sizeof pack, "romfs:/basic-%s.pack.z", g_fw);
    FILE *f = fopen(pack, "rb");
    g_v.fw_ok = f || (HOSVER_MAJOR(v) == 23 && (HOSVER_MINOR(v) == 5 || HOSVER_MINOR(v) == 6));
    if (!f) f = fopen("romfs:/basic.pack.z", "rb");
    if (!f) { snprintf(err, n, "%s", tr(T_ERR_NO_PACK)); return false; }
    fseek(f, 0, SEEK_END); size_t zn = ftell(f); fseek(f, 0, SEEK_SET);
    uint8_t *z = malloc(zn ? zn : 1);
    bool rd = z && fread(z, 1, zn, f) == zn && zn > 8 && !memcmp(z, "2OZ1", 4);
    fclose(f);
    uLongf pn = rd ? (uLongf)(z[4] | z[5] << 8 | z[6] << 16 | (uint32_t)z[7] << 24) : 0;
    g_pack_data = rd ? malloc(pn ? pn : 1) : NULL;
    rd = g_pack_data && uncompress(g_pack_data, &pn, z + 8, zn - 8) == Z_OK;
    free(z);
    if (!rd || !pack_parse(&g_pack, g_pack_data, pn)) { snprintf(err, n, "%s", tr(T_ERR_BAD_PACK)); return false; }
    if (R_FAILED(ncmInitialize()) || R_FAILED(ncmOpenContentMetaDatabase(&g_db, NcmStorageId_BuiltInSystem)) ||
        R_FAILED(ncmOpenContentStorage(&g_cs, NcmStorageId_BuiltInSystem))) { snprintf(err, n, "%s", tr(T_ERR_STORAGE)); return false; }
    progress((void *)tr(T_PR_PREPARING), 0, 0, tr(T_PR_KEYS));
    char dlog[1024] = "";
    if (!keys_derive(&g_keys, dlog, sizeof dlog)) {
        // fall back to a Lockpick_RCM key file
        if (!keys_from_file(&g_keys, "sdmc:/switch/prod.keys")) {
            snprintf(err, n, "%s", tr(T_ERR_KEYS));
            return false;
        }
    }
    list_stock();
    refresh_state();
    load_themes();
    // 2on1 UI Pro is offered only when the user has put the files there (nothing hints at it otherwise)
    g_v.pro = ns2_folder_exists(NS2_DIR) && g_pack.npro > 0;    // and only if this pack can make it
    if (g_v.pro) {
        progress((void *)tr(T_PR_PREPARING), 0, 0, tr(T_PR_NS2));
        g_v.pro_ok = ns2_check(NS2_DIR, &g_ns2);
        g_v.ns2 = &g_ns2;
    }
    return true;
}

// HOME's sounds: the installed archive when there is one (what HOME plays), else the system's own.
static void load_sounds(void) {
    uint8_t *d = NULL; size_t n = 0;
    FILE *f = fopen("sdmc:/atmosphere/contents/0100000000001000/romfs/sound/qlaunch.bfsar", "rb");
    if (f) {
        fseek(f, 0, SEEK_END); n = ftell(f); fseek(f, 0, SEEK_SET);
        d = malloc(n);
        if (!d || fread(d, 1, n, f) != n) { free(d); d = NULL; }
        fclose(f);
    }
    if (!d) {
        PackTarget t = {0};
        t.tid = 0x0100000000001000ULL;
        snprintf(t.path, sizeof t.path, "0100000000001000/romfs/sound/qlaunch.bfsar");
        const char *why;
        if (!read_stock(NULL, &t, &d, &n, &why)) return;
    }
    audio_init(d, n);
    free(d);
}

// After the splash (and the disclaimer the first time): the main menu, with HOME's start-up sound.
static void start_main(void) {
    g_v.splash = false;
    g_v.screen = S_MAIN;
    load_sounds();
    audio_play(SND_STARTUP);
}

// What A (or a tap) does on the current screen.
static bool activate(void) {                     // false = leave the app
    char d[40];
    switch (g_v.screen) {
    case S_MAIN:
        switch (g_v.sel) {
        case MAIN_THEMES: open_themes(); break;
        case MAIN_RECEIVE: open_receive(); break;
        case MAIN_RESTORE: refresh_state(); g_v.backup_sel = 0; g_v.screen = S_BACKUPS; break;
        case MAIN_REMOVE:
            refresh_state();
            g_v.from = S_MAIN;
            if (g_v.state == STATE_NONE) show(S_INFO, "%s", tr(T_NOT_INSTALLED));
            else show(S_CONFIRM_REMOVE, "%s", tr(T_CF_REMOVE));
            break;
        default: return false;
        }
        break;
    case S_THEMES: case S_DETAILS:
        if (usable()) confirm_install();
        break;
    case S_RECEIVE:
        close_receive();
        open_themes();
        break;
    case S_PARTS: {
        int item = screens_parts_item(&g_v, g_v.psel);
        if (item == ITEM_INSTALL) confirm_install();
        else if (item < PART_COUNT) g_v.parts ^= PART_BIT(item);
        else if (item == ITEM_NS2) { char t[1024]; screens_ns2_text(&g_v, t, sizeof t); g_v.from = S_PARTS; show(S_INFO, "%s", t); }
        break;
    }
    case S_BACKUPS:
        if (g_v.nbackups) {
            pretty(g_backups[g_v.backup_sel], d, sizeof d);
            const char *bfw = g_backup_fw[g_v.backup_sel];
            char warn[320] = "";
            if (!bfw[0]) snprintf(warn, sizeof warn, tr(T_CF_RESTORE_UNKNOWN), g_fw);
            else if (strcmp(bfw, g_fw)) snprintf(warn, sizeof warn, tr(T_CF_RESTORE_OTHER), bfw, g_fw);
            show(S_CONFIRM_RESTORE, tr(T_CF_RESTORE), d, warn);
        }
        break;
    case S_CONFIRM_INSTALL: case S_CONFIRM_REMOVE: case S_CONFIRM_RESTORE:
        if (g_v.dsel == 1) run(g_v.screen);
        else g_v.screen = screens_under(&g_v, g_v.screen);
        break;
    case S_CONFIRM_DELETE:
        if (g_v.dsel == 1) delete_selected();
        else g_v.screen = S_BACKUPS;
        break;
    case S_CONFIRM_THEME_DELETE:
        if (g_v.dsel == 1) delete_theme();
        else g_v.screen = S_THEMES;
        break;
    case S_RESTART:
        if (R_SUCCEEDED(spsmInitialize())) spsmShutdown(true);
        break;
    case S_INFO:
        g_v.screen = g_v.from;
        break;
    case S_ABOUT:
        g_v.screen = S_MAIN;
        break;
    case S_LANG:
        save_lang(g_v.lsel);
        g_v.screen = S_MAIN;
        break;
    case S_DISCLAIMER:
        if (g_v.dsel == 0) return false;             // Quit
        g_agreed = DISCLAIMER_VERSION;
        save_settings();
        start_main();
        break;
    case S_ERROR:
        if (g_v.fatal) return false;
        refresh_state();
        g_v.screen = S_MAIN;
        break;
    default: break;
    }
    return true;
}

static void back(void) {
    switch (g_v.screen) {
    case S_BACKUPS: case S_THEMES: g_v.screen = S_MAIN; break;
    case S_PARTS: g_v.screen = g_parts_from; break;
    case S_DETAILS: g_v.screen = S_THEMES; break;
    case S_RECEIVE: close_receive(); g_v.screen = S_MAIN; break;
    case S_CONFIRM_INSTALL: case S_CONFIRM_REMOVE: case S_CONFIRM_RESTORE: case S_CONFIRM_DELETE: case S_CONFIRM_THEME_DELETE:
        g_v.screen = screens_under(&g_v, g_v.screen); break;
    case S_ERROR: if (!g_v.fatal) { refresh_state(); g_v.screen = S_MAIN; } break;
    case S_INFO: g_v.screen = g_v.from; break;
    case S_ABOUT: case S_LANG: g_v.screen = S_MAIN; break;
    default: break;
    }
}

// Up/down in lists: one step on the press; held, it repeats after a short pause. On the D-pad the
// repeat is steady; on a stick it speeds up with the tilt, so a full tilt runs down a list quickly.
static int list_step(PadState *pad, u64 down) {
    static int held, dir;
    if (down & HidNpadButton_AnyDown) { held = 0; dir = 1; return 1; }
    if (down & HidNpadButton_AnyUp) { held = 0; dir = -1; return -1; }
    u64 b = padGetButtons(pad);
    int d = (b & HidNpadButton_AnyDown) ? 1 : (b & HidNpadButton_AnyUp) ? -1 : 0;
    if (!d || d != dir) { held = 0; dir = d; return 0; }
    held++;
    if (held < 18) return 0;                                 // ~0.3 s before repeating
    int every = 6;                                           // D-pad: 10 rows a second
    if (!(b & (HidNpadButton_Up | HidNpadButton_Down))) {    // stick: 6 (half tilt) .. 2 frames (full)
        HidAnalogStickState l = padGetStickPos(pad, 0), r = padGetStickPos(pad, 1);
        int y = abs(l.y) > abs(r.y) ? abs(l.y) : abs(r.y);
        float t = (y - 16384) / 16383.0f;
        t = t < 0 ? 0 : t > 1 ? 1 : t;
        every = 6 - (int)(t * 4 + 0.5f);
    }
    return (held - 18) % every == 0 ? d : 0;
}

// The button a touched hint stands for; a page of S_DETAILS is opened here.
static u64 touched_button(char b) {
    switch (b) {
    case 'A': return HidNpadButton_A; case 'B': return HidNpadButton_B; case 'X': return HidNpadButton_X; case 'Y': return HidNpadButton_Y;
    case 'L': return HidNpadButton_L; case 'R': return HidNpadButton_R; case '+': return HidNpadButton_Plus; case '-': return HidNpadButton_Minus;
    }
    if (b >= '1' && b < '1' + DETAIL_PAGES && g_v.page != b - '1') { g_v.page = b - '1'; audio_play(SND_FOCUS); }
    return 0;
}

int main(int argc, char *argv[]) {
    romfsInit();
    padConfigureInput(1, HidNpadStyleSet_NpadStandard);
    PadState pad;
    padInitializeDefault(&pad);
    hidInitializeTouchScreen();
    if (!ui_nx_init()) { romfsExit(); return 1; }
    ColorSetId theme = ColorSetId_Dark;
    if (R_SUCCEEDED(setsysInitialize())) { setsysGetColorSetId(&theme); setsysExit(); }
    g_v.light = theme == ColorSetId_Light;
    g_v.backups = (const char (*)[32])g_backups;
    g_v.backup_fw = (const char (*)[16])g_backup_fw;
    g_v.message = g_message;
    g_v.lib = &g_lib;
    g_v.installed = g_installed;
    load_lang();
    g_v.splash = true;
    u64 t0 = armGetSystemTick();
    progress(NULL, 0, 0, tr(T_PR_PREPARING));
    char err[512];
    bool ok = prepare(err, sizeof err);
    // The splash stays at least SPLASH_MS even when preparing is quick, with the step line cleared.
    while (armTicksToNs(armGetSystemTick() - t0) < SPLASH_MS * 1000000ull && appletMainLoop())
        progress(NULL, 0, 0, "");
    if (!ok) { show(S_ERROR, "%s", err); g_v.fatal = true; }
    else if (g_agreed < DISCLAIMER_VERSION) { show(S_DISCLAIMER, "%s", tr(T_DISCLAIMER)); g_v.dsel = 1; }
    else start_main();
    bool touching = false, dragging = false;
    int tx = 0, ty = 0, ty0 = 0, dragged = 0;    // dragged: rows, since the finger came down
    while (appletMainLoop()) {
        padUpdate(&pad);
        u64 k = padGetButtonsDown(&pad);
        int none = 0, *sel = &none, n = 0;           // the list on this screen, if it has one
        switch (g_v.screen) {
        case S_MAIN: sel = &g_v.sel; n = MAIN_COUNT; break;
        case S_THEMES: sel = &g_v.tsel; n = g_lib.n + 1; break;
        case S_PARTS: sel = &g_v.psel; n = screens_parts_count(&g_v); break;
        case S_LANG: sel = &g_v.lsel; n = LANG_ROWS; break;
        case S_BACKUPS: sel = &g_v.backup_sel; n = g_v.nbackups; break;
        default: break;
        }
        bool list = n > 0;
        HidTouchScreenState ts = {0};
        if (hidGetTouchScreenStates(&ts, 1)) {
            if (ts.count) {
                tx = ts.touches[0].x; ty = ts.touches[0].y;
                if (!touching) { touching = true; dragging = false; ty0 = ty; dragged = 0; }
                if (abs(ty - ty0) > 24) dragging = true;
                int rows = (ty0 - ty) / 72;          // a list follows the finger, row by row
                for (; list && n > LIST_ROWS && dragged != rows; dragged += rows > dragged ? 1 : -1) {
                    int to = *sel + (rows > dragged ? 1 : -1);
                    if (to >= 0 && to < n) { *sel = to; audio_play(SND_NAVI); }
                }
            } else if (touching) {                   // tap on release: select, then act
                touching = false;
                int i = dragging ? -1 : screens_hit(&g_v, tx, ty);
                char b = dragging || i >= 0 ? 0 : screens_hit_button(tx, ty);
                if (b) k |= touched_button(b);
                if (i >= 0) {
                    // a theme or a backup is shown first; the second tap opens it
                    bool look = (g_v.screen == S_THEMES || g_v.screen == S_BACKUPS) && *sel != i;
                    if (list) *sel = i; else g_v.dsel = i;
                    if (look) audio_play(SND_NAVI); else k |= HidNpadButton_A;
                }
            }
        }
        const u64 BEFORE = HidNpadButton_L | HidNpadButton_ZL, AFTER = HidNpadButton_R | HidNpadButton_ZR;
        bool dialog = (g_v.screen >= S_CONFIRM_INSTALL && g_v.screen <= S_CONFIRM_THEME_DELETE) || g_v.screen == S_DISCLAIMER;
        if (list) {
            int step = list_step(&pad, k);
            if (step) {
                int to = *sel + step;
                bool press = k & (HidNpadButton_AnyDown | HidNpadButton_AnyUp);     // held: it stops at the end
                if (press && n > LIST_ROWS) to = (to + n) % n;                       // a long list goes round
                if (to >= 0 && to < n) { *sel = to; audio_play(SND_NAVI); }
                else if (press) audio_play(SND_LIMIT);
            }
            if (n > LIST_ROWS && (k & (BEFORE | AFTER))) {                           // a screenful
                int to = *sel + (k & AFTER ? LIST_ROWS : -LIST_ROWS);
                to = to < 0 ? 0 : to >= n ? n - 1 : to;
                audio_play(to == *sel ? SND_LIMIT : SND_NAVI);
                *sel = to;
            }
        }
        if (g_v.screen == S_DETAILS) {
            int step = k & (AFTER | HidNpadButton_AnyRight) ? 1 : k & (BEFORE | HidNpadButton_AnyLeft) ? DETAIL_PAGES - 1 : 0;
            if (step) { g_v.page = (g_v.page + step) % DETAIL_PAGES; audio_play(SND_FOCUS); }
        }
        if (dialog && (k & HidNpadButton_AnyLeft)) { if (g_v.dsel != 0) audio_play(SND_FOCUS); else audio_play(SND_LIMIT); g_v.dsel = 0; }
        if (dialog && (k & HidNpadButton_AnyRight)) { if (g_v.dsel != 1) audio_play(SND_FOCUS); else audio_play(SND_LIMIT); g_v.dsel = 1; }
        if ((k & HidNpadButton_Plus) && g_v.screen != S_RESTART) break;
        if ((k & HidNpadButton_X) && g_v.screen == S_THEMES && g_v.tsel && !g_lib.e[g_v.tsel - 1].built_in) {
            show(S_CONFIRM_THEME_DELETE, tr(T_CF_THEME_DELETE), screens_theme_name(&g_v));
            audio_play(SND_DIALOG);
            k &= ~(u64)HidNpadButton_A;
        }
        if ((k & HidNpadButton_Y) && g_v.screen == S_THEMES && usable()) {
            audio_play(SND_DECIDE);
            g_v.page = PAGE_OVERVIEW;
            g_v.screen = S_DETAILS;
            k &= ~(u64)HidNpadButton_A;
        }
        if ((k & HidNpadButton_Minus) && (g_v.screen == S_THEMES || g_v.screen == S_DETAILS) && usable()) {
            audio_play(SND_DECIDE);
            g_v.psel = 0;
            startup_choice();
            g_parts_from = g_v.screen;
            g_v.screen = S_PARTS;
            k &= ~(u64)HidNpadButton_A;
        }
        if ((k & HidNpadButton_X) && g_v.screen == S_BACKUPS && g_v.nbackups) {
            char d[40];
            pretty(g_backups[g_v.backup_sel], d, sizeof d);
            show(S_CONFIRM_DELETE, tr(T_CF_DELETE), d);
            audio_play(SND_DIALOG);
            k &= ~(u64)HidNpadButton_A;
        }
        if ((k & HidNpadButton_Minus) && g_v.screen == S_MAIN && !g_v.fatal) {
            audio_play(SND_DECIDE);
            g_v.lsel = g_v.lang_choice;
            g_v.screen = S_LANG;
            audio_play(SND_DIALOG);
        }
        if ((k & HidNpadButton_Y) && g_v.screen == S_MAIN && !g_v.fatal) {
            audio_play(SND_DECIDE);
            show(S_ABOUT, "%s", tr(T_ABOUT));
            audio_play(SND_DIALOG);
        }
        if (g_v.screen == S_THEMES) startup_choice();
        if ((k & HidNpadButton_Y) && g_v.screen == S_CONFIRM_INSTALL && g_v.ask_startup) {
            int button = g_v.dsel;
            g_v.parts ^= PART_BIT(PART_STARTUP);
            confirm_install();                       // its text says what happens to the pictures
            g_v.dsel = button;
            audio_play(SND_FOCUS);
            k &= ~(u64)HidNpadButton_A;
        }
        if ((k & HidNpadButton_X) && g_v.screen == S_PARTS) {
            audio_play(SND_DECIDE);
            confirm_install();
            audio_play(SND_DIALOG);
            k &= ~(u64)HidNpadButton_A;
        }
        if (k & HidNpadButton_B) {
            if (g_v.screen == S_MAIN || g_v.screen == S_DISCLAIMER || (g_v.screen == S_ERROR && g_v.fatal)) break;
            if (g_v.screen != S_RESTART) audio_play(SND_BACK);
            back();
        }
        if (k & HidNpadButton_A) {
            Screen before = g_v.screen;
            bool nothing = before == S_THEMES && !usable();
            bool sw = before == S_PARTS && screens_parts_item(&g_v, g_v.psel) < PART_COUNT;
            audio_play(nothing ? SND_LIMIT : sw ? SND_FOCUS : SND_DECIDE);
            if (!activate()) break;
            bool opened = g_v.screen != before && ((g_v.screen >= S_CONFIRM_INSTALL && g_v.screen <= S_CONFIRM_THEME_DELETE) ||
                                                   g_v.screen == S_RESTART || g_v.screen == S_ERROR || g_v.screen == S_INFO || g_v.screen == S_ABOUT);
            if (opened) audio_play(SND_DIALOG);
        }
        if (g_v.screen == S_RECEIVE) poll_receive();
        if (g_v.screen <= S_PARTS) g_v.top[g_v.screen] = screens_top(&g_v, g_v.screen);
        g_v.frame++;
        draw();                                      // every frame: the cursor turns
    }
    if (g_v.screen == S_RECEIVE) close_receive();
    library_free(&g_lib);
    audio_exit();
    if (g_rom_tid) romfs_close(&g_rom);
    if (g_keys.spl) splCryptoExit();
    ncmContentStorageClose(&g_cs);
    ncmContentMetaDatabaseClose(&g_db);
    ncmExit();
    pack_free(&g_pack);
    free(g_pack_data);
    free(g_stock);
    ui_nx_exit();
    romfsExit();
    return 0;
}
