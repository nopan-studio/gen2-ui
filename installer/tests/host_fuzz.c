// Damaged theme files must be refused or build something, never crash. Build it with
// SAN="-fsanitize=address,undefined".  usage: host_fuzz <pack> <stock-romfs> <rounds> <theme.g2t>...
#include <stdio.h>
#include <stdlib.h>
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

int main(int argc, char **argv) {
    size_t pn, tn, sn[64];
    uint8_t *pd = slurp(argv[1], &pn), *stock[64] = {0};
    Pack p;
    if (!pd || !pack_parse(&p, pd, pn)) return 2;
    int pick[8], np = 0, taken = 0, built = 0, refused = 0;
    for (uint32_t i = 0; i < p.count && i < 64 && np < 8; i++) {
        if (!strstr(p.t[i].path, "ResidentMenu") && !strstr(p.t[i].path, "MiniSet") && !strstr(p.t[i].path, "ColorTable") && p.t[i].kind != KIND_ZCMP) continue;
        char path[512];
        snprintf(path, sizeof path, "%s/%s", argv[2], p.t[i].path);
        if ((stock[i] = slurp(path, &sn[i]))) pick[np++] = i;
    }
    srand(1);
    for (int r = 0; r < atoi(argv[3]); r++) {
        uint8_t *file = slurp(argv[4 + r % (argc - 4)], &tn);
        if (!file) return 2;
        size_t n = rand() % 8 ? tn : 16 + rand() % (tn - 16);
        uint8_t *d = malloc(n);                              // its own block, so reading past it is seen
        memcpy(d, file, n);
        free(file);
        for (int k = rand() % 4; k >= 0; k--) {
            size_t o = 16;                                   // half of the changes near the start of a chunk
            for (int j = rand() % 12; j && o + 8 < n; j--) o += 8 + (size_t)rd32le(d + o + 4);
            if (o + 64 > n || rand() % 2) o = 16 + rand() % (n - 16);
            else o += rand() % 64;
            d[o] = rand() % 3 ? rand() : 0xff;
        }
        wr32le(d + 8, (uint32_t)(n - 16)); wr32le(d + 12, crc32(0, d + 16, n - 16));
        Theme t;
        const char *why = "";
        if (theme_parse(&t, d, n, &why)) {
            taken++;
            int i = pick[rand() % np];
            Buf out = {0};
            pack_build(&p.t[i], &t, stock[i], sn[i], sha1, &out, &why) ? built++ : refused++;
            buf_free(&out);
        }
        free(d);
    }
    printf("%d files taken: %d built, %d refused while building\n", taken, built, refused);
    for (int i = 0; i < 64; i++) free(stock[i]);
    pack_free(&p); free(pd);
    return 0;
}
