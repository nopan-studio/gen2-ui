#include <dirent.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#include "install.h"
#include "texops.h"
#include "prosnd.h"

#define PATHMAX 512
#define NO_SPLASH "the start-up pictures cannot be put back: try again"
static bool fail(const char **why, const char *w) { *why = w; return false; }

static void mkparents(const char *path) {
    char t[PATHMAX];
    snprintf(t, sizeof t, "%s", path);
    for (char *p = t + 1; *p; p++)
        if (*p == '/' && p[-1] != ':') { *p = 0; mkdir(t, 0777); *p = '/'; }
}

static bool exists(const char *path) { struct stat st; return stat(path, &st) == 0; }

static bool read_all(const char *path, uint8_t **d, size_t *n) {
    FILE *f = fopen(path, "rb");
    if (!f) return false;
    fseek(f, 0, SEEK_END); long l = ftell(f); fseek(f, 0, SEEK_SET);
    *d = malloc(l > 0 ? l : 1); *n = l;
    bool ok = *d && fread(*d, 1, l, f) == (size_t)l;
    fclose(f);
    if (!ok) free(*d);
    return ok;
}

static bool write_all(const char *path, const void *d, size_t n) {
    mkparents(path);
    FILE *f = fopen(path, "wb");
    if (!f) return false;
    bool ok = fwrite(d, 1, n, f) == n;
    return fclose(f) == 0 && ok;
}

static bool copy_file(const char *src, const char *dst) {
    uint8_t *d; size_t n;
    if (!read_all(src, &d, &n)) return false;
    bool ok = write_all(dst, d, n);
    free(d);
    return ok;
}

static void rm_tree(const char *path) {
    DIR *dir = opendir(path);
    if (!dir) { remove(path); return; }
    struct dirent *de;
    char sub[PATHMAX];
    while ((de = readdir(dir))) {
        if (!strcmp(de->d_name, ".") || !strcmp(de->d_name, "..")) continue;
        snprintf(sub, sizeof sub, "%s/%s", path, de->d_name);
        rm_tree(sub);
    }
    closedir(dir);
    rmdir(path);
}

static void contents(const Env *e, const char *rel, char *out) { snprintf(out, PATHMAX, "%s/atmosphere/contents/%s", e->root, rel); }
static void flag_of(const Env *e, const char *rel, char *out) { snprintf(out, PATHMAX, "%s/atmosphere/contents/%.16s/fsmitm.flag", e->root, rel); }
static void marker(const Env *e, char *out) { snprintf(out, PATHMAX, "%s/" DATA_DIR "/installed.txt", e->root); }

static void list_path(const Env *e, char *out) { snprintf(out, PATHMAX, "%s/" DATA_DIR "/files.txt", e->root); }

int install_state(const Env *e, const Pack *p) {
    char path[PATHMAX];
    marker(e, path);
    if (exists(path)) return STATE_BASIC;
    for (uint32_t i = 0; i < p->nmanaged; i++) { contents(e, p->managed[i], path); if (exists(path)) return STATE_OTHER; }
    return STATE_NONE;
}

static void progress(const Env *e, int done, int total, const char *what) { if (e->progress) e->progress(e->progress_ctx, done, total, what); }

static bool in_stock(const Env *e, const char *rel) {
    for (uint32_t i = 0; e->stock && i < e->nstock; i++) if (!strcmp(e->stock[i], rel)) return true;
    return false;
}

static bool read_stock_file(const Env *e, const char *rel, uint8_t **d, size_t *n) {
    PackTarget t;
    memset(&t, 0, sizeof t);
    snprintf(t.path, sizeof t.path, "%s", rel);
    t.tid = strtoull(rel, NULL, 16);
    const char *why;
    return e->read(e->read_ctx, &t, d, n, &why);
}

// A file of a whole title (see whole_title) that equals its stock file: the system has it, so
// backups leave it out (it would add the title's whole RomFS, ~41 MB, to every backup).
static bool stock_copy(const Env *e, const char *rel, const char *sd) {
    if (!in_stock(e, rel)) return false;
    uint8_t *a, *b; size_t an, bn;
    if (!read_stock_file(e, rel, &a, &an)) return false;
    bool same = false;
    if (read_all(sd, &b, &bn)) { same = an == bn && !memcmp(a, b, an); free(b); }
    free(a);
    return same;
}

