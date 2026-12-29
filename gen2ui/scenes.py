"""The background pictures of the ready-made themes, drawn from code in a scheme's own colours.

A scene takes its colours from far to near: the sky from top to bottom first, then the things in it. The console shows
one picture in its light and its dark theme, blended into each background, so the colours are neither very light nor
very dark; tests/test_units.py checks that HOME can be read on every one.

x and y are in px of the picture, y down.
"""
import base64
import io
import json
import os
import sys

import numpy as np

from . import calm_scenes, pixel_scenes, rice_scenes
from .rice_scenes import _curve
from .scene_art import H, W, X, Y, _around, _disc, _drawn, _glow, _lay, _line, _rgb, _sky, _specks, _stars, _under


def dunes(c, rnd):
    im = _sky(c[:3], 330)
    _lay(im, c[3], _glow(690, 190, 130) * .55)
    _lay(im, c[3], _disc(690, 190, 52))
    for i, near in enumerate(c[4:]):
        top = 280 + 62 * i + (50 - 4 * i) * _line(rnd, .2)
        _lay(im, near * (1.1 - .3 * np.clip((Y - top) / 150, 0, 1))[..., None], _under(top))      # the sun is on the crests
    return im


def peaks(c, rnd):
    im = _sky(c[:3], 400)
    _stars(im, c[3], rnd, 110, 300)
    _lay(im, c[3], _glow(770, 84, 80) * .35)
    _lay(im, c[3], _disc(770, 84, 34))
    for i, near in enumerate(c[4:]):
        top = 285 + 58 * i + (95 - 14 * i) * _line(rnd, .52)
        fog = np.clip((Y - top) / 190, 0, 1)[..., None] * .4
        _lay(im, near + (c[2] - near) * fog, _under(top))
    return im


def sea(c, rnd):
    im = _sky(c[:2], 200)
    for i, near in enumerate(c[2:]):
        turn, long = rnd.uniform(0, 6.3), 330 + 46 * i
        s = np.sin(X[0] / long * 2 * np.pi + turn)
        top = 120 + 74 * i - 22 * np.abs(s) ** 1.6 * np.sign(s) - 9 * np.sin(X[0] / 173 + turn)
        _lay(im, near, Y - top)
        _lay(im, near + (255 - near) * .28, np.minimum(Y - top, 4 - (Y - top)))      # the crest
        _lay(im, near * .82, (Y - top) / 150 * .7)
    return im


def sunset(c, rnd):
    low = 350
    im = _sky(c[:4], low)
    sun = _sky([c[4], c[5]], low)
    _lay(im, c[4], _glow(480, 300, 190) * .4)
    _lay(im, sun, _disc(480, 270, 128))
    for i in range(4):                                      # clouds across the sun
        _lay(im, im[int(120 + 40 * i), 0], np.minimum(Y - (262 + 24 * i), 262 + 24 * i + 4 + 2 * i - Y))
    _lay(im, _sky([c[3], c[3], c[6], c[7]]), Y - low)
    for y in range(low + 6, H, 11):                         # its light on the water
        half = 128 * (1 - .55 * (y - low) / (H - low)) * rnd.uniform(.45, 1.05)
        shift, thick = rnd.uniform(-22, 22), 2 + (y - low) / 70
        _lay(im, c[4], np.minimum(half - np.abs(X - 480 - shift), thick - np.abs(Y - y)) * .7)
    return im


def city(c, rnd):
    im = _sky(c[:3], 460)
    _lay(im, c[3], _glow(480, 480, 230) * .5)
    for i, near in enumerate(c[4:7]):
        x = -20.0
        while x < W:
            w, top = rnd.uniform(46, 96), 190 + 88 * i + rnd.uniform(-70, 70)
            _lay(im, near, np.minimum(np.minimum(X - x, x + w - X), Y - top) + .5)
            if i and rnd.random() < .3:
                _lay(im, near, np.minimum(1.5 - np.abs(X - x - w / 2), Y - top + 34))      # a mast
            if i:
                for wx in np.arange(max(x + 9, 0), x + w - 12, 13):
                    for wy in np.arange(top + 12, H, 18):
                        if rnd.random() < .34:
                            y0, x0 = int(wy), int(wx)
                            lit = c[7 + rnd.integers(len(c) - 7)]
                            im[y0:y0 + 8, x0:x0 + 6] += (lit - im[y0:y0 + 8, x0:x0 + 6]) * (.35 + .4 * (i - 1))
            x += w + rnd.uniform(-6, 12)
    return im


def aurora(c, rnd):
    im = _sky(c[:2])
    _stars(im, c[2], rnd, 130, 420)
    for i, light in enumerate(c[3:6]):
        low = 330 - 62 * i + 62 * _line(rnd, .42)
        up = low - Y                                        # px above the lower edge
        rays = .72 + .28 * _line(rnd, .85, X[0] * 3)
        _lay(im, light, np.where(up > 0, np.exp(-up / 105), np.exp(up / 13)) * rays * .8)
    for i, near in enumerate(c[6:]):
        _lay(im, near, _under(415 + 55 * i + 40 * _line(rnd, .5)))
    return im


