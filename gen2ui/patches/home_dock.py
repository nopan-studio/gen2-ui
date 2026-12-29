"""HOME with a row of small games at the bottom, the bar at the top with only the chosen buttons, the profiles in a column
at the right, the clock at the top left, and signal and battery beside the footer (theme section `dock`). The bar can
also stand under the games instead (bar_y below games_y).

Published layouts for the same program do all of this (ThemezerNX/Layouts, for example "FairTech Animated"); the places here are our own:

- a button that is not wanted is switched off AND far off the screen, as the game slots that are left out in
  home_columns (seen on a console: the cursor never goes there). An older version of ours only emptied its pictures,
  so the cursor still stopped at it;
- the games do not scroll (home_columns has the how and why), so the first games are on HOME, the rest in All Software;
- a game's touch area is as wide as its step, although the selected game is drawn larger, over its neighbours: the
  cursor goes by the touch areas. All games stand on one line, so the smaller ones are lower (home_layout.pick);
- the cursor goes by the size a touch area (B_Hit) is written with, whatever its parents' scale, a finger by the scaled
  one (exelix11/SwitchThemeInjector, CustomLayouts.md). So both are made the same here: the size on the screen, and a
  scale that undoes the parents' (`hit`);
- the program lines the parts of Hud up from the right by their widths, so the clock is moved inside its own pane (L_Time).

The person sets the places of the game row, the bar, the profiles, the clock and the battery apart from each other
(NUMBERS); `within` keeps them where the D-pad reaches everything. The editor's dockReach and dockAt (index.html) and
dock_home in installer/source/core/theme.c do the same arithmetic.

Runs after home_layout.arrange, with the layout values of `layout`. Numbers are px of a 1280 x 720 screen from its
middle, y up.
"""
from struct import pack_into

from ..formats import flyt
from . import home_layout as H
from .home_columns import SQUEEZE, WIDE, hit

# button in the theme file: its part in RdtBase, as in custom_icon.BUTTONS
STANDARD = ('power', 'album', 'settings', 'controllers')
NUMBERS = {                                # default, lowest, highest; also the order in a .g2t file
    'games': (8, 4, 12),                   # how many are on HOME
    'size': (126.0, 80.0, 190.0),          # a game that is not selected
    'large': (204.0, 80.0, 300.0),         # the selected one
    'gap': (8.0, 4.0, 40.0),
    'games_x': (0.0, -300.0, 300.0),       # middle of the row
    'games_y': (-274.0, -300.0, 60.0),     # the line the games stand on
    'bar_x': (0.0, -500.0, 500.0),
    'bar_y': (295.0, -310.0, 310.0),       # over the games, or under them when it is lower than games_y
    'bar_step': (112.0, 46.0, 200.0),      # from button to button
    'bar_size': (70.0, 50.0, 100.0),       # % of the standard bar's buttons
    'faces_y': (295.0, 60.0, 300.0),       # the first profile, the others are under it
    'clock_x': (-492.0, -540.0, 620.0),    # about where the clock ends
    'clock_y': (295.0, -335.0, 330.0),
    'hud_x': (-340.0, -480.0, 620.0),      # where signal and battery end
    'hud_y': (-325.0, -335.0, 330.0),
}
# ready arrangements: the numbers above, only those that differ from the standard dock. Each is within its own limits
# (tests/test_units.py), so the sliders start from what is drawn. 'buttons' is left out so that the person's choice stays.
PRESETS = {
    'Dock': {},
    'Bar below': dict(games=7, size=120.0, large=190.0, games_y=-40.0, bar_y=-270.0),
    'Compact': dict(games=12, size=84.0, large=140.0, gap=6.0, games_y=-290.0),
    'Deck': dict(games=5, size=150.0, large=260.0, games_y=-250.0, gap=14.0, bar_size=60.0, bar_step=96.0),
    'Cinema': dict(games=6, size=130.0, large=230.0, games_y=-20.0, bar_y=-280.0, bar_size=80.0, bar_step=120.0),
    'Middle row': dict(games=7, size=120.0, large=190.0, games_y=-110.0),
    'Top row': dict(games=8, size=112.0, large=170.0, games_y=30.0, bar_y=-60.0),
    'Four large': dict(games=4, size=190.0, large=290.0, gap=16.0, games_y=-270.0, bar_size=60.0, bar_step=96.0),
    'Left side': dict(games=6, size=100.0, large=170.0, games_x=-200.0, games_y=-280.0, bar_x=-200.0, bar_size=60.0, bar_step=90.0),
    'Low bar': dict(games=9, size=100.0, large=160.0, games_y=-130.0, bar_y=-285.0, bar_size=55.0, bar_step=84.0),
    'Minimal': dict(buttons=['settings', 'album'], bar_y=300.0, bar_size=50.0, bar_step=80.0, games=6, size=110.0, large=170.0, gap=10.0),
}
LAUNCHER, LAUNCHER_GAP = 104.0 / 126.0, 20.0       # All Software: of a game's size; from the last game
EDGE, FACES_EDGE = 620.0, 545.0            # the row ends here; here when it is as high as the profiles, as the bar always does
FACE_X, FACE_STEP, FACE_SCALE = 580.0, 60.0, 0.72
FACE_NAME = -132.0                         # from a profile to the middle of its name, left of it
CLOCK_X = 18.0                             # the clock inside its pane when both are at their standard places
LOCK_Y = -90.0                             # parental controls: on the side of the bar away from the games
BAR_ROOM = 40.0                            # between the bar and the games when it is under them, besides its half height


