// Host test: build every pack target from the stock romfs, with a theme if one is given, and compare with
// the Python output.  usage: host_pack <pack> <stock-romfs> <build/atmosphere/contents> [theme.g2t]
// With "-" as the build, only builds (for damaged themes): 0 when it neither crashed nor hung.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <zlib.h>
#include "sha1.h"
#include "../source/core/pack.h"


static uint8_t *slurp(const char *path, size_t *n) {
    FILE *f = fopen(path, "rb");
    if (!f) return NULL;
    fseek(f, 0, SEEK_END); *n = ftell(f); fseek(f, 0, SEEK_SET);
    uint8_t *b = malloc(*n ? *n : 1);
    if (fread(b, 1, *n, f) != *n) { free(b); b = NULL; }
    fclose(f);
    return b;
}

static bool same_zcmp(const Buf *a, const uint8_t *b, size_t bn) {
    uLongf x = rd32le(a->p + 16), y = rd32le(b + 16);
    uint8_t *p = malloc(x), *q = malloc(y);
    bool ok = x == y && uncompress(p, &x, a->p + 0x80, a->n - 0x80) == Z_OK && uncompress(q, &y, b + 0x80, bn - 0x80) == Z_OK && !memcmp(p, q, x);
    free(p); free(q);
    return ok;
}

int main(int argc, char **argv) {
    size_t pn;
    uint8_t *pd = slurp(argv[1], &pn);
    Pack p;
    if (!pd || !pack_parse(&p, pd, pn)) { puts("bad pack"); return 2; }
    Theme th;
    size_t tn;
    uint8_t *td = argc > 4 ? slurp(argv[4], &tn) : NULL;
    const char *bad = "missing file";
    bool only = !strcmp(argv[3], "-");
    if (argc > 4 && (!td || !theme_parse(&th, td, tn, &bad))) { printf("theme: %s\n", bad); return only ? 0 : 2; }
    int pass = 0, fail = 0;
    for (uint32_t i = 0; i < p.count; i++) {
        char path[512];
        size_t sn, en;
        snprintf(path, sizeof path, "%s/%s", argv[2], p.t[i].path);
        uint8_t *s = slurp(path, &sn);
        snprintf(path, sizeof path, "%s/%s", argv[3], p.t[i].path);
        uint8_t *e = slurp(path, &en);
        Buf out = {0};
        const char *why = "missing file";
        bool ok = s && (e || only) && pack_build(&p.t[i], td ? &th : NULL, s, sn, sha1, &out, &why);
        if (only) { ok ? pass++ : fail++; buf_free(&out); free(s); free(e); continue; }
        // ZCMP output is recompressed by this zlib: compare what is inside
        bool same = ok && (p.t[i].kind == KIND_ZCMP ? same_zcmp(&out, e, en) : out.n == en && !memcmp(out.p, e, en));
        if (!same) printf("FAIL %s: %s\n", p.t[i].path, ok ? "bytes differ" : why);
        same ? pass++ : fail++;
        buf_free(&out); free(s); free(e);
    }
    printf("pass %d  fail %d  (of %u)\n", pass, fail, p.count);
    pack_free(&p);
    free(td); free(pd);
    return only ? 0 : fail != 0;
}