def icebergs(c, rnd):
    low = 345
    im = _sky(c[:3], low)
    _lay(im, _sky([c[2], c[3], c[4]]), Y - low)
    for x, wide, high in ((200, 250, 120), (820, 230, 150), (520, 330, 235)):
        px = np.array([-.5, -.34, -.2, -.06, .08, .24, .38, .5]) * wide + x
        py = np.array([0, .42, .6, 1, .82, .5, .34, 0]) * high * rnd.uniform(.9, 1.08, 8)
        for flip, deep in ((-1, 1), (1, .62)):              # above the water, and mirrored in it
            top = np.interp(X[0], px, py, 0, 0) * deep
            inside = np.minimum(top - (Y - low) * flip, (Y - low) * flip + 1)
            ridge = x + .08 * wide - (Y - low) * flip * .22 + 5 * np.sin(Y / 23) + 3 * np.sin(Y / 7)
            side = np.clip(X - ridge, 0, 1)[..., None]      # the lit and the shaded side
            _lay(im, c[5] + (c[6] - c[5]) * side, inside * (1 if flip < 0 else .42))
    for y in range(low + 12, H, 15):
        _lay(im, c[5], np.minimum(1.2 - np.abs(Y - y - 3 * np.sin(X / 60 + y)), 90 * np.sin(X / 140 + y * 1.7) - 30) * .22)
    return im


def forest(c, rnd):
    im = _sky(c[:3], 380)
    _lay(im, c[3], _glow(640, 150, 150) * .6)
    for i, near in enumerate(c[4:]):
        ground = 300 + 56 * i + 26 * _line(rnd, .4)
        top, x = ground.copy(), -10.0
        while x < W + 20:                                   # firs: cones with steps
            high = rnd.uniform(60, 105) * (1 + .28 * i)
            d = np.abs(X[0] - x) / (high * .21)
            step = d + .16 * ((d * 5) % 1)
            at = ground[int(np.clip(x, 0, W - 1))]
            top = np.minimum(top, np.where(d < 1, at + 14 - high * (1 - step), H))
            x += rnd.uniform(.16, .42) * high
        fog = np.clip((Y - ground + 40) / 130, 0, 1)[..., None] * .55
        _lay(im, near + (c[2] - near) * fog * (i < len(c) - 5), _under(top))
    return im


def shapes(c, rnd):
    """Large flat flowers and pills in the tones of one colour."""
    im = np.broadcast_to(c[0], (H, W, 3)).copy()
    for colour, (x, y, r, leaves, deep) in zip(c[1:], ((150, 110, 235, 0, 0), (800, 455, 260, 9, .07), (840, 60, 150, 4, .16), (330, 500, 150, 12, .05), (520, 210, 105, 6, .1))):
        turn = np.arctan2(Y - y, X - x)
        _lay(im, colour, r * (1 + deep * np.cos(leaves * turn + .4)) - np.hypot(X - x, Y - y) + .5)
    a = np.radians(-32)
    u, v = (X - 610) * np.cos(a) + (Y - 330) * np.sin(a), (Y - 330) * np.cos(a) - (X - 610) * np.sin(a)
    _lay(im, c[6], 46 - np.hypot(np.maximum(np.abs(u) - 105, 0), v) + .5)
    return im


def ribbons(c, rnd):
    """Folds of coloured glass: every one lets the ones behind through and catches light on its edge."""
    im = _sky(c[:2])
    _lay(im, c[2], _glow(170, 470, 230) * .8)
    _lay(im, c[3], _glow(860, 90, 240) * .7)
    for i, colour in enumerate(c[4:]):
        middle = 90 + 105 * i + 105 * np.sin(X / 310 + i * .75) + (X - 480) * .16
        half = 78 + 30 * np.sin(X / 260 + i * 1.3)
        v = (Y - middle) / half                             # -1..1 across the fold
        inside = half * (1 - np.abs(v))
        _lay(im, colour, np.minimum(inside, 1) * (.34 + .4 * np.clip((v + 1) / 2, 0, 1) ** 1.5))
        _lay(im, colour + (255 - colour) * .55, np.clip(inside, 0, 1) * np.exp(-np.maximum(inside, 0) / 5) * (v < 0) * .6)
    return im


