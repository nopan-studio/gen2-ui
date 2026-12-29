// A Gen2 UI theme compiled by the editor (gen2ui/device.py describes the file), put into the finished
// system files of the standard look. Gives the same bytes as a themed build on a PC (tests/theme_check.py).
#pragma once
#include "buf.h"
#include "sarc.h"

#define THEME_MAX_SIZE (12u << 20)              // three start-up pictures make most of it
#define THEME_BUTTONS 9
#define THEME_MOVES 10
#define THEME_GAMES 12
enum { TL_TILE_SIZE, TL_TILE_GAP, TL_ROW_Y, TL_TITLE_SIZE, TL_TITLE_Y, TL_BAR_X, TL_BAR_Y, TL_BAR_SPACING,
       TL_BAR_OPACITY, TL_TOP_Y, TL_TOP_INSET, TL_COUNT };
enum { TS_REGULAR, TS_BOLD, TS_SLANTED, TS_WIDE, TS_NARROW, TS_SPACED, TS_HIDDEN, TS_COUNT };        // theme.TITLE_STYLES
enum { TG_GONE, TG_SIZE, TG_OPACITY, TG_TILT, TG_COUNT };                                              // 0, then of theme.GAMES
enum { TM_NONE, TM_FLIP, TM_TUMBLE, TM_SPIN, TM_BOUNCE, TM_HOP, TM_SWING, TM_STRETCH, TM_COUNT };                                     // theme.GAME_MOVES
enum { SPLASH_HEKATE, SPLASH_ATMOSPHERE, SPLASH_LOGO, SPLASH_COUNT };                                 // splash.NAMES
enum { TC_BACKGROUND, TC_PLATE, TC_DIALOG, TC_CARD, TC_SELECT, TC_TEXT, TC_SUBTEXT, TC_ACCENT, TC_LINE, TC_ONLINE, TC_COUNT };

// games at the bottom and chosen buttons at the top (gen2ui/patches/home_dock.py NUMBERS)
enum { TD_GAMES, TD_SIZE, TD_LARGE, TD_GAP, TD_GAMES_X, TD_GAMES_Y, TD_BAR_X, TD_BAR_Y, TD_BAR_STEP, TD_BAR_SIZE, TD_FACES_Y,
       TD_CLOCK_X, TD_CLOCK_Y, TD_HUD_X, TD_HUD_Y, TD_COUNT };

typedef struct { double x, y, size; } Place;       // px of a 1280 x 720 screen from its middle, y up
// every part at a place of its own (device.py STAG, gen2ui/patches/home_stage.py resolve)
enum { SF_SCROLL = 1, SF_BELOW = 2, SF_NO_TITLE = 4, SF_HELD = 8, SF_FACES = 16, SF_FACE_NAMES = 32 };
#define STAGE_PLATES 12
#define STAGE_BACKS 4
typedef struct { bool on, name; double x, y, k, dx, dy, w, h, touch_w, touch_h, name_x, name_y; } StageButton;
typedef struct { double x, y, w, h; uint8_t id, rgb[2][3]; } StageBox;      // id, rgb: only of the backs; rgb: [light, dark]
typedef struct {
    int flags, games, plates, backs;
    double left, right, touch_w, touch_h, turn, hud_x, hud_y, lock_x, lock_y;      // left, right: of the scroll window
    Place launcher;
    double face_k, face_w, face_h, face_name_x, face_name_y, face[8][2];
    StageButton button[THEME_BUTTONS];
    double game[THEME_GAMES][2];
    StageBox plate[STAGE_PLATES], back[STAGE_BACKS];
} Stage;
typedef struct {
    char name[128], author[128];                 // UTF-8, no control characters
    // what the console shows of it
    uint8_t colours[2][TC_COUNT][3];             // [light, dark]
    uint8_t cursor[4][3];                        // right, bottom, left, top
    uint8_t icon_colours[2][THEME_BUTTONS][3];
    double shown_tiles;                          // tile corner radius, also when it is the standard one
    const uint8_t *preview;                      // 160 x 90 RGB picture, or NULL
    int preview_strength;                        // %
    bool has_gradient, has_from;                 // the picture is grey: from (or the background colour) .. gradient[light, dark]
    uint8_t gradient[2][3], from[2][3];
    // what is built; the pointers point into the file's data
    const uint8_t *palette; uint32_t npalette;   // 5 bytes each: block, id, r, g, b
    bool has_tiles, has_dialog, has_layout;
    double tiles, dialog, layout[TL_COUNT];
    bool has_games;                              // how games look that are not selected; size and opacity 100 without it
    double games[TG_COUNT], game_width, game_drop; int game_move;     // width: % of the height
    bool bar_screen, no_names, unusable;         // unusable: from before gen2ui/reach.py had the limits of the D-pad
    double bar_thick, bar_border;                // border: 0 without one
    uint8_t border_rgb[2][3];                    // [light, dark]
    int ngames;                                  // side bar: this many games at fixed places (0: the standard row)
    Place place[THEME_GAMES + 1];                // of the games, then of All Software
    double side_step, side_middle;               // the bar's buttons: from one to the next, height of the bar's middle
    bool side_right, side_round;                 // the bar is on the right; games are circles
    int bar_along;                               // 1: the bar is along the top, -1: along the bottom, 0: at a side
    bool has_show;                               // the theme names its HOME buttons; else all nine, as the console orders them
    int nbuttons;                                // how many are on HOME
    uint8_t button_at[THEME_BUTTONS];            // place of each from the left or the top, 255: not on HOME
    bool has_dock;
    double dock[TD_COUNT];
    bool has_stage;
    Stage stage;
    bool has_footer, no_footer;                  // of every screen of the HOME program
    double pads_x, pads_y;                       // its console picture: px to the right and up from its standard place
    int title_style; bool title_colour;
    uint8_t title_rgb[2][3];                     // [light, dark]
    bool has_buttons;                            // else every icon has its button's own movement and is 40 wide
    uint8_t press[THEME_BUTTONS]; double icon_size[THEME_BUTTONS];
    const uint8_t *still, *rainbow, *flvc;       // NULL: the standard cursor
    uint32_t flvc_n;
    int frames;
    bool cursor_colours;
    const uint8_t *picture; uint32_t pic_w, pic_h; bool pic_bc1;
    const uint8_t *icon[THEME_BUTTONS]; bool icon_colour[THEME_BUTTONS];
    const uint8_t *splash[SPLASH_COUNT]; uint32_t splash_n[SPLASH_COUNT];     // packed start-up pictures (splash.h), or NULL
} Theme;

// Checks everything it reads: a theme file can come from anyone. d must stay valid while t is used.
bool theme_parse(Theme *t, const uint8_t *d, size_t n, const char **why);

// Dock: x of the first game's middle, and size of All Software.
double theme_dock_first(const Theme *t);
#define DOCK_LAUNCHER (104.0 / 126.0)
#define DOCK_LAUNCHER_GAP 20.0

// The files of an archive while it is edited (pack.c): files[i] is NULL for an unchanged one, else bufs[i].p.
typedef struct { const Sarc *s; const uint8_t **files; size_t *sizes; Buf *bufs; } Members;

// path: "<tid>/romfs/..." of the archive
bool theme_archive(const Theme *t, const char *path, Members *m, const char **why);
bool theme_color_table(const Theme *t, uint8_t *d, size_t n, const char **why);    // system palette
bool theme_mii(const Theme *t, uint8_t *d, size_t n, const char **why);            // Mii Maker's unpacked layouts
