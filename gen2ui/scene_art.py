"""The drawing tools of the pictures (gen2ui.scenes, gen2ui.rice_scenes): x and y are in px of the picture, y down."""
import numpy as np

W, H = 960, 540                                             # as large as the console shows a sharp picture
Y, X = np.mgrid[0:H, 0:W].astype(np.float32) + .5


def _rgb(text):
    return [np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], np.float32) for c in text.split()]


def _lay(im, colour, cover):
    """`colour` (one, or one for every pixel) over the picture where `cover` is 1."""
    im += (colour - im) * np.clip(cover, 0, 1)[..., None]


def _sky(stops, bottom=H):
    """From the first colour at the top to the last at `bottom`."""
    at = np.linspace(0, bottom, len(stops))
    return np.stack([np.interp(Y, at, [s[i] for s in stops]) for i in range(3)], -1).astype(np.float32)


def _disc(x, y, r):
    return r - np.hypot(X - x, Y - y) + .5


def _under(top):
    """Where the picture is below a line, with a smooth edge on steep parts too."""
    return (Y - top) / np.hypot(1, np.gradient(top)) + .5


def _glow(x, y, size):
    return np.exp(-((X - x) ** 2 + (Y - y) ** 2) / (2 * size * size))


def _around(im, x, y, r):
    """(picture, x, y) of only what is within r px of a place, for the many small things."""
    at = np.s_[int(np.clip(y - r, 0, H)):int(np.clip(y + r + 1, 0, H)), int(np.clip(x - r, 0, W)):int(np.clip(x + r + 1, 0, W))]
    return im[at], X[at], Y[at]


def _specks(im, colours, spots, long, wide):
    """Petals and leaves in the wind: small ovals, each turned by its own angle."""
    for x, y, a in spots:
        im_, x_, y_ = _around(im, x, y, long + 1)
        u, v = (x_ - x) * np.cos(a) + (y_ - y) * np.sin(a), (y_ - y) * np.cos(a) - (x_ - x) * np.sin(a)
        _lay(im_, colours[int(x) % len(colours)], (1 - np.hypot(u / long, v / wide)) * 5)


def _stars(im, colour, rnd, count, low):
    for x, y, r, a in zip(rnd.uniform(0, W, count), low * rnd.uniform(0, 1, count) ** 1.3, rnd.uniform(.7, 1.7, count), rnd.uniform(.35, 1, count)):
        im_, x_, y_ = _around(im, x, y, 3)
        _lay(im_, colour, np.clip(r - np.hypot(x_ - x, y_ - y) + .5, 0, 1) * a)


def _line(rnd, rough, x=X[0]):
    """A random line across the picture, about -1..1: waves that get shorter, and lower by `rough`."""
    waves = [(rough ** n, 2 ** n * rnd.uniform(.8, 1.3), rnd.uniform(0, 2 * np.pi)) for n in range(8)]
    return sum(a * np.sin(x / W * 2 * np.pi * f + p) for a, f, p in waves) / sum(a for a, _, _ in waves) * 1.6


def _drawn(draw):
    """How much of each pixel is covered by what `draw` puts on a sheet, whose places are in px of the picture."""
    from PIL import Image, ImageDraw
    k, sheet = 3, Image.new('L', (W * 3, H * 3))
    pen = ImageDraw.Draw(sheet)

    class Pen:
        def area(self, points, on=1):
            pen.polygon([(x * k, y * k) for x, y in points], fill=255 * on)

        def box(self, x, y, w, h, on=1):
            pen.rectangle([x * k, y * k, (x + w) * k - 1, (y + h) * k - 1], fill=255 * on)

        def line(self, points, wide):
            pen.line([(x * k, y * k) for x, y in points], fill=255, width=max(1, round(wide * k)), joint='curve')

        def dot(self, x, y, r, on=1):
            pen.ellipse([(x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k], fill=255 * on)
    draw(Pen())
    return np.asarray(sheet.resize((W, H), Image.Resampling.BOX), np.float32) / 255
