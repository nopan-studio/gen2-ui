"""All icon sets for the nine HOME buttons: the classic shapes in their styles (gen2ui.rounded) and the
sets here, which show other things. Like those they are original drawings, made by code. Whatever the
look, each icon is one thing that tells what its button does.

everyday: things around the house and the arcade, as lines
cute:     the same with little faces, filled

modern, geometric, formal and glass are in gen2ui.icon_looks; retro, arcade, monsters and cozy in gen2ui.icon_themes;
space, sea, tiles and shapes in gen2ui.icon_worlds; quest and dots in gen2ui.icon_grids; oneline, onecut, brush and
paper in gen2ui.icon_minimal.
"""
from functools import lru_cache

import numpy as np

from . import icon_grids as grids, icon_looks as looks, icon_minimal as minimal, icon_themes as themes, icon_worlds as worlds, rounded
from .icon_art import _Art
from .icon_themes import _gear
from .rounded import _arc, _bezier, _box, _corners


# ---- everyday ---------------------------------------------------------------------------------

def _friends(s):
    s.ring(15, 12.6, 5.4)
    s.line((5.2, 33), *_arc(15, 31.6, 9.8, 9.4, 180, 360), (24.8, 33), (5.2, 33))
    s.line(*_arc(25.4, 12.6, 5.4, 5.4, -75, 75))
    s.line(*_arc(25, 31.6, 9.8, 9.4, -62, 0), (34.8, 33), (31, 33))


def _newspaper(s):
    s.line(*_box(4.8, 6.4, 28.4, 33.6, 3.2))
    s.line((28.4, 13.6), (32, 13.6), *_arc(32, 16.8, 3.2, 3.2, 270, 360, 12), *_arc(31.8, 30.2, 3.4, 3.4, 0, 90, 12), (25, 33.6))
    s.fill(_box(9.8, 11.4, 16.6, 18.4, 1.2))
    s.line((20.6, 12.7), (23.4, 12.7), pen=2.6)
    s.line((20.6, 17.1), (23.4, 17.1), pen=2.6)
    s.line((11.1, 22.9), (23.4, 22.9), pen=2.6)
    s.line((11.1, 28), (19, 28), pen=2.6)


def _storefront(s):
    s.line((4.8, 14.6), (8.4, 6), (31.6, 6), (35.2, 14.6), (4.8, 14.6))
    for i in range(4):
        s.fill(_arc(8.6 + 7.6 * i, 14.6, 4.1, 5.4, 0, 180, 20))
    s.line((7.6, 21), (7.6, 34.2), (32.4, 34.2), (32.4, 21))
    s.fill(_box(20, 24.4, 27, 35, 1.4))
    s.line((12.6, 25.8), (15.4, 25.8))


def _camera(s):
    s.line(*_corners([(4.6, 11.4), (12.2, 11.4), (15, 6.6), (25, 6.6), (27.8, 11.4), (35.4, 11.4), (35.4, 33.4), (4.6, 33.4)],
                     [5, 2, 2.4, 2.4, 2, 5, 5, 5]))
    s.ring(20, 21.8, 6.2)
    s.dot(30, 16.6, 1.7)


def _nodes(s):
    for x, y in ((29, 9.4), (10, 20), (29, 30.6)):
        s.ring(x, y, 4.5)
    s.line((14.4, 17.6), (24.6, 11.8))
    s.line((14.4, 22.4), (24.6, 28.2))


def _arcade(s):
    s.line(*_box(4.8, 24, 35.2, 34.4, 4))
    s.line((15, 23), (15, 12))
    s.dot(15, 10.4, 6)
    s.line((26, 19.6), (30, 19.6), pen=4)


def _cartridge(s):
    s.line(*_corners([(7, 5.4), (27.6, 5.4), (33, 10.8), (33, 34.6), (7, 34.6)], [4, 1.6, 1.6, 4, 4]))
    s.line(*_box(12.8, 12.4, 27.2, 21.6, 2), pen=2.6)
    for x in (14, 20, 26):
        s.line((x, 28), (x, 34), pen=2.6)


def _sliders(s):
    for x, y in ((26, 9), (13, 20), (25, 31)):
        s.line((5.4, y), (34.6, y))
        s.cut_dot(x, y, 4.2)
        s.ring(x, y, 4.2)


def _plug(s):
    s.line((14, 5.6), (14, 13))
    s.line((26, 5.6), (26, 13))
    s.line((6.8, 13.6), (33.2, 13.6))
    s.line((9.6, 13.6), (9.6, 18.4), *_arc(20, 18.4, 10.4, 9.8, 180, 0), (30.4, 13.6))
    s.line((20, 28.2), (20, 34.8))


# ---- cute -------------------------------------------------------------------------------------

def _face(s, x, y, w=5.4, k=1.0):
    for side in (-w, w):
        s.cut_dot(x + side, y, 1.95 * k)
    s.cut_line(*_arc(x, y + 0.8 * k, 2.5 * k, 2.7 * k, 15, 165, 16), pen=1.9 * k)


def _cloud(s):
    s.dot(12, 23.4, 8)
    s.dot(20.6, 17.6, 10.6)
    s.dot(29, 24.2, 7.2)
    s.fill([(12, 20), (29, 20), (29, 31.4), (12, 31.4)])
    _face(s, 20, 21.4)


def _letter(s):
    s.fill(_box(4, 7, 36, 33.6, 6))
    s.cut_line((3, 8.4), (17.4, 17.8), *_arc(20, 14.2, 4.4, 4.4, 126, 54, 10), (22.6, 17.8), (37, 8.4), pen=2)
    _face(s, 20, 24.6)


