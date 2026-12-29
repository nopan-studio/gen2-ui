"""HOME with a row of small games at the bottom, the bar at the top with only the chosen buttons, the profiles in a column
at the right, the clock at the top left, and signal and battery beside the footer (theme section `dock`). Experimental.

Published layouts for the same program do all of this (ThemezerNX/Layouts, for example "FairTech Animated"); the places here are our own:

- a button that is not wanted is switched off AND far off the screen, as the game slots that are left out in
  home_columns (seen on a console: the cursor never goes there). An older version of ours only emptied its pictures,
  so the cursor still stopped at it;
- the games do not scroll (home_columns has the how and why), so the first games are on HOME, the rest in All Software;
- a game's touch area is as wide as its step, although the selected game is drawn larger, over its neighbours: the
  cursor goes by the touch areas. All games stand on one line, so the smaller ones are lower (home_layout.pick);
- the program lines the parts of Hud up from the right by their widths, so the clock is moved inside its own pane (L_Time).

Runs after home_layout.arrange, with the layout values of `layout`. Numbers are px of a 1280 x 720 screen from its
middle, y up.
"""
from struct import pack_into

from ..formats import flyt
from . import home_layout as H
from .home_columns import AWAY, SQUEEZE, WIDE

# button in the theme file: its part in RdtBase, as in custom_icon.BUTTONS
STANDARD = ('power', 'album', 'settings', 'controllers')
GAMES, STEP, FIRST_X = 8, 134.0, -520.0
SMALL, LARGE, GROUND = 126.0, 204.0, -274.0        # a game, the selected game, the line they stand on
LAUNCHER_X, LAUNCHER = 553.0, 104.0
TOP = 295.0                                        # height of the bar, the clock and the first profile
BAR_SCALE, BAR_STEP = 0.7, 112.0
FACE_X, FACE_STEP, FACE_SCALE = 580.0, 60.0, 0.72
FACE_NAME = -132.0                                 # from a profile to the middle of its name, left of it
HUD_X, HUD_Y = -340.0, -325.0                      # its right end; right of the footer's controller
CLOCK_X = 18.0                                     # the clock inside its pane: ends near CLOCK_END
CLOCK_END = -492.0                                 # about where it ends on the screen, for the editor's drawing
LOCK_Y = 205.0                                     # parental controls: under the bar


def layout(v):
    """The layout values (theme.Theme.layout) with those the dock decides itself."""
    return {**v, 'tile_size': LARGE, 'tile_gap': 14.0, 'row_y': 0.0, 'bar_x': 0.0, 'bar_y': 0.0,
            'bar_spacing': H.BAR_STEP, 'top_y': 0.0, 'top_inset': 0.0}


def _scale(p, k):
    pack_into('<2f', p, flyt.SCALE, k, k)


def _off(p):
    flyt.set_translate(p, 1.0, AWAY)
    p[0] &= ~1


def base(lyt, buttons, bar=None):
    """RdtBase, arranged by home_layout.base."""
    from .custom_icon import BUTTONS
    ps = flyt.parts(lyt)
    panes = {flyt.pane_name(p): p for t, p in ps if t in flyt.PANE_TAGS}

    y, low = GROUND + LARGE / 2, GROUND + SMALL / 2
    left, right = FIRST_X - STEP / 2, LAUNCHER_X + LAUNCHER / 2
    flyt.set_translate(panes['N_ScrollWindow'], 0.0, low)
    flyt.set_size(panes['N_ScrollWindow'], WIDE, 322.0)
    flyt.set_translate(panes['N_ScrollArea'], (left + right) / 2, low)
    flyt.set_size(panes['N_ScrollArea'], right - left, STEP)
    flyt.set_translate(panes['N_GameRoot'], FIRST_X, y)
    pack_into('<2f', panes['N_GameRoot'], flyt.SCALE, SQUEEZE, 1.0)
    pack_into('<2f', panes['N_Game'], flyt.SCALE, 1 / SQUEEZE, 1.0)
    for i in range(H.SLOTS):
        p = panes['N_Icon_%02d' % i]
        if i < GAMES:
            flyt.set_translate(p, i * STEP, 0.0)
        else:
            _off(p)
    flyt.set_translate(panes['N_Icon_%02d' % H.SLOTS], LAUNCHER_X - FIRST_X, low - y)
    flyt.set_translate(panes['L_BtnFlc'], 0.0, 0.0)
    panes['L_BtnChangeUser'][0] &= ~1

    k = BAR_SCALE
    flyt.set_translate(panes['N_System'], 0.0, TOP)
    _scale(panes['N_System'], k)
    for name, (_, part, _) in BUTTONS.items():
        if name in buttons:
            flyt.set_translate(panes[part], (buttons.index(name) - (len(buttons) - 1) / 2) * BAR_STEP / k, 0.0)
        else:
            _off(panes[part])
    flyt.set_translate(panes['P_NavPill'], 0.0, 0.0)
    flyt.set_size(panes['P_NavPill'], (len(buttons) - 1) * BAR_STEP / k + H.PILL, bar['thickness'] if bar else H.PILL)

    flyt.set_translate(panes['N_MyPage'], FACE_X, TOP)
    _scale(panes['N_MyPage'], FACE_SCALE)
    for i in range(8):
        flyt.set_translate(panes['L_BtnAccount_%02d' % i], 0.0, -i * FACE_STEP / FACE_SCALE)
    flyt.set_translate(panes['L_ChildLock'], 0.0, LOCK_Y)
    flyt.set_translate(panes['L_Hud'], HUD_X, HUD_Y)
    return flyt.rebuild(lyt, ps)


def _edit(files, name, fn):
    k = 'blyt/%s.bflyt' % name
    ps = flyt.parts(files[k])
    fn(lambda n, tags=flyt.PANE_TAGS: flyt.pane(ps, n, tags))
    files[k] = flyt.rebuild(files[k], ps)


def arrange(files, buttons, games=None, bar=None):
    """The HOME archive (edited in place) after home_layout.arrange with the values of `layout` and no `games`."""
    from .custom_icon import BUTTONS
    from .home_columns import launcher
    k = 'blyt/RdtBase.bflyt'
    files[k] = base(files[k], buttons, bar)

    def game(pane):
        flyt.set_translate(pane('B_Hit'), 0.0, (SMALL - LARGE) / 2)
        flyt.set_size(pane('B_Hit'), STEP - 2, STEP - 2)
    _edit(files, 'RdtBtnIconGame', game)
    look = {'opacity': 100.0, 'tilt': 0.0, 'width': 100.0, 'move': 'none', **(games or {}),
            'size': 100 * SMALL / LARGE, 'drop': (LARGE - SMALL) / 2 * H.TILE / LARGE}
    H.pick(files, look, H.PICKS[:1])
    k = 'blyt/RdtBtnFullLauncher.bflyt'
    files[k] = launcher(files[k], LAUNCHER)

    def button(pane):
        flyt.set_translate(pane('B_Hit'), 0.0, 0.0)
        flyt.set_size(pane('B_Hit'), 90.0, 90.0)
        _scale(pane('N_Tip'), 0.88 / BAR_SCALE)            # as large as under the standard bar
    for name in buttons:
        _edit(files, BUTTONS[name][0], button)

    def face(pane):
        flyt.set_translate(pane('N_Tip'), FACE_NAME / FACE_SCALE, 0.0)
    _edit(files, 'RdtBtnMyPage', face)

    def clock(pane):
        x, y, _ = flyt.translate(pane('L_Time'))
        flyt.set_translate(pane('L_Time'), x + CLOCK_X, y + TOP - HUD_Y)
    _edit(files, 'Hud', clock)
