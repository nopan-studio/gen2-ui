"""Four more icon sets: original drawings, made by code (see gen2ui.icon_sets), by the rules of gen2ui.icon_themes.

space:  out among the planets
sea:    on the water and under it
tiles:  the classic icons, cut out of the round squares of a phone's apps
shapes: the same, cut out of nine soft shapes: flowers, a clover, an arch
"""
import numpy as np

from . import rounded
from .icon_art import _flip, _turned
from .rounded import _arc, _bezier, _box, _corners


def _star(x, y, r, points=5, deep=.45, turn=-90):
    a = np.radians(np.arange(2 * points) * 180 / points + turn)
    k = np.where(np.arange(2 * points) % 2, r * deep, r)
    return list(zip(x + k * np.cos(a), y + k * np.sin(a)))


# ---- space ------------------------------------------------------------------------------------

def _ringed_planet(s):
    def ring(start, end):
        return _turned(_arc(0, 0, 18, 5.6, start, end), -24)
    s.line(*ring(180, 360), pen=2.7)
    s.cut_dot(20, 20, 12.6)
    s.dot(20, 20, 10.8)
    s.cut_line(*ring(-4, 184), pen=6)
    s.line(*ring(-8, 188), pen=2.7)


def _satellite(s):
    def at(p):
        return _turned(p, 45, 19, 21)
    s.fill(at(_box(-4.8, -6, 4.8, 6, 1.4)))
    s.line(*at([(-16, 0), (16, 0)]), pen=2.4)
    for side in (-1, 1):
        s.fill(at(_box(side * 12.5 - 5.1, -5, side * 12.5 + 5.1, 5, .8)))
        s.cut_line(*at([(side * 12.5, -6), (side * 12.5, 6)]), pen=1.5)
    s.line(*at([(0, -6), (0, -9)]), pen=2.4)
    for r in (5, 9.6):
        s.line(*_arc(25.4, 14.6, r, r, -80, -10), pen=2.5)


def _star_bag(s):
    s.line((13.4, 13), *_arc(20, 11, 6.6, 6.8, 180, 360), (26.6, 13), pen=2.8)
    s.fill(_corners([(6.6, 12), (33.4, 12), (35, 36), (5, 36)], [2.4, 2.4, 4, 4]))
    s.cut_poly(_star(20, 24.6, 8), .7)


def _telescope(s):
    def at(p):
        return _turned(p, -28, 19, 15)
    s.fill(at(_box(3, -6.6, 17, 6.6, 1.4)))
    s.fill(at(_box(-8.4, -4.6, 1.4, 4.6, .8)))
    s.fill(at(_box(-16, -3, -10, 3, .8)))
    s.dot(18.4, 21.4, 3)
    for x in (9.4, 18.4, 27.4):
        s.line((18.4, 22), (x, 35.2), pen=2.6)


def _saucer(s):
    s.fill(_arc(20, 13.6, 7.6, 8.6, 180, 360))
    s.cut_line(*_arc(20, 14, 4.4, 5.2, 195, 255, 12), pen=1.6)
    s.cut_oval(20, 17.4, 18.4, 7)
    s.oval(20, 17.6, 16.8, 5.4)
    for x in (10.6, 20, 29.4):
        s.cut_dot(x, 18.6 - abs(x - 20) * .08, 1.5)
    for x, low in ((-6.4, 32.4), (0, 35.4), (6.4, 32.4)):
        s.line((20 + x * .8, 26), (20 + x * 1.6, low), pen=2.6)


def _yoke(s):
    """What a spaceship is steered with."""
    s.line((8, 9.4), (5.8, 21), *_bezier((5.8, 21), (6, 26), (10, 26.6), (14, 25)), (26, 25), *_bezier((26, 25), (30, 26.6), (34, 26), (34.2, 21)), (32, 9.4), pen=5.6)
    s.fill(_box(11, 14.6, 29, 28.4, 3.6))
    s.line((20, 28), (20, 36), pen=6)
    s.cut_line((13.8, 21.4), (19, 21.4), pen=2.1)
    s.cut_line((16.4, 18.8), (16.4, 24), pen=2.1)
    s.cut_dot(24.6, 21.4, 2.1)


def _star_chart(s):
    s.fill(_box(6.6, 3.6, 33.4, 36.4, 3.4))
    way = [(11.6, 10.4), (17.4, 13.4), (19.4, 20), (17.4, 27.4), (25.6, 30), (28, 21.6), (19.4, 20)]
    s.cut_line(*way, pen=1.4)
    for x, y in way[:-1]:
        s.cut_dot(x, y, 2.3)
    s.cut_dot(27.4, 10.4, 1.4)


def _control_panel(s):
    s.fill(_box(3.8, 5.4, 36.2, 34.6, 4))
    for x, y in ((11, 24), (20, 16.4), (29, 21)):
        s.cut_line((x, 10.4), (x, 29.6), pen=2.2)
        s.fill(_box(x - 3.9, y - 3.7, x + 3.9, y + 3.7))
        s.cut(_box(x - 3, y - 2.2, x + 3, y + 2.2, 1.2))


