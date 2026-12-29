// The pictures shown while the console starts (gen2ui/splash.py): hekate's boot logo, Atmosphère's splash screen and the
// system's Switch logo. They are not in atmosphere/contents, so what was there before is kept in DATA_DIR/splash and
// put back by a theme without such a picture, by a restore and by a removal.
#pragma once
#include "pack.h"
#include "theme.h"

// Build id of the sysmodule that holds the Switch logo, and where the logo is, counted from the start of an IPS patch.
typedef bool (*LogoFinder)(void *ctx, uint8_t id[32], uint32_t *offset);

// Puts the theme's start-up pictures in place and those it does not have (t NULL: all) back to what they were.
// Returns a bit (1 << SPLASH_*) for each that could not be changed; it is then as before.
uint32_t splash_apply(const char *root, const Theme *t, Sha1Fn sha1, LogoFinder logo, void *ctx);
// All of them back to what they were; false when one could not be put back (it can be tried again).
bool splash_restore(const char *root, Sha1Fn sha1);

// Finds the logo in the vi sysmodule's main NSO: by its build id, else as the only thing there that is a grey picture.
bool splash_find_logo(const uint8_t *nso, size_t n, uint8_t id[32], uint32_t *offset);
