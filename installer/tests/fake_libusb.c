// A libusb-1.0 with one device: this app's MTP responder (source/core/mtp.c), running in a thread. With it
// in LD_LIBRARY_PATH the real libmtp tools talk to the responder without a console (tests/test_mtp.sh).
// GEN2_SD is the folder used as the SD card. Packets are cut as on the cable.
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <libusb-1.0/libusb.h>
#include "../source/core/mtp.h"

#define PACKET 512
typedef struct Pk { struct Pk *next; int n; uint8_t d[PACKET]; } Pk;
typedef struct { Pk *first, *last; pthread_mutex_t mu; pthread_cond_t cv; bool closed; } Pipe;
static Pipe g_out = {.mu = PTHREAD_MUTEX_INITIALIZER, .cv = PTHREAD_COND_INITIALIZER};
static Pipe g_in = {.mu = PTHREAD_MUTEX_INITIALIZER, .cv = PTHREAD_COND_INITIALIZER};
static pthread_t g_thread;

static void push(Pipe *p, const uint8_t *d, int n) {
    Pk *k = calloc(1, sizeof *k);
    k->n = n; if (n) memcpy(k->d, d, n);
    pthread_mutex_lock(&p->mu);
    if (p->last) p->last->next = k; else p->first = k;
    p->last = k;
    pthread_cond_signal(&p->cv);
    pthread_mutex_unlock(&p->mu);
}
// Packets until one is not full or cap is reached; -1 closed, -2 no answer in time.
static int pull(Pipe *p, uint8_t *d, int cap, int seconds) {
    int n = 0;
    struct timespec t;
    clock_gettime(CLOCK_REALTIME, &t); t.tv_sec += seconds;
    pthread_mutex_lock(&p->mu);
    for (;;) {
        while (!p->first && !p->closed)
            if (seconds ? pthread_cond_timedwait(&p->cv, &p->mu, &t) : pthread_cond_wait(&p->cv, &p->mu)) { pthread_mutex_unlock(&p->mu); return -2; }
        if (!p->first) { pthread_mutex_unlock(&p->mu); return -1; }
        Pk *k = p->first;
        if (k->n > cap - n) { fprintf(stderr, "fake_libusb: a packet does not fit its buffer\n"); abort(); }
        p->first = k->next; if (!p->first) p->last = NULL;
        if (k->n) memcpy(d + n, k->d, k->n);
        n += k->n;
        bool end = k->n < PACKET || n == cap;
        free(k);
        if (end) break;
    }
    pthread_mutex_unlock(&p->mu);
    return n;
}

static int dev_recv(void *c, uint8_t *d, int cap) { return pull(&g_out, d, cap, 0); }
static bool dev_send(void *c, const uint8_t *d, size_t n) {
    for (size_t o = 0; o < n; o += PACKET) push(&g_in, d + o, n - o < PACKET ? (int)(n - o) : PACKET);
    if (n % PACKET == 0) push(&g_in, NULL, 0);
    return true;
}
static uint64_t dev_space(void *c, bool all) { return all ? 32ull << 30 : 8ull << 30; }
static void dev_got(void *c, const char *f, const char *t, const char *why) { fprintf(stderr, "[console] received %s = %s %s\n", f, t, why ? why : ""); }
static void dev_gone(void *c, const char *f) { fprintf(stderr, "[console] removed %s\n", f); }
static void *dev_main(void *a) {
    MtpHost h = {NULL, dev_recv, dev_send, getenv("GEN2_SD"), "1.0", dev_space, dev_got, dev_gone};
    mtp_serve(&h);
    return NULL;
}

struct libusb_device { int x; };
struct libusb_device_handle { int x; };
static struct libusb_device g_dev;
static struct libusb_device_handle g_handle;
static const struct libusb_endpoint_descriptor EP[3] = {
    {.bLength = 7, .bDescriptorType = 5, .bEndpointAddress = 0x81, .bmAttributes = 2, .wMaxPacketSize = PACKET},
    {.bLength = 7, .bDescriptorType = 5, .bEndpointAddress = 0x01, .bmAttributes = 2, .wMaxPacketSize = PACKET},
    {.bLength = 7, .bDescriptorType = 5, .bEndpointAddress = 0x82, .bmAttributes = 3, .wMaxPacketSize = 0x18, .bInterval = 6}};
static const struct libusb_interface_descriptor IFD = {.bLength = 9, .bDescriptorType = 4, .bNumEndpoints = 3, .bInterfaceClass = 6,
    .bInterfaceSubClass = 1, .bInterfaceProtocol = 1, .endpoint = EP};
static const struct libusb_interface IF = {&IFD, 1};
static struct libusb_config_descriptor CFG = {.bLength = 9, .bDescriptorType = 2, .bNumInterfaces = 1, .bConfigurationValue = 1, .interface = &IF};

