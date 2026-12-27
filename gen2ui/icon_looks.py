"""Four icon sets that are about a look: original drawings, made by code (see gen2ui.icon_sets).

modern:    lines, with the part that matters filled
geometric: circles, squares and triangles only
formal:    engraved: square shapes with a fine line round them
glass:     panes of glass: see-through, with light on their edges; what is on them is solid
"""
import numpy as np

from .icon_art import _flip, _turned
from .icon_themes import _gear
from .rounded import _arc, _bezier, _box, _corners


def _pad_shape():
    return (_bezier((11.6, 8.4), (17, 9.6), (23, 9.6), (28.4, 8.4)) + _bezier((28.4, 8.4), (35.4, 7.2), (39.4, 20), (38.4, 28)) +
            _bezier((38.4, 28), (37.4, 35), (31.4, 34.8), (28, 29.6)) + _bezier((28, 29.6), (26, 26.8), (14, 26.8), (12, 29.6)) +
            _bezier((12, 29.6), (8.6, 34.8), (2.6, 35), (1.6, 28)) + _bezier((1.6, 28), (.6, 20), (4.6, 7.2), (11.6, 8.4)))


def _power_sign(s, x, y, r, pen):
    """The power sign, cut out."""
    s.cut_line(*_arc(x, y, r, r, -48, 228, 50), pen=pen)
    s.cut_line((x, y - r * 1.3), (x, y - r * .1), pen=pen)


# ---- modern -----------------------------------------------------------------------------------

LINE = 2.8


def _line_globe(s):
    s.ring(20, 20, 14.8, LINE)
    s.line(*_arc(20, 20, 6.4, 14.8, 0, 360, 60), pen=LINE)
    s.line((5.2, 20), (34.8, 20), pen=LINE)


def _bell(s):
    side = _bezier((6.4, 28.4), (10.6, 23.6), (10.2, 20), (10.2, 15.8))
    s.line(*side, *_arc(20, 15.4, 9.8, 10, 180, 360), *_flip(side)[::-1], side[0], pen=LINE)
    s.fill([*_arc(20, 32, 4.8, 4.6, 0, 180)])


def _line_bag(s):
    s.line(*_corners([(7.4, 12.6), (32.6, 12.6), (34.8, 34.8), (5.2, 34.8)], [3, 3, 5, 5]), pen=LINE)
    s.line((13.4, 18.4), (13.4, 11), *_arc(20, 11, 6.6, 6.2, 180, 360), (26.6, 18.4), pen=LINE)


def _line_picture(s):
    s.line(*_box(5.2, 5.2, 34.8, 34.8, 6), pen=LINE)
    s.dot(14, 14, 2.9)
    s.poly([(9, 31), (9, 27.6), (15.4, 21.6), (19, 24.8), (25.8, 16.4), (31, 23), (31, 31)], [1.4, 1, 1.4, .6, 1.4, 1, 1.4])


def _line_share(s):
    s.line((10, 20), (29.4, 9.4), pen=LINE)
    s.line((10, 20), (29.4, 30.6), pen=LINE)
    for x, y in ((10, 20), (29.4, 9.4), (29.4, 30.6)):
        s.dot(x, y, 5)


def _line_pad(s):
    s.line(*_pad_shape(), pen=LINE)
    s.line((10, 17.6), (16, 17.6), pen=2.5)
    s.line((13, 14.6), (13, 20.6), pen=2.5)
    s.dot(24.6, 19.4, 1.9)
    s.dot(29, 15.6, 1.9)


def _line_cartridge(s):
    s.line(*_corners([(7.4, 5.2), (26.4, 5.2), (32.6, 11.4), (32.6, 34.8), (7.4, 34.8)], [4.4, 2, 2, 4.4, 4.4]), pen=LINE)
    s.fill(_box(12.4, 13.4, 27.6, 23.4, 1.8))
    for x in (14, 20, 26):
        s.line((x, 28.6), (x, 34), pen=2.4)


def _line_gear(s):
    a = np.linspace(0, 2 * np.pi, 361)
    r = 13.4 + 1.9 * np.tanh(2.6 * np.cos(8 * a + np.pi))
    s.line(*zip(20 + r * np.cos(a), 20 + r * np.sin(a)), pen=LINE)
    s.dot(20, 20, 4.6)


def _line_power(s):
    s.line(*_arc(20, 21, 14, 14, -48, 228, 80), pen=LINE)
    s.line((20, 4.6), (20, 19), pen=LINE)


# ---- geometric --------------------------------------------------------------------------------

def _disc_globe(s):
    s.dot(20, 20, 16.2)
    s.cut_line(*_arc(20, 20, 7.4, 17.4, 0, 360, 60), pen=2.3)
    s.cut_line((3, 20), (37, 20), pen=2.3)


