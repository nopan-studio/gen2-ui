"""The start-up pictures of the ready-made themes (gen2ui.splash), drawn from what a theme has: its dark colours, its
icons, its corners, the ring of its cursor and what is behind HOME.

    hekate      the theme's background with its power button in the middle
    atmosphere  its nine buttons in a row, in their colours, on its plain dark background
    logo        its power button on black

They are only used when the person chooses them while installing. Few colours, as a PNG: the console needs every pixel
as it is, so a photograph would make a theme file megabytes larger.
Always the dark theme's: a console that starts at night should not light up the room.
"""
import base64
import hashlib
import io
import json

import numpy as np

from . import gradient, icon_sets, scenes, splash, theme

COLOURS = 128, 64, 32, 16                                    # of the background: fewer where the picture would be larger than MOST
MOST = 300_000                                              # characters of a data URL
POWER, ROW, GAP = 168, 72, 30                               # px of a 1280 x 720 screen


def _box(w, h, x, y, side, r):
    """How much of each pixel a rounded square with its middle at (x, y) covers."""
    Y, X = np.ogrid[0:h, 0:w]
    dx, dy = (np.abs(v + .5 - c) - (side / 2 - r) for v, c in ((X, x), (Y, y)))
    return np.clip(r - np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)) - np.minimum(np.maximum(dx, dy), 0) + .5, 0, 1)


def _lay(im, colour, cover):
    im += (np.asarray(colour, np.float32) - im) * cover[..., None]


def _icon(im, th, button, x, y, px, colour):
    """A button's sign with its middle at (x, y)."""
    own = th.icons.get(button)
    sign = icon_sets.icon(button, px, own.set if own and own.set else 'rounded') / 255
    left, top = round(x - px / 2), round(y - px / 2)
    _lay(im[top:top + px, left:left + px], colour, sign)


def _colour(th, button):
    own = th.icons.get(button)
    return own.colours[1] if own and own.colours else theme._rgb(theme.ICONS[button][1], button)


def _ring(th, w, h, x, y):
    """The colours of the cursor around (x, y): right, bottom, left, top."""
    stops = th.cursor_colours or [theme._rgb(c, '') for c in theme.CURSOR_COLOURS]
    Y, X = np.ogrid[0:h, 0:w]
    at = (np.arctan2(Y + .5 - y, X + .5 - x) / (np.pi / 2)) % 4
    return np.stack([np.interp(at, range(5), [*(s[i] for s in stops), stops[0][i]]) for i in range(3)], -1)


def _button(im, th, side):
    """The power button as HOME shows a selected tile: the theme's corners, and the cursor's ring around it. Returns where it is."""
    h, w = im.shape[:2]
    x, y = w / 2, h / 2
    r = min(side / 2, (24 if th.tile_radius is None else th.tile_radius) * side / 200)
    gap, wide = side * .055, side * .045
    ring = _box(w, h, x, y, side + 2 * (gap + wide), r and r + gap + wide) - _box(w, h, x, y, side + 2 * gap, r and r + gap)
    _lay(im, _ring(th, w, h, x, y), np.clip(ring, 0, 1))
    _lay(im, th.shown(1, 'card'), _box(w, h, x, y, side, r))
    _icon(im, th, 'power', x, y, round(side * .56), th.shown(1, 'text'))
    return _box(w, h, x, y, side + 2 * (gap + wide), r and r + gap + wide) > 0


def _behind(th, data):
    """What HOME has behind it in the dark theme, 1280 x 720."""
    from PIL import Image
    w, h = splash.SCREEN
    ground = np.array(th.shown(1, 'background'), np.float32)
    if th.gradient_colours:
        g = data['gradient']
        t = gradient.shade(g.get('type', gradient.TYPES[0]), g.get('angle', theme.NUMBERS['gradient', 'angle'][0]))
        t = np.asarray(Image.fromarray(t.astype(np.float32)).resize((w, h), Image.Resampling.BICUBIC))[..., None]
        first, second = (np.array(c[1], np.float32) for c in (th.gradient_from, th.gradient_colours))
        return first + (second - first) * t
    if th.picture:
        return np.asarray(th.picture.convert('RGB').resize((w, h), Image.Resampling.BICUBIC), np.float32).copy()
    return np.broadcast_to(ground, (h, w, 3)).copy()


def _png(im, colours=(256,), button=None):
    """A PNG with a palette. The `button` (where it is) gets 128 colours of its own, or its ring would lose them to the background."""
    from PIL import Image

    def fewer(pixels, n):
        q = Image.fromarray(pixels).quantize(n, Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        return np.asarray(q), q.getpalette()[:3 * n]
    im = np.rint(np.clip(im, 0, 255)).astype(np.uint8)
    if button is not None:
        rows, cols = (np.flatnonzero(button.any(a)) for a in (1, 0))
        at = np.s_[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]
        own, own_colours = fewer(im[at], 128)
    for n in colours:
        index, palette = fewer(im, n)
        if button is not None:
            index = index.copy()
            index[at] = np.where(button[at], own + len(palette) // 3, index[at])
            palette = palette + own_colours
        out, q = io.BytesIO(), Image.fromarray(index)
        q.putpalette(palette)
        q.save(out, 'PNG', optimize=True)
        url = 'data:image/png;base64,' + base64.b64encode(out.getvalue()).decode()
        if len(url) <= MOST:
            break
    return url


def _draw(data):
    th = theme.Theme(data)
    w, h = splash.SCREEN
    first = _behind(th, data)
    button = _button(first, th, POWER)
    second = np.broadcast_to(np.array(th.shown(1, 'background'), np.float32), (h, w, 3)).copy()
    for i, k in enumerate(theme.ICONS):
        _icon(second, th, k, w / 2 + (i - 4) * (ROW + GAP), h / 2, ROW, _colour(th, k))
    logo = np.zeros((splash.LOGO[1], splash.LOGO[0], 3), np.float32)
    _button(logo, th, 200)
    return {'hekate': _png(first, COLOURS, button), 'atmosphere': _png(second), 'logo': _png(logo)}


def pictures(data):
    """The `splash` section for the theme object `data`. Kept with the scenes (scenes.DRAWN): drawing takes a moment."""
    key = 'splash ' + hashlib.sha1(json.dumps(data, sort_keys=True).encode()).hexdigest()
    if key not in scenes.DRAWN:
        scenes.DRAWN[key] = _draw(data)
    return scenes.DRAWN[key]