def planets(c, rnd):
    im = _sky(c[:3])
    for x, y, size in ((240, 380, 190), (640, 120, 210)):
        _lay(im, c[3], _glow(x, y, size) * .45)
    _stars(im, c[4], rnd, 170, H)
    x, y = X - 700, Y - 330
    u, v = x * .94 - y * .34, (x * .34 + y * .94) / .26     # along the ring and across it, laid flat
    r = np.hypot(u, v)
    ring = np.minimum(np.minimum(r - 168, 252 - r), 5 * np.abs(r - 214) - 14) * .5
    _lay(im, c[7], ring * .8)
    ball = _disc(700, 330, 124)
    bands = .5 + .5 * np.sin((v * .26 + 6 * np.sin(u / 60)) / 13)
    light = np.clip(.62 - (x * .6 + y * .8) / 300, .34, 1)
    _lay(im, (c[5] + (c[6] - c[5]) * bands[..., None]) * light[..., None], ball)
    _lay(im, c[7], np.where(v > 0, ring * .8, 0))
    for px, py, pr, colour in ((190, 330, 44, c[8]), (330, 455, 17, c[7])):
        shade = np.clip(.75 - ((X - px) * .6 + (Y - py) * .8) / (pr * 2.6), .4, 1.1)
        _lay(im, colour * shade[..., None], _disc(px, py, pr))
    return im


def reef(c, rnd):
    im = _sky(c[:3])
    angle = np.arctan2(X - 560, Y + 190)
    rays = np.clip(sum(np.sin(angle * f + p) for f, p in ((19, 1), (31, 2.2), (47, .4))) / 2.2, 0, 1)
    _lay(im, c[3], rays * np.clip(1 - Y / 400, 0, 1) * .5)
    for i, near in enumerate(c[4:6]):
        top = 400 + 62 * i + 46 * _line(rnd, .5)
        for x in rnd.uniform(0, W, 9 + 3 * i):              # weed
            high, wide = rnd.uniform(90, 210), rnd.uniform(5, 9)
            im_, x_, y_ = _around(im, x, top[int(x)], 230)
            up = (top[int(x)] + 20 - y_) / high             # 0 at its foot, 1 at its tip
            sway = x + 13 * np.sin(y_ / 26 + x) * np.clip(up, 0, 1)
            _lay(im_, near, np.where((up > -.2) & (up < 1), wide * np.sqrt(np.clip(1 - up, 0, 1)) - np.abs(x_ - sway) + .5, 0))
        _lay(im, near, _under(top))
    for x0, y0, count, size in ((300, 215, 9, 13), (700, 300, 6, 19)):
        for _ in range(count):
            x, y, k = x0 + rnd.normal(0, 72), y0 + rnd.normal(0, 26), size * rnd.uniform(.8, 1.2)
            im_, x_, y_ = _around(im, x, y, 2 * k)
            _lay(im_, c[6], (1 - np.hypot((x_ - x) / k, (y_ - y) / k / .46)) * k * .5 + .5)
            _lay(im_, c[6], np.minimum((x_ - x - .7 * k), x + 1.55 * k - x_) * .8 - np.maximum(np.abs(y_ - y) - (x_ - x - .7 * k) * .6, 0) * 2)
    for x, y, r in zip(rnd.uniform(40, W - 40, 26), rnd.uniform(60, 420, 26), rnd.uniform(3, 11, 26)):
        im_, x_, y_ = _around(im, x, y, r + 2)
        _lay(im_, c[3], (1.3 - np.abs(np.hypot(x_ - x, y_ - y) - r)) * .7)
    return im