// Copy every managed file that exists (and the flags of their titles) into backups/<name>.
static bool copy_managed(const Env *e, const Pack *p, const char *name, int *count) {
    char src[PATHMAX], dst[PATHMAX];
    *count = 0;
    for (uint32_t i = 0; i < p->nmanaged; i++) {
        contents(e, p->managed[i], src);
        if (exists(src) && !stock_copy(e, p->managed[i], src)) {
            snprintf(dst, sizeof dst, "%s/" DATA_DIR "/backups/%s/atmosphere/contents/%s", e->root, name, p->managed[i]);
            if (!copy_file(src, dst)) return false;
            (*count)++;
        }
        flag_of(e, p->managed[i], src);
        snprintf(dst, sizeof dst, "%s/" DATA_DIR "/backups/%s/atmosphere/contents/%.16s/fsmitm.flag", e->root, name, p->managed[i]);
        if (exists(src) && !exists(dst) && !copy_file(src, dst)) return false;
    }
    snprintf(dst, sizeof dst, "%s/" DATA_DIR "/backups/%s", e->root, name);
    if (e->system && exists(dst)) {                          // which system the files were made for
        char info[64];
        int l = snprintf(info, sizeof info, "system %s\n", e->system);
        snprintf(dst, sizeof dst, "%s/" DATA_DIR "/backups/%s/info.txt", e->root, name);
        if (!write_all(dst, info, (size_t)l)) return false;
    }
    return true;
}

// A backup cut short (a full SD card) is taken away again: restored later, it would remove the files it lacks.
static bool backup(const Env *e, const Pack *p, const char *name, int *count) {
    char path[PATHMAX];
    snprintf(path, sizeof path, "%s/" DATA_DIR "/backups/%s", e->root, name);
    bool there = exists(path);                               // the clock was set back: not ours to delete
    if (copy_managed(e, p, name, count)) return true;
    if (!there) rm_tree(path);
    return false;
}

// From the first file that is changed until the last, what is there is no install of ours: if it stops in
// between (SD card error, power), the app says so, and the next install makes a backup and writes every file.
static void forget(const Env *e) {
    char path[PATHMAX];
    marker(e, path);
    remove(path);
    list_path(e, path);
    remove(path);
}

void backup_system(const Env *e, const char *name, char *out, size_t n) {
    char path[PATHMAX], t[64];
    uint8_t *d; size_t dn;
    out[0] = 0;
    snprintf(path, sizeof path, "%s/" DATA_DIR "/backups/%s/info.txt", e->root, name);
    if (!read_all(path, &d, &dn)) return;
    snprintf(t, sizeof t, "%.*s", (int)(dn < 63 ? dn : 63), (const char *)d);
    free(d);
    if (strncmp(t, "system ", 7)) return;
    size_t k = strcspn(t + 7, "\r\n");
    snprintf(out, n, "%.*s", (int)k, t + 7);
}

// keep: paths to leave alone, with a NULL at the end; may be NULL.
static bool remove_managed(const Env *e, const Pack *p, const char *const *keep) {
    char path[PATHMAX];
    for (uint32_t i = 0; i < p->nmanaged; i++) {
        bool stays = false;
        for (const char *const *k = keep; k && *k && !stays; k++) stays = !strcmp(*k, p->managed[i]);
        if (stays) continue;
        contents(e, p->managed[i], path);
        if (exists(path) && remove(path) != 0) return false;
    }
    return true;
}

// Remove a title's fsmitm.flag when its romfs folder holds no files any more.
static bool has_files(const char *dir) {
    DIR *d = opendir(dir);
    if (!d) return false;
    struct dirent *de;
    char sub[PATHMAX];
    bool any = false;
    while (!any && (de = readdir(d))) {
        if (!strcmp(de->d_name, ".") || !strcmp(de->d_name, "..")) continue;
        snprintf(sub, sizeof sub, "%s/%s", dir, de->d_name);
        struct stat st;
        if (stat(sub, &st) == 0) any = S_ISDIR(st.st_mode) ? has_files(sub) : true;
    }
    closedir(d);
    return any;
}