def _clamp(x, low, high):
    return max(low, min(high, x))


def within(d):
    """The dock section (all numbers filled in) with the places held where nothing covers anything the cursor goes to."""
    d, n, b = dict(d), d['games'], len(d['buttons'])
    d['games_y'] = min(d['games_y'], 220.0 - max(d['large'], d['size']))
    edge = FACES_EDGE if d['games_y'] + d['size'] > d['faces_y'] - 385.0 else EDGE
    d['size'] = min(d['size'], (edge + EDGE - LAUNCHER_GAP - (n - 1) * d['gap']) / (n + LAUNCHER))
    half = _wide(d) / 2
    d['games_x'] = _clamp(d['games_x'], half - EDGE, edge - half)
    d['large'] = _clamp(d['large'], d['size'], 2 * (636.0 + first(d)))         # the first one, selected, stays on the screen
    d['bar_y'] = _bar_y(d)
    left = -490.0 if abs(d['clock_y'] - d['bar_y']) < 60.0 and d['clock_x'] < -300.0 else -600.0
    pill = d['bar_size']                                                        # 100 px at 100 %
    if b > 1:                                                                   # a touch area is as wide as its step
        d['bar_step'] = _clamp(d['bar_step'], 0.92 * pill, min((FACES_EDGE - left - pill) / (b - 1), (FACES_EDGE - left) / b))
    half = ((b - 1) * d['bar_step'] + max(pill, d['bar_step'])) / 2
    d['bar_x'] = _clamp(d['bar_x'], left + half, FACES_EDGE - half)
    return d


def under(d):
    """Whether the bar is under the games (it is, whenever it is lower than they are)."""
    return d['bar_y'] < d['games_y']


def _bar_y(d):
    """Over the selected game and its title, or under the row: the side the bar is nearer to, if there is room under."""
    over = d['games_y'] + d['large'] + 90.0
    below = d['games_y'] - BAR_ROOM - 0.5 * d['bar_size']
    if below >= NUMBERS['bar_y'][1] and d['bar_y'] < (over + below) / 2:
        return _clamp(d['bar_y'], NUMBERS['bar_y'][1], below)
    return max(d['bar_y'], over)


def _wide(d):
    """Width of the row, with All Software."""
    return d['games'] * d['size'] + (d['games'] - 1) * d['gap'] + LAUNCHER_GAP + d['size'] * LAUNCHER


def first(d):
    """x of the first game's middle."""
    return d['games_x'] - _wide(d) / 2 + d['size'] / 2


def layout(v, d):
    """The layout values (theme.Theme.layout) with those the dock decides itself."""
    return {**v, 'tile_size': d['large'], 'tile_gap': 14.0, 'row_y': 0.0, 'bar_x': 0.0, 'bar_y': 0.0,
            'bar_spacing': H.BAR_STEP, 'top_y': 0.0, 'top_inset': 0.0}


def _scale(p, k):
    pack_into('<2f', p, flyt.SCALE, k, k)


