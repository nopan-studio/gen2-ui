"""Four icon sets that say it with little: original drawings, made by code (see gen2ui.icon_sets), by the rules of
gen2ui.icon_themes. Each set has one idea and keeps to it in all nine icons.

oneline: a pen that is never lifted: every icon is one line from its start to its end
onecut:  one solid shape, and a single cut that makes it a thing
brush:   ink: strokes that start full and run dry
paper:   folded: flat planes in three greys, no lines
"""
import numpy as np

from .icon_art import _flip, _turned
from .rounded import _arc, _bezier, _box, _corners


# ---- one line ---------------------------------------------------------------------------------

LINE = 2.7


def _one(*points):
    return lambda s: s.line(*points, pen=LINE)


def _cloud():
    return [*_arc(29.2, 24.4, 6.6, 6.6, 172, 450), *_arc(11, 24, 7, 7, 90, 262), *_arc(20, 17, 9.6, 9.6, 180, 352)]


def _sealed_letter():
    """The flap's fold runs through a loop, its seal."""
    fold = [(6.3, 9.1), *_bezier((6.3, 9.1), (13, 16), (24.4, 21), (24.4, 25.4)), *_arc(20, 25.4, 4.4, 4, 0, 180),
            *_bezier((15.6, 25.4), (15.6, 21), (27, 16), (33.7, 9.1))]
    return [*fold, *_arc(30.2, 12.6, 5, 5, -45, 0, 8), *_arc(30.2, 28, 5, 5, 0, 90, 14), *_arc(9.8, 28, 5, 5, 90, 180, 14),
            *_arc(9.8, 12.6, 5, 5, 180, 270, 14), *_arc(30.2, 12.6, 5, 5, 270, 315, 8)]


def _bag():
    return [*_corners([(26.6, 13), (32.4, 13), (35, 35), (5, 35), (7.6, 13), (26.6, 13)], [0, 3.4, 5, 5, 3.4, 0], closed=False),
            (26.6, 13), (26.6, 11.4), *_arc(20, 11.4, 6.6, 6.6, 360, 180), (13.4, 19)]


def _landscape():
    """The hills run into the frame, and the frame into the sun."""
    return [*_corners([(4.8, 27.4), (13.4, 19), (19.4, 25), (25.4, 19), (30, 23.4), (35.2, 23.4), (35.2, 34.4), (4.8, 34.4), (4.8, 5.6), (26, 5.6)],
                      [0, 3, 3, 3, 2, 3, 5, 5, 5, 0], closed=False), *_arc(27, 10.8, 5.2, 5.2, 270, 610)]


def _nodes():
    """The way through all three ends of the share sign."""
    r, turn = 4.6, np.degrees(np.arctan2(10.8, 20.2))
    return [*_arc(29.6, 9.2, r, r, -180 - turn, 180 - turn), *_arc(9.4, 20, r, r, -turn, turn - 360), *_arc(29.6, 30.8, r, r, 180 + turn, 540 + turn)]


def _sliders():
    """Three on one wire: each knob is a loop."""
    return [(5, 8.6), *_arc(25.4, 8.6, 4.2, 4.2, 180, 540), *_arc(31, 14.3, 4.6, 5.7, -90, 90, 20), *_arc(14.6, 20, 4.2, 4.2, 0, 360),
            *_arc(9, 25.7, 4.6, 5.7, 270, 90, 20), *_arc(25.4, 31.4, 4.2, 4.2, 180, 540), (35, 31.4)]


def _pad():
    """Its sticks are loops of the line along the top."""
    left = _bezier((20, 29), (13, 27.6), (12, 35), (7, 35)) + _bezier((7, 35), (.6, 35), (3, 10.4), (12.6, 10.4)) + _arc(12.6, 14.6, 4.2, 4.2, 270, 630)
    return [*left, *_flip(left)[::-1]]


def _cartridge():
    teeth = [(33, 34.8), (28.4, 34.8), (28.4, 29.4), (24, 29.4), (24, 34.8), (19.6, 34.8)]
    return [*_corners([(7, 21.6), (33, 21.6), *teeth, (19.6, 29.4), (15.2, 29.4), (15.2, 34.8), (7, 34.8), (7, 5.2), (26, 5.2), (33, 12.2), (33, 21.6)],
                      [0, .1, 3, 1, 1, 1, 1, 1, 1, 1, 1, 3, 4, 2, 2, 0], closed=False)]


