// SHA-1 for the host tests (the console has it in hardware).
#pragma once
#include <stdint.h>
#include <string.h>
static void sha1(void *dst, const void *src, size_t n) {
    uint32_t h[5] = {0x67452301, 0xefcdab89, 0x98badcfe, 0x10325476, 0xc3d2e1f0};
    const uint8_t *p = src;
    uint8_t tail[128] = {0};
    size_t rest = n % 64, tn = rest < 56 ? 64 : 128, blocks = n / 64;
    if (rest) memcpy(tail, p + n - rest, rest);
    tail[rest] = 0x80;
    for (int i = 0; i < 8; i++) tail[tn - 1 - i] = (uint8_t)((uint64_t)n * 8 >> 8 * i);
    for (size_t b = 0; b < blocks + tn / 64; b++) {
        const uint8_t *q = b < blocks ? p + 64 * b : tail + 64 * (b - blocks);
        uint32_t w[80], v[5];
        for (int i = 0; i < 16; i++) w[i] = (uint32_t)q[4 * i] << 24 | q[4 * i + 1] << 16 | q[4 * i + 2] << 8 | q[4 * i + 3];
        for (int i = 16; i < 80; i++) { uint32_t x = w[i - 3] ^ w[i - 8] ^ w[i - 14] ^ w[i - 16]; w[i] = x << 1 | x >> 31; }
        memcpy(v, h, sizeof v);
        for (int i = 0; i < 80; i++) {
            uint32_t f = i < 20 ? ((v[1] & v[2]) | (~v[1] & v[3])) + 0x5a827999 : i < 40 ? (v[1] ^ v[2] ^ v[3]) + 0x6ed9eba1
                       : i < 60 ? ((v[1] & v[2]) | (v[1] & v[3]) | (v[2] & v[3])) + 0x8f1bbcdc : (v[1] ^ v[2] ^ v[3]) + 0xca62c1d6;
            uint32_t t = (v[0] << 5 | v[0] >> 27) + f + v[4] + w[i];
            v[4] = v[3]; v[3] = v[2]; v[2] = v[1] << 30 | v[1] >> 2; v[1] = v[0]; v[0] = t;
        }
        for (int i = 0; i < 5; i++) h[i] += v[i];
    }
    for (int i = 0; i < 20; i++) ((uint8_t *)dst)[i] = (uint8_t)(h[i / 4] >> (24 - 8 * (i % 4)));
}