def base(lyt, d, bar=None):
    """RdtBase, arranged by home_layout.base."""
    ps = flyt.parts(lyt)
    panes = {flyt.pane_name(p): p for t, p in ps if t in flyt.PANE_TAGS}

    size, step, buttons = d['size'], d['size'] + d['gap'], d['buttons']
    y, low, x0 = d['games_y'] + d['large'] / 2, d['games_y'] + size / 2, first(d)
    launcher = size * LAUNCHER
    left = x0 - size / 2
    end = (d['games'] - 1) * step + size / 2 + LAUNCHER_GAP + launcher      # of the row, from the first game's middle
    flyt.set_translate(panes['N_ScrollWindow'], 0.0, low)
    flyt.set_size(panes['N_ScrollWindow'], WIDE, 322.0)
    flyt.set_translate(panes['N_ScrollArea'], (left + x0 + end) / 2, low)
    flyt.set_size(panes['N_ScrollArea'], x0 + end - left, size)
    flyt.set_translate(panes['N_GameRoot'], x0, y)
    pack_into('<2f', panes['N_GameRoot'], flyt.SCALE, SQUEEZE, 1.0)
    pack_into('<2f', panes['N_Game'], flyt.SCALE, 1 / SQUEEZE, 1.0)
    for i in range(H.SLOTS):
        p = panes['N_Icon_%02d' % i]
        if i < d['games']:
            flyt.set_translate(p, i * step, 0.0)
        else:
            H.off(p)
    flyt.set_translate(panes['N_Icon_%02d' % H.SLOTS], end - launcher / 2, low - y)
    flyt.set_translate(panes['L_BtnFlc'], 0.0, 0.0)
    panes['L_BtnChangeUser'][0] &= ~1

    k = d['bar_size'] / 100
    flyt.set_translate(panes['N_System'], d['bar_x'], d['bar_y'])
    _scale(panes['N_System'], k)
    H.show(panes, buttons, lambda i: ((i - (len(buttons) - 1) / 2) * d['bar_step'] / k, 0.0))
    flyt.set_translate(panes['P_NavPill'], 0.0, 0.0)
    flyt.set_size(panes['P_NavPill'], (len(buttons) - 1) * d['bar_step'] / k + H.PILL, bar['thickness'] if bar else H.PILL)

    flyt.set_translate(panes['N_MyPage'], FACE_X, d['faces_y'])
    _scale(panes['N_MyPage'], FACE_SCALE)
    for i in range(8):
        flyt.set_translate(panes['L_BtnAccount_%02d' % i], 0.0, -i * FACE_STEP / FACE_SCALE)
    flyt.set_translate(panes['L_ChildLock'], d['bar_x'], d['bar_y'] + LOCK_Y * (-1 if under(d) else 1))
    flyt.set_translate(panes['L_Hud'], d['hud_x'], d['hud_y'])
    return flyt.rebuild(lyt, ps)


def _edit(files, name, fn):
    k = 'blyt/%s.bflyt' % name
    ps = flyt.parts(files[k])
    fn(lambda n, tags=flyt.PANE_TAGS: flyt.pane(ps, n, tags))
    files[k] = flyt.rebuild(files[k], ps)


def arrange(files, d, games=None, bar=None):
    """The HOME archive (edited in place) after home_layout.arrange with the values of `layout` and no `games`."""
    from .custom_icon import BUTTONS
    from .home_columns import launcher
    small, large, k = d['size'], d['large'], d['bar_size'] / 100
    name = 'blyt/RdtBase.bflyt'
    files[name] = base(files[name], d, bar)

    def game(pane):
        flyt.set_translate(pane('B_Hit'), 0.0, (small - large) / 2)
        flyt.set_size(pane('B_Hit'), small + d['gap'] - 2, small)
    _edit(files, 'RdtBtnIconGame', game)
    look = {'opacity': 100.0, 'tilt': 0.0, 'width': 100.0, 'move': 'none', **(games or {}),
            'size': 100 * small / large, 'drop': (large - small) / 2 * H.TILE / large}
    H.pick(files, look, H.PICKS[:1])
    name = 'blyt/RdtBtnFullLauncher.bflyt'
    files[name] = launcher(files[name], small * LAUNCHER)

    def button(pane):                                       # side by side without a gap, as in the standard bar
        hit(pane('B_Hit'), d['bar_step'] - 2, 96 * k, k)
        _scale(pane('N_Tip'), 0.88 / k)                     # as large as under the standard bar
    for b in d['buttons']:
        _edit(files, BUTTONS[b][0], button)

    def face(pane):
        hit(pane('B_Hit'), FACE_STEP - 2, FACE_STEP - 2, FACE_SCALE)
        flyt.set_translate(pane('N_Tip'), FACE_NAME / FACE_SCALE, 0.0)
    _edit(files, 'RdtBtnMyPage', face)

    def clock(pane):
        x, y, _ = flyt.translate(pane('L_Time'))
        right = d['clock_x'] - NUMBERS['clock_x'][0] - (d['hud_x'] - NUMBERS['hud_x'][0])
        flyt.set_translate(pane('L_Time'), x + CLOCK_X + right, y + d['clock_y'] - d['hud_y'])
    _edit(files, 'Hud', clock)
