// What the installer shows, drawn in the successor's System Settings style. Pure drawing from a
// View (no libnx), so tests/host_ui.c can render every screen to PNG on a PC.
#pragma once
#ifndef APP_VERSION                      // set by the Makefile (APP_VERSION, also the hbmenu version)
#error "APP_VERSION not defined"
#endif
#include <stdbool.h>
#include <stddef.h>
#include "core/library.h"
#include "core/ns2.h"
#include "core/parts.h"

typedef enum {
    S_MAIN, S_THEMES, S_BACKUPS, S_PARTS,                    // list screens
    S_RECEIVE,
    S_CONFIRM_INSTALL, S_CONFIRM_REMOVE, S_CONFIRM_RESTORE, S_CONFIRM_DELETE, S_CONFIRM_THEME_DELETE,   // two-button dialogs
    S_PROGRESS, S_RESTART, S_ERROR, S_INFO, S_ABOUT, S_LANG, S_DISCLAIMER          // one-button dialogs (S_INFO: a note on the parts screen)
} Screen;

// Every row opens the next step (a screen or a confirmation); About is Y, Exit is +.
enum { MAIN_THEMES, MAIN_RECEIVE, MAIN_RESTORE, MAIN_REMOVE, MAIN_COUNT };
// rows of the parts screen besides the parts themselves
enum { ITEM_NS2 = 100, ITEM_INSTALL = 101 };
enum { RX_WAITING, RX_CONNECTED, RX_FAILED };
enum { STATE_SHOWN_NONE, STATE_SHOWN_BASIC, STATE_SHOWN_OTHER };

typedef struct {
    Screen screen;
    int sel;                         // main menu item
    int backup_sel, nbackups;
    const char (*backups)[32];       // "YYYYMMDD-HHMMSS", newest first
    const char (*backup_fw)[16];     // system version each backup was made on ("" = not recorded)
    const Library *lib;              // saved themes; the themes screen lists the standard look, then these
    int tsel;                        // themes screen row (0 = the standard look)
    const char *installed;           // file of the installed theme ("" = the standard look, or nothing installed)
    int rx, rx_got;                  // receive screen: RX_*, how many files came
    const char *rx_address;          // the console's on the network, "" without one
    bool rx_net_failed;
    const char *rx_last, *rx_why;    // the last file, and why it was refused (NULL or "" when it was not)
    bool from_parts;                 // the install dialog was opened on the parts screen, not on the themes
    int dsel;                        // dialog button: 0 = cancel (left), 1 = confirm (right)
    const char *fw;                  // "23.5.0"
    bool fw_ok;
    int state;                       // STATE_SHOWN_*
    const char *message;             // dialog / error text ('\n' separated)
    bool fatal;                      // error dialog closes the app
    const char *ptitle, *pwhat;      // progress
    int pdone, ptotal;
    uint32_t parts;                  // parts screen: chosen parts (PART_BIT)
    int psel;                        // parts screen row (screens_parts_item maps it)
    bool pro;                        // sdmc:/switch/gen2/ns2 exists: Pro rows are shown (only then)
    bool pro_ok;                     // and every file passed the check (else one status row)
    const Ns2Report *ns2;
    bool light;                      // the console's light theme
    unsigned frame;                  // animation clock (60 per second)
    int lang_choice;                 // 0 = same as the console, else Lang + 1
    int lang_system;                 // Lang of the console's system language
    int lsel;                        // language picker row (0 = same as the console)
    bool splash;                     // start-up: the progress screen is the splash (logo, name, version)
} View;

void screens_draw(const View *v);
// The check of sdmc:/switch/gen2/ns2 as dialog text (one line per file).
void screens_ns2_text(const View *v, char *out, size_t n);
// Touch: index of the list item or dialog button under (x, y), or -1.
int screens_hit(const View *v, int x, int y);
// Name shown for the chosen theme (themes screen row).
const char *screens_theme_name(const View *v);
// Parts screen rows: the layout parts, the Pro parts (or a status row) when v->pro, Install.
int screens_parts_count(const View *v);
int screens_parts_item(const View *v, int row);   // PART_* or ITEM_*
// Screen a dialog sits on.
Screen screens_under(const View *v, Screen s);
#define LANG_ROWS 6                      // language picker: same as the console, English, 简体中文, 日本語, Deutsch, Français
