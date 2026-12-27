"""Four icon sets with a world of their own: original drawings, made by code (see gen2ui.icon_sets).

Every icon is one thing that does the button's job in that world. Nothing is put on a thing to make it fit the
set, and no thing comes back in a set. Each set lists its drawings in the order of the HOME buttons: Online,
News, eShop, Album, GameShare, Controllers, virtual game cards, Settings, Power.

retro:    gadgets from before the internet
arcade:   pixels, on the console's own pixel grid
monsters: catching and trading them
cozy:     a small town with friendly neighbours
"""
import numpy as np

from .icon_art import _flip, _turned
from .rounded import _arc, _bezier, _box, _corners


def _blocks(s, art, x0, y0, size, gap=0.0):
    """Squares where the rows of `art` have a #."""
    for j, row in enumerate(art.split()):
        for i, c in enumerate(row):
            if c == '#':
                x, y = x0 + i * size, y0 + j * size
                s.fill([(x, y), (x + size - gap, y), (x + size - gap, y + size - gap), (x, y + size - gap)])


def _gear(s, hole=9.4):
    for a in np.arange(8) * 45 + 22.5:
        s.fill(_turned(_corners([(-4.2, -11), (-2.9, -17.2), (2.9, -17.2), (4.2, -11)], [.1, 1.3, 1.3, .1]), a))
    s.dot(20, 20, 13.2)
    if hole:
        s.cut_dot(20, 20, hole)


def _eyes(s, x, y, w, r=1.8):
    s.cut_dot(x - w, y, r)
    s.cut_dot(x + w, y, r)


# ---- retro ------------------------------------------------------------------------------------

def _dish(s):
    s.fill([(12, 27), (18, 27), (22.4, 36), (6, 36)])
    s.fill(_arc(16, 19.4, 12.8, 12.8, 45, 225))
    s.cut_line(*_turned([(-14, 0), (14, 0)], 45, 17, 18.4), pen=1.6)
    s.line((14, 21.4), (22, 13.4), pen=2.6)
    s.dot(22, 13.4, 2.7)
    s.line(*_arc(22, 13.4, 7.2, 7.2, -85, -5), pen=2.8)
    s.line(*_arc(22, 13.4, 12.4, 12.4, -85, -5), pen=2.8)


def _radio(s):
    s.line((9, 13), (30, 4.6), pen=2.6)
    s.fill(_box(3.6, 13, 36.4, 35.4, 3.6))
    s.cut_dot(26.4, 24.2, 6.2)
    s.dot(26.4, 24.2, 3.4)
    for y in (19.4, 24.2, 29):
        s.cut_line((8.6, y), (15.4, y), pen=2.3)


def _cash_register(s):
    s.fill(_box(9.4, 3.6, 25, 10.4, 1.8))
    s.fill(_box(15.4, 9, 19, 14))
    s.poly([(8.4, 13), (31.6, 13), (35.4, 26.6), (4.6, 26.6)], [2.4, 2.4, 1, 1])
    for y, w in ((17.4, 6), (22, 6.6)):
        for x in (-w, 0, w):
            s.cut_line((20 + x - .9, y), (20 + x + .9, y), pen=2.4)
    s.fill(_box(3.4, 28.8, 36.6, 36.4, 2.2))
    s.cut_line((17, 32.6), (23, 32.6), pen=2.2)


def _instant_camera(s):
    s.fill(_box(4.4, 3.6, 35.6, 26.4, 4.6))
    s.cut_dot(18, 14.4, 7.4)
    s.dot(18, 14.4, 4.7)
    s.cut(_box(28, 7.6, 32, 11.6, .9))
    s.fill(_box(8.4, 28.4, 31.6, 36.8, 1.4))


def _link_cable(s):
    for f in (lambda p: p, lambda p: [(40 - x, 40 - y) for x, y in p]):
        s.fill(f(_box(6.4, 3.6, 13.2, 9, 1)))
        s.fill(f(_box(4, 8.4, 15.6, 19.4, 2.6)))
    s.line((9.8, 18), (9.8, 26), *_arc(14.9, 26.4, 5.1, 5.6, 180, 0), (20, 14), *_arc(25.1, 13.6, 5.1, 5.6, 180, 360), (30.2, 22), pen=2.9)


def _joystick(s):
    s.dot(21.4, 9.8, 6.2)
    s.line((21.4, 12), (21.4, 24), pen=4)
    s.fill(_box(7, 20.4, 13.4, 24, 1.2))
    s.fill(_box(4, 25, 36, 36.2, 3.4))