int libusb_init(libusb_context **c) { if (c) *c = NULL; return 0; }
int libusb_init_context(libusb_context **c, const struct libusb_init_option *o, int n) { return libusb_init(c); }
void libusb_exit(libusb_context *c) {}
void libusb_set_debug(libusb_context *c, int l) {}
int libusb_set_option(libusb_context *c, enum libusb_option o, ...) { return 0; }
const char *libusb_error_name(int e) { return "error"; }
const char *libusb_strerror(int e) { return "error"; }
ssize_t libusb_get_device_list(libusb_context *c, libusb_device ***l) { *l = calloc(2, sizeof **l); (*l)[0] = &g_dev; return 1; }
void libusb_free_device_list(libusb_device **l, int u) { free(l); }
libusb_device *libusb_ref_device(libusb_device *d) { return d; }
void libusb_unref_device(libusb_device *d) {}
uint8_t libusb_get_bus_number(libusb_device *d) { return 1; }
uint8_t libusb_get_device_address(libusb_device *d) { return 7; }
libusb_device *libusb_get_device(libusb_device_handle *h) { return &g_dev; }
int libusb_get_device_descriptor(libusb_device *d, struct libusb_device_descriptor *o) {
    *o = (struct libusb_device_descriptor){.bLength = 18, .bDescriptorType = 1, .bcdUSB = 0x200, .bMaxPacketSize0 = 64, .idVendor = 0x057e,
        .idProduct = 0x201d, .bcdDevice = 0x100, .iManufacturer = 1, .iProduct = 2, .iSerialNumber = 3, .bNumConfigurations = 1};
    return 0;
}
int libusb_get_config_descriptor(libusb_device *d, uint8_t i, struct libusb_config_descriptor **c) { *c = &CFG; return 0; }
int libusb_get_active_config_descriptor(libusb_device *d, struct libusb_config_descriptor **c) { *c = &CFG; return 0; }
void libusb_free_config_descriptor(struct libusb_config_descriptor *c) {}
int libusb_open(libusb_device *d, libusb_device_handle **h) {
    static bool on;
    if (!on) { on = true; pthread_create(&g_thread, NULL, dev_main, NULL); }
    *h = &g_handle;
    return 0;
}
void libusb_close(libusb_device_handle *h) {}
int libusb_get_configuration(libusb_device_handle *h, int *c) { *c = 1; return 0; }
int libusb_set_configuration(libusb_device_handle *h, int c) { return 0; }
int libusb_kernel_driver_active(libusb_device_handle *h, int i) { return 0; }
int libusb_detach_kernel_driver(libusb_device_handle *h, int i) { return 0; }
int libusb_attach_kernel_driver(libusb_device_handle *h, int i) { return 0; }
int libusb_claim_interface(libusb_device_handle *h, int i) { return 0; }
int libusb_release_interface(libusb_device_handle *h, int i) { return 0; }
int libusb_set_interface_alt_setting(libusb_device_handle *h, int i, int a) { return 0; }
int libusb_clear_halt(libusb_device_handle *h, unsigned char e) { return 0; }
int libusb_reset_device(libusb_device_handle *h) { return 0; }
int libusb_get_string_descriptor_ascii(libusb_device_handle *h, uint8_t i, unsigned char *d, int n) { return snprintf((char *)d, n, "%s", i == 1 ? "Gen2 UI" : i == 2 ? "Gen2 Installer" : "GEN2UI0001"); }
int libusb_control_transfer(libusb_device_handle *h, uint8_t t, uint8_t r, uint16_t v, uint16_t i, unsigned char *d, uint16_t n, unsigned int ms) { return LIBUSB_ERROR_PIPE; }
int libusb_handle_events_timeout_completed(libusb_context *c, struct timeval *t, int *d) { return 0; }
int libusb_handle_events_timeout(libusb_context *c, struct timeval *t) { return 0; }
int libusb_handle_events_completed(libusb_context *c, int *d) { return 0; }
struct libusb_transfer *libusb_alloc_transfer(int n) { return calloc(1, sizeof(struct libusb_transfer)); }
void libusb_free_transfer(struct libusb_transfer *t) { free(t); }
int libusb_submit_transfer(struct libusb_transfer *t) { return LIBUSB_ERROR_NOT_SUPPORTED; }
int libusb_cancel_transfer(struct libusb_transfer *t) { return LIBUSB_ERROR_NOT_FOUND; }
int libusb_interrupt_transfer(libusb_device_handle *h, unsigned char e, unsigned char *d, int n, int *got, unsigned int ms) { *got = 0; return LIBUSB_ERROR_TIMEOUT; }
int libusb_bulk_transfer(libusb_device_handle *h, unsigned char e, unsigned char *d, int n, int *got, unsigned int ms) {
    if (e == 1) {
        for (int o = 0; o < n; o += PACKET) push(&g_out, d + o, n - o < PACKET ? n - o : PACKET);
        if (!n) push(&g_out, NULL, 0);
        *got = n;
        return 0;
    }
    int r = pull(&g_in, d, n, 5);
    *got = r > 0 ? r : 0;
    return r < 0 ? LIBUSB_ERROR_TIMEOUT : 0;
}