static void tidy_flags(const Env *e, const Pack *p) {
    char dir[PATHMAX], flag[PATHMAX];
    for (uint32_t i = 0; i < p->nmanaged; i++) {
        snprintf(dir, sizeof dir, "%s/atmosphere/contents/%.16s/romfs", e->root, p->managed[i]);
        flag_of(e, p->managed[i], flag);
        if (exists(flag) && !has_files(dir)) remove(flag);
    }
}

// Backups hold no stock copies (see stock_copy): after a restore, every whole title that has files
// again gets its other stock files back, so it stays whole.
static bool fill_titles(const Env *e) {
    char dir[PATHMAX], dst[PATHMAX];
    for (uint32_t i = 0; e->stock && i < e->nstock; i++) {
        snprintf(dir, sizeof dir, "%s/atmosphere/contents/%.16s/romfs", e->root, e->stock[i]);
        contents(e, e->stock[i], dst);
        if (!whole_title(e->stock[i]) || exists(dst) || !has_files(dir)) continue;
        uint8_t *d; size_t n;
        if (!read_stock_file(e, e->stock[i], &d, &n)) return false;
        bool ok = write_all(dst, d, n);
        free(d);
        if (!ok) return false;
    }
    return true;
}

// Remove folders left empty under atmosphere/contents/<title>/ (rmdir fails on non-empty ones,
// so other mods' files and folders are never touched).
static void prune_dirs(const Env *e, const Pack *p) {
    char path[PATHMAX], top[PATHMAX];
    for (uint32_t i = 0; i < p->nmanaged; i++) {
        contents(e, p->managed[i], path);
        snprintf(top, sizeof top, "%s/atmosphere/contents/%.16s", e->root, p->managed[i]);
        char *s;
        while ((s = strrchr(path, '/')) && (size_t)(s - path) >= strlen(top)) {
            *s = 0;
            if (rmdir(path) != 0) break;
        }
    }
}

// Remove <root>/switch/gen2/backups and <root>/switch/gen2 when nothing is left in them.
static void prune_own(const Env *e) {
    char path[PATHMAX];
    snprintf(path, sizeof path, "%s/" DATA_DIR "/backups", e->root);
    rmdir(path);
    snprintf(path, sizeof path, "%s/" DATA_DIR, e->root);
    rmdir(path);
}

// ---- the files of the last install ----
// files.txt: "gen2 1 <system version>", then "<sha1> S|B <path>" a line (S: a stock file, B: a built one).
typedef struct { char path[160]; uint8_t sha1[20]; bool stock; } Own;
typedef struct { Own *f; int n; bool same_system; } Owned;

static const Own *own_find(const Owned *o, const char *path) {
    for (int i = 0; o->f && i < o->n; i++) if (!strcmp(o->f[i].path, path)) return &o->f[i];
    return NULL;
}

static void hex(const uint8_t *h, char *out) { for (int i = 0; i < 20; i++) sprintf(out + 2 * i, "%02x", h[i]); }

