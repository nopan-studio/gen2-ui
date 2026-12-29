"""The console's footer: the picture of the console with its controllers, bottom left, and the button hints, bottom right
(theme section `footer`).

Both are parts of FooterAll in qlaunch's common.szs, not of HOME, and that file cannot tell its screens apart: what is changed here
also changes in System Settings and on every other screen of that program. Two layouts others made do the same on a console:
JAG Layout (Migush) moves L_Ctrl, Complete No Footer (NSX) hides N_Root_00; both in ThemezerNX/Layouts.

Numbers are px of a 1280 x 720 screen, to the right and up from the standard place.
"""
from ..formats import flyt
from .home_layout import _move

ICON = (55.0, 21.0, 69.0, 30.0)            # the picture on the standard screen: from the left and the bottom edge, width, height
HINTS = (930.0, 21.0, 300.0, 30.0)         # the room for the hints
MOVE = (-51.0, 1152.0, -17.0, 665.0)       # how far the picture can be moved: left, right, down, up; all of it stays on the screen
AWAY = -2000.0                             # and this far down it goes when the footer is hidden


def arrange(files, footer):
    """The common archive (edited in place). footer: {'icon': (x, y), 'shown': bool}"""
    k = 'blyt/FooterAll.bflyt'
    ps = flyt.parts(files[k])

    def pane(name):
        return flyt.pane(ps, name, ('pan1', 'prt1'))
    if footer['shown']:
        _move(pane('L_Ctrl'), *footer['icon'])
    else:                                  # not shown, and off the screen for an animation that shows it again
        pane('N_Root_00')[0] &= ~1
        _move(pane('L_Ctrl'), 0.0, AWAY)
        _move(pane('N_Right'), 0.0, AWAY)
    files[k] = flyt.rebuild(files[k], ps)
