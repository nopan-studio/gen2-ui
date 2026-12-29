// The themes on the SD card: .g2t files made by the editor (theme.h), in <root>/switch/gen2/themes, and the ones
// inside the app. One on the SD card replaces the app's with the same file name.
#pragma once
#include "install.h"
#include "theme.h"

#define THEMES_DIR DATA_DIR "/themes"
#define THEME_FILE_MAX 64                        // with the ending 0

typedef struct {
    char file[THEME_FILE_MAX];
    bool built_in;                               // inside the app: cannot be deleted
    uint32_t size;                               // of the file, in bytes
    const char *why;                             // NULL, or why it cannot be used (t.name is the file name then)
    Theme t;                                     // without the file's data: of its pointers only preview stays, a copy
    bool own_cursor;                             // what the pointers said
    uint16_t shapes;                             // a bit for each button with an icon of its own
    uint8_t splashes;                            // a bit for each start-up picture (SPLASH_*)
} LibTheme;

typedef struct { LibTheme *e; int n; unsigned serial; } Library;     // serial: another number after every load

extern const char *library_built_in;             // the folder of the app's own themes, NULL: none

// A name a theme file may have: letters, digits, spaces and ._-() with the ending .g2t.
bool theme_file_ok(const char *name);
void library_load(Library *l, const char *root);     // the saved ones, then the app's, each by name; replaces what was loaded before
void library_free(Library *l);
int library_saved(const Library *l);                 // how many are on the SD card
int library_find(const Library *l, const char *file);    // -1: not there
bool library_delete(const char *root, const char *file);
// The whole theme, from the SD card or else the app; t points into *data (free it after use).
bool library_read(const char *root, const char *file, Theme *t, uint8_t **data, const char **why);
// Puts a received file in the library if it is a good theme (written next to it first, then renamed).
bool library_store(const char *root, const char *file, const uint8_t *d, size_t n, const char **why);