def _cartridge(s):
    """A game cartridge with an empty label."""
    s.fill(_corners([(6, 3.6), (27.4, 3.6), (34, 10.2), (34, 36.4), (6, 36.4)], [4, 1.6, 1.6, 4, 4]))
    s.cut(_box(9.8, 9.4, 30.2, 27.2, 1.6))
    for x in (13.4, 20, 26.6):
        s.cut_line((x, 31.6), (x, 38), pen=2.1)


def _knob(s):
    s.dot(20, 21.6, 9.4)
    s.cut_line((20, 20), (24.4, 15.6), pen=2.6)
    for a in range(-225, 46, 45):
        c, d = np.cos(np.radians(a)), np.sin(np.radians(a))
        s.line((20 + 13.6 * c, 21.6 + 13.6 * d), (20 + 15.4 * c, 21.6 + 15.4 * d), pen=3)


def _rocker(s):
    s.fill(_box(7.4, 3.4, 32.6, 36.6, 4.4))
    s.cut(_box(11.6, 7.6, 28.4, 32.4, 1.8))
    s.fill(_box(13.6, 9.6, 26.4, 20.4, .8))
    s.cut_line((20, 12.8), (20, 17.2), pen=2.2)
    s.ring(20, 26, 2.8, pen=2)


# ---- arcade -----------------------------------------------------------------------------------

def _pixel_globe(s):
    _blocks(s, """...#####...
..#.###.#..
.##.###.##.
##.#####.##
##.#####.##
...........
##.#####.##
##.#####.##
.##.###.##.
..#.###.#..
...#####...""", 16 / 3, 16 / 3, 8 / 3)


def _pixel_paper(s):
    _blocks(s, """##########..
#........#..
#.######.#..
#........###
#.##.###.#.#
#.##.....#.#
#.##.###.#.#
#........#.#
#.######.#.#
#........#.#
############""", 4, 16 / 3, 8 / 3)


def _pixel_bag(s):
    _blocks(s, """....####....
...##..##...
...#....#...
############
############
##.######.##
##.######.##
##..####..##
###......###
############
############
############""", 4, 4, 8 / 3)


def _pixel_photo(s):
    _blocks(s, """############
#..........#
#.##.......#
#.##...#...#
#.....###..#
#..#.#####.#
#.########.#
#.########.#
#..........#
############""", 4, 20 / 3, 8 / 3)


def _pixel_swap(s):
    _blocks(s, """.......#....
.......##...
##########..
###########.
##########..
.......##...
...##..#....
..##########
.###########
..##########
...##.......
....#.......""", 4, 4, 8 / 3)


def _pixel_pad(s):
    _blocks(s, """.##########.
############
###.########
##...##.#.##
###.########
############
.##########.""", 4, 32 / 3, 8 / 3)


def _pixel_cartridge(s):
    _blocks(s, """########..
#########.
##########
##......##
##......##
##......##
##......##
##########
##########
##########
#.#.##.#.#
#.#.##.#.#""", 20 / 3, 4, 8 / 3)


def _pixel_gear(s):
    _blocks(s, """....####....
.##.####.##.
.##########.
..########..
####....####
####....####
####....####
####....####
..########..
.##########.
.##.####.##.
....####....""", 4, 4, 8 / 3)


def _pixel_power(s):
    _blocks(s, """.....##.....
.....##.....
..##.##.##..
.###.##.###.
###..##..###
##...##...##
##........##
##........##
###......###
.###....###.
..########..
....####....""", 4, 4, 8 / 3)


# ---- monsters ---------------------------------------------------------------------------------

def _trainers(s):
    s.dot(28, 13.6, 5.6)
    s.fill([*_arc(28, 34.4, 9.4, 12.6, 180, 360)])
    s.cut([*_arc(15, 36, 14, 17.4, 180, 360)])
    s.cut_dot(15, 13, 9)
    s.dot(15, 13.4, 6.8)
    s.cut_line((5, 13.2), (24, 13.2), pen=2)
    s.fill([*_arc(15, 12.2, 7.6, 8, 180, 360)])
    s.line((5, 11.3), (15, 11.3), pen=2.2)
    s.fill([*_arc(15, 35.6, 11.6, 13.6, 180, 360)])


def _spotted(s):
    s.fill(_box(3.8, 3.8, 36.2, 28.8, 7))
    s.poly([(13.4, 27), (26.6, 27), (20, 36.6)], [.4, .4, 1.4])
    s.cut_line((20, 9.4), (20, 17), pen=4)
    s.cut_dot(20, 22.8, 2.2)


