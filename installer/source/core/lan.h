// Receiving themes over the local network: a small HTTP server for the app (gen2ui/lan.py), open only while the
// receive screen is. It can do two things: say who it is, and take a theme. No file can be read or removed.
//
//   GET /                      {"app": "gen2-installer", "version": "1.1.0", "name": "..."}
//   PUT /themes/<name>.g2t     200 {"ok": true}, or 4xx {"error": "why"}
//
// The app finds the console by a UDP broadcast of LAN_ASK to the same port; the answer is LAN_ASK, a space, the name.
// Plain sockets, so tests/host_lan.c runs the same code on a computer.
#pragma once
#include <stdbool.h>

#define LAN_PORT 47821
#define LAN_ASK "GEN2-INSTALLER 1"

typedef struct {
    const char *root, *version, *name;               // name: the console's own, UTF-8
    void *ctx;
    bool (*stopped)(void *ctx);                      // asked several times a second
    void (*received)(void *ctx, const char *file, const char *theme, const char *why);   // why: NULL, or why it was refused
} LanHost;

// Serves until stopped() says so (true), or until the network is gone or the port is taken (false).
bool lan_serve(const LanHost *h);
