"""HOME with the first games at fixed places, and the button bar at a side, along the top or along the bottom (theme
section `columns`).

An earlier side bar and vertical game row fought with the program, which scrolls the games until whatever is selected,
also a button of the bar, is between the ends of N_ScrollWindow. Here the games do not scroll at all, the way layouts
made by others do it (exelix11/SwitchThemeInjector, CustomLayouts.md; ThemezerNX/LayoutDocs, "stationary game icons"):

- N_ScrollWindow is so wide that everything is always between its ends;
- N_GameRoot is squeezed to nothing across, and N_Game inside it, which the program moves, stretched back: a move of
  N_Game no longer shows, and the games keep their places.

Seen on a console with all nine buttons at a side: the games and the middle seven buttons can be selected, the first and the
last button cannot. Neither rows as high as a button nor touch areas that do not overlap changed that, and the program's rule is
not known. What does work on every console is going sideways: from a game to the button beside it, and back. So the bar
goes from the height of the highest game to that of the lowest one (`high`, `low`): its first and its last button always
have a game or All Software beside them, whatever up and down do there. The other buttons are evenly between them, and as
many fit as leave STEP px from one to the next (`room`). A theme that names no buttons gets the recommended ones (`recommended`).

The bar can also lie along the top or the bottom (`bar`: H_STEP apart at most, H_SCALE, H_Y from the middle). The places of the games
are then those of the arrangement, moved to the middle of the screen and up or down until they and their titles are
between the bar and the other edge (`places`), and the bar can be moved up or down (`bar_y`, within `along_limits`); an
arrangement that does not fit there is not offered with that bar. It is never longer than H_HALF_LONG each way: the clock and the
footer's hints are beside it.

So only the first games are on HOME, newest first; the others are in All Software. Where the games are is the style
(STYLES): grid and round are `count` x `rows` games, row by row; the others have fixed places. The line "switch user" under a game has no room and is hidden.
Runs after home_layout.arrange, with the layout values of `layout`. Numbers are px of a 1280 x 720 screen from its
middle, y up.
"""
from struct import pack_into

from ..formats import flyt, usd
from . import home_layout as H

STANDARD = ('online', 'news', 'shop', 'album', 'share', 'controllers', 'cards', 'settings', 'power')

COUNT, ROWS = (3, 1, 4), (2, 2, 3)          # default, lowest, highest
MOST = {2: 3, 3: 4}                        # columns there is room for, by rows
BAR_X = 580.0
BAR_SCALE = 0.62
# all nine HOME buttons, those a theme can do without last (the names of theme.ICONS)
IMPORTANT = ('settings', 'album', 'power', 'controllers', 'shop', 'news', 'share', 'online', 'cards')
STEP, GOOD_STEP, MANY = 46.0, 49.0, 7      # from button to button at a side: at least, and for the recommended buttons, of which there are at most this many
SHAPES = {
    # high, low: heights of the highest and the lowest game, and of the bar's first and last button; size: of a game;
    # font, title_y: of the titles; launcher: size of All Software
    # grid and round, by rows; across: between two games
    2: dict(high=108.0, low=-186.0, size=208.0, across=20.0, font=24.0, title_y=-6.0, launcher=150.0),
    3: dict(high=152.0, low=-224.0, size=129.0, across=22.0, font=18.0, title_y=-12.0, launcher=120.0),
    # places: (x, height from 0: `high` to 1: `low`, size if another) of the games, the last one of All Software.
    # Nearest to the bar (at the left as written here) is something at both ends, 0 and 1, and nothing is between them and the bar
    # hero: the title of the large game grows with it, so that game is in the middle, where a long one has room
    'hero': dict(high=122.0, low=-192.0, size=180.0, font=18.0, title_y=-12.0, launcher=120.0,
                 places=((40, .5, 392.0), (-266, 0), (358, 0), (-266, 1), (358, 1), (532, 1))),
    # shelf: All Software is over the first game
    'shelf': dict(high=140.0, low=-190.0, size=190.0, font=24.0, title_y=-6.0, launcher=120.0,
                  places=((-274, 1), (-68, 1), (138, 1), (344, 1), (-274, 0))),
    # strip: one large game over a thin row
    'strip': dict(high=58.0, low=-236.0, size=110.0, font=18.0, title_y=-12.0, launcher=120.0,
                  places=((40, 0, 248.0), (-274, 1), (-117, 1), (40, 1), (197, 1), (354, 1), (-274, 0))),
    # front: a front page: one large game, three beside it, a row under them
    'front': dict(high=66.0, low=-228.0, size=129.0, font=18.0, title_y=-12.0, launcher=120.0,
                  places=((-210, 0, 250.0), (30, 0), (190, 0), (350, 0), (-270, 1), (-110, 1), (50, 1), (210, 1), (370, 1))),
    # library: ten games in two rows
    'library': dict(high=138.0, low=-216.0, size=144.0, font=20.0, title_y=-8.0, launcher=110.0,
                    places=(*((x, i) for i in (0, 1) for x in (-274, -111, 52, 215, 378)), (530, .5))),
}
STYLES = ('grid', 'round', *(k for k in SHAPES if isinstance(k, str)))
GRIDS = ('grid', 'round')
LAUNCHER_GAP = 30.0
WINDOW_Y, WINDOW_H = -27.0, 540.0          # of the scroll window: all games and the whole bar, not the profiles
WIDE, SQUEEZE = 100000.0, 1e-5
BUTTON_H = 90.0                            # a touch area is not higher than this, however far the buttons are apart
BARS = ('side', 'top', 'bottom')
H_STEP, H_SCALE, H_Y = 88.0, 0.8, 300.0   # a bar along the top or bottom: from button to button at most, scale, height from the middle
H_HALF_LONG = 300.0                        # it ends here, at most, on both sides: the clock and the footer's hints begin after it
H_HALF, H_GAP = 28.0, 8.0                  # half a button's touch area across the bar; the room kept between it and the games
H_TITLE = 330.0                            # a title ends here, at most, on the other side
H_MOST = 60.0                              # the bar can be moved this far from H_Y, if the games and the screen's edge allow it
AREA_X, TITLE_ROOM = 40.0, 274.0           # middle of the room beside the bar; the first column is at most this far from
                                           # the middle of the screen, so that a long title does not reach the bar