def _power():
    """The ring comes round, turns in at the top and stops in the middle."""
    return [*_arc(20, 21, 14, 14, 236, -50, 90), *_bezier((29, 10.28), (24.4, 6.4), (20, 3.4), (20, 11)), (20, 20.4)]


# ---- one cut ----------------------------------------------------------------------------------

CUT = 2.7


def _someone(s):
    s.fill(_corners([(4.6, 36), (4.6, 20), (35.4, 20), (35.4, 36)], [4, 14, 14, 4]))
    s.cut_dot(20, 12.6, 8.8 + CUT)
    s.dot(20, 12.6, 8.8)


def _bell(s):
    side = _bezier((4.4, 29), (9.4, 24.6), (8.6, 20), (8.6, 15.6))
    s.fill([*side, *_arc(20, 15.4, 11.4, 11.8, 180, 360), *_flip(side)[::-1]])
    s.fill(_arc(20, 28, 7.4, 8.6, 0, 180))
    s.cut(_box(2, 28, 38, 28 + CUT))


def _solid_bag(s):
    s.fill(_corners([(7, 4.6), (33, 4.6), (35.6, 35.4), (4.4, 35.4)], [5, 5, 6, 6]))
    s.cut_line((12.8, 11), *_arc(20, 12, 7.2, 7.4, 180, 0), (27.2, 11), pen=CUT)


def _solid_camera(s):
    s.fill(_corners([(3.8, 10.6), (12, 10.6), (14.6, 5.4), (25.4, 5.4), (28, 10.6), (36.2, 10.6), (36.2, 34.6), (3.8, 34.6)], [6, 2, 2.4, 2.4, 2, 6, 6, 6]))
    s.cut_line(*_arc(20, 21.8, 7, 7, 0, 360, 60), pen=CUT)


def _solid_plane(s):
    s.poly([(36, 4), (24.4, 36), (17.4, 22.6), (4, 15.6)], [2.6, 3, 2, 3])
    s.cut_line((17.4, 22.6), (27.4, 12.6), pen=CUT)


def _solid_pad(s):
    from .icon_looks import _pad_shape
    s.fill(_pad_shape())
    s.cut_line((8.6, 17.4), (17, 17.4), pen=CUT)
    s.cut_line((12.8, 13.2), (12.8, 21.6), pen=CUT)


def _solid_card(s):
    s.fill(_corners([(6.4, 4), (25.6, 4), (33.6, 12), (33.6, 36), (6.4, 36)], [5, 2.4, 2.4, 5, 5]))
    s.cut(_box(12.4, 14.4, 27.6, 24.6, 2.4))


def _solid_gear(s):
    a = np.linspace(0, 2 * np.pi, 361)
    r = 14 + 2.6 * np.tanh(1.9 * np.cos(6 * a))
    s.fill(list(zip(20 + r * np.sin(a), 20 - r * np.cos(a))))
    s.cut_dot(20, 20, 5.4)


def _solid_moon(s):
    s.dot(20, 20, 16.4)
    s.cut_dot(28.4, 13, 12.6)


# ---- ink --------------------------------------------------------------------------------------

def _stroke(s, points, *widths, dry=0.0):
    """One stroke of the brush: its width goes through `widths` on the way; its last part `dry` (0..1) shows the hairs."""
    p = np.array(points, float)
    way = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    way /= way[-1]
    at = np.linspace(0, 1, 40)
    x, y = (np.interp(at, way, v) for v in p.T)
    w = np.interp(at, np.linspace(0, 1, len(widths)), widths)
    n = np.gradient(np.stack([x, y], 1), axis=0)
    n = np.stack([-n[:, 1], n[:, 0]], 1) / np.hypot(*n.T)[:, None] / 2
    edge = np.stack([x, y], 1), n * w[:, None]
    s.fill([tuple(q) for q in (*(edge[0] + edge[1]), *(edge[0] - edge[1])[::-1])])
    s.dot(x[0], y[0], w[0] / 2)
    s.dot(x[-1], y[-1], w[-1] / 2)
    if dry:
        for side, start in ((.42, 1 - dry), (-.3, 1 - dry * .62)):
            i = slice(int(start * 40), 40)
            s.cut_line(*(edge[0] + edge[1] * side)[i], pen=.62)


