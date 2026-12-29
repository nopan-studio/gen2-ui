// The console's side of core/lan.h: its own thread, the console's address and name.
#pragma once
#include <switch.h>

typedef struct {
    bool failed;                             // no sockets, or the port is taken
    char address[16];                        // "192.168.1.20", "" while there is no network
    int received, refused;                   // since the start
    char last[128], why[96];                 // as in UsbMtpInfo
    char file[64];
} LanInfo;

Result lan_start(const char *root, const char *version);
void lan_info(LanInfo *out);
void lan_stop(void);                         // waits until the current connection is closed