// True when every file at our paths is one that the last install wrote, unchanged. o lists those files.
static bool all_ours(const Env *e, const Pack *p, Owned *o) {
    char path[PATHMAX];
    uint8_t *d; size_t n;
    memset(o, 0, sizeof *o);
    list_path(e, path);
    if (!read_all(path, &d, &n)) return false;
    char *t = malloc(n + 1);
    if (t) { memcpy(t, d, n); t[n] = 0; }
    free(d);
    int max = 0;
    for (size_t i = 0; t && i < n; i++) max += t[i] == '\n';
    Own *list = calloc(max + 1, sizeof *list);
    char *save = NULL, *line = t ? strtok_r(t, "\n", &save) : NULL;
    bool ok = list && line && !strncmp(line, "gen2 1 ", 7);
    o->same_system = ok && e->system && !strcmp(line + 7, e->system);
    int ln = 0;
    while (ok && (line = strtok_r(NULL, "\n", &save))) {
        if (strlen(line) < 44 || strlen(line) >= 43 + 160 || (line[41] != 'S' && line[41] != 'B')) { ok = false; break; }
        snprintf(list[ln].path, sizeof list[ln].path, "%s", line + 43);
        list[ln].stock = line[41] == 'S';
        for (int i = 0; i < 20; i++) { char b[3] = {line[2 * i], line[2 * i + 1], 0}; list[ln].sha1[i] = strtoul(b, NULL, 16); }
        ln++;
    }
    free(t);
    Owned listed = {list, ln, false};
    o->f = ok ? calloc(ln + 1, sizeof *o->f) : NULL;
    ok = o->f != NULL;
    for (uint32_t i = 0; ok && i < p->nmanaged; i++) {
        contents(e, p->managed[i], path);
        if (!exists(path)) continue;
        const Own *w = own_find(&listed, p->managed[i]);
        uint8_t h[20];
        ok = w && read_all(path, &d, &n);
        if (!ok) break;
        e->sha1(h, d, n);
        free(d);
        ok = !memcmp(h, w->sha1, 20);
        if (ok) o->f[o->n++] = *w;
    }
    free(list);
    if (!ok) { free(o->f); o->f = NULL; o->n = 0; }
    return ok;
}

// One file to build: a pack target, a Pro sound file made from a stock file, or a stock file as it is.
typedef struct { const PackTarget *t; const PackPro *pro; PackTarget src; int snd; bool keep; uint8_t sha1[20]; } Job;     // snd: -1 pack, -2 qlaunch, -3 myPage, -4 netConnect, -5 stock file unchanged, >= 0 overlay #
#define JOB_STOCK -5
#define SND_QLAUNCH "0100000000001000/romfs/sound/qlaunch.bfsar"
#define SND_MYPAGE "0100000000001013/romfs/sound/myPage.bfsar"
#define SND_NETCONNECT "0100000000001006/romfs/sound/netConnect.bfsar"

static void add_snd(Job *j, int *n, const char *path, int snd) {
    memset(&j[*n], 0, sizeof *j);
    snprintf(j[*n].src.path, sizeof j[*n].src.path, "%s", path);
    j[*n].src.tid = strtoull(path, NULL, 16);
    j[*n].snd = snd;
    (*n)++;
}

static const char *job_path(const Job *j) { return j->t ? j->t->path : j->src.path; }

bool whole_title(const char *path) {
    return strncmp(path, "0100000000001000", 16) && strncmp(path, "010000000000100C", 16);
}

// The other stock files of every title that has a job (see whole_title). False when such a title has
// none listed (its system files could not be read): without them, ams.mitm would still read the system.
static bool add_stock_jobs(const Env *e, Job *jobs, int *nj) {
    if (!e->stock) return true;
    int built = *nj;
    for (int k = 0; k < built; k++) {
        const char *jp = job_path(&jobs[k]);
        bool listed = false;
        for (uint32_t i = 0; i < e->nstock && !listed; i++) listed = !strncmp(e->stock[i], jp, 16);
        if (whole_title(jp) && !listed) return false;
    }
    for (uint32_t i = 0; i < e->nstock; i++) {
        const char *s = e->stock[i];
        bool title = false, have = false;
        for (int k = 0; k < built && !have; k++) {
            const char *jp = job_path(&jobs[k]);
            if (!strncmp(jp, s, 16)) title = true;
            if (!strcmp(jp, s)) have = true;
        }
        if (title && !have) add_snd(jobs, nj, s, JOB_STOCK);
    }
    return true;
}

static bool build_job(const Env *e, const Job *j, const ProInputs *snd, uint8_t **d, size_t *n, const char **why) {
    uint8_t *stock; size_t sn;
    if (!e->read(e->read_ctx, j->t ? j->t : &j->src, &stock, &sn, why)) return false;
    bool ok;
    if (j->t) {
        Buf out = {0};
        texops_set_art(j->pro ? snd->art : NULL);
        texops_set_hud(j->pro ? snd->hud : NULL);
        ok = pack_build_pro(j->t, j->pro, e->pro_strict, e->theme, stock, sn, e->sha1, &out, NULL, why);
        texops_set_art(NULL);
        texops_set_hud(NULL);
        *d = out.p; *n = out.n;
        if (!ok) buf_free(&out);
    } else if (j->snd == -2) { ok = prosnd_qlaunch(stock, sn, snd->sys, snd->sys_n, d, why); *n = sn; }
    else if (j->snd == -3) { ok = prosnd_mypage(stock, sn, snd->sys, snd->sys_n, d, why); *n = sn; }
    else if (j->snd == -4) { ok = prosnd_netconnect(stock, sn, snd->sys, snd->sys_n, d, why); *n = sn; }
    else if (j->snd == JOB_STOCK) { *d = stock; *n = sn; stock = NULL; ok = true; }
    else ok = prosnd_overlay(j->snd, stock, sn, snd->ovl, snd->ovl_n, d, n, why);
    free(stock);
    return ok;
}