def _shop(s):
    s.poly([(7.4, 4.4), (32.6, 4.4), (36.8, 15), (3.2, 15)], [2, 2, .4, .4])
    for i in range(4):
        s.fill(_arc(7.4 + 8.4 * i, 14.6, 4.2, 5.4, 0, 180, 20))
        if i:
            s.cut_line((3.2 + 8.4 * i, 14), (3.2 + 8.4 * i, 21), pen=1.5)
    s.fill(_box(6, 22.4, 34, 35.8, 2))
    s.fill(_box(6, 17, 9, 26))
    s.fill(_box(31, 17, 34, 26))
    s.cut(_box(20.4, 24.6, 28.6, 36, .8))
    s.cut(_box(10, 24.6, 17, 30.6, .8))


def _critter(s):
    ear = [(5.4, 3.4), (18, 10.4), (8, 20)]
    s.poly(ear, 1.4)
    s.poly(_flip(ear), 1.4)
    s.poly([(20, 4), (23, 12), (17, 12)], .9)
    s.oval(20, 22.8, 14.2, 12.4)
    _eyes(s, 20, 20, 6, 2.1)
    s.dot(13.4, 19.4, .8)
    s.dot(25.4, 19.4, .8)
    s.cut([*_arc(20, 25, 4.4, 4.8, 0, 180, 24)])
    s.poly([(20.8, 24.6), (23.6, 24.6), (22.2, 27.4)], .4)


def _monster_photo(s):
    s.line(*_box(4.8, 5.4, 35.2, 34.6, 3.8), pen=2.9)
    s.place(_critter, 20, 20.4, .62)


def _egg(s, x, y, r):
    s.fill(_bezier((x, y - r), (x + r * .6, y - r), (x + r * .85, y - r * .1), (x + r * .85, y + r * .25)) +
           _bezier((x + r * .85, y + r * .25), (x + r * .85, y + r * 1.25), (x - r * .85, y + r * 1.25), (x - r * .85, y + r * .25)) +
           _bezier((x - r * .85, y + r * .25), (x - r * .85, y - r * .1), (x - r * .6, y - r), (x, y - r)))
    s.cut_dot(x - r * .22, y - r * .3, r * .2)
    s.cut_dot(x + r * .34, y + r * .12, r * .24)
    s.cut_dot(x - r * .3, y + r * .5, r * .2)


def _trade(s):
    for turn in (0, 180):
        s.line(*_turned(_arc(0, 0, 14.2, 14.2, 196, 318), turn), pen=2.9)
        s.fill(_turned(_corners([(6.6, -8.6), (15.4, -13.6), (14.8, -4)], .8), turn))
    _egg(s, 20, 20, 9)


def _handheld(s):
    s.fill(_corners([(7.6, 3.4), (32.4, 3.4), (32.4, 36.6), (7.6, 36.6)], [3, 3, 9, 3]))
    s.cut(_box(11.6, 7.4, 28.4, 19.6, 1.8))
    s.cut_line((11.8, 27), (18.2, 27), pen=2.4)
    s.cut_line((15, 23.8), (15, 30.2), pen=2.4)
    s.cut_dot(23, 28.8, 1.8)
    s.cut_dot(28, 26, 1.8)


def _flame(s):
    s.fill(_bezier((21, 3), (22, 10), (30.6, 12), (29.6, 20.4)) + _bezier((29.6, 20.4), (29, 28), (11, 28), (10.4, 20.4)) + _bezier((10.4, 20.4), (10, 15), (14, 14), (14.4, 9.6)) +
           _bezier((14.4, 9.6), (17, 11), (17.4, 12), (18, 13)) + _bezier((18, 13), (20, 10), (21, 7), (21, 3)))
    s.cut(_bezier((20.4, 15), (21, 18), (24.8, 18.6), (24, 22)) + _bezier((24, 22), (23, 25.6), (17, 25.6), (16, 22)) + _bezier((16, 22), (15.8, 19), (19.8, 18.4), (20.4, 15)))


def _trading_card(s):
    s.fill(_box(6.6, 3.2, 33.4, 36.8, 3.4))
    s.cut(_box(10, 6.6, 30, 23.4, 1.2))
    s.place(_flame, 20, 15.4, .5)
    s.cut_line((11.2, 27.4), (28.8, 27.4), pen=2)
    s.cut_line((11.2, 32), (22, 32), pen=2)


def _wide_gear(s):
    _gear(s, 5.8)


def _bolt_power(s):
    s.line(*_arc(20, 21.4, 13.6, 13.6, -46, 226, 80), pen=3.2)
    s.poly([(22.8, 2.6), (13.4, 16.4), (19, 16.4), (17.2, 27.6), (26.8, 13), (21.2, 13)], .8)


