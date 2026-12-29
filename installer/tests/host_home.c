// Host test: a theme's HOME arrangement and footer, for home_check.py.
// usage: host_home <archive> <out folder> <theme.g2t>...    writes <out folder>/<number of the theme>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../source/core/theme.h"

static uint8_t *slurp(const char *path, size_t *n) {
    FILE *f = fopen(path, "rb");
    if (!f) return NULL;
    fseek(f, 0, SEEK_END); *n = ftell(f); fseek(f, 0, SEEK_SET);
    uint8_t *b = malloc(*n ? *n : 1);
    if (fread(b, 1, *n, f) != *n) { free(b); b = NULL; }
    fclose(f);
    return b;
}

int main(int argc, char **argv) {
    size_t an, tn;
    uint8_t *a = slurp(argv[1], &an);
    Sarc s;
    if (!a || !sarc_open(&s, a, an)) { puts("bad archive"); return 2; }
    int bad = 0;
    for (int i = 3; i < argc; i++) {
        static Theme t;
        const char *why = "missing file";
        uint8_t *d = slurp(argv[i], &tn);
        Members m = {&s, calloc(s.count, sizeof *m.files), calloc(s.count, sizeof *m.sizes), calloc(s.count, sizeof *m.bufs)};
        Buf out = {0};
        if (!d || !theme_parse(&t, d, tn, &why) || !theme_archive(&t, "0100000000001000/romfs/lyt/ResidentMenu.szs", &m, &why) ||
            !theme_archive(&t, "0100000000001000/romfs/lyt/common.szs", &m, &why) ||
            !sarc_repack(&s, m.files, m.sizes, &out)) { printf("%s: %s\n", argv[i], why); bad++; }
        char path[1024];
        snprintf(path, sizeof path, "%s/%d", argv[2], i - 3);
        FILE *f = out.n ? fopen(path, "wb") : NULL;
        if (f) { fwrite(out.p, 1, out.n, f); fclose(f); }
        for (int k = 0; k < s.count; k++) buf_free(&m.bufs[k]);
        free(m.files); free(m.sizes); free(m.bufs); buf_free(&out); free(d);
    }
    sarc_close(&s);
    free(a);
    return bad ? 1 : 0;
}
