// See usb_mtp.h. The order of the usb:ds calls follows libnx's usb_comms.c.
#include <malloc.h>
#include <stdlib.h>
#include <string.h>
#include <sys/statvfs.h>
#include "usb_mtp.h"
#include "core/mtp.h"
#include <stdio.h>

#define BUFFER 0x10000
#define TICK 100000000ull                        // ns between looks at the stop flag and the cable

static struct {
    Thread thread;
    Mutex lock;
    UsbMtpInfo info;
    volatile bool stop;
    bool running;
    char root[64], version[16];
    UsbDsInterface *iface;
    UsbDsEndpoint *in, *out, *event;
    uint8_t *buf_in, *buf_out;                   // page-aligned, as usb:ds wants them
} g;

static bool configured(void) { UsbState s; return R_SUCCEEDED(usbDsGetState(&s)) && s == UsbState_Configured; }

// A computer that saves power suspends the port: still the same connection.
static bool attached(void) { UsbState s; return R_SUCCEEDED(usbDsGetState(&s)) && (s == UsbState_Configured || s == UsbState_Suspended); }

// One buffer over an endpoint; bytes done, or -1 (stopped, cable out, error).
static int transfer(UsbDsEndpoint *ep, uint8_t *buf, size_t n) {
    u32 urb, done = 0;
    UsbDsReportData report;
    if (g.stop || !attached()) return -1;
    if (R_FAILED(usbDsEndpoint_PostBufferAsync(ep, buf, n, &urb))) return -1;
    bool given_up = false;
    while (R_FAILED(eventWait(&ep->CompletionEvent, TICK))) {
        if (given_up) return -1;                             // cancelled, and still no answer
        if (!g.stop && attached()) continue;
        usbDsEndpoint_Cancel(ep);
        given_up = true;
    }
    eventClear(&ep->CompletionEvent);
    if (R_FAILED(usbDsEndpoint_GetReportData(ep, &report)) || R_FAILED(usbDsParseReportData(&report, urb, NULL, &done))) return -1;
    return given_up ? -1 : (int)done;
}

static int do_recv(void *ctx, uint8_t *d, int cap) {
    int n = transfer(g.out, g.buf_out, cap < BUFFER ? cap : BUFFER);
    if (n > cap) n = cap;
    if (n > 0) memcpy(d, g.buf_out, n);
    return n;
}

static bool do_send(void *ctx, const uint8_t *d, size_t n) {
    for (size_t o = 0; o < n;) {
        size_t k = n - o < BUFFER ? n - o : BUFFER;
        bool last = o + k == n;
        memcpy(g.buf_in, d + o, k);
        usbDsEndpoint_SetZlt(g.in, last);                    // a full last packet is followed by an empty one
        if (transfer(g.in, g.buf_in, k) != (int)k) return false;
        o += k;
    }
    return true;
}

static uint64_t do_space(void *ctx, bool all) {
    struct statvfs v;
    char path[72];
    snprintf(path, sizeof path, "%s/", g.root);
    if (statvfs(path, &v)) return 0;
    return (uint64_t)(all ? v.f_blocks : v.f_bfree) * v.f_frsize;
}

static void do_received(void *ctx, const char *file, const char *theme, const char *why) {
    mutexLock(&g.lock);
    if (why) g.info.refused++;
    else { g.info.received++; snprintf(g.info.file, sizeof g.info.file, "%s", file); }
    snprintf(g.info.last, sizeof g.info.last, "%s", why || !theme[0] ? file : theme);
    snprintf(g.info.why, sizeof g.info.why, "%s", why ? why : "");
    mutexUnlock(&g.lock);
}
static void do_removed(void *ctx, const char *file) { mutexLock(&g.lock); g.info.removed++; mutexUnlock(&g.lock); }

static void set_state(UsbMtpState s) { mutexLock(&g.lock); g.info.state = s; mutexUnlock(&g.lock); }

static void run(void *arg) {
    MtpHost h = {NULL, do_recv, do_send, g.root, g.version, do_space, do_received, do_removed};
    while (!g.stop) {
        if (!configured()) { set_state(USB_WAITING); svcSleepThread(TICK); continue; }
        set_state(USB_CONNECTED);
        mtp_serve(&h);
    }
}

#define TRY(x) do { rc = (x); if (R_FAILED(rc)) return rc; } while (0)

