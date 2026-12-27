// A computer that sends nonsense: the MTP responder must answer or stop, never crash or leave the themes
// folder. Build with SAN="-fsanitize=address,undefined".  usage: host_mtp <empty folder> <rounds> <theme.g2t>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../source/core/mtp.h"

static uint8_t *g_theme; static size_t g_n;
static int g_left, g_sent, g_ok, g_stored;
static uint32_t pick(void) {
    static const uint32_t V[] = {0, 1, 2, 3, 0x100, 0x101, 0x102, 0x10001, 0xffffffff, 0xfffffffe, 0xdc07, 0xdc41, 0xdc04, 0x3000, 0x3001, 0xc0, 0xff, 5000};
    return rand() % 12 ? V[rand() % 18] : (uint32_t)rand();
}
static int recv_(void *c, uint8_t *d, int cap) {
    static const uint16_t OPS[] = {0x1001, 0x1002, 0x1003, 0x1004, 0x1005, 0x1006, 0x1007, 0x1008, 0x1009, 0x100b, 0x100c, 0x100d, 0x9801, 0x9802, 0x9803, 0x9805, 0x1010};
    static int info, step;
    if (!g_left--) return -1;
    g_sent++;
    memset(d, 0, 64);
    if (g_sent % 40 == 1) { wr32le(d, 16); d[4] = 1; d[6] = 2; d[7] = 0x10; return 16; }     // open
    if (step == 0 && rand() % 4 == 0) step = 1;                                              // a file, mostly right
    if (step == 1) { step = 2; wr32le(d, 20); d[4] = 1; d[6] = 0x0c; d[7] = 0x10; wr32le(d + 12, 0x10001); wr32le(d + 16, rand() % 9 ? 3 : pick()); return 20; }
    if (step == 2) {
        static const char *const N[] = {"a.g2t", "b c.g2t", "../a.g2t", "x/y.g2t", ".g2t", "themes", "very-long-name-very-long-name-very-long-name-very-long-name-very.g2t", "A.G2T"};
        const char *s = N[rand() % 8];
        step = 3; info = 12 + 53 + 2 * (strlen(s) + 1);
        memset(d, 0, 1024);
        wr32le(d, rand() % 9 ? info : pick()); d[4] = 2;
        d[12 + 5] = 0x30; d[12 + 4] = rand() % 8 == 0; wr32le(d + 12 + 8, rand() % 9 ? g_n : pick());
        d[12 + 52] = rand() % 9 ? strlen(s) + 1 : rand();
        for (size_t i = 0; s[i]; i++) d[12 + 53 + 2 * i] = s[i];
        return rand() % 9 ? info : rand() % info;
    }
    if (step == 3) { step = 4; wr32le(d, 12); d[4] = 1; d[6] = 0x0d; d[7] = 0x10; return 12; }
    if (step == 4) {
        step = 0;
        size_t n = 12 + g_n;
        wr32le(d, rand() % 5 ? n : rand() % 2 ? 0xffffffff : n / 2); d[4] = 2;
        int k = n < (size_t)cap ? (int)n : cap;                                              // the test theme is small
        memcpy(d + 12, g_theme, k - 12);
        if (rand() % 3 == 0) d[12 + rand() % (k - 12)] ^= 1;
        return k;
    }
    if (rand() % 20 == 0) { for (int i = 0; i < 64; i++) d[i] = rand(); return rand() % 65; }
    d[0] = 32; d[4] = 1;
    uint16_t op = OPS[rand() % 17];
    d[6] = op; d[7] = op >> 8;
    for (int i = 0; i < 5; i++) wr32le(d + 12 + 4 * i, pick());
    return 32 - 4 * (rand() % 3 ? 0 : rand() % 6);
}
static bool send_(void *c, const uint8_t *d, size_t n) {
    if (n < 12 || rd32le(d) != n) { printf("bad length %zu\n", n); exit(1); }
    g_ok += rd16le(d + 4) == 3 && rd16le(d + 6) == 0x2001;
    return true;
}
static uint64_t space_(void *c, bool all) { return 1ull << 33; }
static void got_(void *c, const char *f, const char *t, const char *why) { g_stored += !why; }
int main(int argc, char **argv) {
    FILE *f = fopen(argv[3], "rb");
    g_theme = malloc(1 << 20); g_n = fread(g_theme, 1, 1 << 20, f); fclose(f);
    MtpHost h = {NULL, recv_, send_, argv[1], "1.0", space_, got_, NULL};
    for (int i = 0; i < atoi(argv[2]); i++) { srand(i); g_left = 300; mtp_serve(&h); }
    printf("%d transfers, %d good answers, %d themes stored\n", g_sent, g_ok, g_stored);
    free(g_theme);
}
