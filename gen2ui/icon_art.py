"""The drawing tools of the icon sets (gen2ui.icon_sets, gen2ui.icon_themes), on gen2ui.rounded's 40 x 40 grid."""
import copy

import numpy as np
from PIL import Image, ImageDraw

from . import rounded
from .rounded import _arc, _corners, _Sheet


class _Art(_Sheet):
    """A sheet to fill, draw lines on and cut out of again."""

    def __init__(self, scale, pen, fit):
        super().__init__(rounded.ICON, scale, pen)
        self.fit(*fit)

    def _inside(self, points):
        im = Image.new('1', self.ink.shape[::-1])
        ImageDraw.Draw(im).polygon([((x - self.left) * self.per_unit, (y - self.top) * self.per_unit) for x, y in points], fill=1)
        return np.asarray(im)

    def fill(self, points):
        self.ink |= self._inside(points)

    def cut(self, points):
        self.ink &= ~self._inside(points)

    def cut_line(self, *points, pen=2.2):
        ink, self.ink = self.ink, np.zeros(self.ink.shape, bool)
        self.line(*points, pen=pen)
        self.ink = ink & ~self.ink

    def dot(self, x, y, r):
        at = self._around((x,), (y,), r)
        self.ink[at] |= np.hypot(self.x[at] - x, self.y[at] - y) <= r

    def cut_dot(self, x, y, r):
        at = self._around((x,), (y,), r)
        self.ink[at] &= np.hypot(self.x[at] - x, self.y[at] - y) > r

    def oval(self, x, y, rx, ry, turn=0):
        self.fill(_oval(x, y, rx, ry, turn))

    def cut_oval(self, x, y, rx, ry, turn=0):
        self.cut(_oval(x, y, rx, ry, turn))

    def poly(self, points, soft=1.5):
        """A filled polygon with its corners rounded off."""
        self.fill(_corners(points, soft))

    def cut_poly(self, points, soft=0.8):
        self.cut(_corners(points, soft))

    def ring(self, x, y, r, pen=None):
        self.line(*_arc(x, y, r, r, 0, 360, 60), pen=pen)

    def place(self, drawing, x, y, k, cut=False, flip=False):
        """Another icon's drawing (or its mirror picture) at k times its size, its middle at x, y; `cut` takes it out."""
        part, way = copy.copy(self), -1 if flip else 1
        part.ink = np.zeros(self.ink.shape, bool)
        part.x, part.y = (way * (self.x - x) / k + 20)[:, ::way], (self.y - y) / k + 20
        part.per_unit = self.per_unit * k
        edge = self.left if not flip else self.left + self.ink.shape[1] / self.per_unit
        part.left, part.top = way * (edge - x) / k + 20, (self.top - y) / k + 20
        drawing(part)
        self.ink = self.ink & ~part.ink[:, ::way] if cut else self.ink | part.ink[:, ::way]


def _turned(points, degrees, x=20, y=20):
    """Points around 0, 0 turned clockwise and moved to x, y."""
    c, d = np.cos(np.radians(degrees)), np.sin(np.radians(degrees))
    return [(x + c * a - d * b, y + d * a + c * b) for a, b in points]


def _oval(x, y, rx, ry, turn=0):
    return _turned(_arc(0, 0, rx, ry, 0, 360, 60), turn, x, y)


def _flip(points, x=20):
    """The mirror picture."""
    return [(2 * x - a, b) for a, b in points]