def _square_message(s):
    s.fill([(4, 4.4), (36, 4.4), (36, 27.4), (18.4, 27.4), (8.6, 36.6), (8.6, 27.4), (4, 27.4)])
    s.cut(_box(9.6, 10.4, 30.4, 13.8))
    s.cut(_box(9.6, 18, 22.6, 21.4))


def _square_bag(s):
    s.fill(_box(5, 14, 35, 36))
    s.fill(_arc(20, 14, 10, 10, 180, 360))
    s.cut(_arc(20, 14, 5.4, 5.4, 180, 360) + [(25.4, 14.1), (14.6, 14.1)])


def _square_picture(s):
    s.fill(_box(4.6, 4.6, 35.4, 35.4))
    s.cut_dot(13.2, 13.2, 4)
    s.cut([(8.6, 31.4), (22.4, 14.6), (31.4, 25.6), (31.4, 31.4)])


def _two_ways(s):
    for f in (lambda p: p, lambda p: [(40 - x, 40 - y) for x, y in p]):
        s.fill(f([(4, 8.8), (21, 8.8), (21, 3.6), (36.4, 11.8), (21, 20), (21, 14.8), (4, 14.8)]))


def _pill_pad(s):
    s.fill(_box(2.8, 9.6, 37.2, 30.4, 10.4))
    s.cut(_box(8.2, 18.2, 17.4, 21.8))
    s.cut(_box(11, 15.4, 14.6, 24.6))
    s.cut_dot(27.2, 20, 4.2)


def _square_cartridge(s):
    s.fill([(6, 3.8), (25.4, 3.8), (34, 12.4), (34, 36.2), (6, 36.2)])
    s.cut(_box(11.4, 13.4, 28.6, 24.4))
    for x in (13.4, 20, 26.6):
        s.cut(_box(x - 1.3, 29.6, x + 1.3, 37))


def _switches(s):
    for y, x in ((11.6, 27.6), (28.4, 12.4)):
        s.fill(_box(4, y - 7.4, 36, y + 7.4, 7.4))
        s.cut_dot(x, y, 4.6)


def _broad_power(s):
    ring = _arc(20, 21.6, 14.8, 14.8, -52, 232, 80), _arc(20, 21.6, 9, 9, 232, -52, 80)
    s.fill([*ring[0], *ring[1]])
    s.fill(_box(17.1, 3.8, 22.9, 21))


# ---- formal -----------------------------------------------------------------------------------

def _smaller(ink, r):
    """The drawing without its outermost r pixels."""
    out = ink.copy()
    for a in np.radians(np.arange(0, 360, 10)):
        for d in (r / 2, r):
            out &= np.roll(ink, (round(d * np.sin(a)), round(d * np.cos(a))), (0, 1))
    return out


def _engraved(shape, cuts):
    def draw(s):
        shape(s)
        whole = s.ink
        s.ink = _smaller(whole, 3.1 * s.per_unit)
        cuts(s)
        s.ink = s.ink | whole & ~_smaller(whole, 1.55 * s.per_unit)
    return draw


def _formal_globe(s):
    s.dot(20, 20, 16)


def _formal_globe_cuts(s):
    s.cut_line(*_arc(20, 20, 5.8, 13.4, 0, 360, 60), pen=1.6)
    for y in (13.8, 20, 26.2):
        s.cut_line((5, y), (35, y), pen=1.6)


def _gazette(s):
    s.fill(_box(4.6, 5, 35.4, 35, .4))


def _gazette_cuts(s):
    s.cut(_box(10.4, 10.6, 29.6, 14, .2))
    s.cut(_box(10.4, 17.4, 18.6, 29.4, .2))
    for y in (18.4, 23.4, 28.4):
        s.cut(_box(21.2, y - 1, 29.6, y + 1, .1))


def _boutique_bag(s):
    s.fill([(6.6, 13), (33.4, 13), (35.4, 36.6), (4.6, 36.6)])


def _boutique_cuts(s):
    s.cut_line((13.4, 14), (13.4, 20.6), pen=1.7)
    s.cut_line((26.6, 14), (26.6, 20.6), pen=1.7)


def _boutique(s):
    _engraved(_boutique_bag, _boutique_cuts)(s)
    s.line((13.4, 13), (13.4, 9.4), *_arc(20, 9.6, 6.6, 6, 180, 360), (26.6, 13), pen=1.7)


def _gallery(s):
    s.fill(_box(4, 5.6, 36, 34.4, .4))


def _gallery_cuts(s):
    s.cut(_box(9.6, 11.2, 30.4, 28.8, .2))
    s.dot(14.4, 15.8, 1.9)
    s.fill([(10.6, 27.8), (17.4, 20), (20.4, 23.4), (24.4, 17), (29.4, 24), (29.4, 27.8)])