# ---- cozy -------------------------------------------------------------------------------------

def _sprout_blob(s):
    s.fill(_bezier((20, 11.4), (29, 11.4), (29, 20), (33.4, 25)) + _bezier((33.4, 25), (40, 33), (34, 36), (28, 34.4)) + _bezier((28, 34.4), (23, 36.6), (17, 36.6), (12, 34.4)) +
           _bezier((12, 34.4), (6, 36), (0, 33), (6.6, 25)) + _bezier((6.6, 25), (11, 20), (11, 11.4), (20, 11.4)))
    s.line((20, 13), (20, 8.4), pen=2.4)
    s.oval(15.6, 6.4, 4.6, 2.6, 24)
    s.oval(24.4, 6.4, 4.6, 2.6, -24)
    _eyes(s, 20, 21.4, 4.4, 1.4)
    s.cut_line(*_arc(20, 21.6, 6, 4.6, 25, 155), pen=1.8)


def _neighbours(s):
    s.place(_sprout_blob, 29.4, 13.6, .6)
    s.place(_sprout_blob, 14.2, 24.4, .9, cut=True)
    s.cut_dot(14.2, 26, 9)
    s.place(_sprout_blob, 14.2, 23.8, .74)


def _mailbox(s):
    s.line((27.6, 4.6), (27.6, 14), pen=2.6)
    s.fill(_box(26.4, 3.4, 35.4, 8.8, .8))
    s.fill(_corners([(3.6, 11.6), (36.4, 11.6), (36.4, 29.4), (3.6, 29.4)], [8, 8, 1.6, 1.6]))
    s.cut_line((19.4, 30), (19.4, 19), *_bezier((19.4, 19), (19.2, 15), (16.6, 12.6), (12.4, 10.6)), pen=1.9)
    s.cut_line((8.6, 21), (14.4, 21), pen=2.4)
    s.fill(_box(17, 31, 23, 37, 1))


def _market_stall(s):
    s.poly([(7, 4), (33, 4), (37, 13), (3, 13)], [2, 2, .3, .3])
    for i in range(5):
        s.fill(_arc(6.4 + 6.8 * i, 12.8, 3.4, 4.8, 0, 180, 20))
    for i in (1, 3):
        a, b = 7 + 5.2 * i, 3 + 6.8 * i
        s.cut([(a + .5, 5.8), (a + 4.7, 5.8), (b + 6, 13), *_arc(b + 3.4, 12.8, 2.4, 3.4, 0, 180, 16), (b + .8, 13)])
    for x in (6.6, 33.4):
        s.line((x, 15), (x, 35), pen=2.7)
    for x in (13, 20, 27):
        s.dot(x, 23, 2.9)
    s.fill(_box(4, 25.4, 36, 31, 1.6))


def _pegged_photo(s):
    s.line(*_bezier((2.8, 6), (12, 10), (28, 10), (37.2, 6)), pen=2.2)
    s.cut(_box(5.6, 8.2, 34.4, 20))
    s.fill(_box(6.6, 9.6, 33.4, 37, 2.4))
    s.cut(_box(10.2, 13.6, 29.8, 29.6, .8))
    s.dot(24.8, 18.2, 2.2)
    s.fill([(10.2, 29.8), (10.2, 25.6), *_bezier((10.2, 25.6), (14, 19.6), (18, 20.6), (21, 25)), *_bezier((21, 25), (24, 22.6), (27, 23), (29.8, 25.4)), (29.8, 29.8)])
    s.cut(_box(16.4, 2, 23.6, 13.8, 1.4))
    s.fill(_box(18, 3.2, 22, 13.4, 1))


def _gift(s):
    for f in (lambda p: p, _flip):
        s.line(*f(_bezier((20, 12), (5, 13.4), (10.4, -1), (20, 12))), pen=2.9)
    s.fill(_box(3.8, 11.6, 36.2, 19.2, 2))
    s.fill(_box(6.2, 21.2, 33.8, 36.2, 3))
    s.cut_line((20, 13), (20, 37), pen=2.4)


def _soft_pad(s):
    s.fill(_box(2.8, 9.2, 37.2, 30.8, 10.8))
    s.cut_line((8.8, 20), (16.4, 20), pen=2.9)
    s.cut_line((12.6, 16.2), (12.6, 23.8), pen=2.9)
    s.cut_dot(24.4, 22.6, 2.3)
    s.cut_dot(30.2, 17.4, 2.3)


