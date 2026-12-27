// See lan.h. One request per connection, one connection at a time.
#include <arpa/inet.h>
#include <errno.h>
#include <fcntl.h>
#include <netinet/in.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/socket.h>
#include <unistd.h>
#include "lan.h"
#include "library.h"

#define TICK 100                                 // ms between looks at stopped()
#define PATIENCE 50                              // ticks without a byte before a connection is dropped
#define LONGEST 1200                             // ticks one connection may take at all
#define HEAD 2048

typedef struct { const LanHost *h; int s, left; } Conn;

// Waits until the socket is ready; false: stopped, too slow or broken.
static bool ready(Conn *c, short what) {
    for (int i = 0; i < PATIENCE && c->left > 0; i++) {
        struct pollfd p = {c->s, what, 0};
        int r = poll(&p, 1, TICK);
        if (r > 0) return p.revents & (what | POLLHUP);
        if (r < 0 && errno != EINTR) return false;
        c->left--;
        if (c->h->stopped(c->h->ctx)) return false;
    }
    return false;
}

static int take(Conn *c, void *d, size_t n) {    // bytes, 0 at the end, -1
    for (;;) {
        if (!ready(c, POLLIN)) return -1;
        ssize_t r = recv(c->s, d, n, 0);
        if (r >= 0) return (int)r;
        if (errno != EAGAIN && errno != EWOULDBLOCK && errno != EINTR) return -1;
    }
}

static void give(Conn *c, const char *d, size_t n) {
    while (n) {
        if (!ready(c, POLLOUT)) return;
        ssize_t r = send(c->s, d, n, MSG_NOSIGNAL);
        if (r < 0 && (errno == EAGAIN || errno == EWOULDBLOCK || errno == EINTR)) continue;
        if (r <= 0) return;
        d += r; n -= r;
    }
}

static void answer(Conn *c, const char *status, const char *json) {
    char out[HEAD];
    int n = snprintf(out, sizeof out, "HTTP/1.1 %s\r\nContent-Type: application/json\r\nContent-Length: %d\r\nConnection: close\r\n\r\n%s",
                     status, (int)strlen(json), json);
    give(c, out, n);
}

static void quoted(char *out, size_t cap, const char *s) {      // text for JSON, without what needs care
    size_t o = 0;
    for (; *s && o + 1 < cap; s++) if ((unsigned char)*s >= 32 && *s != '"' && *s != '\\') out[o++] = *s;
    out[o] = 0;
}

static void refuse(Conn *c, const char *status, const char *why) {
    char json[256];
    snprintf(json, sizeof json, "{\"error\": \"%s\"}", why);
    answer(c, status, json);
}

static void take_theme(Conn *c, const char *file, const char *length, const uint8_t *have, size_t nhave) {
    const char *why = NULL;
    char *end = NULL;
    unsigned long n = length && *length >= '0' && *length <= '9' ? strtoul(length, &end, 10) : 0;
    if (!end || (*end && *end != '\r')) { refuse(c, "411 Length Required", "no length"); return; }
    if (n > THEME_MAX_SIZE) { refuse(c, "413 Content Too Large", "too large"); return; }
    if (!theme_file_ok(file)) { refuse(c, "400 Bad Request", "bad file name"); return; }
    uint8_t *d = malloc(n ? n : 1);
    if (!d) { refuse(c, "507 Insufficient Storage", "out of memory"); return; }
    size_t got = nhave < n ? nhave : n;
    memcpy(d, have, got);
    while (got < n) {
        int r = take(c, d + got, n - got);
        if (r <= 0) { free(d); return; }                        // cut off: nothing is kept
        got += r;
    }
    Theme t;
    char name[sizeof t.name] = "";
    if (library_store(c->h->root, file, d, n, &why) && theme_parse(&t, d, n, &why)) snprintf(name, sizeof name, "%s", t.name);
    free(d);
    c->h->received(c->h->ctx, file, name, why);
    if (why) refuse(c, "400 Bad Request", why);
    else answer(c, "200 OK", "{\"ok\": true}");
}

