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
    S_DETAILS,                                               // what is in the chosen theme, in DETAIL_PAGES pages
    S_RECEIVE,
    S_CONFIRM_INSTALL, S_CONFIRM_REMOVE, S_CONFIRM_RESTORE, S_CONFIRM_DELETE, S_CONFIRM_THEME_DELETE,   // two-button dialogs
    S_PROGRESS, S_RESTART, S_ERROR, S_INFO, S_ABOUT, S_LANG, S_DISCLAIMER          // one-button dialogs (S_INFO: a note on the screen `from`)
} Screen;

// Every row opens the next step (a screen or a confirmation); About is Y, Exit is +.
enum { MAIN_THEMES, MAIN_RECEIVE, MAIN_RESTORE, MAIN_REMOVE, MAIN_COUNT };
// rows of the parts screen besides the parts themselves
enum { ITEM_NS2 = 100, ITEM_INSTALL = 101 };
enum { PAGE_OVERVIEW, PAGE_HOME_LIGHT, PAGE_HOME_DARK, PAGE_SETTINGS, PAGE_DIALOG, DETAIL_PAGES };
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
    Screen from;                     // where the install dialog or the note was opened
    int page;                        // of S_DETAILS
    int top[S_PARTS + 1];            // first row shown in each list (screens_top)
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
    bool ask_startup;                // the install dialog has a switch for the start-up pictures (PART_STARTUP in parts)
    bool splash;                     // start-up: the progress screen is the splash (logo, name, version)
} View;

void screens_draw(const View *v);
// The check of sdmc:/switch/gen2/ns2 as dialog text (one line per file).
void screens_ns2_text(const View *v, char *out, size_t n);
// Touch: index of the list item or dialog button under (x, y), or -1.
int screens_hit(const View *v, int x, int y);
// Name shown for the chosen theme (themes screen row).
const char *screens_theme_name(const View *v);
// Does the chosen theme have start-up pictures?
bool screens_has_startup(const View *v);
// Parts screen rows: the layout parts, the start-up pictures when the theme has some, the Pro parts (or a status row) when v->pro, Install.
int screens_parts_count(const View *v);
int screens_parts_item(const View *v, int row);   // PART_* or ITEM_*
// The first row a list shows: the one it had, moved as little as needed to show the chosen row.
#define LIST_ROWS 7                      // rows on the screen
int screens_top(const View *v, Screen s);
// Touch: the button whose hint is under (x, y) ('A', 'X', '+', ...; '1'.. for a page of S_DETAILS), or 0.
char screens_hit_button(int x, int y);
// Name of the installed theme.
const char *screens_installed_name(const View *v);
// Screen a dialog sits on.
Screen screens_under(const View *v, Screen s);
#define LANG_ROWS 6                      // language picker: same as the console, English, 简体中文, 日本語, Deutsch, Français