def _ink_globe(s):
    _stroke(s, _arc(20, 20, 14, 14, -70, 285, 80), 2.4, 4.2, 4.8, 4, 3.4, 2, dry=.3)
    _stroke(s, _bezier((19, 6.4), (10.4, 14), (10.4, 26), (19, 33.6)), 1.4, 3.2, 3.2, 1.2)
    _stroke(s, _bezier((21, 6.4), (29.6, 14), (29.6, 26), (21, 33.6)), 1.4, 3.2, 3.2, 1.2)
    _stroke(s, [(6, 20.6), (20, 20.4), (34, 19.4)], 2.6, 3.4, 2)


def _ink_bubble(s):
    _stroke(s, [*_arc(20, 17.6, 15, 11.8, 128, 445, 80)], 2, 4, 4.8, 4.2, 3.8, 2.6)
    _stroke(s, _bezier((21.4, 29.2), (17, 30), (14, 33), (8, 36)), 3.6, 3, .6)
    _stroke(s, _bezier((10.6, 26.6), (12.4, 29), (11.6, 32.6), (8, 36)), 2.4, 2.6, .6)
    _stroke(s, [(12.4, 15.2), (28, 14)], 3.6, 2.8, 1.6)
    _stroke(s, [(12.8, 21.4), (22.6, 20.8)], 3.4, 2.6, 1.4)


def _ink_bag(s):
    _stroke(s, _bezier((8.6, 12), (7.6, 20), (6.6, 28), (5.8, 33.4)) + _bezier((5.8, 33.4), (14, 35.6), (26, 35.2), (34.4, 33.2)), 2.6, 4, 4.6, 5, 4)
    _stroke(s, _bezier((31, 12.4), (32, 20), (33.4, 27), (34.6, 34)), 2.4, 4, 3.6)
    _stroke(s, _bezier((7, 13.6), (14, 11.8), (24, 12.4), (33.4, 13)), 3.6, 4.2, 2)
    _stroke(s, _bezier((13.6, 19.4), (11.6, 1), (28.4, 1), (26.6, 19.4)), 1.4, 3, 3.8, 3, 1.4)


def _ink_picture(s):
    """A mountain and the sun, in a frame of two strokes."""
    _stroke(s, _bezier((6.8, 6.6), (5.4, 14), (5.6, 26), (6.4, 33)) + _bezier((6.4, 33), (14, 34.6), (26, 34.4), (34, 33)), 2.6, 4, 4.8, 4.6, 3.4)
    _stroke(s, _bezier((5.4, 7.4), (14, 5.8), (26, 5.8), (33.4, 6.8)) + _bezier((33.4, 6.8), (34.6, 14), (34.4, 26), (33.4, 34)), 3.6, 4, 4.4, 4, 2.4)
    s.dot(13.4, 14.4, 3)
    _stroke(s, _bezier((10.4, 29.4), (15, 27), (19, 21), (21.6, 15.6)), 1.2, 3.6, 4)
    _stroke(s, _bezier((21.6, 15.6), (24, 21), (27, 26), (31, 29)), 4, 5.4, 2.4)


def _ink_ways(s):
    for f in (lambda p: p, lambda p: [(40 - x, 40 - y) for x, y in p]):
        _stroke(s, f(_bezier((4, 14.6), (14, 10.4), (24, 11), (34, 12.6))), 5, 4.6, 3.4, 3.4)
        _stroke(s, f(_bezier((25.6, 4.6), (28, 8.4), (31, 11), (35.6, 12.8))), 1.6, 4, 3.8)
        _stroke(s, f(_bezier((35.6, 12.8), (31, 14), (28, 16), (25.4, 18.8))), 3.8, 3.4, 1)


def _ink_pad(s):
    _stroke(s, [*_bezier((6.6, 31), (4, 24), (7, 13), (13, 13.4)), *_bezier((13, 13.4), (18, 14.8), (22, 14.8), (27, 13.4)), *_bezier((27, 13.4), (33, 13), (36, 24), (33.4, 31))],
            7, 10, 13, 13.6, 13, 13.6, 13, 10, 5)
    s.cut_line((8.8, 17), (15.4, 16.6), pen=2.3)
    s.cut_line((12, 13.4), (12.2, 20.2), pen=2.3)
    s.cut_dot(28, 17, 2.4)


