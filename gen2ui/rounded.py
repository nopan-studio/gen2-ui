"""Our own icons for the nine HOME buttons, in several styles, and rounded clock digits, drawn from code.

Original drawings: nothing is taken from a console's files. The build and the editor's preview use the
same shapes, only at another size. A shape is a coverage picture (0..1) from distances to its lines.

Icons live on a 40 x 40 grid (the button's icon pane, y down), digits on the console's 14 x 24 digit cell.
"""
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

ICON, DIGIT = (40.0, 40.0), (14.0, 24.0)
PEN = 3.1                                  # line width of the icons
DIGIT_PEN = 2.5
SS = 4                                     # samples per pixel and direction


@lru_cache(maxsize=4)
def _grid(h, w, scale):
    y, x = np.mgrid[:h * SS, :w * SS].astype(np.float32)
    return (x + 0.5) / SS / scale, (y + 0.5) / SS / scale


class _Sheet:
    """Draws on a grid of w x h units at `scale` pixels per unit."""

    left = top = 0.0                       # the grid's corner in the drawing

    def __init__(self, size, scale, pen):
        w, h = (round(v * scale) for v in size)
        self.pen, self.shape, self.per_unit = pen, (h, w), scale * SS
        self.x, self.y = _grid(h, w, scale)
        self.ink = np.zeros(self.x.shape, bool)

    def _around(self, xs, ys, r):
        """The part of the sheet that something of radius r between these places can reach."""
        return tuple(slice(max(0, int((min(v) - r - o) * self.per_unit)), max(0, int((max(v) + r - o) * self.per_unit) + 2))
                     for v, o in ((ys, self.top), (xs, self.left)))

    def line(self, *points, pen=None):
        r = (pen or self.pen) / 2
        for (ax, ay), (bx, by) in zip(points, points[1:]):
            at = self._around((ax, bx), (ay, by), r)
            x, y, dx, dy = self.x[at], self.y[at], bx - ax, by - ay
            t = np.clip(((x - ax) * dx + (y - ay) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
            self.ink[at] |= np.hypot(x - ax - t * dx, y - ay - t * dy) <= r

    def fit(self, k, x, y):
        """Show an icon's drawing at `k` times its size with x, y in the middle; the pen stays as wide."""
        self.pen /= k
        self.x, self.y = (self.x - 20) / k + x, (self.y - 20) / k + y
        self.per_unit, self.left, self.top = self.per_unit * k, x - 20 / k, y - 20 / k

    def coverage(self):
        h, w = self.shape
        return self.ink.reshape(h, SS, w, SS).mean((1, 3))


def _arc(cx, cy, rx, ry, start, end, n=40):
    """Points of an ellipse arc, degrees clockwise from the right (y down)."""
    a = np.radians(np.linspace(start, end, n))
    return list(zip(cx + rx * np.cos(a), cy + ry * np.sin(a)))


def _box(x0, y0, x1, y1, r=0):
    """The outline of a box with round corners."""
    p = [q for cx, cy, a in ((x1 - r, y0 + r, 270), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180))
         for q in _arc(cx, cy, r, r, a, a + 90, 14)]
    return p + p[:1]


def _bezier(p0, p1, p2, p3, n=30):
    t = np.linspace(0, 1, n)[:, None]
    p = [np.array(v, float) for v in (p0, p1, p2, p3)]
    return [tuple(v) for v in (1 - t) ** 3 * p[0] + 3 * t * (1 - t) ** 2 * p[1] + 3 * t * t * (1 - t) * p[2] + t ** 3 * p[3]]


def _corners(points, radius, closed=True):
    """A polygon with its corners rounded off; radius: one number, or one per corner."""
    out, n = [], len(points)
    sizes = radius if isinstance(radius, (list, tuple)) else [radius] * n
    for i, (p, size) in enumerate(zip(points, sizes)):
        p = np.array(p, float)
        if not closed and i in (0, n - 1):
            out.append(tuple(p))
            continue
        ends = []
        for q in (points[i - 1], points[(i + 1) % n]):
            d = np.array(q, float) - p
            ends.append(p + d * min(0.5, size / np.hypot(*d)))
        out += _bezier(ends[0], ends[0] + (p - ends[0]) * 0.55, ends[1] + (p - ends[1]) * 0.55, ends[1], 12)
    return out + out[:1] if closed else out


# ---- icons ------------------------------------------------------------------------------------
# Every icon is a body (a closed outline), marks on it, and lines beside it. The styles treat those
# three differently (_Icon), so each icon is drawn once for all of them; the sharp set and the pixel art
# are drawings of their own.

def _online(s):                            # a globe, on the round base
    s.body(_arc(20, 20, 14.2, 14.2, 0, 360, 90))
    s.mark(*_arc(20, 20, 6.2, 14.2, 0, 360, 90), w=0.8)
    s.mark((5.8, 20), (34.2, 20), w=0.8)


def _news(s):                              # a speech bubble with two lines
    s.body(_corners([(4.5, 6.5), (35.5, 6.5), (35.5, 28.5), (22.5, 28.5), (15, 35), (15, 28.5), (4.5, 28.5)],
                    [5.5, 5.5, 5.5, 1.5, 2, 1.5, 5.5]))
    s.mark((12, 14.3), (28, 14.3))
    s.mark((12, 21), (22, 21))


def _shop(s):                              # a bag, wider at the bottom
    s.beside(*_arc(20, 11.2, 6.4, 6.6, 180, 360), (26.4, 13))
    s.beside((13.6, 11.2), (13.6, 13))
    s.body(_corners([(7.6, 13), (32.4, 13), (34.6, 34.5), (5.4, 34.5)], 5))
    s.mark((13.6, 13), (13.6, 18.5))
    s.mark((26.4, 13), (26.4, 18.5))


def _album(s):                             # hills and a sun in a frame
    s.body(_box(4.5, 6.2, 35.5, 33.8, 6))
    s.mark_dot(13, 15.2, 2.9)
    s.mark(*_corners([(5.5, 29.5), (14.2, 22.6), (19, 26.4), (27, 17.6), (34.8, 25.4)], 3.4, closed=False))


def _share(s):                             # a screen sending waves
    case, room = _box(4.2, 19.4, 35.8, 35, 4.4), _box(11, 10, 29, 21.8, 3)      # its top is open for the waves
    if s.style == 'solid':
        s.body(case)
        s.clear(room, 0)
    else:
        if s.style == 'duotone':
            s.fill(case)
            s.clear(room, 0)
        n = len(case) // 4                 # the box starts at its top right corner
        s.beside((30.4, 19.4), *case[:4 * n], (9.6, 19.4))
    s.mark_dot(20, 26.4 if s.style == 'solid' else 25.6, 2.5)
    for r, a in ((8.4, 30 if s.style == 'bold' else 40), (15, 40), (21.4, 34)):
        s.beside(*_arc(20, 25.6, r, r, 270 - a, 270 + a))


def _controllers(s):                       # a right Joy-Con leaning to the right, arranged like the console's own icon
    k = np.sqrt(0.5)

    def at(x, y):                          # from the upright controller: x from its rail, y from its middle
        return 16.8 + k * (x - y), 16.8 + k * (x + y)
    s.body([at(x, y) for x, y in [(0, 17.5), (0, -17.5), *_arc(5.4, -8.3, 9.2, 9.2, 270, 360), *_arc(5.4, 8.3, 9.2, 9.2, 0, 90), (0, 17.5)]])
    for x, y in ((0, -3.1), (3.1, 0), (0, 3.1), (-3.1, 0)):
        s.mark_dot(*at(7.3 + x, -6.2 + y), 1.45)
    s.mark_dot(*at(7.3, 6.4), 3)           # stick


def _cards(s):                             # a game card in front of another one
    s.body(_box(14, 4, 34.5, 28.5, 5))
    s.clear(_box(6, 11.5, 26, 35.5, 5))
    s.body(_box(6, 11.5, 26, 35.5, 5))
    s.mark((12.4, 18.6), (19.6, 18.6))


def _settings(s):                          # a gear with round teeth
    if s.style == 'thin':                  # the teeth as an outline too
        a = np.linspace(0, 2 * np.pi, 361)
        r = 13.4 + 1.9 * np.tanh(2.5 * np.cos(8 * a + np.pi))
        s.body(list(zip(20 + r * np.cos(a), 20 + r * np.sin(a))))
        s.mark(*_arc(20, 20, 4.6, 4.6, 0, 360, 60))
        return
    a = np.radians(np.arange(8) * 45 + 22.5)
    for c, d in zip(np.cos(a), np.sin(a)):
        s.beside((20 + 12 * c, 20 + 12 * d), (20 + 14.2 * c, 20 + 14.2 * d), units=6.4)
    s.clear(_arc(20, 20, 11, 11, 0, 360, 90), 0)
    s.body(_arc(20, 20, 11, 11, 0, 360, 90))
    s.mark_dot(20, 20, 4)


def _power(s):
    if s.style == 'solid':                 # nothing to fill: the sign cut out of a disc
        s.body(_arc(20, 20, 14.6, 14.6, 0, 360, 90))
        s.mark(*_arc(20, 21, 7.6, 7.6, -48, 228, 60))
        s.mark((20, 11), (20, 19))
        return
    if s.style == 'duotone':
        s.fill(_arc(20, 21, 14, 14, 0, 360, 90))
    s.beside(*_arc(20, 21, 14, 14, -52, 232, 80))
    s.beside((20, 5.4), (20, 19.5))


ICONS = {'online': _online, 'news': _news, 'shop': _shop, 'album': _album, 'share': _share,
         'controllers': _controllers, 'cards': _cards, 'settings': _settings, 'power': _power}
# Drawn on the same grid the icons still look unequal: a wide frame seems bigger than a slim controller, a
# bubble sits higher than its tail says. (scale, middle x, middle y): that point of the drawing goes to
# the middle of the pane. The line width stays the same.
FIT = {'online': (1.02, 20, 20), 'news': (0.96, 20, 19.4), 'shop': (0.98, 20, 20.3), 'album': (0.95, 20, 20),
       'share': (0.93, 20, 19.9), 'controllers': (0.98, 20.3, 20.3), 'cards': (0.94, 20.2, 19.8), 'settings': (0.98, 20, 20),
       'power': (0.99, 20, 20.4)}
# icon style: line width
STYLES = {'rounded': PEN, 'thin': 1.9, 'bold': 4.2, 'solid': PEN, 'duotone': 2.7, 'sharp': 3.0, 'pixel': None}
TINT = 0.36                                # how much a duotone icon's fill covers


class _Icon(_Sheet):
    """A sheet that draws an icon's parts the way a style asks for."""

    def __init__(self, button, scale, style):
        super().__init__(ICON, scale, STYLES[style])
        self.fit(*FIT[button])
        self.style = style
        self.tint = np.zeros(self.ink.shape, bool)

    def _inside(self, points):
        im = Image.new('1', self.ink.shape[::-1])
        ImageDraw.Draw(im).polygon([((x - self.left) * self.per_unit, (y - self.top) * self.per_unit) for x, y in points], fill=1)
        return np.asarray(im)

    def _stroke(self, points, width):
        """The samples a line covers."""
        ink, self.ink = self.ink, np.zeros(self.ink.shape, bool)
        self.line(*points, pen=width)
        ink, self.ink = self.ink, ink
        return ink

    def fill(self, points):
        self.tint |= self._inside(points)

    def body(self, points):
        self.line(*points)
        if self.style == 'solid':
            self.ink |= self._inside(points)
        elif self.style == 'duotone':
            self.fill(points)

    def beside(self, *points, units=None):
        self.line(*points, pen=units)

    def mark(self, *points, w=1.0):
        if self.style == 'solid':
            self.ink &= ~self._stroke(points, self.pen * w * 0.9)
        else:
            self.line(*points, pen=self.pen * w)

    def mark_dot(self, x, y, r):
        at = np.hypot(self.x - x, self.y - y) <= r * (0.88 if self.style == 'thin' else 1)
        self.ink = self.ink & ~at if self.style == 'solid' else self.ink | at

    def clear(self, points, room=1.3):
        """Take away what lies behind a body, and `room` line widths around it."""
        out = self._inside(points)
        if room:
            out = out | self._stroke(points, self.pen * (1 + 2 * room * 0.7))
        self.ink &= ~out
        self.tint &= ~out

    def coverage(self):
        h, w = self.shape
        return np.where(self.ink, 1, self.tint * TINT).reshape(h, SS, w, SS).mean((1, 3))


# ---- the sharp set: straight lines, square ends, frames cut at the top left and bottom right --------

class _Sharp(_Sheet):
    def fill(self, *points, ink=True):
        im = Image.new('1', self.ink.shape[::-1])
        ImageDraw.Draw(im).polygon([(x * self.per_unit, y * self.per_unit) for x, y in points], fill=1)
        self.ink = self.ink | np.asarray(im) if ink else self.ink & ~np.asarray(im)

    def path(self, *points, closed=False):
        """A line with pointed corners; its open ends are cut straight."""
        p = np.array(points, float)
        step = np.roll(p, -1, 0) - p
        side = np.stack([-step[:, 1], step[:, 0]], 1) / np.hypot(*step.T)[:, None]      # per piece
        before = np.roll(side, 1, 0)
        if not closed:
            before[0], side[-1] = side[0], side[-2]
        out = (before + side) / (1 + (before * side).sum(1))[:, None] * self.pen / 2
        for i in range(len(p) - (not closed)):
            j = (i + 1) % len(p)
            self.fill(p[i] + out[i], p[j] + out[j], p[j] - out[j], p[i] - out[i])

    def diamond(self, x, y, r):
        self.fill((x - r, y), (x, y - r), (x + r, y), (x, y + r))


def _cut(x0, y0, x1, y1, c=4.5):
    return (x0 + c, y0), (x1, y0), (x1, y1 - c), (x1 - c, y1), (x0, y1), (x0, y0 + c)


def _octagon(cx, cy, r):
    """From the right end of the top edge, clockwise."""
    a = np.radians(np.arange(8) * 45 - 67.5)
    return list(zip(cx + r * np.cos(a), cy + r * np.sin(a)))


def _sharp_online(s):
    s.path(*_octagon(20, 20, 15.4), closed=True)
    s.path((20, 6.5), (26, 14), (26, 26), (20, 33.5), (14, 26), (14, 14), closed=True)
    s.path((6, 20), (34, 20))


def _sharp_news(s):
    s.path((9.7, 6.2), (34.8, 6.2), (34.8, 23), (30.3, 27.5), (19, 27.5), (12.2, 33.2), (12.2, 27.5), (5.2, 27.5), (5.2, 10.7), closed=True)
    s.path((11.7, 13.6), (28.3, 13.6))
    s.path((11.7, 20), (22, 20))


def _sharp_shop(s):
    s.path(*_cut(6, 12.5, 34, 34.5), closed=True)
    s.path((13.4, 19.5), (13.4, 9), (16.9, 5.5), (23.1, 5.5), (26.6, 9), (26.6, 19.5))


def _sharp_album(s):
    s.path(*_cut(5.3, 6.8, 34.7, 33.2), closed=True)
    s.diamond(14, 14.6, 3.6)
    s.path((6, 30), (14.2, 21.8), (19.4, 27), (26.6, 18.2), (34.2, 25.8))


def _sharp_share(s):
    s.path((12, 20.4), (5.3, 20.4), (5.3, 34.5), (30.2, 34.5), (34.7, 30), (34.7, 20.4), (28, 20.4))
    s.diamond(20, 26.6, 3.6)
    s.path((13.6, 20), (16.8, 15), (23.2, 15), (26.4, 20))
    s.path((8.4, 15), (13.6, 7), (26.4, 7), (31.6, 15))


def _sharp_controllers(s):
    k = np.sqrt(0.5)

    def at(x, y):                          # as _controllers
        return 16.6 + k * (x - y), 16.6 + k * (x + y)
    s.path(*(at(*p) for p in ((0, -16.4), (8.2, -16.4), (14, -10.6), (14, 10.6), (8.2, 16.4), (0, 16.4))), closed=True)
    for x, y in ((0, -3.2), (3.2, 0), (0, 3.2), (-3.2, 0)):
        cx, cy = at(7 + x, -5.8 + y)
        s.fill((cx - 1.35, cy - 1.35), (cx + 1.35, cy - 1.35), (cx + 1.35, cy + 1.35), (cx - 1.35, cy + 1.35))
    s.diamond(*at(7, 6.2), 3.9)


def _sharp_cards(s):
    s.path(*_cut(14.5, 5.3, 34.3, 28.5), closed=True)
    s.fill((3, 8.4), (28.8, 8.4), (28.8, 38), (3, 38), ink=False)
    s.path(*_cut(6, 11.6, 25.6, 34.7), closed=True)
    s.path((11.6, 19), (20, 19))


def _sharp_settings(s):
    teeth = []
    for a in range(0, 360, 60):
        teeth += [(r * np.cos(np.radians(a + b)), r * np.sin(np.radians(a + b))) for r, b in ((11.2, -20), (15.6, -13), (15.6, 13), (11.2, 20))]
    s.path(*((20 + y, 20 + x) for x, y in teeth), closed=True)
    s.diamond(20, 20, 5)


def _sharp_power(s):
    s.path((27.4, 8.4), *_octagon(20, 20.8, 15.2)[1:-1], (12.6, 8.4))
    s.path((20, 4), (20, 20))


SHARP = {'online': _sharp_online, 'news': _sharp_news, 'shop': _sharp_shop, 'album': _sharp_album, 'share': _sharp_share,
         'controllers': _sharp_controllers, 'cards': _sharp_cards, 'settings': _sharp_settings, 'power': _sharp_power}


# Pixel art, 15 x 15: one square is exactly 4 x 4 texels of the console's icon
PIXELS = {
    'online': """
...............
.....#####.....
...##..#..##...
..#...#.#...#..
..#..#...#..#..
.#...#...#...#.
.#...#...#...#.
.#############.
.#...#...#...#.
.#...#...#...#.
..#..#...#..#..
..#...#.#...#..
...##..#..##...
.....#####.....
...............""",
    'news': """
...............
..###########..
.#...........#.
.#...........#.
.#..#######..#.
.#...........#.
.#...........#.
.#..#####....#.
.#...........#.
.#...........#.
..###..######..
....#.#........
....##.........
....#..........
...............""",
    'shop': """
...............
.....#####.....
....#.....#....
....#.....#....
..###########..
..#.#.....#.#..
..#.#.....#.#..
..#.........#..
.#...........#.
.#...........#.
.#...........#.
.#...........#.
.#...........#.
..###########..
...............""",
    'album': """
...............
...............
..###########..
.#...........#.
.#..##.......#.
.#..##...#...#.
.#......###..#.
.#.....#...#.#.
.#..#.#.....##.
.#.#.#.......#.
.##..........#.
.#...........#.
..###########..
...............
...............""",
    'share': """
...............
.....#####.....
...##.....##...
..#..#####..#..
....#.....#....
......###......
..##.#...#.##..
.#...........#.
.#.....#.....#.
.#....###....#.
.#.....#.....#.
.#...........#.
.#...........#.
..###########..
...............""",
    'controllers': """
...............
.........##....
........#..#...
.......#....#..
......#..#.#.#.
.....#.......#.
....#....#.#.#.
...#.........#.
..#..##.....#..
.#...##....#...
.#........#....
..#......#.....
...#....#......
....####.......
...............""",
    'cards': """
...............
.....########..
....#........#.
....#........#.
..#######....#.
.#.......#...#.
.#..###..#...#.
.#.......#...#.
.#.......#...#.
.#.......#...#.
.#.......####..
.#.......#.....
.#.......#.....
..#######......
...............""",
    'settings': """
...............
......###......
..##..#.#..##..
..#.##...##.#..
...#.......#...
...#..###..#...
.##..#...#..##.
.#...#...#...#.
.##..#...#..##.
...#..###..#...
...#.......#...
..#.##...##.#..
..##..#.#..##..
......###......
...............""",
    'power': """
...............
.......#.......
.......#.......
...##..#..##...
..#....#....#..
.#.....#.....#.
.#.....#.....#.
.#...........#.
.#...........#.
.#...........#.
.#...........#.
..#.........#..
...##.....##...
.....#####.....
...............""",
}


def _pixel_icon(button, px):
    art = np.array([[c == '#' for c in row] for row in PIXELS[button].split()], np.uint8) * 255
    n = len(art)
    big = art.repeat(px, 0).repeat(px, 1)                            # n * px: divides by px without a rest
    return np.uint8(big.reshape(px, n, px, n).mean((1, 3)).round())


# ---- digits: the lines run in a box x L to R, y TOP to LOW ----------------------------

L, R, M, TOP, LOW = 2.45, 11.55, 7.0, 3.25, 20.75
_RX = (R - L) / 2
TOP_FLAT, LOW_FLAT = TOP + 0.4, LOW - 0.35    # a flat end looks bigger than a round one of the same height


def _d0(s):
    s.line(*_arc(M, TOP + 4.7, _RX, 4.7, 180, 360), *_arc(M, LOW - 4.7, _RX, 4.7, 0, 180), (L, TOP + 4.7))


def _d1(s):
    s.line((3.9, 6.9), (7.9, TOP_FLAT), (7.9, LOW_FLAT))


def _d2(s):
    s.line(*_arc(M, TOP + 4.35, _RX - 0.15, 4.35, 188, 360), *_bezier((R - 0.15, TOP + 4.35), (R - 0.15, 12.2), (5.4, 15.4), (L + 0.4, LOW_FLAT)),
           (R - 0.25, LOW_FLAT))


def _d3(s):
    s.line(*_arc(M - 0.1, TOP + 4.15, _RX - 0.55, 4.15, 200, 450), (5.9, TOP + 8.3))
    s.line((5.9, TOP + 8.3), *_arc(M - 0.1, LOW - 4.6, _RX, 4.6, -90, 160))


def _d4(s):
    s.line((8.9, LOW_FLAT), (8.9, TOP_FLAT), (L, 16), (R, 16))


def _d5(s):
    s.line((10.2, TOP_FLAT), (4.1, TOP_FLAT), (3.6, 11.4), *_bezier((3.6, 11.4), (5.4, 9.9), (R - 0.35, 9.2), (R - 0.35, LOW - 4.9)),
           *_arc(M - 0.1, LOW - 4.9, _RX - 0.25, 4.9, 0, 154))


def _d6(s):
    s.line(*_arc(M, LOW - 5.1, _RX, 5.1, 0, 360, 60))
    s.line(*_bezier((9.4, TOP), (5.4, 7), (L, 10.8), (L, LOW - 5.1)))


def _d7(s):
    s.line((L + 0.35, TOP_FLAT), (R - 0.35, TOP_FLAT), (5.6, LOW_FLAT))


def _d8(s):
    s.line(*_arc(M, TOP + 4.1, _RX - 0.45, 4.1, 0, 360, 60))
    s.line(*_arc(M, LOW - 4.65, _RX, 4.65, 0, 360, 60))


def _d9(s):                                # the six, turned round
    s.line(*_arc(M, TOP + 5.1, _RX, 5.1, 0, 360, 60))
    s.line(*_bezier((4.6, LOW), (8.6, 24 - 7), (R, 24 - 10.8), (R, TOP + 5.1)))


DIGITS = (_d0, _d1, _d2, _d3, _d4, _d5, _d6, _d7, _d8, _d9)


@lru_cache(maxsize=None)
def _pixels(draw, size, scale, pen, sheet=_Sheet):
    s = sheet(size, scale, pen)
    draw(s)
    out = np.uint8(np.round(s.coverage() * 255))
    out.flags.writeable = False
    return out


@lru_cache(maxsize=None)
def icon(button, px, style='rounded'):
    """(px, px) uint8 coverage of a button's icon."""
    if style == 'pixel':
        out = _pixel_icon(button, px)
    elif style == 'sharp':
        out = _pixels(SHARP[button], ICON, px / ICON[0], STYLES[style], _Sharp)
    else:
        s = _Icon(button, px / ICON[0], style)
        ICONS[button](s)
        out = np.uint8(np.round(s.coverage() * 255))
    out.flags.writeable = False
    return out


def digit(n, scale=1):
    """(24 * scale, 14 * scale) uint8 coverage of a digit."""
    return _pixels(DIGITS[n], DIGIT, scale, DIGIT_PEN)


def digit_atlas(scale=2):
    """The ten digits below each other, as the console keeps them."""
    return np.concatenate([digit(n, scale) for n in range(10)])