def _moon_and_stars(s):
    s.dot(17.6, 21.6, 14.2)
    s.cut_dot(24.4, 15.4, 12)
    s.fill(_star(25.6, 14.4, 6.6, 4, .36))
    s.fill(_star(33, 24.4, 3.8, 4, .36))


# ---- sea --------------------------------------------------------------------------------------

def _lighthouse(s):
    s.poly([(15.6, 14.6), (24.4, 14.6), (27.4, 36.4), (12.6, 36.4)], [.4, .4, 1.4, 1.4])
    s.cut_line((10, 23.4), (30, 19.4), pen=2.6)
    s.cut_line((10, 31), (30, 27), pen=2.6)
    s.fill(_box(13, 12.6, 27, 15.6, 1))
    s.fill(_box(16.4, 7.4, 23.6, 13))
    s.cut_dot(20, 10, 1.7)
    s.poly([(20, 2.8), (25.4, 7.8), (14.6, 7.8)], .8)
    for f in (lambda p: p, _flip):
        s.fill(f([(28, 10), (36.8, 6), (36.8, 14)]))


def _bottled_letter(s):
    def at(p):
        return _turned(p, 42, 19.4, 20.6)
    s.fill(at(_corners([(-7.6, -7), (-3.4, -11.6), (-3.4, -15), (3.4, -15), (3.4, -11.6), (7.6, -7), (7.6, 15.6), (-7.6, 15.6)], [3, 1.6, .4, .4, 1.6, 3, 4, 4])))
    s.fill(at(_box(-2.6, -20, 2.6, -16.4, .8)))
    s.cut(at(_box(-4.4, -4.6, 4.4, 11.6, 1)))
    s.fill(at(_box(-2.8, -2.8, 2.8, 9.8, .6)))
    for y in (.6, 3.6, 6.6):
        s.cut_line(*at([(-1.3, y), (1.3, y)]), pen=1.3)


def _treasure(s):
    s.fill(_corners([(4, 17.4), (4, 5.4), (36, 5.4), (36, 17.4)], [.6, 9, 9, .6]))
    s.fill(_box(4, 19.6, 36, 34.6, 2.4))
    for x in (10.4, 29.6):
        s.cut_line((x, 3), (x, 37), pen=1.7)
    s.cut(_box(14.6, 14.4, 25.4, 26.4, 1.6))
    s.fill(_box(16.4, 16.2, 23.6, 24.6, 1.4))
    s.cut_dot(20, 19.6, 1.4)
    s.cut_line((20, 19.6), (20, 22.4), pen=1.4)


def _porthole(s):
    s.dot(20, 20, 16.6)
    s.cut_dot(20, 20, 10.8)
    for a in range(0, 360, 45):
        s.cut_dot(20 + 13.7 * np.cos(np.radians(a + 22.5)), 20 + 13.7 * np.sin(np.radians(a + 22.5)), 1.1)
    s.dot(23.6, 15.8, 2.5)
    s.fill([*_bezier((9.9, 22.6), (14, 18.4), (16.6, 25.6), (20.6, 22.6)), *_bezier((20.6, 22.6), (24, 20), (27, 24), (30.2, 21.4)), *_arc(20, 20, 10.9, 10.9, 8, 166)])


def _fish(s, turn):
    def at(p):
        return _turned(_turned(p, 0, 0, -9.4), turn)
    s.fill(at(_bezier((-13.6, 1), (-7, -8.4), (3, -7.6), (8, 0)) + _bezier((8, 0), (3, 6.4), (-7, 6.4), (-13.6, 1))))
    s.fill(at(_corners([(5.6, 0), (14.4, -5.8), (12.6, 0), (14.4, 5.8)], [.3, 1, .8, 1])))
    s.cut_dot(*at([(-7.4, -1.4)])[0], 1.5)
    s.cut_line(*at(_arc(-6.4, 0, 3.6, 5, -50, 50, 12)), pen=1.4)


def _two_fish(s):
    _fish(s, 0)
    _fish(s, 180)


def _crab(s):
    for f in (lambda p: p, _flip):
        s.line(*f([(9, 21), (5.4, 16.6), (6.6, 12)]), pen=2.6)
        s.fill(f(_turned(_arc(0, 0, 5.4, 5.4, -40, 240), 20, 8.4, 8.6)))
        s.line(*f([(10, 29), (5.6, 34)]), pen=2.4)
        s.line(*f([(15, 31), (12.6, 36)]), pen=2.4)
        s.line(*f([(16.4, 17), (16.4, 12.6)]), pen=2.2)
        s.dot(*f([(16.4, 11.4)])[0], 2.2)
    s.oval(20, 24, 13.6, 8.6)
    s.cut_line((10.4, 23.6), (16.4, 23.6), pen=2.1)
    s.cut_line((13.4, 20.6), (13.4, 26.6), pen=2.1)
    s.cut_dot(24.4, 25.4, 1.8)
    s.cut_dot(28.8, 21.8, 1.8)