bool install_parts(const Env *e, const Pack *p, uint32_t parts, const ProInputs *snd, const char **why) {
    char staging[PATHMAX], path[PATHMAX], dst[PATHMAX];
    if (parts & PARTS_LAYOUT) parts |= PART_BIT(PART_BASE);
    bool pictures = false;
    for (int i = 0; e->theme && i < SPLASH_COUNT; i++) pictures |= e->theme->splash[i] != NULL;
    if (!pictures || !(parts & PARTS_LAYOUT)) parts &= ~PART_BIT(PART_STARTUP);
    if ((parts & PARTS_SOUND) && (!snd || !snd->sys || !snd->ovl)) return fail(why, "the Switch 2 sound files are missing");
    if ((parts & PART_BIT(PART_ICONS)) && (!snd || !snd->art)) return fail(why, "the Switch 2 icons are missing");
    if ((parts & PART_BIT(PART_HUD)) && (!snd || !snd->hud)) return fail(why, "the Switch 2 HUD font is missing");
    uint32_t pro_mask = (parts & PART_BIT(PART_ICONS) ? PRO_ICONS : 0) | (parts & PART_BIT(PART_HUD) ? PRO_HUD : 0);
    Job *jobs = calloc(p->count + 3 + prosnd_overlay_count() + e->nstock, sizeof *jobs);
    int nj = 0;
    if (!jobs) return fail(why, "out of memory");
    for (uint32_t i = 0; i < p->count; i++) {
        int k = part_of(p->t[i].path);
        if (k < 0 || !(parts & PART_BIT(k))) continue;
        if ((parts & PART_BIT(PART_SND_USER)) && !strcmp(p->t[i].path, SND_MYPAGE)) continue;   // made below
        jobs[nj].t = &p->t[i];
        jobs[nj].pro = pro_mask ? pack_pro(p, &p->t[i], pro_mask) : NULL;
        jobs[nj++].snd = -1;
    }
    if (parts & PART_BIT(PART_SND_HOME)) {
        add_snd(jobs, &nj, SND_QLAUNCH, -2);
        add_snd(jobs, &nj, SND_NETCONNECT, -4);          // Wi-Fi settings: the same button sounds
    }
    if (parts & PART_BIT(PART_SND_USER)) add_snd(jobs, &nj, SND_MYPAGE, -3);
    if (parts & PART_BIT(PART_SND_OVERLAY))
        for (int i = 0; i < prosnd_overlay_count(); i++) {
            snprintf(path, sizeof path, "010000000000100C/romfs/sound/%s.raw", prosnd_overlay_name(i));
            add_snd(jobs, &nj, path, i);
        }
    if (!nj) { free(jobs); return fail(why, "nothing is chosen"); }
    if (!add_stock_jobs(e, jobs, &nj)) { free(jobs); return fail(why, "system file not found"); }
    snprintf(staging, sizeof staging, "%s/" DATA_DIR "/staging", e->root);
    rm_tree(staging);
    int total = nj + 3;
    progress(e, 0, total, "checking the installed files");
    Owned own;
    bool ours = all_ours(e, p, &own);
    const char **keep = calloc(nj + 1, sizeof *keep);
    bool ok = keep || fail(why, "out of memory");
    int nkeep = 0;
    for (int i = 0; ok && i < nj; i++) {
        const char *jp = job_path(&jobs[i]);
        progress(e, i, total, jp);
        const Own *w = own_find(&own, jp);
        if (w && w->stock && jobs[i].snd == JOB_STOCK && own.same_system) memcpy(jobs[i].sha1, w->sha1, 20);
        else {
            uint8_t *d = NULL; size_t n = 0;
            ok = build_job(e, &jobs[i], snd, &d, &n, why);
            if (ok) e->sha1(jobs[i].sha1, d, n);
            if (!w || memcmp(w->sha1, jobs[i].sha1, 20)) w = NULL;
            snprintf(path, sizeof path, "%s/%s", staging, jp);
            ok = ok && (w || write_all(path, d, n) || fail(why, "cannot write to the SD card"));
            free(d);
        }
        jobs[i].keep = w != NULL;
        if (w) keep[nkeep++] = jp;
    }
    free(own.f);
    if (!ok) { rm_tree(staging); free(jobs); free(keep); return false; }
    int saved = 0;
    if (!ours) {
        progress(e, nj, total, "backing up current files");
        if (!backup(e, p, e->stamp, &saved)) { rm_tree(staging); free(jobs); free(keep); return fail(why, "backup failed: nothing was changed"); }
    }
    progress(e, nj + 1, total, "installing");
    forget(e);
    const char *stuck = saved ? "cannot move new files in (restore the backup)" : "the install stopped halfway: install again, or remove Gen2 UI";
    ok = remove_managed(e, p, keep) || fail(why, saved ? "cannot remove old files (restore the backup)" : stuck);
    for (int i = 0; ok && i < nj; i++) {
        snprintf(path, sizeof path, "%s/%s", staging, job_path(&jobs[i]));
        contents(e, job_path(&jobs[i]), dst);
        mkparents(dst);
        if (!jobs[i].keep && rename(path, dst) != 0) ok = fail(why, stuck);
        flag_of(e, job_path(&jobs[i]), dst);
        if (ok && !exists(dst) && !write_all(dst, "", 0)) ok = fail(why, "cannot write fsmitm.flag");
    }
    free(keep);
    if (!ok) { free(jobs); return false; }
    tidy_flags(e, p);
    prune_dirs(e, p);
    rm_tree(staging);
    // the look is complete without them, so a start-up picture that cannot be changed is only told
    uint32_t failed = splash_apply(e->root, parts & PART_BIT(PART_STARTUP) ? e->theme : NULL, e->sha1, e->logo, e->logo_ctx);
    if (e->splash_failed) *e->splash_failed = failed;
    marker(e, path);
    char info[192];
    int l = snprintf(info, sizeof info, "basic\nparts %x\n", (unsigned)parts);
    if (saved) l += snprintf(info + l, sizeof info - l, "backup %s\n", e->stamp);
    if (e->theme && e->theme_file) l += snprintf(info + l, sizeof info - l, "theme %.64s\n", e->theme_file);
    write_all(path, info, l);
    list_path(e, path);
    FILE *f = fopen(path, "wb");
    if (f) {
        fprintf(f, "gen2 1 %s\n", e->system ? e->system : "?");
        for (int i = 0; i < nj; i++) {
            char h[41];
            hex(jobs[i].sha1, h);
            fprintf(f, "%s %c %s\n", h, jobs[i].snd == JOB_STOCK ? 'S' : 'B', job_path(&jobs[i]));
        }
        ok = !ferror(f);
        if (fclose(f) || !ok) remove(path);                  // a list cut short would only cost a backup
    }
    free(jobs);
    progress(e, total, total, "done");
    return true;
}