NAME_X = 185.0                             # from a button to the middle of its name
SCREEN_W, SCREEN_H, OVER = 1280.0, 720.0, 240.0


def shape(cols):
    return SHAPES[cols['rows'] if cols['style'] in GRIDS else cols['style']]


def bar_of(cols):
    return cols.get('bar', 'side')


def bar_sign(cols):
    """+1: the bar is at the top, -1: at the bottom, 0: at a side."""
    return {'side': 0, 'top': 1, 'bottom': -1}[bar_of(cols)]


def room(cols):
    """How many buttons fit."""
    if bar_sign(cols):
        return len(IMPORTANT)
    s = shape(cols)
    return min(len(IMPORTANT), int((s['high'] - s['low']) / STEP) + 1)


def recommended(cols):
    """The buttons a theme with this arrangement gets when it names none: the most important ones there is good room for,
    as they are ordered on the console."""
    s = shape(cols)
    n = MANY if bar_sign(cols) else min(MANY, int((s['high'] - s['low']) / GOOD_STEP) + 1)
    return _keep(STANDARD, n)


def fit(cols, names):
    """`names`, without the least important ones if there are more than fit."""
    return _keep(names, room(cols))


def _keep(names, n):
    kept = [b for b in IMPORTANT if b in names][:n]
    return tuple(b for b in names if b in kept)


def step(cols):
    """From button to button."""
    n = max(len(cols['buttons']) - 1, 1)
    if bar_sign(cols):
        return min(H_STEP, 2 * (H_HALF_LONG - 50.0 * H_SCALE) / n)
    s = shape(cols)
    return (s['high'] - s['low']) / n


def scale(cols):
    """Of the bar and its buttons: smaller when many of them share a side."""
    return H_SCALE if bar_sign(cols) else min(BAR_SCALE, step(cols) / 82.0)


def middle(cols):
    """Height of the middle of a bar at a side. One button alone is as high as the highest game."""
    s = shape(cols)
    return (s['high'] + s['low']) / 2 if len(cols['buttons']) > 1 else s['high']


def _slot(cols, i):
    """Button i counted from the middle of the bar."""
    return i - (len(cols['buttons']) - 1) / 2


def bar_center(cols):
    """Height of a bar along the top or the bottom, px from the middle, y up (cols['bar_y']: moved from H_Y, up)."""
    return bar_sign(cols) * H_Y + cols.get('bar_y', 0.0)