def _formal_share(s):
    ends = ((29, 9.6), (10.6, 20), (29, 30.4))
    for a, b in ((0, 1), (1, 2)):
        s.line(ends[a], ends[b], pen=1.7)
    for x, y in ends:
        s.cut_dot(x, y, 6.6)
        s.dot(x, y, 6.6)
        s.cut_dot(x, y, 5.05)
        s.dot(x, y, 3.5)


def _formal_pad(s):
    s.fill(_corners([(9, 9), (31, 9), (35.6, 13), (38.4, 31), (31.6, 31), (26.6, 25.4), (13.4, 25.4), (8.4, 31), (1.6, 31), (4.4, 13)], .5))


def _formal_pad_cuts(s):
    s.cut(_box(8.8, 16.4, 16.2, 18.8, .1))
    s.cut(_box(11.3, 13.9, 13.7, 21.3, .1))
    for x, y in ((0, -2.7), (2.7, 0), (0, 2.7), (-2.7, 0)):
        s.cut(_turned(_box(-1.05, -1.05, 1.05, 1.05, .1), 45, 27.5 + x, 17.6 + y))


def _formal_card(s):
    s.fill([(6.8, 4), (27.2, 4), (33.2, 10), (33.2, 36), (6.8, 36)])


def _formal_card_cuts(s):
    s.cut(_box(12.4, 12.2, 27.6, 22, .2))
    s.cut(_box(12.4, 25, 27.6, 26.8, .1))
    s.cut(_box(12.4, 29, 21.4, 30.8, .1))


def _formal_gear(s):
    for a in np.arange(8) * 45:
        s.fill(_turned([(-4.4, -10), (-3.5, -17), (3.5, -17), (4.4, -10)], a))
    s.dot(20, 20, 13.2)
    s.cut_dot(20, 20, 4.2)


def _seal(s):
    _power_sign(s, 20, 21.4, 6.4, 2.4)


# ---- glass ------------------------------------------------------------------------------------

def _glass(*panes, marks):
    """See-through panes, one behind the other, with solid marks on the front one."""
    def draw(s):
        light = ((s.x - 20) + (s.y - 20)) / 28                                # -1 at the top left, 1 at the bottom right
        out = np.zeros(s.ink.shape, np.float32)
        for pane in panes:
            s.ink = np.zeros(s.ink.shape, bool)
            pane(s)
            body, edge = s.ink, s.ink & ~_smaller(s.ink, 1.5 * s.per_unit)
            alpha = np.where(edge, .62 + .38 * np.clip(np.abs(light) * 1.5, 0, 1), np.clip(.33 - .12 * light, .2, .46))
            out = np.where(body, np.maximum(alpha, 1 - (1 - alpha) * (1 - .5 * out)), out)
        s.ink = np.zeros(s.ink.shape, bool)
        marks(s)
        s.ink = np.maximum(out, s.ink)
    return draw


def _glass_globe(s):
    s.dot(20, 20, 16)


def _globe_marks(s):
    s.line(*_arc(20, 20, 6.4, 14.8, 0, 360, 60), pen=2)
    s.line((5.2, 20), (34.8, 20), pen=2)


def _glass_bubble(s):
    s.fill(_box(3.6, 5, 36.4, 29.6, 9))
    s.poly([(9, 26), (21, 26), (10.4, 36.6)], 1.6)


def _bubble_marks(s):
    s.line((11.6, 14), (28.4, 14), pen=2.8)
    s.line((11.6, 20.6), (22, 20.6), pen=2.8)


def _glass_bag(s):
    s.fill(_corners([(6.4, 11.4), (33.6, 11.4), (35.6, 36.4), (4.4, 36.4)], [5, 5, 7, 7]))


def _bag_marks(s):
    s.line((13.2, 18), (13.2, 10.4), *_arc(20, 10.4, 6.8, 6.4, 180, 360), (26.8, 18), pen=2.7)


def _glass_photo_behind(s):
    s.fill(_turned(_box(-13, -11.6, 13, 11.6, 5), 12, 23, 15.6))


def _glass_photo(s):
    s.fill(_box(3.4, 11.4, 32.6, 36, 6.4))


def _photo_marks(s):
    s.dot(11.4, 18.6, 2.7)
    s.poly([(7.4, 32), (15.6, 23.4), (19, 26.6), (23.4, 20.6), (29.2, 28), (29.2, 32)], 1.3)


def _glass_nodes(s):
    for x, y in ((29.2, 9.8), (10.2, 20), (29.2, 30.2)):
        s.dot(x, y, 6.8)


def _node_marks(s):
    s.line((10.2, 20), (29.2, 9.8), pen=2.3)
    s.line((10.2, 20), (29.2, 30.2), pen=2.3)
    for x, y in ((29.2, 9.8), (10.2, 20), (29.2, 30.2)):
        s.dot(x, y, 2.9)