def blossom(c, rnd):
    im = _sky(c[:3], 430)
    d = np.abs(X[0] - 330)
    top = 190 + 320 * (1 - np.exp(-d / 250)) + 5 * _line(rnd, .8) + 16 * np.exp(-(d / 26) ** 2)
    _lay(im, c[3], _under(top) * np.clip(1.15 - (Y - 190) / 330, 0, 1))
    snow = 262 + 17 * np.abs(((X[0] - 330) / 21 + 40) % 2 - 1) + 9 * _line(rnd, .7)
    _lay(im, c[4], np.minimum(_under(top), snow - Y))
    _lay(im, c[2], np.clip((Y - 380) / 170, 0, 1) * .8)
    spots = []
    for x0, y0, x1, y1, wide in ((980, 40, 560, 128, 9), (800, 78, 640, 236, 5), (900, 58, 830, 250, 5), (700, 98, 520, 62, 4)):
        t = np.clip(((X - x0) * (x1 - x0) + (Y - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2), 0, 1)
        bend = 13 * np.sin(t * 6 + x0)
        _lay(im, c[5], wide * (1.1 - .75 * t) - np.hypot(X - x0 - t * (x1 - x0), Y - y0 - t * (y1 - y0) - bend) + .5)
        for t in rnd.uniform(.12, 1.03, 15):
            spots.append((x0 + t * (x1 - x0) + rnd.normal(0, 13), y0 + t * (y1 - y0) + 13 * np.sin(t * 6 + x0) + rnd.normal(0, 13), rnd.uniform(11, 19)))
    for x, y, r in spots:
        im_, x_, y_ = _around(im, x, y, r + 1)
        a, d = np.arctan2(y_ - y, x_ - x), np.hypot(x_ - x, y_ - y)
        _lay(im_, c[6 + int(x) % 2], r * (.62 + .38 * np.abs(np.cos(2.5 * (a + x)))) - d + .5)
        _lay(im_, c[8], r * .2 - d + .5)
    _specks(im, c[6:8], zip(rnd.uniform(0, W, 40), rnd.uniform(60, H, 40), rnd.uniform(0, 3, 40)), 7, 4)
    return im


def grid(c, rnd):
    low = 330
    im = _sky(c[:3], low)
    _stars(im, c[4], rnd, 90, 210)
    _lay(im, c[3], _glow(480, 250, 170) * .5)
    gaps = np.where(Y > 215, ((Y - 215) % 21) - (Y - 215) / 13, 9)      # stripes that get wider
    _lay(im, _sky([c[4], c[4], c[3]], low), np.minimum(_disc(480, 235, 122), gaps))
    for side in (-1, 1):
        far = np.clip((side * (X[0] - 480) - 120) / 360, 0, 1)
        peak = low - 105 * far * (.55 + .45 * np.abs(_line(rnd, .75)))
        _lay(im, c[5], np.where(far > 0, _under(peak), 0))
        _lay(im, c[6], np.where(far > 0, 1.2 - np.abs(Y - peak), 0) * .8)
    deep = np.maximum(Y - low, .5)
    _lay(im, c[5] + (c[2] - c[5]) * (np.exp(-deep / 26) * .6)[..., None], Y - low)
    across = np.abs(((X - 480) / deep * 1.7 + .5) % 1 - .5) * deep / 1.7      # px to the nearest line towards the horizon
    rows = low + 210 * (np.arange(1, 15) / 14.0) ** 2.3
    along = np.min(np.abs(Y[:, :1] - rows[None]), 1)[:, None]
    _lay(im, c[6], np.where(Y > low, np.maximum(1.4 - across, 1.5 - along), 0) * np.clip(deep / 50, .25, 1))
    _lay(im, c[6], 1.6 - np.abs(Y - low))
    return im


def hills(c, rnd):
    im = _sky(c[:3], 360)
    _lay(im, c[3], _glow(250, 150, 120) * .5)
    _lay(im, c[3], _disc(250, 150, 40))
    tints = c[7:]
    for i, near in enumerate(c[4:7]):
        top = 290 + 78 * i + 44 * _line(rnd, .25)
        for x in np.sort(rnd.uniform(0, W, 30 - 6 * i)):    # round trees
            r = rnd.uniform(12, 20) * (1 + .5 * i)
            foot = top[int(x)] + 4
            y, colour = foot - r * 1.5, tints[rnd.integers(len(tints))]
            im_, x_, y_ = _around(im, x, y, 2 * r)
            crown = (1 - np.hypot((x_ - x) / r, (y_ - y) / r / 1.2)) * r + .5
            _lay(im_, near * .7, np.minimum(1.2 + i * .7 - np.abs(x_ - x), np.minimum(y_ - y, foot + 5 - y_)))
            _lay(im_, colour, crown)
            _lay(im_, colour * .84, np.minimum(crown, np.hypot(x_ - x + .5 * r, y_ - y + .5 * r) - r))
        _lay(im, near, _under(top))
    _specks(im, tints, zip(rnd.uniform(0, W, 46), rnd.uniform(40, H, 46), rnd.uniform(0, 3, 46)), 7, 3.4)
    return im


def snow(c, rnd):
    im = _sky(c[:3], 400)
    _stars(im, c[3], rnd, 80, 260)
    for i, near in enumerate(c[4:7]):
        top = 330 + 62 * i + 30 * _line(rnd, .22)
        for x in rnd.uniform(0, W, 17 - 3 * i):
            if i == 1 and 560 < x < 800:                    # room for the house
                continue
            high, foot = rnd.uniform(56, 96) * (1 + .3 * i), top[int(x)] + 6
            im_, x_, y_ = _around(im, x, foot - high / 2, high * .6)
            y = (y_ - foot + high) / high                   # 0 at the tip, 1 at the foot
            wide = high * .27 * (y + .24 * ((y * 4) % 1) - .1)
            tree = np.where((y > 0) & (y < 1), wide - np.abs(x_ - x) + .5, 0)
            _lay(im_, c[7], tree)
            _lay(im_, near, np.where((y * 4) % 1 < .34, tree, 0) * .85)      # snow on its branches
        if i == 1:
            foot = top[680] + 8
            _lay(im, c[7] * .8, np.minimum(44 - np.abs(X - 680), np.minimum(Y - foot + 52, foot - Y)))
            _lay(im, near, np.minimum(1.25 * (Y - foot + 96) - np.abs(X - 680), foot - 46 - Y) + .5)
            _lay(im, c[8], _glow(680, foot - 24, 46) * .45)
            for x in (660, 700):
                _lay(im, c[8], np.minimum(8 - np.abs(X - x), 9 - np.abs(Y - foot + 26)) + .5)
        _lay(im, near * (1.05 - .16 * np.clip((Y - top) / 120, 0, 1))[..., None], _under(top))
    for x, y, r in zip(rnd.uniform(0, W, 150), rnd.uniform(0, H, 150), rnd.uniform(1, 3.2, 150)):
        im_, x_, y_ = _around(im, x, y, 4)
        _lay(im_, c[3], np.clip(r - np.hypot(x_ - x, y_ - y) + .5, 0, 1) * .75)
    return im


def scales(c, rnd):
    """The old Japanese pattern of waves."""
    im = _sky(c[:2])
    r = 88.0
    for j in range(int(H / r * 3) + 5):                     # rows from the top, each over the one before
        y = j * r / 3
        for x in np.arange(r if j % 2 else 0, W + r, 2 * r):
            im_, x_, y_ = _around(im, x, y, r)
            d, near = np.hypot(x_ - x, y_ - y), c[2] + (c[3] - c[2]) * min(y / H, 1)
            for k, colour in ((1, c[4]), (.94, near), (.72, c[4]), (.66, near), (.44, c[4]), (.38, near), (.16, c[4])):
                _lay(im_, colour, r * k - d + .5)
    _lay(im, c[1], np.clip((Y - 120) / 520, 0, 1) * .5)
    return im


def crystal(c, rnd):
    """A sheet of triangles."""
    from PIL import Image, ImageDraw
    n, m = 13, 8
    gx, gy = np.meshgrid(np.linspace(-60, W + 60, n), np.linspace(-60, H + 60, m))
    gx, gy = gx + rnd.uniform(-34, 34, gx.shape), gy + rnd.uniform(-30, 30, gy.shape)
    sheet = Image.new('RGB', (W * 2, H * 2))
    draw = ImageDraw.Draw(sheet)
    for j in range(m - 1):
        for i in range(n - 1):
            q = [(gx[b, a], gy[b, a]) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
            for tri in (((0, 1, 2), (0, 2, 3)) if (i + j) % 2 else ((0, 1, 3), (1, 2, 3))):
                p = np.array([q[t] for t in tri])
                at = np.clip((p[:, 0].mean() / W * .62 + p[:, 1].mean() / H * .38) + rnd.normal(0, .07), 0, .999) * (len(c) - 1)
                a = int(at)
                colour = (c[a] + (c[a + 1] - c[a]) * (at - a)) * rnd.uniform(.9, 1.1)
                draw.polygon([tuple(v * 2) for v in p], fill=tuple(int(v) for v in np.clip(colour, 0, 255)))
    return np.asarray(sheet.resize((W, H), Image.Resampling.LANCZOS), np.float32).copy()


def galaxy(c, rnd):
    im = _sky(c[:2])
    x, y = (X - 560), (Y - 290)
    u, v = x * .9 + y * .44, (y * .9 - x * .44) / .5
    r, a = np.hypot(u, v) + 1, np.arctan2(v, u)
    arms = .5 + .5 * np.cos(2 * (a - 2.6 * np.log(r / 40)))
    fine = .5 + .5 * np.cos(4 * (a - 2.6 * np.log(r / 40)) + 1.3)
    _lay(im, c[3], np.exp(-r / 230) * arms ** 1.5 * .95)
    _lay(im, c[4], np.exp(-((r - 210) / 130) ** 2) * (arms * fine) ** 1.4 * .75)
    _lay(im, c[5], np.exp(-(r / 62) ** 1.4) * .95)
    _stars(im, c[2], rnd, 240, H)
    n = 420                                                 # stars along the arms
    q = rnd.exponential(150, n) + 24
    t = 2.6 * np.log(q / 40) + np.pi * rnd.integers(0, 2, n) + rnd.normal(0, .3, n)
    p, w = q * np.cos(t), q * np.sin(t) * .5
    for sx, sy in zip(560 + p * .9 - w * .44, 290 + p * .44 + w * .9):
        if 2 < sx < W - 3 and 2 < sy < H - 3:
            im[int(sy), int(sx)] += (c[2] - im[int(sy), int(sx)]) * rnd.uniform(.3, .9)
    return im


def contours(c, rnd):
    """The lines of a map of mountains, each height in its colour."""
    high = np.zeros((H, W), np.float32)
    for x, y, size, k in zip(rnd.uniform(0, W, 9), rnd.uniform(0, H, 9), rnd.uniform(90, 230, 9), rnd.uniform(.5, 1, 9)):
        high += k * np.exp(-((X - x) ** 2 + (1.5 * (Y - y)) ** 2) / (2 * size * size))
    high = (high - high.min()) / np.ptp(high) * 12.99
    steep = np.hypot(*np.gradient(high)) + 1e-6
    at = np.floor(high) / 12 * (len(c) - 2)
    im = np.stack([np.interp(at, range(len(c) - 1), [k[i] for k in c[:-1]]) for i in range(3)], -1).astype(np.float32)
    _lay(im, c[-1], (1.5 - np.abs(high - np.round(high)) / steep) * np.where((high > .5) & (np.round(high) % 4 == 0), .85, .4))
    return im


def leaves(c, rnd):
    im = _sky(c[:2])
    _lay(im, c[2], _glow(500, 250, 220) * .7)
    for i, near in enumerate(c[3:]):
        for k in range(9):                                  # from the edges towards the middle
            side = 2 * np.pi * (k + .5 * i + rnd.uniform(-.2, .2)) / 9
            x0, y0 = 480 + (590 - 28 * i) * np.cos(side), 270 + (375 - 16 * i) * np.sin(side)
            turn, long = side + np.pi + rnd.uniform(-.4, .4), rnd.uniform(210, 300)
            im_, x_, y_ = _around(im, x0, y0, long * 1.1)
            u = ((x_ - x0) * np.cos(turn) + (y_ - y0) * np.sin(turn)) / long      # 0 at the stem, 1 at the tip
            v = (y_ - y0) * np.cos(turn) - (x_ - x0) * np.sin(turn)
            v = v - 26 * np.sin(np.clip(u, 0, 1) * 2.2)
            half = long * .27 * np.sin(np.pi * np.clip(u, 0, 1) ** .72)
            cut = np.clip(np.abs(((u + np.abs(v) / long * .55) * 8) % 1 - .5) * 9 - .55, 0, 1) if k % 2 else 1      # some are slit like a monstera's
            leaf = np.clip(half - np.abs(v), 0, 1) * np.where(np.abs(v) > half * .42, cut, 1)
            _lay(im_, near * np.where(v > 0, 1.07, .9)[..., None], leaf)
            _lay(im_, near + (255 - near) * .22, np.minimum(leaf, 1.4 - np.abs(v)))
    return im


def dots(c, rnd):
    """Dots of a screen that is lit where a ball in a wave of light is, one of them in the last colour."""
    pitch = 12
    x, y = (X // pitch + .5) * pitch, (Y // pitch + .5) * pitch
    im = np.empty((H, W, 3), np.float32)
    im[:] = c[0]
    ball = np.hypot(x - 700, y - 250) / 205
    lit = np.where(ball < 1, .22 + .78 * np.clip(.9 * np.sqrt(np.clip(1 - ball ** 2, 0, 1)) - .55 * (x - 700) / 205 - .5 * (y - 250) / 205, 0, 1),
                   .34 * np.clip(.5 + .5 * np.sin(x / 74 + 1.7 * np.sin(y / 92)) * np.cos(y / 58 - x / 210), 0, 1) ** 1.3)
    r = np.hypot(X - x, Y - y)
    _lay(im, c[1] + (c[2] - c[1]) * lit[..., None], 1.6 + 3.2 * lit - r)
    _lay(im, c[3], (np.hypot(x - 834, y - 90) < pitch * .75) * (5.2 - r))
    return im


def _lens(x, y, angle, long, wide, n=22):
    """The outline of a pointed leaf that starts at (x, y) and points along `angle`."""
    t = np.linspace(0, 1, n)
    w = wide * np.sin(np.pi * t) ** .85
    ca, sa = np.cos(angle), np.sin(angle)
    return [(x + ca * t[i] * long - sa * w[i], y + sa * t[i] * long + ca * w[i]) for i in range(n)] + \
           [(x + ca * t[i] * long + sa * w[i], y + sa * t[i] * long - ca * w[i]) for i in range(n - 1, -1, -1)]


def ghost(c, rnd):
    """What an electronic paper screen still shows of the page before: lines of text in two columns, very faint."""
    im = np.empty((H, W, 3), np.float32)
    im[:] = c[0]
    boxes = []
    for x, y0, wide in ((36, 168, 196), (730, 168, 196)):
        boxes.append((x, y0 - 34, wide * .55, 13))                                     # the heading
        y = y0
        while y < 500:
            if rnd.random() < .14:
                y += 12
                continue
            last = rnd.random() < .16
            boxes.append((x, y, wide * (rnd.uniform(.25, .65) if last else rnd.choice([1, 1, .97, .94])), 4.5))
            y += 14
    _lay(im, c[1], _drawn(lambda p: [p.box(*b) for b in boxes]))
    _lay(im, c[1], _drawn(lambda p: [p.box(0, 128, W, 1.5), p.box(0, 518, W, 1.5)]) * .7)      # the running head and foot
    return im


def transit(c, rnd):
    """A map of the lines of a city railway, across the middle of the picture: ground, water, four lines, the white of the
    stations, their rim. The stations where two lines meet are larger."""
    im = np.empty((H, W, 3), np.float32)
    im[:] = c[0]
    river = _curve((-40, 340), (200, 250), (360, 470), (600, 390), n=40) + _curve((600, 390), (780, 320), (880, 470), (1000, 410), n=40)[1:]
    _lay(im, c[1], _drawn(lambda p: p.line(river, 56)))
    lines = (
        (c[2], ((-20, 280), (140, 280), (220, 200), (420, 200), (500, 120), (700, 120), (780, 200), (980, 200))),
        (c[3], ((-20, 100), (320, 100), (420, 200), (500, 280), (540, 280), (980, 280))),
        (c[4], ((160, 100), (220, 160), (220, 200), (220, 300), (300, 380))),
        (c[5], ((700, 90), (700, 120), (620, 200), (540, 280), (540, 380))),
    )
    stops = {}
    for colour, way in lines:
        _lay(im, colour, _drawn(lambda p: p.line(way, 8)))
        for point in way:
            stops[point] = stops.get(point, 0) + 1
    for (x, y), n in stops.items():
        if 0 < x < W and 0 < y < H:
            r = 12 if n > 1 else 6.5
            _lay(im, c[7], _drawn(lambda p: p.dot(x, y, r + 3)))
            _lay(im, c[6], _drawn(lambda p: p.dot(x, y, r)))
    return im


def specimen(c, rnd):
    """A pressed sprig at each edge, on paper that has yellowed at its edges: paper (2), leaf, vein, stem, a second leaf, shade."""
    im = _sky(c[:2])
    _lay(im, c[6], (1 - _glow(480, 270, 520)) * .55)
    leaves, veins, stems = [], [], []

    def sprig(base, tip, bend, count, long, wide, side=1, tilt=.9):
        way = _curve(base, (base[0] + bend, base[1] - 120), (tip[0] - bend * .6, tip[1] + 140), tip, n=40)
        stems.append(way)
        for k in range(count):
            at = (k + .6) / (count + .4)
            i = int(at * (len(way) - 1))
            (x0, y0), (x1, y1) = way[i], way[min(i + 1, len(way) - 1)]
            heading = np.arctan2(y1 - y0, x1 - x0)
            for s in (-1, 1):
                size = (1.05 - .65 * at) * rnd.uniform(.9, 1.1)
                a = heading + s * tilt * (.8 + .3 * at) + rnd.normal(0, .06) + (.2 * side if k % 2 == s % 2 else 0)
                leaves.append((len(leaves) % 2, _lens(x0, y0, a, long * size, wide * size)))
                veins.append([(x0, y0), (x0 + np.cos(a) * long * size * .86, y0 + np.sin(a) * long * size * .86)])
        leaves.append((0, _lens(*way[-1], np.arctan2(way[-1][1] - way[-3][1], way[-1][0] - way[-3][0]), long * .5, wide * .55)))
    sprig((70, 600), (150, 40), 90, 8, 120, 24)
    sprig((900, 600), (800, 90), -70, 11, 78, 15, -1, .62)
    _lay(im, c[4], _drawn(lambda p: [p.line(w, 3.2) for w in stems]))
    for k, colour in enumerate((c[2], c[5])):
        _lay(im, colour, _drawn(lambda p: [p.area(poly) for kind, poly in leaves if kind == k]))
    _lay(im, c[3], _drawn(lambda p: [p.line(v, 1.5) for v in veins]) * .8)
    return im


def overprint(c, rnd):
    """Two inks printed one over the other on paper, the second a little off: paper, then what each ink lets through of the
    paper's light. Where they meet they mix."""
    def cover(distance, turn):                              # a printed edge is never quite straight, and a large area never quite even
        edge = 1.6 * (np.sin(Y / 11 + turn) + np.sin(X / 17 + 2 * turn) + np.sin((X + Y) / 7 + 3 * turn)) / 3
        return np.clip(distance + edge + .5, 0, 1) * (.93 + .07 * np.sin(X / 37 + Y / 23 + turn))
    first = cover(np.maximum(_disc(905, 480, 240), _disc(40, 560, 150)), 1)
    second = cover(np.maximum(_disc(70, 530, 230), _disc(770, 560, 150)), 4)
    second = np.roll(second, (-5, 7), (0, 1))                # printed a little off
    grain = .95 + .05 * rnd.random((H, W))
    paper = np.empty((H, W, 3), np.float32)
    paper[:] = c[0]
    return paper * grain[..., None] * (1 - (1 - c[1] / 255) * first[..., None]) * (1 - (1 - c[2] / 255) * second[..., None])


def vessels(c, rnd):
    """Pots on a table before a wall, lit from the left: wall (2), table, the shadow, then a light and a shaded colour for each pot."""
    im = _sky(c[:2], 380)
    _lay(im, c[2], Y - 404 + .5)

    def pot(x, base, high, width, light, shade):
        t = np.clip((base - Y) / high, 0, 1)
        half = width(t) * high
        nx = np.clip((X - x) / np.maximum(half, 1), -1, 1)
        body = np.minimum(half - np.abs(X - x), np.minimum(Y - (base - high), base - Y)) + .5
        dark = np.clip(.5 + .62 * nx, 0, 1) ** 1.3 + .12 * np.exp(-((nx - .93) / .08) ** 2)           # the light comes from the left
        _lay(im, c[3], np.exp(-((Y - base - 3) / 9) ** 2) * np.clip(1 - np.abs(X - x - half.max() * .55) / (half.max() * 1.7), 0, 1) * .55)
        _lay(im, light + (shade - light) * np.clip(dark, 0, 1)[..., None], body)

    def bottle(t, belly=.3, neck=.075):
        u = np.clip(t / .74, 0, 1)
        body = np.clip(np.sin(np.pi * (.2 + .8 * u)), 0, None) ** .9
        return np.where(t < .74, neck + (belly - neck) * body, neck + .02 * (t - .74) / .26)
    pot(800, 470, 270, bottle, c[4], c[5])
    pot(655, 456, 140, lambda t: bottle(t, .4, .17), c[6], c[7])
    pot(900, 462, 80, lambda t: .3 + .17 * t ** 1.3, c[8], c[9])
    return im


def twill(c, rnd):
    """Woven cloth with a seam across it and two rows of stitches: threads (2), the shade of the seam, the stitching."""
    ridge = .5 + .5 * np.sin((X + Y) * 2 * np.pi / 10 + .8 * np.sin(X / 70 + Y / 130))           # the twill's diagonal, a little uneven
    warp = np.interp(X[0], np.arange(0, W + 40, 40), rnd.random(W // 40 + 1))[None, :] * .35 + .65      # threads that are lighter or darker, in bands
    im = c[0] + (c[1] - c[0]) * (ridge * warp)[..., None]
    for y in (84, 482):
        _lay(im, c[2], np.exp(-((Y - y) / 2.4) ** 2) * .55)                         # the fold of the seam
        _lay(im, c[1], np.exp(-((Y - y - 4) / 2.2) ** 2) * .5)
        for dy in (-11, 12):
            at = y + dy
            _lay(im, c[3], _drawn(lambda p: [p.box(x, at - 1.8, 17, 3.6) for x in np.arange(-3 + 6 * (dy > 0), W, 25)]))
            _lay(im, c[2], _drawn(lambda p: [p.box(x, at + 1.8, 17, 1.6) for x in np.arange(-3 + 6 * (dy > 0), W, 25)]) * .5)
    return im


def citrus(c, rnd):
    """Two halves of fruit, cut across and cropped by the edge: the ground, then rind, pith and flesh of each."""
    im = np.empty((H, W, 3), np.float32)
    im[:] = c[0]

    def half(x, y, r, segments, rind, pith, flesh, light):
        d, a = np.hypot(X - x, Y - y), np.arctan2(Y - y, X - x)
        _lay(im, rind, r - d + .5)
        _lay(im, pith, r * .93 - d + .5)
        _lay(im, flesh, r * .84 - d + .5)
        f = (a / (2 * np.pi) * segments) % 1
        _lay(im, pith, (3.4 - np.minimum(f, 1 - f) * 2 * np.pi * d / segments) * np.clip((r * .84 - d) / 2, 0, 1))
        _lay(im, light, np.clip(1 - np.abs(((a * segments * 3 / (2 * np.pi)) % 1) - .5) * 4, 0, 1) * np.clip((r * .82 - d) / 40, 0, 1) * .35)
        _lay(im, pith, r * .07 - d + .5)
    half(900, 500, 250, 10, c[1], c[2], c[3], c[4])
    half(60, 430, 150, 8, c[5], c[6], c[7], c[8])
    return im


SCENES = {f.__name__: f for f in (dunes, peaks, sea, sunset, city, aurora, icebergs, forest, shapes, ribbons, planets, reef, blossom, grid, hills,
                                  snow, scales, crystal, galaxy, contours, leaves, dots, ghost, transit, specimen, overprint, vessels, twill, citrus)} | pixel_scenes.SCENES | rice_scenes.SCENES | calm_scenes.SCENES


DRAWN = {}                                                  # the pictures so far
if getattr(sys, 'frozen', False):                           # drawing all takes seconds: the desktop app has them ready (desktop/helper.spec)
    with open(os.path.join(os.path.dirname(__file__), 'pictures.json'), encoding='ascii') as f:
        DRAWN = json.load(f)


def picture(kind, colours, seed=1):
    """A scene in the hex colours of the text `colours`, as the data URL that a theme holds."""
    key = '%s %d %s' % (kind, seed, colours)
    if key not in DRAWN:
        DRAWN[key] = _draw(kind, colours, seed)
    return DRAWN[key]


def _draw(kind, colours, seed):
    from PIL import Image
    im = SCENES[kind](_rgb(colours), np.random.default_rng(seed))
    out = io.BytesIO()
    Image.fromarray(np.rint(np.clip(im, 0, 255)).astype(np.uint8)).save(out, 'JPEG', quality=86, optimize=True, subsampling=0)
    return 'data:image/jpeg;base64,' + base64.b64encode(out.getvalue()).decode()