def _leaf(s):
    s.fill(_bezier((34.6, 5.4), (17, 4), (1, 13), (9.6, 30.4)) + _bezier((9.6, 30.4), (27, 37), (37, 22), (34.6, 5.4)))
    s.cut_line((9, 31), (27, 13), pen=2)
    for a, b in (((15.6, 24.4), (15.2, 16.8)), ((15.6, 24.4), (24, 25.2)), ((20.6, 19.4), (20.4, 13)), ((20.6, 19.4), (27.6, 19.8))):
        s.cut_line(a, b, pen=1.7)
    s.line((10, 30), (5.4, 34.8), pen=3)


def _leaf_cards(s):
    s.fill(_turned(_box(-10.4, -13.6, 10.4, 13.6, 3), 13, 24.4, 18.4))
    front = _turned(_box(-10.8, -14, 10.8, 14, 3), -7, 15.4, 20.8)
    s.cut_line(*front, pen=4)
    s.fill(front)
    s.place(_leaf, 15.4, 20.8, .42, cut=True)


def _tools(s):
    """A hammer over a wrench."""
    def wrench(p):
        return _turned(p, 45)
    s.line(*wrench([(0, -8), (0, 16.4)]), pen=5.4)
    x, y = wrench([(0, -12.4)])[0]
    s.dot(x, y, 6.6)
    s.cut(wrench(_box(-2.4, -22, 2.4, -11.6, .6)))
    def hammer(p):
        return _turned(p, -45)
    s.cut_line(*hammer([(0, -12), (0, 20)]), pen=8.8)
    s.line(*hammer([(0, -9), (0, 17)]), pen=4.6)
    s.fill(hammer(_corners([(-8.6, -17.6), (5, -17.6), (9.4, -11.4), (4, -9), (-8.6, -9)], [1.4, 2, 1, 1, 1.4])))


def _bed(s):
    s.line((4.6, 12), (4.6, 34.4), pen=3.2)
    s.line((35.4, 27), (35.4, 34.4), pen=3.2)
    s.fill(_corners([(15.6, 18), (37, 18), (37, 30), (15.6, 30)], [1, 6, .6, 1]))
    s.fill(_box(3, 26, 37, 30.4))
    s.dot(10.2, 21.6, 3.5)
    s.line((22, 5), (28.4, 5), (22, 12), (28.4, 12), pen=2.5)


SETS = {
    'retro': (_dish, _radio, _cash_register, _instant_camera, _link_cable, _joystick, _cartridge, _knob, _rocker),
    'arcade': (_pixel_globe, _pixel_paper, _pixel_bag, _pixel_photo, _pixel_swap, _pixel_pad, _pixel_cartridge, _pixel_gear, _pixel_power),
    'monsters': (_trainers, _spotted, _shop, _monster_photo, _trade, _handheld, _trading_card, _wide_gear, _bolt_power),
    'cozy': (_neighbours, _mailbox, _market_stall, _pegged_photo, _gift, _soft_pad, _leaf_cards, _tools, _bed),
}
# as rounded.FIT: (scale, middle x, middle y), so that every icon looks as big as the others and sits in the middle
FIT = {
    'retro': {'online': (0.94, 19.2, 17.9), 'news': (0.98, 20.2, 20.0), 'shop': (0.98, 19.8, 20.5),
        'album': (0.95, 20.0, 20.0), 'share': (1.00, 20.0, 20.0), 'controllers': (1.02, 20.0, 20.8),
        'cards': (0.98, 19.9, 20.0), 'settings': (1.00, 20.0, 19.7), 'power': (0.99, 20.0, 20.0)},
    'monsters': {'online': (0.96, 20.0, 20.3), 'news': (0.99, 20.0, 19.2), 'shop': (0.95, 20.0, 20.0),
        'album': (0.93, 20.0, 20.0), 'share': (1.02, 20.0, 20.0), 'controllers': (1.00, 19.9, 19.9),
        'cards': (0.97, 20.0, 20.0), 'settings': (0.97, 20.0, 20.0), 'power': (1.01, 20.0, 20.1)},
    'cozy': {'online': (0.92, 20.6, 19.8), 'news': (0.98, 20.3, 20.2), 'shop': (0.93, 20.0, 20.2), 'album': (0.89, 20.0, 19.9),
        'share': (0.98, 20.0, 20.7), 'controllers': (0.99, 20.0, 20.0), 'cards': (0.97, 19.9, 19.4),
        'settings': (0.97, 18.9, 19.3), 'power': (0.94, 19.8, 20.3)},
}