def _glass_pad(s):
    s.fill(_pad_shape())


def _pad_marks(s):
    s.line((8.4, 18.4), (15.2, 18.4), pen=2.6)
    s.line((11.8, 15), (11.8, 21.8), pen=2.6)
    for x, y in ((0, -3.2), (3.2, 0), (0, 3.2), (-3.2, 0)):
        s.dot(28.2 + x, 18.4 + y, 1.6)


def _glass_cartridge_behind(s):
    s.fill(_turned(_corners([(-10.4, -13.4), (5, -13.4), (10.4, -8), (10.4, 13.4), (-10.4, 13.4)], [3.6, 2, 2, 3.6, 3.6]), 14, 24.4, 17.6))


def _glass_cartridge(s):
    s.fill(_corners([(4.4, 7), (20.6, 7), (27, 13.4), (27, 36.4), (4.4, 36.4)], [4, 2, 2, 4, 4]))


def _cartridge_marks(s):
    s.fill(_box(9, 16, 22.4, 25.4, 1.8))
    for x in (10.6, 15.7, 20.8):
        s.line((x, 30.4), (x, 33.4), pen=2.2)


def _glass_gear(s):
    _gear(s, 0)


def _gear_marks(s):
    s.ring(20, 20, 5.6, 2.9)


def _power_marks(s):
    s.line(*_arc(20, 21, 7.4, 7.4, -48, 228, 50), pen=2.9)
    s.line((20, 10.6), (20, 19.6), pen=2.9)


SETS = {
    'modern': (_line_globe, _bell, _line_bag, _line_picture, _line_share, _line_pad, _line_cartridge, _line_gear, _line_power),
    'geometric': (_disc_globe, _square_message, _square_bag, _square_picture, _two_ways, _pill_pad, _square_cartridge, _switches, _broad_power),
    'formal': (_engraved(_formal_globe, _formal_globe_cuts), _engraved(_gazette, _gazette_cuts), _boutique, _engraved(_gallery, _gallery_cuts),
               _formal_share, _engraved(_formal_pad, _formal_pad_cuts), _engraved(_formal_card, _formal_card_cuts),
               _engraved(_formal_gear, lambda s: None), _engraved(_formal_globe, _seal)),
    'glass': (_glass(_glass_globe, marks=_globe_marks), _glass(_glass_bubble, marks=_bubble_marks), _glass(_glass_bag, marks=_bag_marks),
              _glass(_glass_photo_behind, _glass_photo, marks=_photo_marks), _glass(_glass_nodes, marks=_node_marks),
              _glass(_glass_pad, marks=_pad_marks), _glass(_glass_cartridge_behind, _glass_cartridge, marks=_cartridge_marks),
              _glass(_glass_gear, marks=_gear_marks), _glass(_glass_globe, marks=_power_marks)),
}
# as rounded.FIT: (scale, middle x, middle y)
FIT = {
    'modern': {'online': (1.00, 19.9, 20.0), 'news': (1.04, 20.0, 20.4), 'shop': (0.99, 20.0, 20.3),
        'album': (0.95, 20.0, 20.0), 'share': (1.09, 20.6, 20.0), 'controllers': (0.85, 20.0, 21.0),
        'cards': (0.99, 19.9, 20.0), 'settings': (1.01, 20.0, 20.0), 'power': (1.01, 20.0, 20.0)},
    'geometric': {'online': (1.00, 20.0, 20.0), 'news': (0.99, 19.8, 19.8), 'shop': (1.00, 20.0, 20.5),
        'album': (0.99, 20.0, 20.0), 'share': (0.99, 20.0, 20.0), 'controllers': (0.99, 20.0, 20.0),
        'cards': (0.99, 19.8, 20.1), 'settings': (0.97, 20.0, 20.0), 'power': (1.03, 20.0, 20.3)},
    'formal': {'online': (1.01, 20.0, 20.0), 'news': (1.00, 20.0, 20.0), 'shop': (0.97, 20.0, 20.3),
        'album': (0.98, 20.0, 20.0), 'share': (1.00, 20.7, 20.0), 'controllers': (0.93, 20.0, 20.1),
        'cards': (1.01, 19.9, 20.0), 'settings': (0.95, 20.0, 20.0), 'power': (1.01, 20.0, 20.0)},
    'glass': {'online': (1.01, 20.0, 20.0), 'news': (1.00, 19.8, 19.8), 'shop': (0.98, 20.0, 20.0),
        'album': (0.95, 20.1, 19.4), 'share': (0.99, 20.6, 20.0), 'controllers': (0.92, 20.0, 21.0),
        'cards': (0.97, 19.8, 19.7), 'settings': (0.97, 20.0, 20.0), 'power': (1.01, 20.0, 20.0)},
}