def along_limits(cols):
    """(lowest, highest) cols['bar_y'] for a bar along an edge: it stays on the screen, and the games and their titles fit
    between it and the other edge."""
    sign = bar_sign(cols)
    _, lo, hi = along_raw(cols)
    room = hi - lo - H_TITLE + H_HALF + H_GAP                  # the bar is at least this far from the middle
    out = SCREEN_H / 2 - H_HALF
    low, high = (room - H_Y, out - H_Y) if sign > 0 else (H_Y - out, H_Y - room)
    return max(-H_MOST, low), min(H_MOST, high)


def button_at(cols, i):
    """(x, y) of the bar's button i (0: the leftmost, or the topmost), px from the middle of the screen, y up."""
    sign = bar_sign(cols)
    if sign:
        return _slot(cols, i) * step(cols), bar_center(cols)
    return (-1 if cols['side'] == 'left' else 1) * BAR_X, middle(cols) - _slot(cols, i) * step(cols)


def layout(v, cols):
    """The layout values (theme.Theme.layout) with those the columns decide themselves."""
    s = shape(cols)
    return {**v, 'tile_size': s['size'], 'tile_gap': 20.0, 'row_y': 0.0,
            'title_size': min(v['title_size'], s['font']), 'title_y': s['title_y'],
            'bar_x': 0.0, 'bar_y': 0.0, 'bar_spacing': H.BAR_STEP}


def places(cols):
    """(x, y, size) of the games on the screen, then of All Software. None: the arrangement does not fit with this bar."""
    games, last = _side_places(cols)
    sign = bar_sign(cols)
    if not sign:
        return games, last
    all_, lo, hi = along_raw(cols)
    center = bar_center(cols)
    floor, ceiling = (-H_TITLE, center - H_HALF - H_GAP) if sign > 0 else (center + H_HALF + H_GAP, H_TITLE)
    if hi - lo > ceiling - floor:
        return None
    dy = (floor + ceiling) / 2 - (lo + hi) / 2                       # in the middle of the room, or as near to it as the ends allow
    dy = max(floor - lo, min(ceiling - hi, dy))
    moved = [(x, y + dy, w) for x, y, w in all_]
    return moved[:-1], moved[-1]


def along_raw(cols):
    """The places of the arrangement for a bar along an edge: in the middle of the screen across, as drawn up and down; the
    lowest end of their touch areas, and the highest end of those or of the titles of the games."""
    from ..reach import HIT
    games, last = _side_places(cols)
    all_, look = (*games, last), shape(cols)
    spans = [(x - w * HIT, x + w * HIT) for x, _, w in all_]
    dx = -(min(a for a, _ in spans) + max(b for _, b in spans)) / 2
    low, high = [], []
    for _, y, w in all_:
        k = w / look['size']
        low.append(y - w * HIT)
        high.append(max(y + w * HIT, y + k * (look['size'] / 2 + 34 + look['title_y']) + k * look['font'] / 2))
    return [(x + dx, y, w) for x, y, w in all_], min(low), max(high)


def _side_places(cols):
    side, s = 1 if cols['side'] == 'left' else -1, shape(cols)

    def y(level):
        return s['high'] + (s['low'] - s['high']) * level
    size, last = s['size'], s['launcher']
    if 'places' in s:
        out = [(side * p[0], y(p[1]), p[2] if len(p) > 2 else size) for p in s['places']]
        return out[:-1], (*out[-1][:2], last)
    # row by row from left to right; All Software after the last row, on the side away from the bar
    n, pitch = cols['count'], size + s['across']
    left = max(AREA_X - (n * pitch - s['across'] + LAUNCHER_GAP + last) / 2 + size / 2, -TITLE_ROOM)
    across = [side * (left + c * pitch) for c in range(n)][::side]
    out = [(x, y(r / (cols['rows'] - 1)), size) for r in range(cols['rows']) for x in across]
    return out[:H.SLOTS], (side * (left + (n - 1) * pitch + size / 2 + LAUNCHER_GAP + last / 2), out[-1][1], last)


def _scale(p, x, y):
    pack_into('<2f', p, flyt.SCALE, x, y)


