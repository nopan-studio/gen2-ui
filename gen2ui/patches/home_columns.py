"""HOME with the button bar at a side and the games in columns (theme section `columns`). Experimental.

An earlier side bar and vertical game row fought with the program, which scrolls the games until whatever is selected,
also a button of the bar, is between the ends of N_ScrollWindow. Here the games do not scroll at all, the way layouts
made by others do it (exelix11/SwitchThemeInjector, CustomLayouts.md; ThemezerNX/LayoutDocs, "stationary game icons"):

- N_ScrollWindow is so wide that everything is always between its ends;
- N_GameRoot is squeezed to nothing across, and N_Game inside it, which the program moves, stretched back: a move of
  N_Game no longer shows, and the games keep their places.

Seen on a console (4 rows of 100 px): all games and the middle seven buttons of the bar can be selected, its first and
last cannot. A row of games lay a little beyond the second and the second last button there, nearer in height than the
first and last button, and those reached higher and lower than the games. The program's rule is not known, so both are
avoided: every row of games is exactly as high as a button (ROWS), and the bar ends within the height the games had.

So only the first games are on HOME, newest first; the others are in All Software. Where the games are is the style
(STYLES): grid and round are `count` x `rows` games, row by row; the others have fixed places. The line "switch user" under a game has no room and is hidden.
Runs after home_layout.arrange, with the layout values of `layout`. Numbers are px of a 1280 x 720 screen from its
middle, y up.
"""
from struct import pack_into

from ..formats import flyt, usd
from . import home_layout as H

COUNT, ROWS = (3, 1, 4), (2, 2, 3)          # default, lowest, highest
MOST = {2: 3, 3: 4}                        # columns there is room for, by rows
BAR_X = 580.0
BAR_SCALE = 0.62
SHAPES = {
    # step: from button to button of the bar; middle: height of the middle button; size: of a game; font, title_y: of the
    # titles; launcher: size of All Software
    # grid and round, by rows; first: the button (0: the topmost) beside the first row; every: buttons from row to row
    2: dict(step=51.0, middle=-18.0, size=208.0, first=2, every=5, across=20.0, font=24.0, title_y=-6.0, launcher=150.0),
    3: dict(step=53.0, middle=-35.0, size=129.0, first=1, every=3, across=22.0, font=18.0, title_y=-12.0, launcher=120.0),
    # places: (x, the button it is beside, size if another) of the games, the last one of All Software
    # hero: the title of the large game grows with it, so that game is in the middle, where a long one has room
    'hero': dict(step=53.0, middle=-35.0, size=180.0, font=18.0, title_y=-12.0, launcher=120.0,
                 places=((40, 4, 392.0), (-266, 2), (346, 2), (-266, 6), (346, 6), (526, 6))),
    'stagger': dict(step=51.0, middle=-18.0, size=208.0, font=24.0, title_y=-6.0, launcher=150.0,
                    places=((-274, 2), (-46, 2), (182, 2), (-160, 7), (68, 7), (296, 7), (505, 7))),
    'split': dict(step=53.0, middle=-35.0, size=129.0, font=18.0, title_y=-12.0, launcher=120.0,
                  places=(*((x, i) for i in (1, 4, 7) for x in (-376, -225)), *((x, i) for i in (1, 4, 7) for x in (305, 456)), (40, 7))),
    'shelf': dict(step=51.0, middle=-18.0, size=190.0, font=24.0, title_y=-6.0, launcher=120.0,
                  places=((-274, 7), (-68, 7), (138, 7), (344, 7), (518, 7))),
    'diamond': dict(step=53.0, middle=-35.0, size=180.0, font=18.0, title_y=-12.0, launcher=120.0,
                    places=((-274, 4), (-86, 2), (-86, 6), (102, 4), (290, 2), (290, 6), (470, 4))),
    # strip: one large game over a thin row
    'strip': dict(step=55.0, middle=-27.0, size=110.0, font=18.0, title_y=-12.0, launcher=110.0,
                  places=((40, 3, 248.0), (-274, 7), (-117, 7), (40, 7), (197, 7), (354, 7), (512, 7))),
    'stairs': dict(step=53.0, middle=-35.0, size=152.0, font=20.0, title_y=-10.0, launcher=120.0,
                   places=((-274, 1), (-58, 3), (158, 5), (374, 7), (540, 7))),
    # arc: All Software is under its middle
    'arc': dict(step=53.0, middle=-35.0, size=122.0, font=18.0, title_y=-12.0, launcher=122.0,
                places=((-274, 5), (-117, 3), (40, 2), (197, 3), (354, 5), (40, 6))),
    # gallery: three sizes, hung with much wall between them
    'gallery': dict(step=53.0, middle=-35.0, size=120.0, font=18.0, title_y=-12.0, launcher=110.0,
                    places=((-190, 4, 270.0), (170, 2, 170.0), (170, 6), (400, 4), (550, 7))),
}
STYLES = ('grid', 'round', 'hero', 'stagger', 'split', 'shelf', 'diamond', 'strip', 'stairs', 'arc', 'gallery')
GRIDS = ('grid', 'round')
LAUNCHER_GAP = 30.0
WINDOW_Y, WINDOW_H = -27.0, 540.0          # of the scroll window: all games and the whole bar, not the profiles
WIDE, SQUEEZE = 100000.0, 1e-5
AWAY = 9999.0
AREA_X, TITLE_ROOM = 40.0, 274.0           # middle of the room beside the bar; the first column is at most this far from
                                           # the middle of the screen, so that a long title does not reach the bar