def _ink_cards(s):
    _stroke(s, _bezier((16.4, 7), (22, 4.4), (29, 4.2), (33.6, 5.4)) + _bezier((33.6, 5.4), (34.6, 12), (34.4, 20), (33, 27.4)), 1.6, 3.6, 4, 4, 1.4)
    _stroke(s, _bezier((7.4, 12.4), (6.4, 19), (6.4, 28), (7, 34)) + _bezier((7, 34), (14, 35.4), (20, 35.2), (25.6, 34)), 2.8, 4, 4.8, 4.4, 3.4)
    _stroke(s, _bezier((6.6, 13), (13, 11.4), (20, 11.4), (25.4, 12.6)) + _bezier((25.4, 12.6), (26.4, 20), (26.4, 28), (25.6, 34.6)), 3.4, 4, 4, 3.8, 3)
    _stroke(s, [(12, 19.4), (20.6, 18.6)], 3.2, 2.8, 1.4)


def _ink_gear(s):
    for a in range(0, 360, 60):
        _stroke(s, _turned([(10, .3), (15, -.3)], a - 88), 6.4, 6.4, 6)
    _stroke(s, _arc(20, 20, 9, 9, -60, 300, 70), 4.4, 5.6, 5.2, 4.8, 4)


def _ink_power(s):
    _stroke(s, _arc(20, 21, 13.8, 13.8, -48, 226, 80), 2.6, 4.6, 5.6, 5, 4, 1.4, dry=.34)
    _stroke(s, _bezier((20.6, 4.4), (19.6, 9), (19.8, 14), (20.2, 20.4)), 5, 4.6, 4, 1.6)


# ---- paper ------------------------------------------------------------------------------------

DARK, MIDDLE, LIGHT = 1.0, .62, .34


def _plane(s, shade, *points, soft=0.0):
    """A flat piece in one of the greys, over what lies there."""
    s.ink = np.where(s._inside(_corners(points, soft) if soft else points), np.float32(shade), s.ink)


def _paper_globe(s):
    """Cut in gores, on its stand."""
    _plane(s, DARK, *_arc(18.4, 17.4, 17, 17, -62, 98), *_arc(18.4, 17.4, 14.6, 14.6, 98, -62))
    _plane(s, MIDDLE, (17, 31), (27, 36.6), (9, 36.6))
    for a, b, shade in ((-1, -.5, DARK), (-.5, .12, MIDDLE), (.12, .66, LIGHT), (.66, 1, MIDDLE)):
        _plane(s, shade, *_arc(18.4, 17.4, 12.4 * a, 12.4, -90, 90), *_arc(18.4, 17.4, 12.4 * b, 12.4, 90, -90))


def _paper_envelope(s):
    _plane(s, MIDDLE, (3.8, 7), (36.2, 7), (36.2, 33.4), (3.8, 33.4))
    _plane(s, LIGHT, (3.8, 7), (36.2, 7), (20, 23.4))
    _plane(s, DARK, (3.8, 33.4), (20, 17.6), (36.2, 33.4))


def _paper_bag(s):
    s.line((10.6, 14), (10.6, 4.8), (20, 4.8), (20, 14), pen=2.8)
    s.ink = s.ink * np.float32(MIDDLE)
    _plane(s, DARK, (4.6, 13), (25.4, 13), (25.4, 36.4), (4.6, 36.4))
    _plane(s, MIDDLE, (25.4, 13), (30.4, 11.4), (30.4, 28), (25.4, 36.4))
    _plane(s, LIGHT, (30.4, 11.4), (35.4, 9.4), (35.4, 32.4), (25.4, 36.4), (30.4, 28))


def _paper_photo(s):
    _plane(s, LIGHT, (4.4, 5.6), (27, 5.6), (35.6, 14.2), (35.6, 34.4), (4.4, 34.4))
    _plane(s, MIDDLE, (27, 5.6), (35.6, 14.2), (27, 14.2))
    _plane(s, MIDDLE, (17.4, 34.4), (27, 19.4), (35.6, 32.4), (35.6, 34.4))
    _plane(s, DARK, (4.4, 34.4), (4.4, 28), (13.6, 14.6), (26, 34.4))


def _paper_plane(s):
    _plane(s, LIGHT, (36.4, 4), (13.4, 24), (14.4, 35.4), (20, 27.6))
    _plane(s, DARK, (36.4, 4), (3.6, 18.2), (13.4, 24))
    _plane(s, MIDDLE, (36.4, 4), (17.8, 25.8), (28.6, 32.4))


