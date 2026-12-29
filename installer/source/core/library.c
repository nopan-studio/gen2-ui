#include <dirent.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/stat.h>
#include "library.h"

#define MAX_THEMES 500
const char *library_built_in = "romfs:/themes";
static bool fail(const char **why, const char *w) { *why = w; return false; }

bool theme_file_ok(const char *s) {
    size_t n = strlen(s);
    if (n < 5 || n >= THEME_FILE_MAX || s[0] == '.' || s[0] == ' ' || strcasecmp(s + n - 4, ".g2t")) return false;
    for (; *s; s++)
        if (!((*s >= 'a' && *s <= 'z') || (*s >= 'A' && *s <= 'Z') || (*s >= '0' && *s <= '9') || strchr(" ._-()", *s))) return false;
    return true;
}

static void path_of(const char *root, const char *file, char *out, size_t n) { snprintf(out, n, "%s/" THEMES_DIR "/%s", root, file); }

bool library_read(const char *root, const char *file, Theme *t, uint8_t **data, const char **why) {
    char path[512];
    *data = NULL;
    if (!theme_file_ok(file)) return fail(why, "the theme file cannot be read");
    path_of(root, file, path, sizeof path);
    FILE *f = fopen(path, "rb");
    if (!f && library_built_in) {
        snprintf(path, sizeof path, "%s/%s", library_built_in, file);
        f = fopen(path, "rb");
    }
    if (!f) return fail(why, "the theme file cannot be read");
    fseek(f, 0, SEEK_END); long n = ftell(f); fseek(f, 0, SEEK_SET);
    uint8_t *d = n > 0 && n <= THEME_MAX_SIZE ? malloc(n) : NULL;
    bool ok = d && fread(d, 1, n, f) == (size_t)n;
    fclose(f);
    if (!ok) fail(why, d || n > 0 ? "the theme file cannot be read" : "not a theme file");
    ok = ok && theme_parse(t, d, n, why);
    if (!ok) { free(d); return false; }
    *data = d;
    return true;
}

static int by_name(const void *a, const void *b) {
    const LibTheme *x = a, *y = b;
    if (x->built_in != y->built_in) return x->built_in ? 1 : -1;
    int c = strcasecmp(x->t.name, y->t.name);
    return c ? c : strcmp(x->file, y->file);
}

void library_free(Library *l) {
    for (int i = 0; i < l->n; i++) free((void *)l->e[i].t.preview);
    free(l->e);
    l->e = NULL; l->n = 0;
}

// Keeps the look, not the whole file.
static void keep_look(LibTheme *e, const Theme *t) {
    e->t = *t;
    e->own_cursor = t->cursor_colours;
    for (int i = 0; i < THEME_BUTTONS; i++) { if (t->icon[i]) e->shapes |= 1 << i; e->t.icon[i] = NULL; }
    for (int i = 0; i < SPLASH_COUNT; i++) { if (t->splash[i]) e->splashes |= 1 << i; e->t.splash[i] = NULL; }
    e->t.palette = e->t.still = e->t.rainbow = e->t.flvc = e->t.picture = e->t.preview = NULL;
    uint8_t *own = t->preview ? malloc(160 * 90 * 3) : NULL;
    if (own) memcpy(own, t->preview, 160 * 90 * 3);
    e->t.preview = own;
}

// before: what was loaded last time. The app's own themes cannot have changed, so they are not read again.
static void load_folder(Library *l, Library *before, const char *root, const char *dir, bool built_in) {
    DIR *d = opendir(dir);
    if (!d) return;
    for (struct dirent *de; l->n < MAX_THEMES && (de = readdir(d));) {
        if (!theme_file_ok(de->d_name) || (built_in && library_find(l, de->d_name) >= 0)) continue;
        LibTheme *e = realloc(l->e, (l->n + 1) * sizeof *e);
        if (!e) break;
        l->e = e; e += l->n++;
        int old = built_in ? library_find(before, de->d_name) : -1;
        if (old >= 0 && before->e[old].built_in) {
            *e = before->e[old];
            before->e[old].t.preview = NULL;                     // moved
            continue;
        }
        memset(e, 0, sizeof *e);
        snprintf(e->file, sizeof e->file, "%s", de->d_name);
        e->built_in = built_in;
        Theme t;
        uint8_t *data;
        if (library_read(root, e->file, &t, &data, &e->why)) {
            keep_look(e, &t);
            e->size = rd32le(data + 8) + 16;                     // theme_parse compared it with the file's
            e->why = NULL;
            free(data);
        }
        if (!e->t.name[0]) snprintf(e->t.name, sizeof e->t.name, "%.*s", (int)strlen(e->file) - 4, e->file);
    }
    closedir(d);
}

void library_load(Library *l, const char *root) {
    char dir[512];
    Library before = *l;
    *l = (Library){.serial = before.serial + 1};
    snprintf(dir, sizeof dir, "%s/" THEMES_DIR, root);
    load_folder(l, &before, root, dir, false);
    if (library_built_in) load_folder(l, &before, root, library_built_in, true);
    library_free(&before);
    if (l->n) qsort(l->e, l->n, sizeof *l->e, by_name);
}

int library_saved(const Library *l) {
    int n = 0;
    for (int i = 0; i < l->n; i++) n += !l->e[i].built_in;
    return n;
}

int library_find(const Library *l, const char *file) {
    for (int i = 0; i < l->n; i++) if (!strcasecmp(l->e[i].file, file)) return i;
    return -1;
}

bool library_delete(const char *root, const char *file) {
    char path[512];
    if (!theme_file_ok(file)) return false;
    path_of(root, file, path, sizeof path);
    return remove(path) == 0;
}

bool library_store(const char *root, const char *file, const uint8_t *d, size_t n, const char **why) {
    Theme t;
    char path[512], part[520];
    if (!theme_file_ok(file)) return fail(why, "bad file name");
    if (!theme_parse(&t, d, n, why)) return false;
    static const char *const DIRS[] = {"switch", DATA_DIR, THEMES_DIR};
    for (int i = 0; i < 3; i++) { snprintf(path, sizeof path, "%s/%s", root, DIRS[i]); mkdir(path, 0777); }
    path_of(root, file, path, sizeof path);
    snprintf(part, sizeof part, "%s.part", path);
    FILE *f = fopen(part, "wb");
    if (!f) return fail(why, "cannot write to the SD card");
    bool ok = fwrite(d, 1, n, f) == n;
    ok = fclose(f) == 0 && ok;
    if (ok) {                                                    // FAT: rename does not replace
        char old[520];
        snprintf(old, sizeof old, "%s.old", path);
        remove(old);
        bool had = rename(path, old) == 0;
        ok = rename(part, path) == 0;
        if (had) { if (ok) remove(old); else rename(old, path); }  // the theme that was there stays if the new one cannot
    }
    if (!ok) { remove(part); return fail(why, "cannot write to the SD card"); }
    return true;
}
