"""Limits that keep every game and button of HOME within reach of the D-pad.

Seen on a console, and known from layouts made by others (exelix11/SwitchThemeInjector, CustomLayouts.md):

- the cursor moves by place: the program looks for the next touch area (B_Hit) in the direction pressed, and skips one
  of the wrong size. So the games, the bar and the profiles each keep a strip of the screen of their own, and touch
  areas do not overlap (the limits of tile size, row and top bar in theme.NUMBERS keep games and profiles apart);
- the program scrolls the games until what is selected, also a button of the bar, is between the ends of
  N_ScrollWindow. So all buttons stay between them, or the games move along with the bar.

theme.Theme applies this to every theme, so builds and files for the console are always within the limits. The editor
does the same while a theme is edited (`reach` in assets/editor/index.html): keep both alike (tests/test_units.py compares them).
Numbers are px of a 1280 x 720 screen from its middle, y up, as in patches.home_layout.
"""
HIT = 33 / 64                              # half a tile's touch area, of the tile's size
ROW_Y, BAR_Y = 38.0, -201.0
BUTTON_W, BUTTON_H = 45.0, 50.0             # half
WINDOW = 540.0                             # half N_ScrollWindow
MAX_SPACING = (WINDOW - BUTTON_W) / 4


def _clamp(x, low, high):
    return max(low, min(high, x))


def apply(v):
    """The layout section (all values filled in; changed in place) within the limits."""
    v['tile_gap'] = max(v['tile_gap'], v['tile_size'] / 32)
    v['bar_spacing'] = _clamp(v['bar_spacing'], 90.0, MAX_SPACING)
    hit, room = v['tile_size'] * HIT, WINDOW - BUTTON_W - 4 * v['bar_spacing']
    v['bar_x'] = _clamp(v['bar_x'], -room, room)
    v['bar_y'] = min(v['bar_y'], ROW_Y + v['row_y'] - hit - BUTTON_H - BAR_Y)      # under the games