def base(lyt, cols, bar=None):
    """RdtBase, arranged by home_layout.base."""
    ps = flyt.parts(lyt)
    panes = {flyt.pane_name(p): p for t, p in ps if t in flyt.PANE_TAGS}
    games, launcher = places(cols)
    look, all_ = shape(cols), (*games, launcher)

    # the games stay where they are
    left, right = min(x - w / 2 for x, _, w in all_), max(x + w / 2 for x, _, w in all_)
    bottom, top = min(y - w / 2 for _, y, w in all_), max(y + w / 2 for _, y, w in all_)
    flyt.set_translate(panes['N_ScrollWindow'], 0.0, 0.0 if bar_sign(cols) else WINDOW_Y)
    flyt.set_size(panes['N_ScrollWindow'], WIDE, SCREEN_H if bar_sign(cols) else WINDOW_H)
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
            H.off(p)
    flyt.set_translate(panes['N_Icon_%02d' % H.SLOTS], launcher[0] - x0, launcher[1] - y0)
    flyt.set_translate(panes['L_BtnFlc'], 0.0, 0.0)
    panes['L_BtnChangeUser'][0] &= ~1

    if bar_sign(cols):
        return flyt.rebuild(lyt, _along(ps, panes, cols, bar))
    # the bar
    side, k, mid = -1 if cols['side'] == 'left' else 1, scale(cols), middle(cols)
    system, pill = panes['N_System'], panes['P_NavPill']
    flyt.set_translate(system, side * BAR_X, mid)
    _scale(system, k, k)
    H.show(panes, cols['buttons'], lambda i: (0.0, -_slot(cols, i) * step(cols) / k))
    thick = bar['thickness'] if bar else H.PILL
    long = (len(cols['buttons']) - 1) * step(cols) / k + H.PILL
    flyt.set_translate(pill, 0.0, 0.0)
    if bar and bar['back'] == 'screen':                     # the whole height, out to the edge of the screen
        inner, outer = BAR_X - thick * k / 2, (SCREEN_W + OVER) / 2
        long, thick = (SCREEN_H + OVER) / k, (outer - inner) / k
        flyt.set_translate(pill, side * ((outer + inner) / 2 - BAR_X) / k, -mid / k)
    flyt.set_size(pill, thick, long)
    return flyt.rebuild(lyt, ps)


def _along(ps, panes, cols, bar):
    """The bar along the top or the bottom, buttons from left to right; `ps` is the parts of RdtBase."""
    sign, k = bar_sign(cols), H_SCALE
    system, pill = panes['N_System'], panes['P_NavPill']
    flyt.set_translate(system, 0.0, bar_center(cols))
    _scale(system, k, k)
    H.show(panes, cols['buttons'], lambda i: (_slot(cols, i) * step(cols) / k, 0.0))
    thick = bar['thickness'] if bar else H.PILL
    long = (len(cols['buttons']) - 1) * step(cols) / k + H.PILL
    flyt.set_translate(pill, 0.0, 0.0)
    if bar and bar['back'] == 'screen':                     # the whole width, out to the edge of the screen
        center = bar_center(cols)
        inner, outer = center - sign * thick * k / 2, sign * (SCREEN_H + OVER) / 2
        long, thick = (SCREEN_W + OVER) / k, abs(outer - inner) / k
        flyt.set_translate(pill, 0.0, ((outer + inner) / 2 - center) / k)
    flyt.set_size(pill, long, thick)
    return ps


def hit(p, w, h, k):
    """A touch area (B_Hit) of w x h px on the screen, in parts that are drawn at the scale k. The cursor goes by its size
    as written, a finger by the scaled one (home_dock), so both are made w x h."""
    flyt.set_translate(p, 0.0, 0.0)
    flyt.set_size(p, w, h)
    _scale(p, 1 / k, 1 / k)


def buttons(files, cols):
    """Touch areas of the bar's buttons that do not overlap, and their names beside the bar."""
    from .custom_icon import BUTTONS
    side, k, sign, apart = 1 if cols['side'] == 'left' else -1, scale(cols), bar_sign(cols), step(cols)
    for lyt, _, _ in (BUTTONS[b] for b in cols['buttons']):
        path = 'blyt/%s.bflyt' % lyt
        ps = flyt.parts(files[path])
        tip = flyt.pane(ps, 'N_Tip', ('pan1',))
        if sign:                                            # the name under the button, over it when the bar is at the bottom
            hit(flyt.pane(ps, 'B_Hit', ('bnd1',)), apart - 2, 56.0, k)
            x, y, z = flyt.translate(tip)
            flyt.set_translate(tip, x, -abs(y) if sign > 0 else abs(y), z)
        else:
            hit(flyt.pane(ps, 'B_Hit', ('bnd1',)), 56.0, min(apart, BUTTON_H) - 2, k)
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
