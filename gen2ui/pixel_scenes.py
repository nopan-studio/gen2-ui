"""Pixel-art pictures for the ready-made themes, drawn from code by the rules of gen2ui.scenes.

They are drawn 240 x 135 px large and shown four times as large, so each pixel is one 4 x 4 block of the console's
compressed pictures (BC1) and stays sharp. Colours do not run into each other: where one turns into the next, their pixels
mix in a fixed pattern, as on old consoles.
"""
import numpy as np

W, H, SIZE = 240, 135, 4
Y, X = np.mgrid[0:H, 0:W]
_FOUR = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])
MIX = (np.tile(_FOUR, (H // 4 + 1, W // 4 + 1))[:H, :W] + .5) / 16             # Bayer's pattern: how much of the next colour a pixel needs to turn


def _sky(stops, bottom=H):
    """From the first colour at the top to the last at `bottom`."""
    at = np.clip(Y / bottom, 0, 1) * (len(stops) - 1)
    return np.stack(stops)[np.minimum((at + MIX).astype(int), len(stops) - 1)].astype(np.float32)


def _box(im, colour, x, y, w, h):
    im[max(y, 0):max(y + h, 0), max(x, 0):max(x + w, 0)] = colour


def _disc(x, y, r):
    return (X - x) ** 2 + (Y - y) ** 2 < r * r


def _ball(im, light, dark, x, y, r, side=(-.6, -.6)):
    """A round thing with the light from one side."""
    shade = ((X - x) * side[0] + (Y - y) * side[1]) / r
    im[_disc(x, y, r)] = dark
    im[_disc(x, y, r) & (shade > MIX * .7 - .45)] = light


def _sprite(im, art, x, y, **colours):
    """The rows of `art`, its letters in their colours; a dot is see-through."""
    for j, row in enumerate(art.split()):
        for i, c in enumerate(row):
            if c != '.' and 0 <= y + j < H and 0 <= x + i < W:
                im[y + j, x + i] = colours[c]


def _line(rnd, rough):
    """A random line across the picture, about -1..1."""
    waves = [(rough ** n, 2 ** n * rnd.uniform(.8, 1.3), rnd.uniform(0, 2 * np.pi)) for n in range(6)]
    return sum(a * np.sin(X[0] / W * 2 * np.pi * f + p) for a, f, p in waves) / sum(a for a, _, _ in waves) * 1.6


def _land(im, colour, edge, top):
    """Ground below a line, with a lighter edge that frays into it."""
    top = np.rint(top)
    im[top <= Y] = colour
    im[(top <= Y) & (Y - top < 1 + 5 * (1 - MIX) ** 2)] = edge


def _stars(im, colour, rnd, count, low):
    for x, y, big in zip(rnd.integers(2, W - 2, count), rnd.integers(1, low, count), rnd.random(count)):
        im[y, x] = colour
        if big > .9:
            im[y, x - 1:x + 2] = im[y - 1:y + 2, x] = colour


def _cloud(im, light, dark, x, y, k):
    """Heaps on a flat bottom."""
    shape = np.zeros((H, W), bool)
    for dx, dy, r in ((-13, 0, 6), (-5, -4, 9), (6, -2, 8), (14, 1, 5)):
        shape |= _disc(x + dx * k, y + dy * k, r * k)
    shape &= y + 3 * k > Y
    im[shape] = light
    im[shape & (Y > y - 4 * k + 6 * k * MIX)] = dark


def _pine(im, light, dark, x, y, tall):
    """A fir tree standing at x, y."""
    for j in range(tall):
        half = int((j % 6) * .7 + j * .24)
        _box(im, dark, x - half, y - tall + j, 2 * half + 1, 1)
        _box(im, light, x - half, y - tall + j, max(half // 2, j % 2), 1)
    _box(im, dark, x, y, 1, 2)


def meadow(c, rnd):
    """sky (3), cloud and its shade, far hills (2), grass and its edge, tree and its shade, wood, roof, wall, flowers (2)."""
    im = _sky(c[:3], 84)
    for x, y, k in ((36, 20, 1.25), (112, 12, .7), (196, 23, 1.5), (150, 33, .6)):
        _cloud(im, c[3], c[4], x, y, k)
    _land(im, c[5], c[6], 62 + 12 * _line(rnd, .45))
    _land(im, c[6], c[8], 82 + 7 * _line(rnd, .3))
    for x in range(-4, W, 9):                               # the edge of a wood
        _ball(im, c[9], c[10], x + int(rnd.integers(0, 6)), 90 + int(rnd.integers(-3, 3)), int(rnd.integers(6, 10)))
    _land(im, c[7], c[8], 98 + 3 * _line(rnd, .3))
    way = np.rint(176 + 14 * np.sin(Y / 9) + (Y - 98) * .7)
    im[(np.abs(X - way) < 3 + (Y - 98) * .22) & (Y > 101)] = c[13]
    im[(np.abs(X - way) < 3 + (Y - 98) * .22) & (Y > 101) & (MIX > .86)] = c[11]
    _box(im, c[13], 186, 92, 26, 16)                        # a house
    _box(im, c[11], 186, 107, 26, 1)
    for j in range(11):
        _box(im, c[12] if j % 3 else c[11], 193 - j, 82 + j, 12 + 2 * j, 1)
    _box(im, c[11], 205, 78, 4, 8)
    _box(im, c[11], 196, 98, 6, 10)
    for x in (189, 205):
        _box(im, c[11], x, 97, 5, 5)
        _box(im, c[0], x + 1, 98, 3, 3)
    for x, y, r in ((22, 90, 15), (228, 94, 12), (62, 100, 9)):
        _box(im, c[11], x - 1, y + r - 3, 3 + r // 8, 12)
        _ball(im, c[9], c[10], x, y, r)
    for x in range(78, 150, 9):                             # a fence
        _box(im, c[13], x, 108, 2, 8)
    _box(im, c[13], 76, 110, 74, 1)
    _box(im, c[13], 76, 113, 74, 1)
    for x, y, k in zip(rnd.integers(2, W - 3, 90), rnd.integers(112, H - 2, 90), rnd.integers(0, 4, 90)):
        if abs(x - way[y, 0]) > 13:
            _sprite(im, ('g.g .g.', 'f', '.f. fhf .f.', 'g..g .gg.')[k], x, y, g=c[8], f=c[14 + x % 2], h=c[3])
    return im


def platforms(c, rnd):
    """A game for a pocket console, in its four colours from light to dark."""
    a, b, d, e = c
    im = _sky([a, a, a, b], 150)
    for x, y, k in ((30, 18, 1), (128, 11, .8), (208, 24, 1.2)):
        _cloud(im, a + (255 - a) * .12, b, x, y, k)
    for x, y, r in ((52, 118, 46), (150, 126, 40), (214, 116, 38)):               # round hills with stripes
        im[_disc(x, y, r)] = b
        im[_disc(x, y, r) & ~_disc(x, y, r - 1.5)] = d
        im[_disc(x, y, r - 5) & ((X + Y // 2) % 14 < 2) & (Y % 9 < 5)] = d
    for x, y in ((14, 36), (196, 42), (106, 88), (96, 30)):                       # coins
        _sprite(im, '.eee. eaabe eabbe eabbe eabbe eaabe .eee.', x, y, e=e, a=a, b=b)
        _sprite(im, '.eee. eaabe eabbe eabbe eabbe eaabe .eee.', x + 9, y, e=e, a=a, b=b)

    def ground(x, y, w, h):
        _box(im, d, x, y, w, h)
        im[y:y + h, x:x + w][((Y + X // 6 % 2 * 3) % 6 == 0)[y:y + h, x:x + w] | (X % 6 == 0)[y:y + h, x:x + w]] = e      # bricks
        _box(im, a, x, y, w, 1)
        _box(im, b, x, y + 1, w, 3)
        for i in range(x, x + w):
            _box(im, b, i, y + 4, 1, (0, 1, 2, 1)[i % 4])
        _box(im, e, x, y, 1, h)
        _box(im, e, x + w - 1, y, 1, h)
    for x, y, w in ((2, 50, 40), (182, 56, 46), (84, 44, 38)):
        ground(x, y, w, 9)
    ground(0, 114, 103, 21)
    ground(124, 114, 116, 21)
    for i in range(4):                                      # steps
        ground(186 + 14 * i, 107 - 7 * i, 54 - 14 * i, 8 + 7 * i)
    for x, y in ((18, 110), (66, 110), (140, 110)):         # tufts
        _sprite(im, '..e...e .ede.ede eddeddde eddddddd', x, y, e=e, d=d)
    _sprite(im, """...eeee...
..eaaaae..
.eaeaaeae.
.eaeaaeae.
.eaaaaaae.
..eabbae..
.eebaabee.
eabbbbbbae
.eebbbbee.
..ebeebe..
.eee..eee.""", 80, 103, e=e, a=a, b=b)
    _box(im, e, 160, 90, 2, 24)                             # a flag
    _sprite(im, 'ddddd.... dddddddd. dddaadddd dddddddd. ddddd....', 162, 91, d=e, a=a)
    return im


def castle(c, rnd):
    """sky (4), moon, stars, far land, castle and its light side, near wood and its light side, windows."""
    im = _sky(c[:4], 96)
    _stars(im, c[5], rnd, 60, 50)
    _ball(im, c[4], c[4] * .84, 184, 28, 19, (-.7, -.5))
    for x, y, r in ((178, 24, 3), (189, 34, 4), (187, 20, 2)):
        im[_disc(x, y, r)] = c[4] * .84
    _land(im, c[6], c[6] * 1.12, 74 + 13 * _line(rnd, .5))
    stone, lit = c[7], c[8]

    def tower(x, top, w, roof):
        _box(im, stone, x, top, w, 110 - top)
        _box(im, lit, x + w - 2, top, 2, 110 - top)
        for i in range(x - 1, x + w + 1, 3):
            _box(im, stone, i, top - 3, 2, 3)
        _box(im, stone, x - 1, top, w + 2, 2)
        if roof:
            for j in range(roof):
                half = int(j * (w / 2 + 2) / roof)
                _box(im, stone, x + w // 2 - half, top - 3 - roof + j, 2 * half + 1, 1)
                _box(im, lit, x + w // 2 + half, top - 3 - roof + j, 1, 1)
            _box(im, stone, x + w // 2, top - 9 - roof, 1, 6)
            _box(im, c[11], x + w // 2 + 1, top - 9 - roof, 5, 3)
        for y in range(top + 6, 72, 13):
            _box(im, c[11], x + w // 2 - 1, y, 2, 4)
    im[(np.abs(X - 116) < 30 + (Y - 88) * 1.6) & (Y > 88)] = stone                # the rock it stands on
    for x, top, w, roof in ((66, 60, 12, 12), (150, 56, 13, 14), (84, 40, 13, 16), (131, 44, 12, 14), (104, 24, 18, 20)):
        tower(x, top, w, roof)
    _box(im, stone, 66, 78, 96, 22)
    for i in range(66, 162, 6):
        _box(im, stone, i, 75, 3, 3)
    im[_disc(113, 92, 7) | ((np.abs(X - 113) < 7) & (Y > 91) & (Y < 104))] = c[11] * .62
    for i in range(108, 120, 3):
        _box(im, stone, i, 86, 1, 18)
    for k, (low, tall) in enumerate(((112, 18), (124, 24), (139, 30))):
        for x in range(-3, W + 6, 9 + 2 * k):
            near = (k + 1) / 3
            _pine(im, stone + (c[10] - stone) * near, stone + (c[9] - stone) * near, x + int(rnd.integers(-3, 4)), low + int(rnd.integers(-3, 3)),
                  tall + int(rnd.integers(-6, 5)))
        _box(im, stone + (c[9] - stone) * near, 0, low, W, H)
    for x, y in ((42, 30), (54, 24), (62, 36), (30, 44), (206, 58)):              # bats
        _sprite(im, 'b.....b bb.b.bb .bbbbb. ..b.b..', x, y, b=stone)
    return im


def rain(c, rnd):
    """A street at night: sky (3), houses (3), street, windows (2), signs (3), rain."""
    im = _sky(c[:3], 104)
    for k in range(3):
        x = -8
        while x < W:
            w, top = int(rnd.integers(15, 28)), int(rnd.integers(6, 34)) + 17 * k
            _box(im, c[3 + k], x, top, w, H)
            _box(im, c[3 + k] * 1.18, x, top, 1, H)
            if rnd.random() < .6:                           # a tank or an aerial
                _box(im, c[3 + k], x + 4, top - 5, *((6, 5) if rnd.random() < .5 else (1, 5)))
            on = rnd.random((H, W)) < (.3, .4, .5)[k]
            for j in range(top + 4, 108, 6):
                for i in range(x + 3, x + w - 4, 5):
                    if 0 <= i < W - 2:
                        _box(im, c[7 + int(rnd.random() < .3)] if on[j, i] else c[3 + k] * .84, i, j, 2, 3)
            x += w + int(rnd.integers(-1, 5 - k))
    signs = ('.#.#. ##### .#.#. ##### .#.#.', '..#.. .###. ##### .###. ..#..', '.###. #...# #.#.# #...# .###.', '##### ..#.. .###. #.#.# #.#.#', '#..#. .#..# #..#. .#..# #..#.')
    for n, (x, y) in enumerate(((10, 14), (58, 92), (204, 18), (150, 96), (112, 8), (224, 92), (26, 94))):
        colour = c[9 + n % 3]
        tall = n % 2 == 0
        w, h = (9, 25) if tall else (22, 10)
        _box(im, c[6] * .8, x - 1, y - 1, w + 2, h + 2)
        im[y - 1:y + h + 1, x - 1:x + w + 1][((X + Y) % 2 == 0)[y - 1:y + h + 1, x - 1:x + w + 1]] = colour * .45
        _box(im, c[6] * .8, x, y, w, h)
        for i in range(3):
            _sprite(im, signs[(n + i) % len(signs)], x + (2 if tall else 2 + 7 * i), y + (2 + 8 * i if tall else 2), **{'#': colour})
    _box(im, c[6], 0, 110, W, H)
    _box(im, c[6] * 1.3, 0, 110, W, 1)
    for y in range(112, H):                                 # what stands above, in the wet street
        shift = int(round(1.6 * np.sin(y * 1.9)))
        im[y] = im[y] + (np.roll(im[220 - y - (y - 112) // 2], shift, 0) - im[y]) * (.5 if y % 3 else .22)
    for x, y in zip(rnd.integers(0, W, 230), rnd.integers(0, H - 5, 230)):
        for j in range(4):
            i = x - j // 2
            if i >= 0:
                im[y + j, i] += (c[12] - im[y + j, i]) * .34
    return im


def island(c, rnd):
    """sky (4), sun, sea (3), glints, sand and its shade, palm and its light side, sail."""
    low = 82
    im = _sky(c[:4], low)
    sun = _disc(150, 62, 30)
    im[sun] = c[4]
    for i, y in enumerate((52, 60, 67, 74)):                # bands across it
        _box(im, c[2 + (i > 1)], 118, y, 64, 1 + i)
    for x, y, k in ((40, 24, 1.1), (92, 14, .7), (214, 20, 1)):
        _cloud(im, c[3], c[2], x, y, k)
    water = _sky([c[5], c[5], c[6], c[7]], H - low)
    im[low:] = water[:H - low]
    _box(im, c[8], 0, low, W, 1)
    for y in range(low + 2, H, 2):                          # the sun on the water, and waves
        half = 26 - (y - low) * .2
        for _ in range(3):
            x, w = int(150 + rnd.uniform(-half, half)), int(rnd.integers(3, 13))
            _box(im, c[4], x - w // 2, y, w, 1)
        for _ in range(4):
            _box(im, c[8], int(rnd.integers(0, W)), y, int(rnd.integers(2, 4 + (y - low) // 6)), 1)
    _sprite(im, """......s....
.....ss.t..
....sss.tt.
...ssss.tt.
..sssss.ttt
.ssssss.ttt
.......b...
bbbbbbbbbbb
.bbbbbbbbb.
..bbbbbbb..""", 206, 75, s=c[13], t=c[10], b=c[11])
    for x, y, w, h in ((38, 110, 64, 15), (232, 140, 60, 22)):
        im[((X - x) / w) ** 2 + ((Y - y) / h) ** 2 < 1] = c[8]
        im[((X - x) / (w - 2)) ** 2 + ((Y - y - 1) / h) ** 2 < 1] = c[10]
        im[((X - x) / (w - 5)) ** 2 + ((Y - y + 1 - 4 * MIX) / (h - 2)) ** 2 < 1] = c[9]

    def palm(x, y, tall, lean):
        for j in range(tall):
            i = int(round(x + lean * (j / tall) ** 2))
            _box(im, c[11], i, y - j, 3, 1)
            _box(im, c[12] if j % 4 else c[11], i, y - j, 1, 1)
        tx, ty = x + lean + 1, y - tall
        for turn, long in ((-2.9, 17), (-2.3, 15), (-1.6, 10), (-.9, 15), (-.25, 17), (.35, 12), (2.8, 12)):
            for t in np.linspace(0, 1, 3 * long):
                px, py = tx + long * t * np.cos(turn), ty + long * t * np.sin(turn) * .8 + 9 * t * t
                _box(im, c[11], int(round(px)), int(round(py)), 1, 1 + int(4 * np.sin(np.pi * min(t + .12, 1)) * (int(t * long) % 3 > 0)))
                _box(im, c[12], int(round(px)), int(round(py)), 1, 1)
        _box(im, c[10], tx - 2, ty + 1, 2, 2)
        _box(im, c[10], tx + 2, ty + 2, 2, 2)
    palm(30, 104, 62, 14)
    palm(62, 108, 40, -10)
    palm(222, 124, 34, 8)
    return im


def moonbase(c, rnd):
    """space (3), stars, planet (3), ring, moon and its light and dark side, rocket (2), window."""
    im = _sky(c[:3], 130)
    haze = _line(rnd, .5)
    im[np.abs(Y - 40 - 16 * haze - (X - 120) * .12) < 24 * (1 - MIX) ** 1.5] = c[2]
    _stars(im, c[3], rnd, 120, 100)
    x, y, r = 176, 40, 26
    ring = np.hypot((X - x) * .94 + (Y - y) * .34, ((Y - y) * .94 - (X - x) * .34) * 3.6)
    band = (ring > 34) & (ring < 47) & ~((ring > 40) & (ring < 42))
    im[band] = c[7]
    ball = _disc(x, y, r)
    rows = np.clip(((Y - y) * .94 - (X - x) * .34 + r) / (2 * r) * 7 + MIX * .9, 0, 7).astype(int)
    im[ball] = np.stack([c[4], c[5], c[4], c[6], c[5], c[4], c[5], c[6]])[rows][ball]
    im[ball & ((X - x) * .7 + (Y - y) * .6 > r * (.25 + .5 * MIX))] = c[6] * .72
    front = band & ((Y - y) * .94 - (X - x) * .34 > 0)
    im[front] = c[7]
    _ball(im, c[9], c[10], 58, 22, 8)
    _land(im, c[10], c[8], 94 + 6 * _line(rnd, .4))
    _land(im, c[8], c[9], 108 + 4 * _line(rnd, .35))
    for a, b, k in ((26, 120, 13), (92, 127, 17), (214, 124, 16), (148, 115, 8), (60, 112, 6)):
        im[((X - a) / k) ** 2 + ((Y - b) / (k * .32)) ** 2 < 1] = c[9]
        im[((X - a) / (k - 1)) ** 2 + ((Y - b - 1) / (k * .3)) ** 2 < 1] = c[10]
    _sprite(im, """......rr......
.....rrrr.....
....rrrrrr....
....wwwwws....
...wwwwwwss...
...wwbbwwss...
...wbbbbwss...
...wbbbbwss...
...wwbbwwss...
...wwwwwwss...
...wwwwwwss...
...wwwwwwss...
..rwwwwwwssr..
.rrwwwwwwssrr.
rrrwwwwwwssrrr
rrrrwwwwssrrrr
rr..rrrrrr..rr
r....kkkk....r""", 124, 96, r=c[11], w=c[12], s=c[12] * .8, b=c[13], k=c[10])
    im[_disc(32, 106, 13) & (Y < 107)] = c[12] * .8          # a dome with its lights on
    im[_disc(31, 106, 12) & (Y < 107)] = c[12]
    im[_disc(31, 106, 9) & (Y < 104)] = c[13]
    _box(im, c[12], 30, 94, 2, 12)
    _box(im, c[12] * .8, 17, 106, 30, 3)
    _box(im, c[11], 44, 84, 1, 22)
    _box(im, c[11], 42, 83, 5, 2)
    return im


def _large(draw):
    return lambda c, rnd: draw(c, rnd).repeat(SIZE, 0).repeat(SIZE, 1)


SCENES = {f.__name__: _large(f) for f in (meadow, platforms, castle, rain, island, moonbase)}
