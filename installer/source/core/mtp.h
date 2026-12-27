// A small MTP device: it shows a computer an "SD Card" with one folder, switch/gen2/themes, and the theme
// files in it, nothing else of the card. The app on the computer finds the same path here as through any
// other MTP program, and Windows, macOS and Linux need no driver. Only the protocol: usb_mtp.c has the
// cable, tests/host_mtp.c a stand-in.
#pragma once
#include "library.h"

typedef struct {
    void *ctx;
    // One transfer from the computer, at most cap bytes (a multiple of 1024): its length, or -1 to stop.
    int (*recv)(void *ctx, uint8_t *d, int cap);
    // A whole transfer to the computer, ended by a short or empty packet. False to stop.
    bool (*send)(void *ctx, const uint8_t *d, size_t n);
    const char *root;                            // the SD card
    const char *version;                         // this app's
    uint64_t (*space)(void *ctx, bool all);      // bytes free / in all on the card
    // what happened, for the screen
    void (*received)(void *ctx, const char *file, const char *theme, const char *why);   // why: NULL, or why it was refused
    void (*removed)(void *ctx, const char *file);
} MtpHost;

void mtp_serve(const MtpHost *h);                // until recv or send ends it (cable out, stopped)