bool install_basic(const Env *e, const Pack *p, const char **why) { return install_parts(e, p, PARTS_LAYOUT, NULL, why); }

uint32_t installed_parts(const Env *e) {
    char path[PATHMAX];
    uint8_t *d; size_t n;
    marker(e, path);
    if (!read_all(path, &d, &n)) return 0;
    char t[256];
    snprintf(t, sizeof t, "%.*s", (int)(n < 255 ? n : 255), (const char *)d);
    free(d);
    const char *s = strstr(t, "\nparts ");
    return s ? (uint32_t)strtoul(s + 7, NULL, 16) : PARTS_LAYOUT | PART_BIT(PART_BASE);
}

void installed_theme(const Env *e, char *out, size_t n) {
    char path[PATHMAX], t[256];
    uint8_t *d; size_t dn;
    out[0] = 0;
    marker(e, path);
    if (!read_all(path, &d, &dn)) return;
    snprintf(t, sizeof t, "%.*s", (int)(dn < 255 ? dn : 255), (const char *)d);
    free(d);
    const char *s = strstr(t, "\ntheme ");
    if (s) snprintf(out, n, "%.*s", (int)strcspn(s + 7, "\r\n"), s + 7);
}

bool uninstall_all(const Env *e, const Pack *p, const char **why) {
    char name[64];
    snprintf(name, sizeof name, "%s", e->stamp);
    int saved;
    progress(e, 0, 3, "backing up current files");
    if (!backup(e, p, name, &saved)) return fail(why, "backup failed: nothing was changed");
    if (!splash_restore(e->root, e->sha1)) return fail(why, NO_SPLASH);       // before the rest: then this can be tried again
    progress(e, 1, 3, "removing");
    forget(e);
    if (!remove_managed(e, p, NULL)) return fail(why, "cannot remove files");
    tidy_flags(e, p);
    prune_dirs(e, p);
    prune_own(e);
    progress(e, 3, 3, "done");
    return true;
}

