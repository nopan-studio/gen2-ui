// The network side (core/lan.c) on a computer, for tests/test_lan.py: host_lan <folder as SD card>
// Prints a line per theme; ends when its input is closed.
#include <poll.h>
#include <stdio.h>
#include <unistd.h>
#include "../source/core/lan.h"

static bool stopped(void *ctx) {
    struct pollfd p = {0, POLLIN, 0};
    char c;
    return poll(&p, 1, 0) > 0 && read(0, &c, 1) <= 0;
}
static void received(void *ctx, const char *file, const char *theme, const char *why) {
    printf("%s | %s | %s\n", file, theme, why ? why : "ok");
    fflush(stdout);
}
int main(int argc, char **argv) {
    LanHost h = {argv[1], "9.9.9", "Test \"Switch\"", NULL, stopped, received};
    if (argc < 2) return 2;
    puts("up"); fflush(stdout);
    return lan_serve(&h) ? 0 : 1;
}
