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
    int c = strcasecmp(x->t.name, y->t.name);
    return c ? c : strcmp(x->file, y->file);
}

void library_free(Library *l) {
    for (int i = 0; i < l->n; i++) free((void *)l->e[i].t.preview);
    free(l->e);
    l->e = NULL; l->n = 0;
}

static void load_folder(Library *l, const char *root, const char *dir, bool built_in) {
    DIR *d = opendir(dir);
    if (!d) return;
    for (struct dirent *de; l->n < MAX_THEMES && (de = readdir(d));) {
        if (!theme_file_ok(de->d_name) || (built_in && library_find(l, de->d_name) >= 0)) continue;
        LibTheme *e = realloc(l->e, (l->n + 1) * sizeof *e);
        if (!e) break;
        l->e = e; e += l->n++;
        memset(e, 0, sizeof *e);
        snprintf(e->file, sizeof e->file, "%s", de->d_name);
        e->built_in = built_in;
        Theme t;
        uint8_t *data;
        if (library_read(root, e->file, &t, &data, &e->why)) {
            const uint8_t *small = t.preview;                    // keep the look, not the whole file
            uint8_t *own = small ? malloc(160 * 90 * 3) : NULL;
            if (own) memcpy(own, small, 160 * 90 * 3);
            memcpy(e->t.colours, t.colours, sizeof t.colours);
            memcpy(e->t.cursor, t.cursor, sizeof t.cursor);
            memcpy(e->t.icon_colours, t.icon_colours, sizeof t.icon_colours);
            e->t.title_style = t.title_style; e->t.title_colour = t.title_colour;
            memcpy(e->t.title_rgb, t.title_rgb, sizeof t.title_rgb);
            memcpy(e->t.name, t.name, sizeof t.name);
            memcpy(e->t.author, t.author, sizeof t.author);
            e->t.shown_tiles = t.shown_tiles;
            e->t.has_layout = t.has_layout;
            memcpy(e->t.layout, t.layout, sizeof t.layout);
            e->t.has_games = t.has_games;
            memcpy(e->t.games, t.games, sizeof t.games);
            e->t.game_width = t.game_width; e->t.game_drop = t.game_drop; e->t.lean = t.lean;
            e->t.bar_screen = t.bar_screen; e->t.bar_thick = t.bar_thick; e->t.bar_border = t.bar_border;
            memcpy(e->t.border_rgb, t.border_rgb, sizeof t.border_rgb);
            e->t.preview = own; e->t.preview_strength = t.preview_strength;
            e->t.has_gradient = t.has_gradient;
            memcpy(e->t.gradient, t.gradient, sizeof t.gradient);
            e->t.has_from = t.has_from;
            memcpy(e->t.from, t.from, sizeof t.from);
            e->why = NULL;
            free(data);
        }
        if (!e->t.name[0]) snprintf(e->t.name, sizeof e->t.name, "%.*s", (int)strlen(e->file) - 4, e->file);
    }
    closedir(d);
}

void library_load(Library *l, const char *root) {
    char dir[512];
    library_free(l);
    snprintf(dir, sizeof dir, "%s/" THEMES_DIR, root);
    load_folder(l, root, dir, false);
    if (library_built_in) load_folder(l, root, library_built_in, true);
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
    if (ok) { remove(path); ok = rename(part, path) == 0; }      // FAT: rename does not replace
    if (!ok) { remove(part); return fail(why, "cannot write to the SD card"); }
    return true;
}
