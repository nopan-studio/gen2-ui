// Puts start-up pictures on a folder as SD card (test_splash.py).
// usage: host_splash <root> <theme.g2t, or - for none> [vi's main NSO]
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "sha1.h"
#include "../source/core/splash.h"

static uint8_t *slurp(const char *path, size_t *n) {
    FILE *f = fopen(path, "rb");
    if (!f) return NULL;
    fseek(f, 0, SEEK_END); *n = ftell(f); fseek(f, 0, SEEK_SET);
    uint8_t *b = malloc(*n ? *n : 1);
    if (fread(b, 1, *n, f) != *n) { free(b); b = NULL; }
    fclose(f);
    return b;
}

static bool find(void *ctx, uint8_t id[32], uint32_t *offset) {
    size_t n;
    uint8_t *d = ctx ? slurp(ctx, &n) : NULL;
    bool ok = d && splash_find_logo(d, n, id, offset);
    free(d);
    return ok;
}

int main(int argc, char **argv) {
    Theme t;
    const char *why = "";
    size_t n;
    bool theme = strcmp(argv[2], "-");
    uint8_t *d = theme ? slurp(argv[2], &n) : NULL;
    if (theme && (!d || !theme_parse(&t, d, n, &why))) { printf("theme: %s\n", why); return 2; }
    printf("%u\n", (unsigned)splash_apply(argv[1], theme ? &t : NULL, sha1, find, argc > 3 ? argv[3] : NULL));
    free(d);
    return 0;
}