static Result describe(void) {
    Result rc;
    u8 maker, product, serial;
    static const u16 LANGS[] = {0x0409};
    TRY(usbDsAddUsbLanguageStringDescriptor(NULL, LANGS, 1));
    TRY(usbDsAddUsbStringDescriptor(&maker, "Gen2 UI"));
    TRY(usbDsAddUsbStringDescriptor(&product, "Gen2 Installer"));
    TRY(usbDsAddUsbStringDescriptor(&serial, "GEN2UI0001"));
    struct usb_device_descriptor dev = {
        .bLength = USB_DT_DEVICE_SIZE, .bDescriptorType = USB_DT_DEVICE, .bcdUSB = 0x0110, .bMaxPacketSize0 = 0x40,
        .idVendor = 0x057e, .idProduct = 0x201d,             // known to libmtp as this console's MTP mode
        .bcdDevice = 0x0100, .iManufacturer = maker, .iProduct = product, .iSerialNumber = serial, .bNumConfigurations = 1};
    TRY(usbDsSetUsbDeviceDescriptor(UsbDeviceSpeed_Full, &dev));
    dev.bcdUSB = 0x0200;
    TRY(usbDsSetUsbDeviceDescriptor(UsbDeviceSpeed_High, &dev));
    dev.bcdUSB = 0x0300; dev.bMaxPacketSize0 = 9;
    TRY(usbDsSetUsbDeviceDescriptor(UsbDeviceSpeed_Super, &dev));
    static const u8 BOS[0x16] = {5, USB_DT_BOS, 0x16, 0, 2,
                                 7, USB_DT_DEVICE_CAPABILITY, 2, 2, 0, 0, 0,
                                 10, USB_DT_DEVICE_CAPABILITY, 3, 0, 0x0e, 0, 3, 0, 0, 0};
    TRY(usbDsSetBinaryObjectStore(BOS, sizeof BOS));
    TRY(usbDsRegisterInterface(&g.iface));

    u8 nr = g.iface->interface_index;
    struct usb_interface_descriptor id = {
        .bLength = USB_DT_INTERFACE_SIZE, .bDescriptorType = USB_DT_INTERFACE, .bInterfaceNumber = nr, .bNumEndpoints = 3,
        .bInterfaceClass = 6, .bInterfaceSubClass = 1, .bInterfaceProtocol = 1};
    struct usb_endpoint_descriptor ep[3] = {
        {.bLength = USB_DT_ENDPOINT_SIZE, .bDescriptorType = USB_DT_ENDPOINT, .bEndpointAddress = USB_ENDPOINT_IN + nr + 1, .bmAttributes = USB_TRANSFER_TYPE_BULK},
        {.bLength = USB_DT_ENDPOINT_SIZE, .bDescriptorType = USB_DT_ENDPOINT, .bEndpointAddress = USB_ENDPOINT_OUT + nr + 1, .bmAttributes = USB_TRANSFER_TYPE_BULK},
        // for events; none are sent, but computers expect the endpoint
        {.bLength = USB_DT_ENDPOINT_SIZE, .bDescriptorType = USB_DT_ENDPOINT, .bEndpointAddress = USB_ENDPOINT_IN + nr + 2, .bmAttributes = USB_TRANSFER_TYPE_INTERRUPT,
         .wMaxPacketSize = 0x18, .bInterval = 6}};
    static const struct { UsbDeviceSpeed speed; u16 packet; } SPEEDS[] = {{UsbDeviceSpeed_Full, 0x40}, {UsbDeviceSpeed_High, 0x200}, {UsbDeviceSpeed_Super, 0x400}};
    for (int s = 0; s < 3; s++) {
        ep[0].wMaxPacketSize = ep[1].wMaxPacketSize = SPEEDS[s].packet;
        TRY(usbDsInterface_AppendConfigurationData(g.iface, SPEEDS[s].speed, &id, USB_DT_INTERFACE_SIZE));
        for (int k = 0; k < 3; k++) {
            TRY(usbDsInterface_AppendConfigurationData(g.iface, SPEEDS[s].speed, &ep[k], USB_DT_ENDPOINT_SIZE));
            struct usb_ss_endpoint_companion_descriptor more = {
                .bLength = USB_DT_SS_ENDPOINT_COMPANION_SIZE, .bDescriptorType = USB_DT_SS_ENDPOINT_COMPANION,
                .bMaxBurst = k < 2 ? 0x0f : 0, .wBytesPerInterval = k < 2 ? 0 : 0x18};
            if (s == 2) TRY(usbDsInterface_AppendConfigurationData(g.iface, SPEEDS[s].speed, &more, USB_DT_SS_ENDPOINT_COMPANION_SIZE));
        }
    }
    TRY(usbDsInterface_RegisterEndpoint(g.iface, &g.in, ep[0].bEndpointAddress));
    TRY(usbDsInterface_RegisterEndpoint(g.iface, &g.out, ep[1].bEndpointAddress));
    TRY(usbDsInterface_RegisterEndpoint(g.iface, &g.event, ep[2].bEndpointAddress));
    TRY(usbDsInterface_EnableInterface(g.iface));
    return usbDsEnable();
}

static void clean(void) {
    usbDsExit();
    free(g.buf_in); free(g.buf_out);
    g.buf_in = g.buf_out = NULL;
}

Result usb_mtp_start(const char *root, const char *version) {
    if (g.running) return 0;
    memset(&g, 0, sizeof g);
    mutexInit(&g.lock);
    snprintf(g.root, sizeof g.root, "%s", root);
    snprintf(g.version, sizeof g.version, "%s", version);
    g.info.state = USB_FAILED;
    Result rc = usbDsInitialize();
    if (R_FAILED(rc)) return rc;
    g.buf_in = memalign(0x1000, BUFFER); g.buf_out = memalign(0x1000, BUFFER);
    rc = g.buf_in && g.buf_out ? describe() : MAKERESULT(Module_Libnx, LibnxError_OutOfMemory);
    if (R_SUCCEEDED(rc)) rc = threadCreate(&g.thread, run, NULL, NULL, 0x20000, 0x2c, -2);
    if (R_SUCCEEDED(rc)) {
        g.info.state = USB_WAITING;
        rc = threadStart(&g.thread);
        if (R_FAILED(rc)) threadClose(&g.thread);
    }
    if (R_FAILED(rc)) { g.info.state = USB_FAILED; clean(); return rc; }
    g.running = true;
    return 0;
}

void usb_mtp_info(UsbMtpInfo *out) {
    mutexLock(&g.lock);
    *out = g.info;
    mutexUnlock(&g.lock);
}

void usb_mtp_stop(void) {
    if (!g.running) return;
    g.stop = true;
    threadWaitForExit(&g.thread);
    threadClose(&g.thread);
    clean();
    g.running = false;
    g.info.state = USB_OFF;
}