def _treasure_map(s):
    s.fill([(4, 8.4), (14.6, 5), (25.4, 8.4), (36, 5), (36, 31.6), (25.4, 35), (14.6, 31.6), (4, 35)])
    s.cut_line((14.6, 3), (14.6, 38), pen=1.4)
    s.cut_line((25.4, 3), (25.4, 38), pen=1.4)
    for a, b in (((7.6, 27.4), (9.6, 25)), ((11.8, 22.2), (12.6, 21.2)), ((17, 18.6), (19.2, 19.4)), ((21.6, 21), (23.2, 22.2))):
        s.cut_line(a, b, pen=2)
    s.cut_line((28, 14), (33, 19), pen=2.2)
    s.cut_line((33, 14), (28, 19), pen=2.2)


def _helm(s):
    for a in range(0, 360, 45):
        s.line(*_turned([(4, 0), (17.4, 0)], a), pen=2.5)
        s.line(*_turned([(14.4, 0), (16.6, 0)], a), pen=3.8)
    s.ring(20, 20, 10.6, 3.4)
    s.dot(20, 20, 4.6)
    s.cut_dot(20, 20, 1.7)


def _anchor(s):
    s.ring(20, 7.4, 3.3, 2.7)
    s.line((20, 11), (20, 34), pen=3.4)
    s.line((13, 15.4), (27, 15.4), pen=3)
    s.line(*_arc(20, 21, 13, 13.4, 8, 172), pen=3.4)
    for f in (lambda p: p, _flip):
        s.poly(f([(2.8, 25.4), (6.6, 17.6), (12.6, 23.4)]), .6)


# ---- the classic icons, cut out ---------------------------------------------------------------

def _classic(button):
    """The drawing of a classic icon, filled."""
    def draw(s):
        icon = rounded._Icon.__new__(rounded._Icon)
        vars(icon).update(vars(s), style='solid', tint=np.zeros(s.ink.shape, bool), pen=3.3)
        rounded.ICONS[button](icon)
        s.ink = icon.ink
    return draw


def _cut_out(button, outline, k):
    def draw(s):
        s.fill(outline)
        s.place(_classic(button), 20, 20, k, cut=True)
    return draw


def _round(leaves, deep, turn=0.0, size=34):
    """A circle with `leaves` waves round its edge."""
    a = np.linspace(0, 2 * np.pi, 361)
    r = 1 + deep * np.cos(leaves * (a - np.radians(turn)))
    x, y = r * np.cos(a), r * np.sin(a)
    k = size / max(np.ptp(x), np.ptp(y))
    return list(zip(20 + k * (x - (x.max() + x.min()) / 2), 20 + k * (y - (y.max() + y.min()) / 2)))


_APP = _corners([(3.4, 3.4), (36.6, 3.4), (36.6, 36.6), (3.4, 36.6)], 9.6)
_SOFT = {
    'online': (_round(12, .05), .62), 'news': (_box(3.4, 5, 36.6, 35, 12), .6), 'shop': (_round(4, .11, 45), .6),
    'album': (_round(7, .06, -90), .6), 'share': (_corners([(4, 3.4), (36, 3.4), (36, 36.6), (4, 36.6)], [15.8, 15.8, 5, 5]), .6),
    'controllers': (_round(9, .06, -90), .62), 'cards': (_round(5, .05, -90), .56), 'settings': (_round(8, .09), .58),
    'power': (_round(3, .07, -90), .56),
}

SETS = {
    'tiles': tuple(_cut_out(b, _APP, .66) for b in rounded.ICONS),
    'shapes': tuple(_cut_out(b, *_SOFT[b]) for b in rounded.ICONS),
    'space': (_ringed_planet, _satellite, _star_bag, _telescope, _saucer, _yoke, _star_chart, _control_panel, _moon_and_stars),
    'sea': (_lighthouse, _bottled_letter, _treasure, _porthole, _two_fish, _crab, _treasure_map, _helm, _anchor),
}
# as rounded.FIT: (scale, middle x, middle y), so that every icon looks as big as the others and sits in the middle
FIT = {
    'space': {'online': (0.94, 20.0, 20.0), 'news': (0.97, 19.7, 20.3), 'shop': (1.01, 20.0, 19.5), 'album': (0.93, 20.2, 19.0),
        'share': (0.97, 20.0, 20.8), 'controllers': (0.95, 20.0, 22.8), 'cards': (1.02, 20.0, 20.0), 'settings': (1.03, 20.0,
        20.0), 'power': (1.01, 20.0, 21.7)},
    'sea': {'online': (0.94, 20.0, 19.7), 'news': (1.04, 19.7, 19.9), 'shop': (1.03, 20.0, 20.0), 'album': (0.95, 20.0, 20.0),
        'share': (1.07, 20.0, 20.0), 'controllers': (0.93, 20.0, 20.2), 'cards': (1.02, 20.0, 20.0), 'settings': (0.85, 20.0,
        20.0), 'power': (0.94, 20.0, 19.5)},
}
