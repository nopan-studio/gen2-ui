"""More background pictures, by the rules of gen2ui.scenes: for the colour schemes of well-known Linux desktops.

They take up what such desktops like to have on the wall, but every one is our own drawing.
"""
import numpy as np

from .scene_art import H, W, X, Y, _around, _disc, _drawn, _glow, _lay, _line, _sky, _stars, _under


def _curve(*p, n=24):
    """Points on the Bezier curve of four places."""
    t = np.linspace(0, 1, n)[:, None]
    a, b, c, d = np.array(p, float)
    return [tuple(q) for q in (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * d]


def _firs(top, rnd, apart, tall):
    """A line of hills with fir trees all along it."""
    x, out = X[0], top.copy()
    at = 0.0
    while at < W:
        h, y = tall * rnd.uniform(.55, 1.2), top[min(int(at), W - 1)]
        off = np.abs(x - at) / (h * .24)                    # 0 at the trunk, 1 at the lowest twigs
        steps = np.clip(off - .13 * ((off * 6) % 1), 0, 1)
        out = np.where(off < 1, np.minimum(out, y + 5 - h * (1 - steps)), out)
        at += apart * rnd.uniform(.4, 1.6)
    return out


def rooftops(c, rnd):
    """A town below the hills at night: sky (3), hills, houses far and near, roofs, light, wires."""
    im = _sky(c[:3], 330)
    for i in range(5):                                      # long clouds
        y = 40 + 46 * i
        _lay(im, c[2], np.exp(-((Y - y - 14 * _line(rnd, .5)) / (9 + 3 * i)) ** 2) * (.3 + .3 * _line(rnd, .4)))
    _lay(im, c[3], _under(238 + 46 * _line(rnd, .35)))
    for k, near in enumerate(c[4:6]):
        x = -10.0
        while x < W:
            w, top = rnd.uniform(26, 58), 268 + 62 * k + rnd.uniform(-44, 26)
            im[int(top):, max(int(x), 0):max(int(x + w), 0)] = near
            for j in np.arange(top + 9, 420, 13):
                for i in np.arange(x + 7, x + w - 9, 11):
                    if rnd.random() < .3:
                        im[int(j):int(j) + 5, max(int(i), 0):max(int(i) + 5, 0)] = near + (c[7] - near) * rnd.uniform(.35, .9)
            x += w + rnd.uniform(-2, 9)
    dark = c[6]

    def house(p, x, y, w, h, k):
        """A house with a tiled roof that is bent up at its ends."""
        p.box(x, y, w, h)
        p.area([*_curve((x - 34 * k, y + 8 * k), (x + 4, y), (x + w * .16, y - 26 * k), (x + w * .24, y - 46 * k)),
                *_curve((x + w * .76, y - 46 * k), (x + w * .84, y - 26 * k), (x + w - 4, y), (x + w + 34 * k, y + 8 * k))])
        p.box(x + w * .2, y - 50 * k, w * .6, 7 * k)
    lights = []

    def town(p):
        for x, y, w, h, k in ((-70, 150, 250, 400, 1.2), (160, 392, 210, 200, .9), (610, 420, 180, 200, .8), (380, 448, 200, 120, .8)):
            house(p, x, y, w, h, k)
        lights.extend([(24, 176, 58, 74), (92, 176, 58, 74), (196, 416, 46, 40), (258, 416, 46, 40), (650, 442, 34, 30), (440, 468, 40, 28)])
        p.area([(0, 540), (0, 470), (300, 500), (640, 494), (960, 470), (960, 540)])

    def poles(p):
        for x, top, k in ((846, 26, 1.0), (640, 214, .55)):
            p.area([(x - 5 * k, H), (x - 3 * k, top), (x + 3 * k, top), (x + 5 * k, H)])
            for j, half in ((14, 60), (40, 48), (74, 34)):
                p.box(x - half * k, top + j * k, 2 * half * k, 5 * k)
                for i in (-.92, -.5, .5, .92):
                    p.box(x + i * half * k - 2 * k, top + (j - 9) * k, 4 * k, 10 * k)
            p.box(x + 6 * k, top + 92 * k, 20 * k, 34 * k)
        for a, b in (((791, 34), (610, 217)), ((816, 34), (625, 217)), ((876, 34), (660, 217)), ((802, 60), (614, 231)), ((890, 60), (664, 231))):
            p.line(_curve(a, (a[0] - 50, a[1] + 110), (b[0] + 60, b[1] + 26), b), 1.3)
            p.line(_curve(a, (a[0] + 60, a[1] + 40), (930, a[1] + 40), (990, a[1] - 6)), 1.6)
            p.line(_curve(b, (b[0] - 120, b[1] + 70), (330, b[1] + 60), (170, b[1] - 60)), 1)
    _lay(im, dark, _drawn(town))
    for x, y, w, h in lights:                               # paper windows
        _lay(im, c[7], np.exp(-np.maximum(np.abs(X - x - w / 2) - w / 2, 0) / 16 - np.maximum(np.abs(Y - y - h / 2) - h / 2, 0) / 16) * .22)
        _lay(im, c[7], np.minimum(np.minimum(X - x, x + w - X), np.minimum(Y - y, y + h - Y)) * .9)
        _lay(im, dark, np.maximum(1.2 - np.abs((X - x) % (w / 4)), 1.2 - np.abs((Y - y) % (h / 3))) * ((X > x) & (X < x + w) & (Y > y) & (Y < y + h)))
    _lay(im, dark * .8, _drawn(poles))
    return im


def marsh(c, rnd):
    """Bare trees in the mist over still water: sky (2), mist, trees from far to near (3)."""
    low = 400
    im = _sky(c[:2], low)
    _lay(im, c[2], _glow(560, 230, 210) * .7)

    def tree(p, x, y, tall, lean):
        def limb(x, y, turn, long, wide, left):
            steps = 5
            for _ in range(steps):
                turn += rnd.normal(0, .13)
                u, v = x + long / steps * np.cos(turn), y - long / steps * np.sin(turn)
                p.line([(x, y), (u, v)], wide)
                p.dot(u, v, wide / 2)
                x, y, wide = u, v, wide * .9
            if left:
                for side in (-1, 1, rnd.choice((-1, 1))):
                    limb(x, y, turn + side * rnd.uniform(.3, .85), long * rnd.uniform(.55, .8), wide * .72, left - 1)
        limb(x, y, np.pi / 2 + lean, tall * .4, tall * .055, 4)
    for k, near in enumerate(c[3:]):
        n = (9, 5, 3)[k]
        spots = [(W * (i + .5 + rnd.uniform(-.35, .35)) / n, rnd.uniform(.8, 1.15) * (170, 270, 400)[k], rnd.normal(0, .1)) for i in range(n)]
        if k == 2:
            spots = [(70, 440, .06), (872, 470, -.05)]
        shape = _drawn(lambda p: [tree(p, x, low + 4, t, a) for x, t, a in spots])
        _lay(im, near, shape)
        ground = low - (12, 7, 3)[k] + (7, 5, 3)[k] * _line(rnd, .5)
        _lay(im, near, _under(ground))
        _lay(im, c[2], np.exp(-((Y - low + 40 - 24 * _line(rnd, .4)) / (56 - 10 * k)) ** 2) * (.6 - .16 * k))     # mist before it
    for y in range(low, H):                                 # the water
        up = max(int(low - (y - low) * 1.7) - 1, 0)
        im[y] = np.roll(im[up], int(2.4 * np.sin(y * .9)), 0) * .86 + c[3] * .14
    for y in range(low + 8, H, 15):
        x0, half = rnd.uniform(100, 860), rnd.uniform(60, 190)
        _lay(im, c[2], np.clip(1 - np.abs(X - x0) / half, 0, 1) * (1.4 - np.abs(Y - y)) * .4)
    return im


def stripes(c, rnd):
    """Stripes that come down and turn off to the side, as on old coffee tins: ground (2), then the stripes."""
    im = _sky(c[:2])
    x0, y0, wide = 640, 236, 38
    away = np.where(Y < y0, np.where(X < x0, x0 - X, -99), np.where(X < x0, np.hypot(X - x0, Y - y0), Y - y0))
    for i, k in enumerate(c[2:]):
        a = 44 + wide * i
        _lay(im, k, np.minimum(away - a, a + wide - 2 - away) + .5)
    _lay(im, im * .82, np.exp(-np.maximum(away - 44 - wide * len(c[2:]), 0) / 9) * (away > 44 + wide * len(c[2:])) * .9)
    grain = rnd.normal(0, 2.2, (H, W, 1)).astype(np.float32)
    return im + grain


def above(c, rnd):
    """Above the clouds at night: sky (3), moon, stars, clouds from far to near."""
    im = _sky(c[:3], 400)
    _stars(im, c[4], rnd, 170, 330)
    _lay(im, c[3], _glow(716, 100, 90) * .45)
    _lay(im, c[3], _disc(716, 100, 46))
    for x, y, r in ((700, 88, 9), (732, 112, 12), (712, 124, 6), (736, 82, 5)):
        _lay(im, c[3] * .9, _disc(x, y, r))
    for i, near in enumerate(c[5:]):
        base = 300 + 52 * i + 12 * _line(rnd, .3)
        top = base.copy()
        for x, r in zip(np.arange(-40, W + 60, 36 + 7 * i), rnd.uniform(24, 66, 40) * (1 + .16 * i)):
            x += rnd.uniform(-14, 14)
            heap = base[int(np.clip(x, 0, W - 1))] + 12 - np.sqrt(np.clip(r * r - (X[0] - x) ** 2, 0, None))
            top = np.where(np.abs(X[0] - x) < r, np.minimum(top, heap), top)
        lit = np.exp(-np.clip(Y - top, 0, None) / (20 + 5 * i))[..., None]
        _lay(im, near + (c[3] - near) * .42 * lit, _under(top))
    return im


def code(c, rnd):
    """Signs that fall down a screen: ground (2), then the signs from dim to bright."""
    im = _sky(c[:2])
    signs = []
    for _ in range(40):
        half = rnd.random((8, 3)) < .52
        signs.append(np.concatenate([half, half[:, 1::-1] if rnd.random() < .5 else rnd.random((8, 2)) < .5], 1).repeat(2, 0).repeat(2, 1))
    for x in range(4, W - 12, 15):
        for _ in range(2):
            head, long = rnd.uniform(-80, H + 160), rnd.uniform(130, 420)
            strong = rnd.uniform(.35, 1)
            for j in range(int(max(head - long, 0) // 20), int(min(head, H - 18) // 20) + 1):
                at = 1 - (head - j * 20) / long             # 1 at the head
                if 0 < at <= 1 and j * 20 + 16 < H:
                    colour = c[4] if head - j * 20 < 20 else c[2] + (c[3] - c[2]) * at
                    spot = im[j * 20 + 2:j * 20 + 18, x:x + 10]
                    spot += (colour - spot) * (signs[rnd.integers(40)] * at ** .8 * strong)[..., None]
    return im


def sheets(c, rnd):
    """Sheets of dark paper on each other, with a light behind one: the sheets, then the light."""
    im = np.empty((H, W, 3), np.float32)
    im[:] = c[0]
    n = len(c) - 2
    for i in range(1, n + 1):
        x0 = 130 + 178 * (i - 1)
        edge = (X - x0) * .84 + (Y - 270) * (.42 - .1 * i) + 30 * np.sin(Y / (96 + 14 * i) + 1.3 * i)      # how far to the right of the sheet's edge
        if i == 3:
            _lay(im, c[-1], np.where(edge < 0, np.exp(edge / 46), 0) * .8)
        _lay(im, im * .55, np.where(edge < 0, np.exp(edge / 17), 0) * (.5 if i != 3 else 0))
        _lay(im, c[i] * (1.12 - .24 * np.clip(edge / 260, 0, 1))[..., None], edge + .5)
        _lay(im, c[-1] if i == 3 else c[i] + (255 - c[i]) * .14, np.minimum(edge + .5, 2 - edge) * (1 if i == 3 else .7))
    return im


def fox(c, rnd):
    """A fox on a hill before the moon: sky (3), moon, stars, hills (3), fox and its light parts."""
    im = _sky(c[:3], 430)
    _stars(im, c[4], rnd, 150, 330)
    _lay(im, c[3], _glow(760, 270, 170) * .4)
    _lay(im, c[3], _disc(760, 270, 150))
    for x, y, r in ((700, 220, 26), (800, 300, 34), (736, 330, 18), (820, 210, 15), (690, 290, 11)):
        _lay(im, c[3] * .93, _disc(x, y, r))
    _lay(im, c[5], _under(_firs(372 + 34 * _line(rnd, .4), rnd, 13, 40)))
    _lay(im, c[6], _under(_firs(432 + 24 * _line(rnd, .4), rnd, 21, 62)))
    hill = 484 - 34 * np.exp(-((X[0] - 800) / 170) ** 2) + 5 * _line(rnd, .5)
    _lay(im, c[7], _under(hill))
    k, x0, y0 = 1.75, 812, 456

    def at(*p):
        return [(x0 + x * k, y0 - y * k) for x, y in p]
    _lay(im, c[8], _drawn(lambda p: (
        p.line(_curve(*at((20, 7), (62, -6), (76, 20), (56, 42))), 22), [p.dot(*q, 11 * (1 - .3 * i / 23)) for i, q in enumerate(_curve(*at((20, 7), (62, -6), (76, 20), (56, 42))))])))
    _lay(im, c[9], _drawn(lambda p: p.area(_curve(*at((62, 34), (70, 46), (58, 56), (46, 60))) + _curve(*at((46, 60), (48, 50), (46, 42), (52, 34))))))
    _lay(im, c[8], _drawn(lambda p: p.area([
        *_curve(*at((-39, 63), (-32, 68), (-28, 74), (-22, 77))), *at((-21, 98), (-10, 83), (-3, 97), (2, 78)), *_curve(*at((2, 78), (6, 62), (18, 54), (25, 32))),
        *_curve(*at((25, 32), (32, 14), (30, 2), (20, 0))), *at((-18, 0), (-18, 3), (-11, 6)), *_curve(*at((-11, 6), (-9, 24), (-16, 34), (-14, 48))),
        *_curve(*at((-14, 48), (-15, 57), (-28, 57), (-39, 63)))])))
    _lay(im, c[9], _drawn(lambda p: (p.area([*_curve(*at((-39, 62.6), (-30, 58), (-20, 58), (-13, 54))), *_curve(*at((-13, 54), (-10, 42), (-10, 32), (-12, 24))),
                                             *_curve(*at((-12, 24), (-17, 34), (-15, 44), (-16, 50))), *_curve(*at((-16, 50), (-18, 56), (-28, 57), (-39, 62.6)))]),)))
    return im


def circuit(c, rnd):
    """The tracks of a circuit board: ground (2), tracks (2), pads, and one lit track's colour."""
    im = _sky(c[:2])
    step, taken = 20, np.zeros((H // 20 + 2, W // 20 + 2), bool)
    ways = []
    for _ in range(420):
        i, j = int(rnd.integers(0, W // step + 1)), int(rnd.integers(0, H // step + 1))
        turn, way = int(rnd.integers(0, 8)), [(i, j)]
        if taken[j, i]:
            continue
        for _ in range(int(rnd.integers(4, 22))):
            if rnd.random() < .22:
                turn = (turn + rnd.choice((-1, 1))) % 8
            u, v = i + (1, 1, 0, -1, -1, -1, 0, 1)[turn], j + (0, 1, 1, 1, 0, -1, -1, -1)[turn]
            if not (0 <= u <= W // step and 0 <= v <= H // step) or taken[v, u] or (u, v) in way or (u != i and v != j and taken[j, u] and taken[v, i]):
                break
            i, j = u, v
            way.append((i, j))
        if len(way) > 3:
            for i, j in way:
                taken[j, i] = True
            ways.append([(i * step + 0.5, j * step + .5) for i, j in way])
    for kind, colour in enumerate((c[2], c[3], c[5])):
        some = [w for n, w in enumerate(ways) if (2 if n % 9 == 4 else n % 2) == kind]
        if kind == 2:
            soft = _drawn(lambda p: [p.line(w, 12) for w in some])
            _lay(im, colour, soft * .16)
        _lay(im, colour, _drawn(lambda p: [p.line(w, 3.2) for w in some]))
        _lay(im, c[4] if kind < 2 else colour, _drawn(lambda p: [p.dot(*w[e], 6.4) for w in some for e in (0, -1)]))
        _lay(im, c[0], _drawn(lambda p: [p.dot(*w[e], 2.8) for w in some for e in (0, -1)]))
    return im


def tentacles(c, rnd):
    """Something comes out of the sea at night: sky (3), moon, stars, sea (2), arms, their light side, suckers."""
    low = 420
    im = _sky(c[:3], low)
    _stars(im, c[4], rnd, 130, 330)
    _lay(im, c[3], _glow(500, 210, 200) * .45)
    _lay(im, c[3], _disc(500, 210, 118))
    _lay(im, c[2], np.exp(-((Y - low) / 34) ** 2) * .6)
    for x, wide, tall, bend, back in ((330, 27, 470, .55, 1), (640, 30, 520, -.6, 1), (90, 44, 640, .5, 0), (880, 48, 700, -.55, 0), (212, 20, 330, -.7, 0), (752, 22, 350, .7, 0)):
        u, v, turn, n = float(x), low + 60.0, np.pi / 2 + bend * .5, int(tall / 3)
        shade = c[7] if not back else c[7] + (c[2] - c[7]) * .3
        spots = []
        for i in range(n):
            t = i / n
            turn += bend * (-.012 + .058 * t ** 3 * 3) * (330 / tall) ** .6 * -np.sign(1) + .012 * np.sin(i / 17 + x)
            u, v = u + 3 * np.cos(turn), v - 3 * np.sin(turn)
            spots.append((u, v, turn, wide * (1 - t) ** .8 + 2.4))
        for u, v, turn, r in spots:
            im_, x_, y_ = _around(im, u, v, r + 2)
            _lay(im_, shade, r - np.hypot(x_ - u, y_ - v) + .5)
        for u, v, turn, r in spots:
            im_, x_, y_ = _around(im, u, v, r + 2)
            side = np.sign(bend)
            _lay(im_, shade + (c[8] - shade) * .5, r * .5 - np.hypot(x_ - u + side * r * .42 * np.sin(turn), y_ - v + side * r * .42 * np.cos(turn)))
        for u, v, turn, r in spots[4::5]:
            side = -np.sign(bend)
            p, q = u - side * r * .62 * np.sin(turn), v - side * r * .62 * np.cos(turn)
            im_, x_, y_ = _around(im, p, q, r * .4 + 2)
            _lay(im_, c[9], r * .27 - np.hypot(x_ - p, y_ - q) + .5)
            _lay(im_, shade, r * .12 - np.hypot(x_ - p, y_ - q) + .5)
    for i in range(6):
        top = low + 6 + 20 * i + 4 * np.sin(X[0] / (34 + 9 * i) + rnd.uniform(0, 6)) + 3 * _line(rnd, .5)
        _lay(im, c[5] + (c[6] - c[5]) * i / 5, _under(top))
        _lay(im, c[3], np.minimum(Y - top, 2.6 - (Y - top)) * np.exp(-((X - 500) / (90 + 26 * i)) ** 2) * .6)
    return im


def hexagons(c, rnd):
    """Plates with light in the gaps between them: plates (3), then the lights."""
    size, u, v = 46, X + 30, Y + 10
    wide, high = size * 3 ** .5, size * 1.5
    row = np.round(v / high)
    best, cell, dx, dy = np.full((H, W), 1e9, np.float32), np.zeros((H, W), int), 0, 0
    for r in (row - 1, row, row + 1):                       # the nearest middle of a plate
        col = np.round(u / wide - (r % 2) / 2)
        x, y = u - (col + (r % 2) / 2) * wide, v - r * high
        near = x * x + y * y < best
        best, cell = np.where(near, x * x + y * y, best), np.where(near, ((col + 3) * 64 + r + 3).astype(int), cell)
        dx, dy = np.where(near, x, dx), np.where(near, y, dy)
    edge = size * 3 ** .5 / 2 - np.maximum(np.abs(dx), np.maximum(np.abs(dx * .5 + dy * .866), np.abs(dx * .5 - dy * .866)))
    tone = rnd.random(64 * 64)[cell % 4096]
    im = (c[0] + (c[1] - c[0]) * tone[..., None]).astype(np.float32)
    _lay(im, c[2], (tone > .9) * .8)
    _lay(im, im + (255 - im) * .16, (edge < 7) * (dy < 0) * np.clip((7 - edge) / 5, 0, 1) * .8)
    glow = np.zeros((H, W, 3), np.float32) + c[0] * .72
    for x, y, r, k in ((770, 90, 210, 0), (200, 470, 240, 1), (930, 480, 190, 2), (420, 30, 170, 1)):
        _lay(glow, c[3 + k], _glow(x, y, r * .62) * 1.25)
    _lay(im, glow, 3.2 - edge)
    _lay(im, glow, np.exp(-np.clip(edge - 3, 0, None) / 7) * .3)
    return im


def canyon(c, rnd):
    """Table mountains: sky (3), sun, then rock from far to near."""
    im = _sky(c[:3], 380)
    _lay(im, c[3], _glow(300, 130, 120) * .5)
    _lay(im, c[3], _disc(300, 130, 44))
    x = X[0]
    for i, near in enumerate(c[4:]):
        floor, top = 330 + 58 * i, np.full(W, 330. + 58 * i) + 7 * _line(rnd, .4)
        for _ in range((5, 4, 2, 0)[min(i, 3)]):
            mid, half, tall = rnd.uniform(0, W), rnd.uniform(36, 120) * (1 + .2 * i), rnd.uniform(70, 190) * (1 - .1 * i)
            off = np.abs(x - mid + 5 * _line(rnd, .8)) - half
            rise = np.where(off < 0, 1, np.where(off < 9, 1 - off / 9 * .45, np.clip(.55 - (off - 9) / (tall * .9), 0, 1)))
            top = np.minimum(top, floor - tall * rise + 2.5 * _line(rnd, .85))
        rock = near * (1 + .07 * np.sign(np.sin((Y + 3 * _line(rnd, .6)) / 6.5 + 1.8 * np.sin(Y / 23))))[..., None]
        haze = np.clip((Y - top) / 230, 0, 1)[..., None] * .4
        _lay(im, rock + (c[2] - rock) * haze * (1 - i / 5), _under(top))
        _lay(im, c[3], np.minimum(Y - top, 3 - (Y - top)) * .25)
    for x0, k in ((90, 1.0), (890, 1.25), (836, .7)):       # cactuses
        _lay(im, c[-1] * .72, _drawn(lambda p: [p.line(w, t * k) or [p.dot(*q, t * k / 2) for q in w] for w, t in (
            ([(x0, 530), (x0, 530 - 100 * k)], 17), ([(x0, 530 - 44 * k), (x0 - 28 * k, 530 - 46 * k), (x0 - 28 * k, 530 - 76 * k)], 11),
            ([(x0, 530 - 30 * k), (x0 + 27 * k, 530 - 32 * k), (x0 + 27 * k, 530 - 62 * k)], 11))]))
    return im


def jellyfish(c, rnd):
    """Jellyfish in the deep: water (3), light from above, then their colours."""
    im = _sky(c[:3])
    for i in range(7):
        a = 180 + 100 * i + rnd.uniform(-30, 30)
        off = np.abs(X - a - (Y + 60) * (i - 3) * .12) / (14 + (Y + 60) * .06)
        _lay(im, c[3], np.clip(1 - off, 0, 1) * np.clip(1 - Y / 430, 0, 1) * .22)
    for x, y in zip(rnd.uniform(0, W, 90), rnd.uniform(0, H, 90)):
        im_, x_, y_ = _around(im, x, y, 3)
        _lay(im_, c[3], (1.5 - np.hypot(x_ - x, y_ - y)) * .5)
    for n, (x, y, r, lean) in enumerate(((500, 74, 54, .1), (842, 380, 66, -.12), (116, 392, 58, .14), (270, 40, 26, -.1), (640, 470, 30, .1), (720, 60, 20, 0))):
        k = c[4 + n % (len(c) - 4)]
        _lay(im, k, _glow(x, y, r * 1.5) * .3)
        s, ways = np.linspace(0, 1, 50), []
        for i in range(9):                                  # its threads
            px = x + r * (-.8 + .2 * i) * (1 - .25 * s) + lean * r * 4 * s + r * .16 * np.sin(s * 9 + i * 1.7 + n)
            ways.append((list(zip(px, y + r * (.15 + s * (2.2 + .8 * np.sin(i * 2.1 + n))))), 1.4 + (i % 3 == 1) * r * .07))
        _lay(im, k + (255 - k) * .25, _drawn(lambda p: [p.line(*w) for w in ways]) * .55)
        u, v = (X - x) / r, (Y - y) / r
        rim = .22 + .07 * np.cos(u * np.pi * 5)
        bell = np.minimum(1 - np.hypot(u, np.minimum(v, 0) / .95), rim - v) * r
        _lay(im, k * .8 + c[1] * .2, bell * .8)
        _lay(im, k + (255 - k) * .3, np.clip(1 - np.abs(bell - 4) / 5, 0, 1) * .55)
        _lay(im, k + (255 - k) * .5, (1 - np.hypot((u + .35) / .3, (v + .5) / .2)) * .8)
    return im


def bubbles(c, rnd):
    """Soap bubbles: sky (3), then the colours that play on them."""
    im = _sky(c[:3])
    for x, y, r, k in ((160, 90, 150, 0), (800, 420, 190, 1), (560, 60, 150, 2), (330, 470, 170, 1)):
        _lay(im, c[3 + k], _glow(x, y, r) * .5)
    sizes = sorted(rnd.uniform(9, 78, 34) ** 1.0)
    for n, r in enumerate(sizes):
        x, y = rnd.uniform(0, W), rnd.uniform(0, H)
        im_, x_, y_ = _around(im, x, y, r + 2)
        u, v = (x_ - x) / r, (y_ - y) / r
        far, a = np.hypot(u, v), np.arctan2(v, u)
        inside = np.clip((1 - far) * r + .5, 0, 1)
        play = (np.sin(a * 1.5 + n) * .5 + .5)[..., None]
        skin = c[3 + n % 3] * (1 - play) + c[3 + (n + 1) % 3] * play
        skin = skin + (255 - skin) * .25
        _lay(im_, skin, inside * (.1 + .75 * far ** 6))
        _lay(im_, c[-1], inside * np.clip(1.25 - np.hypot((u + .42) / .26, (v + .5) / .16), 0, 1) * .75)
        _lay(im_, c[-1], inside * np.clip(1 - np.hypot((u - .5) / .12, (v - .52) / .09), 0, 1) * .5)
    return im


def lookout(c, rnd):
    """A fire lookout above the woods in the evening: sky (4), sun, then the woods from far to near, and the lookout's light."""
    im = _sky(c[:4], 380)
    _lay(im, c[4], _glow(330, 210, 160) * .55)
    _lay(im, c[4], _disc(330, 210, 56))
    woods = c[5:-1]
    for i, near in enumerate(woods):
        top = 268 + 62 * i + (46 - 8 * i) * _line(rnd, .4)
        if i:
            top = _firs(top, rnd, 9 + 5 * i, 24 + 17 * i)
        if i == len(woods) - 1:
            x0, k = 606, 1.0

            def tower(p):
                for side in (-1, 1):
                    p.line([(x0 + side * 34 * k, 132), (x0 + side * 74 * k, H)], 7)
                    p.line([(x0 + side * 12 * k, 132), (x0 + side * 26 * k, H)], 4)
                for j, y in enumerate((132, 208, 290, 378, 470)):
                    half, low = 34 + (y - 132) * .098, (208, 290, 378, 470, 560)[j]
                    p.line([(x0 - half, y), (x0 + half, y)], 5)
                    p.line([(x0 - half, y), (x0 + 34 + (low - 132) * .098, low)], 3)
                    p.line([(x0 + half, y), (x0 - 34 - (low - 132) * .098, low)], 3)
                p.box(x0 - 66, 124, 132, 8)
                p.box(x0 - 66, 100, 132, 3)
                for x in range(-66, 67, 22):
                    p.box(x0 + x - 1.5, 100, 3, 26)
                p.box(x0 - 44, 62, 88, 64)
                p.area([(x0 - 64, 64), (x0 - 10, 30), (x0 + 10, 30), (x0 + 64, 64)])
                p.box(x0 - 2, 12, 4, 22)
            _lay(im, near, _drawn(tower))
            for x in (-38, -17, 4, 25):
                _lay(im, c[-1], np.minimum(np.minimum(X - x0 - x, x0 + x + 14 - X), np.minimum(Y - 72, 96 - Y)) * .9)
        haze = np.clip((Y - top) / 150, 0, 1)[..., None] * .3 * (1 - i / len(woods))
        _lay(im, near + (c[3] - near) * haze, _under(top))
    return im


def lake(c, rnd):
    """Mountains that a lake shows again: sky (3), moon, stars, mountains from far to near, shore."""
    low = 372
    im = _sky(c[:3], low)
    _stars(im, c[4], rnd, 140, 250)
    _lay(im, c[3], _glow(560, 74, 80) * .4)
    _lay(im, c[3], np.minimum(_disc(560, 74, 33), 1 - _disc(546, 64, 29)))
    for i, near in enumerate(c[5:-1]):
        top = low - (150 - 44 * i) + (92 - 22 * i) * _line(rnd, .58)
        _lay(im, near + (c[3] - near) * .22 * np.exp(-np.clip(Y - top, 0, None) / 40)[..., None], _under(top))
        _lay(im, c[2], np.exp(-((Y - low) / 26) ** 2) * .3)
    _lay(im, c[-1], _under(_firs(low - 4 + 4 * _line(rnd, .5), rnd, 9, 26)))
    for y in range(low, H):
        far = y - low
        im[y] = np.roll(im[max(int(low - 1 - far * 1.9), 0)], int(round((1 + far / 34) * np.sin(y * 1.1 + 2 * np.sin(y * .23)))), 0) * .84 + c[0] * .16
    for y in range(low + 5, H, 9):
        x0, half = 560 + rnd.uniform(-1, 1) * (y - low) * .5, rnd.uniform(14, 60)
        _lay(im, c[3], np.clip(1 - np.abs(X - x0) / half, 0, 1) * (1.6 - np.abs(Y - y)) * .55)
    bank = _firs(H - 26 + 46 * np.exp(-((X[0] - 480) / 330) ** 2) - 34 * np.exp(-(X[0] / 90) ** 2) - 34 * np.exp(-((X[0] - W) / 90) ** 2), rnd, 24, 96)
    _lay(im, c[-1] * .7, _under(bank))
    return im


def orbits(c, rnd):
    """Rings of light round a dark star: ground (2), then the colours."""
    im = _sky(c[:2])
    x0, y0 = 650, 250
    r, a = np.hypot(X - x0, (Y - y0)), np.arctan2(Y - y0, X - x0)
    _lay(im, c[2], np.exp(-(r / 190) ** 2) * .5)
    _stars(im, c[-1], rnd, 110, H)
    for i in range(11):
        at, k = 92 + 46 * i, c[2 + i % (len(c) - 3)]
        start = rnd.uniform(0, 2 * np.pi)
        fade = (((a - start) / (2 * np.pi)) % 1) ** 1.6     # brightest at the planet that draws it
        _lay(im, k, np.clip(1.1 + fade * 2.2 - np.abs(r - at), 0, 1) * (.14 + .8 * fade))
        px, py, big = x0 + at * np.cos(start), y0 + at * np.sin(start), rnd.uniform(5, 12)
        im_, x_, y_ = _around(im, px, py, big * 4)
        _lay(im_, k, np.exp(-((x_ - px) ** 2 + (y_ - py) ** 2) / (2 * (big * 1.3) ** 2)) * .5)
        _lay(im_, k + (255 - k) * .25, big - np.hypot(x_ - px, y_ - py) + .5)
    _lay(im, c[0] * .8, 58 - r)
    _lay(im, c[2] + (255 - c[2]) * .3, np.clip(2.4 - np.abs(r - 58), 0, 1) * (.45 + .55 * np.cos(a + 2.2)))
    _lay(im, c[2], np.where(r > 58, np.exp(-(r - 58) / 16), 0) * .6)
    return im


SCENES = {f.__name__: f for f in (rooftops, marsh, stripes, above, code, sheets, fox, circuit, tentacles, hexagons, canyon, jellyfish, bubbles, lookout, lake, orbits)}