def _paper_pad(s):
    for f, shade in ((lambda p: p, DARK), (_flip, MIDDLE)):
        _plane(s, shade, *f([(20, 10.4), (10.6, 8), (4.6, 12.4), (1.6, 31), (7, 34), (13.4, 27), (20, 27)]))
    _plane(s, LIGHT, *_flip([(1.6, 31), (7, 34), (13.4, 27), (4, 16)]))


def _paper_cartridge(s):
    _plane(s, DARK, (6.6, 4.4), (24.4, 4.4), (33.4, 13.4), (33.4, 35.6), (6.6, 35.6))
    _plane(s, LIGHT, (24.4, 4.4), (33.4, 13.4), (24.4, 13.4))
    _plane(s, MIDDLE, (6.6, 35.6), (33.4, 17), (33.4, 35.6))
    for x in (13.4, 20, 26.6):
        s.ink = np.where((abs(s.x - x) < 1.5) & (s.y > 28.6), 0, s.ink)


def _paper_gear(s):
    """Folded once across."""
    a = np.arange(8) * 45
    edge = [p for b in a for p in _turned([(-4.9, -11.8), (-3.4, -16.4), (3.4, -16.4), (4.9, -11.8)], b)]
    _plane(s, DARK, *edge)
    s.ink = np.where((s.x + s.y > 40) & (s.ink > 0), np.float32(MIDDLE), s.ink)
    _plane(s, 0, *_turned(_arc(0, 0, 5.4, 5.4, 22.5, 382.5, 9), 0))


def _paper_bolt(s):
    _plane(s, DARK, (25.6, 3), (4, 22.8), (19, 22.8))
    _plane(s, MIDDLE, (14.4, 37), (36, 17.2), (21, 17.2))


SETS = {
    'oneline': tuple(_one(*p) for p in (_cloud(), _sealed_letter(), _bag(), _landscape(), _nodes(), _pad(), _cartridge(), _sliders(), _power())),
    'onecut': (_someone, _bell, _solid_bag, _solid_camera, _solid_plane, _solid_pad, _solid_card, _solid_gear, _solid_moon),
    'brush': (_ink_globe, _ink_bubble, _ink_bag, _ink_picture, _ink_ways, _ink_pad, _ink_cards, _ink_gear, _ink_power),
    'paper': (_paper_globe, _paper_envelope, _paper_bag, _paper_photo, _paper_plane, _paper_pad, _paper_cartridge, _paper_gear, _paper_bolt),
}
# as rounded.FIT: (scale, middle x, middle y), so that every icon looks as big as the others and sits in the middle
FIT = {
    'oneline': {'online': (0.98, 19.9, 19.4), 'news': (0.98, 19.9, 20.2), 'shop': (0.98, 19.9, 19.9),
        'album': (0.97, 19.8, 20.0), 'share': (0.97, 19.8, 19.9), 'controllers': (0.94, 19.9, 22.5),
        'cards': (1.00, 19.9, 20.2), 'settings': (0.93, 20.0, 19.9), 'power': (1.01, 20.0, 20.4)},
    'onecut': {'online': (0.97, 19.9, 20.2), 'news': (0.97, 19.9, 19.9), 'shop': (0.98, 19.9, 20.0),
        'album': (0.97, 19.9, 20.1), 'share': (1.06, 20.6, 19.2), 'controllers': (0.90, 20.0, 20.8),
        'cards': (0.99, 19.9, 20.1), 'settings': (0.97, 19.9, 19.9), 'power': (0.96, 19.3, 20.3)},
    'brush': {'online': (0.98, 20.1, 20.6), 'news': (0.94, 19.9, 19.5), 'shop': (0.95, 20.0, 20.7),
        'album': (0.95, 19.8, 20.2), 'share': (0.89, 19.9, 19.9), 'controllers': (0.86, 19.9, 20.2),
        'cards': (0.93, 20.2, 19.9), 'settings': (0.90, 19.9, 20.0), 'power': (0.92, 20.2, 20.1)},
    'paper': {'online': (0.96, 20.6, 19.4), 'news': (1.00, 19.9, 20.5), 'shop': (0.95, 19.6, 20.3),
        'album': (1.02, 19.7, 20.4), 'share': (0.99, 20.1, 19.4), 'controllers': (0.92, 19.6, 20.8),
        'cards': (1.02, 19.7, 19.8), 'settings': (0.95, 19.7, 19.7), 'power': (0.96, 19.8, 19.8)},
}
