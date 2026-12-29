#include <arpa/inet.h>
#include <sys/socket.h>
#include <stdio.h>
#include <string.h>
#include "core/lan.h"
#include "net_lan.h"

static struct {
    Thread thread;
    Mutex lock;
    LanInfo info;
    volatile bool stop;
    bool running;
    char root[64], version[16], name[96];
    u64 looked;                                  // when the address was last asked for
} g;

static void look_up_address(void) {              // the network can come and go while the screen is open
    u64 now = armGetSystemTick();
    if (g.looked && armTicksToNs(now - g.looked) < 1000000000ull) return;
    g.looked = now;
    u32 ip = 0;
    char text[16] = "";
    if (R_SUCCEEDED(nifmGetCurrentIpAddress(&ip)) && ip) {
        struct in_addr a = {.s_addr = ip};       // already in network order
        inet_ntop(AF_INET, &a, text, sizeof text);
    }
    mutexLock(&g.lock);
    memcpy(g.info.address, text, sizeof text);
    mutexUnlock(&g.lock);
}

static bool stopped(void *ctx) { look_up_address(); return g.stop; }

static void received(void *ctx, const char *file, const char *theme, const char *why) {
    mutexLock(&g.lock);
    if (why) g.info.refused++;
    else { g.info.received++; snprintf(g.info.file, sizeof g.info.file, "%s", file); }
    snprintf(g.info.last, sizeof g.info.last, "%s", why || !theme[0] ? file : theme);
    snprintf(g.info.why, sizeof g.info.why, "%s", why ? why : "");
    mutexUnlock(&g.lock);
}

static void run(void *arg) {
    LanHost h = {g.root, g.version, g.name, NULL, stopped, received};
    while (!stopped(NULL)) {
        bool ok = g.info.address[0] && lan_serve(&h);
        mutexLock(&g.lock);
        g.info.failed = !ok && g.info.address[0];
        mutexUnlock(&g.lock);
        if (!ok) svcSleepThread(200000000ull);
    }
}

Result lan_start(const char *root, const char *version) {
    if (g.running) return 0;
    memset(&g, 0, sizeof g);
    mutexInit(&g.lock);
    snprintf(g.root, sizeof g.root, "%s", root);
    snprintf(g.version, sizeof g.version, "%s", version);
    snprintf(g.name, sizeof g.name, "Switch");
    if (R_SUCCEEDED(setsysInitialize())) {
        SetSysDeviceNickName nick;
        if (R_SUCCEEDED(setsysGetDeviceNickname(&nick)) && nick.nickname[0]) snprintf(g.name, sizeof g.name, "%.95s", nick.nickname);
        setsysExit();
    }
    Result rc = nifmInitialize(NifmServiceType_User);
    if (R_SUCCEEDED(rc)) {
        rc = socketInitializeDefault();
        if (R_SUCCEEDED(rc)) {
            rc = threadCreate(&g.thread, run, NULL, NULL, 0x20000, 0x2c, -2);
            if (R_SUCCEEDED(rc)) {
                rc = threadStart(&g.thread);
                if (R_FAILED(rc)) threadClose(&g.thread);
            }
            if (R_FAILED(rc)) socketExit();
        }
        if (R_FAILED(rc)) nifmExit();
    }
    g.info.failed = R_FAILED(rc);
    g.running = R_SUCCEEDED(rc);
    return rc;
}

void lan_info(LanInfo *out) {
    mutexLock(&g.lock);                          // also after a failed start, which leaves .failed
    *out = g.info;
    mutexUnlock(&g.lock);
}

void lan_stop(void) {
    if (!g.running) return;
    g.stop = true;
    threadWaitForExit(&g.thread);
    threadClose(&g.thread);
    socketExit();
    nifmExit();
    g.running = false;
}