NAME_X = 185.0                             # from a button to the middle of its name
SCREEN_W, SCREEN_H, OVER = 1280.0, 720.0, 240.0


def shape(cols):
    return SHAPES[cols['rows'] if cols['style'] in GRIDS else cols['style']]


def button_y(cols, i):
    """Height of the bar's button i (0: the topmost)."""
    s = shape(cols)
    return s['middle'] + (4 - i) * s['step']


def layout(v, cols):
    """The layout values (theme.Theme.layout) with those the columns decide themselves."""
    s = shape(cols)
    return {**v, 'tile_size': s['size'], 'tile_gap': 20.0, 'row_y': 0.0,
            'title_size': min(v['title_size'], s['font']), 'title_y': s['title_y'],
            'bar_x': 0.0, 'bar_y': 0.0, 'bar_spacing': H.BAR_STEP}


def places(cols):
    """(x, y, size) of the games on the screen, then of All Software."""
    side, s = 1 if cols['side'] == 'left' else -1, shape(cols)
    size, last = s['size'], s['launcher']
    if 'places' in s:
        out = [(side * p[0], button_y(cols, p[1]), p[2] if len(p) > 2 else size) for p in s['places']]
        return out[:-1], (*out[-1][:2], last)
    n, pitch = cols['count'], size + s['across']
    left = side * AREA_X - (n * pitch - s['across'] + LAUNCHER_GAP + last) / 2 + size / 2
    left = max(left, -TITLE_ROOM) if side > 0 else min(left, TITLE_ROOM - (n - 1) * pitch)
    out = [(left + c * pitch, button_y(cols, s['first'] + r * s['every']), size) for r in range(cols['rows']) for c in range(n)]
    return out[:H.SLOTS], (left + (n - 1) * pitch + size / 2 + LAUNCHER_GAP + last / 2, out[-1][1], last)


def _scale(p, x, y):
    pack_into('<2f', p, flyt.SCALE, x, y)


def base(lyt, cols, bar=None):
    """RdtBase, arranged by home_layout.base."""
    from .home_nav import ROW
    ps = flyt.parts(lyt)
    panes = {flyt.pane_name(p): p for t, p in ps if t in flyt.PANE_TAGS}
    games, launcher = places(cols)
    look, all_ = shape(cols), (*games, launcher)

    # the games stay where they are
    left, right = min(x - w / 2 for x, _, w in all_), max(x + w / 2 for x, _, w in all_)
    bottom, top = min(y - w / 2 for _, y, w in all_), max(y + w / 2 for _, y, w in all_)
    flyt.set_translate(panes['N_ScrollWindow'], 0.0, WINDOW_Y)
    flyt.set_size(panes['N_ScrollWindow'], WIDE, WINDOW_H)
    flyt.set_translate(panes['N_ScrollArea'], (left + right) / 2, (top + bottom) / 2)       # where a finger drags: not on the bar
    flyt.set_size(panes['N_ScrollArea'], right - left, top - bottom)
    (x0, y0, _), root = games[0], panes['N_GameRoot']
    flyt.set_translate(root, x0, y0)
    _scale(root, SQUEEZE, 1.0)
    _scale(panes['N_Game'], 1 / SQUEEZE, 1.0)
    for i in range(H.SLOTS):
        p = panes['N_Icon_%02d' % i]
        if i < len(games):
            flyt.set_translate(p, games[i][0] - x0, games[i][1] - y0)
            _scale(p, *(games[i][2] / look['size'],) * 2)
        else:
            flyt.set_translate(p, 1.0, AWAY)
            p[0] &= ~1
    flyt.set_translate(panes['N_Icon_%02d' % H.SLOTS], launcher[0] - x0, launcher[1] - y0)
    flyt.set_translate(panes['L_BtnFlc'], 0.0, 0.0)
    panes['L_BtnChangeUser'][0] &= ~1

    # the bar
    side, k = -1 if cols['side'] == 'left' else 1, BAR_SCALE
    system, pill = panes['N_System'], panes['P_NavPill']
    flyt.set_translate(system, side * BAR_X, look['middle'])
    _scale(system, k, k)
    for name, (slot, _) in ROW.items():
        flyt.set_translate(panes[name], 0.0, -slot * look['step'] / k)
    thick = bar['thickness'] if bar else H.PILL
    long = 8 * look['step'] / k + H.PILL
    flyt.set_translate(pill, 0.0, 0.0)
    if bar and bar['back'] == 'screen':                     # the whole height, out to the edge of the screen
        inner, outer = BAR_X - thick * k / 2, (SCREEN_W + OVER) / 2
        long, thick = (SCREEN_H + OVER) / k, (outer - inner) / k
        flyt.set_translate(pill, side * ((outer + inner) / 2 - BAR_X) / k, -look['middle'] / k)
    flyt.set_size(pill, thick, long)
    return flyt.rebuild(lyt, ps)