static void request(Conn *c) {
    char head[HEAD + 1];
    size_t n = 0;
    char *body = NULL;
    while (!body) {
        if (n == HEAD) { refuse(c, "431 Request Header Fields Too Large", "too long"); return; }
        int r = take(c, head + n, HEAD - n);
        if (r <= 0) return;
        n += r; head[n] = 0;
        body = strstr(head, "\r\n\r\n");
        if (!body && memchr(head, 0, n)) return;               // not text
    }
    body += 4;
    size_t nbody = n - (body - head);
    const char *length = NULL;
    for (char *l = strstr(head, "\r\n"); l && l + 2 < body - 2; l = strstr(l + 2, "\r\n"))
        if (!strncasecmp(l + 2, "Content-Length:", 15)) { length = l + 17; while (*length == ' ') length++; }
    char *path = strchr(head, ' '), *end = path ? strpbrk(path + 1, " \r") : NULL;
    if (!end) return;
    *path++ = 0; *end = 0;
    if (!strcmp(head, "GET") && !strcmp(path, "/")) {
        char name[96], json[256];
        quoted(name, sizeof name, c->h->name);
        snprintf(json, sizeof json, "{\"app\": \"gen2-installer\", \"version\": \"%s\", \"name\": \"%s\"}", c->h->version, name);
        answer(c, "200 OK", json);
    } else if (!strcmp(head, "PUT") && !strncmp(path, "/themes/", 8)) {
        take_theme(c, path + 8, length, (const uint8_t *)body, nbody);
    } else {
        refuse(c, "404 Not Found", "not found");
    }
}

static int open_port(int kind) {
    int s = socket(AF_INET, kind, 0), on = 1;
    if (s < 0) return -1;
    struct sockaddr_in a = {.sin_family = AF_INET, .sin_port = htons(LAN_PORT), .sin_addr.s_addr = htonl(INADDR_ANY)};
    setsockopt(s, SOL_SOCKET, SO_REUSEADDR, &on, sizeof on);
    if (bind(s, (struct sockaddr *)&a, sizeof a) || (kind == SOCK_STREAM && listen(s, 4))) { close(s); return -1; }
    fcntl(s, F_SETFL, fcntl(s, F_GETFL, 0) | O_NONBLOCK);
    return s;
}

static void answer_search(const LanHost *h, int s) {
    char ask[64], say[128];
    struct sockaddr_in from;
    socklen_t len = sizeof from;
    ssize_t n = recvfrom(s, ask, sizeof ask, 0, (struct sockaddr *)&from, &len);
    if (n != sizeof LAN_ASK - 1 || memcmp(ask, LAN_ASK, n)) return;
    int k = snprintf(say, sizeof say, LAN_ASK " %.96s", h->name);
    sendto(s, say, k, 0, (struct sockaddr *)&from, len);
}

bool lan_serve(const LanHost *h) {
    int tcp = open_port(SOCK_STREAM), udp = open_port(SOCK_DGRAM);
    bool ok = tcp >= 0 && udp >= 0, stop = false;
    while (ok && !(stop = h->stopped(h->ctx))) {
        struct pollfd p[2] = {{tcp, POLLIN, 0}, {udp, POLLIN, 0}};
        int r = poll(p, 2, TICK);
        if (r < 0 && errno != EINTR) ok = false;
        if (r <= 0) continue;
        if ((p[0].revents | p[1].revents) & (POLLERR | POLLHUP | POLLNVAL)) ok = false;
        if (p[1].revents & POLLIN) answer_search(h, udp);
        if (p[0].revents & POLLIN) {
            Conn c = {h, accept(tcp, NULL, NULL), LONGEST};
            if (c.s < 0) continue;
            fcntl(c.s, F_SETFL, fcntl(c.s, F_GETFL, 0) | O_NONBLOCK);
            request(&c);
            shutdown(c.s, SHUT_WR);                             // let the answer arrive, for a second at most
            c.left = 10;
            char rest[1024];
            for (int i = 0; i < 64 && ready(&c, POLLIN) && recv(c.s, rest, sizeof rest, 0) > 0; i++) {}
            close(c.s);
        }
    }
    if (tcp >= 0) close(tcp);
    if (udp >= 0) close(udp);
    return stop;
}