bool restore_backup(const Env *e, const Pack *p, const char *name, const char **why) {
    char src[PATHMAX], dst[PATHMAX], path[PATHMAX];
    snprintf(path, sizeof path, "%s/" DATA_DIR "/backups/%s", e->root, name);
    if (!exists(path)) return fail(why, "backup not found");
    if (!splash_restore(e->root, e->sha1)) return fail(why, NO_SPLASH);
    progress(e, 0, 2, "removing current files");
    forget(e);
    if (!remove_managed(e, p, NULL)) return fail(why, "cannot remove files");
    progress(e, 1, 2, "restoring");
    for (uint32_t i = 0; i < p->nmanaged; i++) {
        snprintf(src, sizeof src, "%s/atmosphere/contents/%s", path, p->managed[i]);
        contents(e, p->managed[i], dst);
        if (exists(src) && !copy_file(src, dst)) return fail(why, "not every file could be put back: restore again");
        snprintf(src, sizeof src, "%s/atmosphere/contents/%.16s/fsmitm.flag", path, p->managed[i]);
        flag_of(e, p->managed[i], dst);
        if (exists(src) && !exists(dst) && !copy_file(src, dst)) return fail(why, "not every file could be put back: restore again");
    }
    if (!fill_titles(e)) return fail(why, "not every file could be put back: restore again");
    tidy_flags(e, p);
    prune_dirs(e, p);
    progress(e, 2, 2, "done");
    return true;
}

bool delete_backup(const Env *e, const char *name, const char **why) {
    char path[PATHMAX];
    if (!name[0] || strchr(name, '/') || name[0] == '.') return fail(why, "bad backup name");
    snprintf(path, sizeof path, "%s/" DATA_DIR "/backups/%s", e->root, name);
    if (!exists(path)) return fail(why, "backup not found");
    rm_tree(path);
    if (exists(path)) return fail(why, "cannot delete the backup");
    prune_own(e);
    return true;
}

static int cmp_desc(const void *a, const void *b) { return strcmp((const char *)b, (const char *)a); }

int list_backups(const Env *e, char names[][32], int max) {
    char path[PATHMAX];
    snprintf(path, sizeof path, "%s/" DATA_DIR "/backups", e->root);
    DIR *d = opendir(path);
    if (!d) return 0;
    int n = 0;
    struct dirent *de;
    while ((de = readdir(d))) {
        if (de->d_name[0] == '.' || strlen(de->d_name) >= 32) continue;
        int at = n;
        if (n < max) n++;
        else {                                               // the folder is in no order: keep the newest ones
            for (int i = at = 0; i < max; i++) if (strcmp(names[i], names[at]) < 0) at = i;
            if (max < 1 || strcmp(de->d_name, names[at]) <= 0) continue;
        }
        snprintf(names[at], 32, "%s", de->d_name);
    }
    closedir(d);
    qsort(names, n, 32, cmp_desc);
    return n;
}
