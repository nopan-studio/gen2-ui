// The cable side of core/mtp.h: while started, a computer sees the themes folder as an MTP device.
// The work is done in its own thread, so the screen stays alive.
#pragma once
#include <switch.h>

typedef enum { USB_OFF, USB_WAITING, USB_CONNECTED, USB_FAILED } UsbMtpState;
typedef struct {
    UsbMtpState state;
    int received, refused, removed;          // since the start
    char last[128];                          // name of the last theme received, or file name of a refused one
    char why[96];                            // why the last one was refused ("" when it was not)
    char file[64];                           // file name of the last one received
} UsbMtpInfo;

Result usb_mtp_start(const char *root, const char *version);
void usb_mtp_info(UsbMtpInfo *out);
void usb_mtp_stop(void);                     // waits until a file being received is done