def hit(p, w, h, k):
    """A touch area (B_Hit) of w x h px on the screen, in parts that are drawn at the scale k. The cursor goes by its size
    as written, a finger by the scaled one (home_dock), so both are made w x h. Before, the areas of the bar were
    written larger than their step and overlapped for the cursor, which could not reach the first and the last button."""
    flyt.set_translate(p, 0.0, 0.0)
    flyt.set_size(p, w, h)
    _scale(p, 1 / k, 1 / k)


def buttons(files, cols):
    """Touch areas of the bar's buttons that do not overlap, and their names beside the bar."""
    from .custom_icon import BUTTONS
    side, k = 1 if cols['side'] == 'left' else -1, BAR_SCALE
    for lyt, _, _ in BUTTONS.values():
        path = 'blyt/%s.bflyt' % lyt
        ps = flyt.parts(files[path])
        tip = flyt.pane(ps, 'N_Tip', ('pan1',))
        hit(flyt.pane(ps, 'B_Hit', ('bnd1',)), 56.0, shape(cols)['step'] - 2, k)
        flyt.set_translate(tip, side * NAME_X / k, 0.0)
        _scale(tip, 0.88 / k, 0.88 / k)                     # as large as under the standard bar
        files[path] = flyt.rebuild(files[path], ps)


def launcher(lyt, size):
    """RdtBtnFullLauncher: its touch area `size` px, everything else in proportion."""
    ps = flyt.parts(lyt)
    area = flyt.pane(ps, 'B_Hit', ('bnd1',))
    k = size / flyt.size(area)[0]
    flyt.set_size(area, size, size)
    _scale(flyt.pane(ps, 'N_Root', ('pan1',)), k, k)
    tip = flyt.pane(ps, 'N_Tip', ('pan1',))
    _scale(tip, 0.75 / k, 0.75 / k)                         # its name stays readable: as large as the game titles
    flyt.set_translate(tip, 0.0, (size / 2 + 14.0) / k)
    return flyt.rebuild(lyt, ps)


def round_cards(lyt):
    """RdtBtnIconGame: circles, the cursor's ring too."""
    half = H.TILE / 2
    ring = flyt.size(flyt.pane(flyt.parts(lyt), 'N_BtnFocusKey', ('pan1',)))[0] / 2
    return usd.edit_layout(lyt, {
        **dict.fromkeys(('P_BtnBase', 'P_PresentBack', 'P_IconGame', 'P_Blank', 'P_BtnDecideKey', 'P_BtnTouch'), usd.round_radius(half)),
        'P_InnerCursor': usd.round_radius(half + 4.0), 'N_BtnFocusKey': usd.round_radius(ring + 5.0)})


def arrange(files, cols, bar=None):
    """The HOME archive (edited in place) after home_layout.arrange with the values of `layout`."""
    k = 'blyt/RdtBase.bflyt'
    files[k] = base(files[k], cols, bar)
    buttons(files, cols)
    k = 'blyt/RdtBtnFullLauncher.bflyt'
    files[k] = launcher(files[k], shape(cols)['launcher'])
    if cols['style'] == 'round':
        k = 'blyt/RdtBtnIconGame.bflyt'
        files[k] = round_cards(files[k])