def _snapshot(s):
    s.fill(_box(12.4, 5.6, 27.6, 16, 3.6))
    s.fill(_box(4, 10, 36, 34.4, 7.4))
    s.cut_dot(20, 22.2, 8.8)
    s.dot(20, 22.2, 6.4)
    s.cut_line(*_arc(20, 22.2, 3.4, 3.4, 180, 270, 12), pen=1.8)
    s.cut_dot(31, 15.4, 1.6)


def _kitty_pad(s):
    for m in (1, -1):
        s.fill([(20 + m * (x - 20), y) for x, y in _corners([(5.6, 20), (6.2, 5.4), (18.4, 13)], [1, 3, 1])])
    s.fill(_box(3.8, 11, 36.2, 33.6, 10))
    s.cut_line((8.6, 20.6), (14.8, 20.6), pen=2.5)
    s.cut_line((11.7, 17.5), (11.7, 23.7), pen=2.5)
    for x, y in ((0, -3), (3, 0), (0, 3), (-3, 0)):
        s.cut_dot(28.3 + x, 20.6 + y, 1.4)
    for x in (18.1, 21.9):
        s.cut_line(*_arc(x, 24.6, 1.9, 2.1, 5, 175, 14), pen=1.8)


def _game(s):
    s.fill(_corners([(6.4, 4), (27.4, 4), (33.6, 10.2), (33.6, 36), (6.4, 36)], [5.5, 2, 2, 5, 5]))
    _face(s, 20, 17)
    for x in (13.4, 20, 26.6):
        s.cut_line((x, 29.4), (x, 38), pen=2.3)


def _sleepy_moon(s):
    s.dot(17.8, 21.4, 14)
    s.cut_dot(25.6, 14.4, 11.4)
    s.cut_line(*_arc(9.8, 21.4, 2.3, 2.2, 10, 170, 14), pen=1.8)
    s.cut_line(*_arc(18.6, 27.4, 2.3, 2.2, 10, 170, 14), pen=1.8)
    s.line((23, 13.6), (29.4, 13.6), (23, 21), (29.4, 21), pen=2.7)
    s.line((30.8, 5), (35, 5), (30.8, 9.8), (35, 9.8), pen=2.2)


def _bag(s):
    s.line((13.2, 13), *_arc(20, 11, 6.8, 6.8, 180, 360), (26.8, 13), pen=2.9)
    s.fill(_corners([(7, 12), (33, 12), (35.6, 36), (4.4, 36)], [2.4, 2.4, 4, 4]))
    _face(s, 20, 22.6)


def _present(s):
    s.line(*_bezier((20, 12), (5, 13.4), (10.4, -1), (20, 12)), pen=3)
    s.line(*_bezier((20, 12), (35, 13.4), (29.6, -1), (20, 12)), pen=3)
    s.fill(_box(4, 11.6, 36, 18.4, 2.8))
    s.fill(_box(6.2, 20.4, 33.8, 35.6, 4.6))
    s.fill(_box(6.2, 20.4, 33.8, 26, 1))
    _face(s, 20, 26)


def _smiling_gear(s):
    _gear(s, 0)
    s.cut_line(*_arc(20, 20, 10.4, 10.4, 0, 360, 60), pen=1.7)
    _face(s, 20, 18.8, 4, .95)


# ---- the sets ---------------------------------------------------------------------------------

_BUTTONS = tuple(rounded.ICONS)
SETS = {name: dict(zip(_BUTTONS, draw)) for name, draw in {
    'everyday': (_friends, _newspaper, _storefront, _camera, _nodes, _arcade, _cartridge, _sliders, _plug),
    'cute': (_cloud, _letter, _bag, _snapshot, _present, _kitty_pad, _game, _smiling_gear, _sleepy_moon),
}.items()} | {name: dict(zip(_BUTTONS, draw)) for name, draw in (looks.SETS | themes.SETS | worlds.SETS | grids.SETS | minimal.SETS).items()}
NAMES = (*rounded.STYLES, *SETS)
# as rounded.FIT: (scale, middle x, middle y) of drawings that would look too big, small, high or low
FIT = {
    ('everyday', 'news'): (0.96, 20, 20), ('everyday', 'shop'): (0.96, 20, 20.1), ('everyday', 'album'): (0.97, 20, 20.3),
    ('everyday', 'share'): (1, 20, 20), ('everyday', 'controllers'): (1, 20, 20.8), ('everyday', 'cards'): (0.98, 20, 20),
    ('everyday', 'settings'): (0.95, 20, 20), ('everyday', 'power'): (1.03, 20, 19.8),
    ('cute', 'online'): (1.04, 20, 19.8), ('cute', 'settings'): (0.97, 20, 20),
    ('cute', 'power'): (1.02, 20, 19.6),
}


@lru_cache(maxsize=None)
def icon(button, px, name):
    """(px, px) uint8 coverage of a button's icon in the set `name`."""
    if name not in SETS:
        return rounded.icon(button, px, name)
    s = _Art(px / rounded.ICON[0], rounded.PEN, FIT.get((name, button)) or (looks.FIT | themes.FIT | worlds.FIT | minimal.FIT).get(name, {}).get(button, (1, 20, 20)))
    SETS[name][button](s)
    out = np.uint8(np.round(s.coverage() * 255))
    out.flags.writeable = False
    return out
