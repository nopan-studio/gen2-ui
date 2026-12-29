"""Background pictures with one thing in them and much room round it, by the rules of gen2ui.scenes.

Every scene is flat: the first colour is the wall or the sky, the others are the one thing.
"""
import numpy as np

from .rice_scenes import _curve
from .scene_art import H, W, X, Y, _disc, _drawn, _lay


def _wall(colour):
    im = np.empty((H, W, 3), np.float32)
    im[:] = colour
    return im


def enso(c, rnd):
    """A circle of one stroke, which runs dry towards its end."""
    im, x, y = _wall(c[0]), X - 664, Y - 282
    turn = (np.degrees(np.arctan2(y, x)) + 128) % 360 / 338                 # 0 where the brush sets down, 1 where it is lifted
    r, wide = np.hypot(x, y * 1.03) + 7 * np.sin(turn * 5.2), 27 - 15 * turn + 5 * np.sin(turn * 7)
    across = (r - 192) / wide
    ink = np.clip((1 - abs(across)) * wide * .8, 0, 1) * np.clip((1 - turn) * 60, 0, 1) * np.clip((turn - .03 * across ** 2) * 160, 0, 1)
    hairs = np.interp(across, np.linspace(-1, 1, 34), rnd.uniform(0, 1, 34))
    _lay(im, c[1], ink * np.clip(1 - (np.clip(turn - .42, 0, 1) * 2.1 - hairs) * 5, 0, 1))
    return im


def thread(c, rnd):
    """One line under everything, with a loop in it."""
    a = np.radians(np.linspace(90, -270, 80))
    way = [*_curve((-20, 452), (260, 540), (560, 486), (846, 496)), *zip(846 + 46 * np.cos(a), 450 + 46 * np.sin(a)), *_curve((846, 496), (900, 498), (930, 478), (985, 440))]
    im = _wall(c[0])
    _lay(im, c[1], _drawn(lambda p: p.line(way, 4)))
    return im


def lowsun(c, rnd):
    """The sun half under the edge of the land."""
    im = _wall(c[0])
    _lay(im, c[2], _disc(690, 392, 118))
    _lay(im, c[1], Y - 392 + .5)
    return im


def folds(c, rnd):
    """A large sheet, folded a few times."""
    im = _wall(c[0])
    for colour, points in ((c[1], [(430, 0), (960, 0), (960, 300)]), (c[2], [(430, 0), (960, 300), (960, 540), (690, 540)]),
                           (c[3], [(430, 0), (690, 540), (250, 540)])):
        _lay(im, colour, _drawn(lambda p: p.area(points)))
    return im


def archway(c, rnd):
    """A way through a thick wall: its shaded side and what lies behind."""
    def arch(x, r, top):
        a = np.linspace(np.pi, 2 * np.pi, 60)
        return [(x - r, 470), *zip(x + r * np.cos(a), top + r * np.sin(a)), (x + r, 470)]
    im = _wall(c[0])
    _lay(im, c[1], Y - 470 + .5)
    _lay(im, c[2], _drawn(lambda p: p.area(arch(524, 176, 262))))
    _lay(im, c[3], _drawn(lambda p: p.area(arch(524, 176, 262))) * _drawn(lambda p: p.area(arch(496, 176, 262))))
    return im


SCENES = {f.__name__: f for f in (enso, thread, lowsun, folds, archway)}
