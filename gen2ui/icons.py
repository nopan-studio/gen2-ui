"""The console's own icons for the editor's preview, read from the user's dump while the editor runs.

Nothing here is stored or shipped: `read` draws the HOME navigation buttons from their stock layouts
with the changes the build makes (patches.home_nav, patches.nav_icon_colour, the palette), and takes
the button symbols from the stock textures.
"""
import base64
import io
import os
from struct import error as StructError, unpack_from

import numpy as np
from PIL import Image

from . import ns2inputs
from .formats import bntx, flyt, sarc, texcodec, usd, yaz0
from .patches import home_nav, nav_icon_colour, palette
from .recipe.colours import color_table

HOME = '0100000000001000/romfs/lyt/ResidentMenu.szs'
LOCK = '0100000000001000/romfs/lyt/Entrance.szs'
PALETTE = '010000000000081E/romfs/lyt/ColorTable'
TEXTURES = 'timg/__Combined.bntx'
# in screen order (home_nav.ROW)
BUTTONS = ('RdtBtnLR', 'RdtBtnNtf', 'RdtBtnShop', 'RdtBtnPvr', 'RdtBtnSplay', 'RdtBtnCtrl', 'RdtBtnVgc', 'RdtBtnSet',
           'RdtBtnPow')
CELL, SCALE = 72, 3                     # a button's area in layout units, pixels per unit
FLASHES = ('P_BtnDecideKey', 'P_BtnTouch', 'P_Effect')


class IconError(ValueError):
    """The dump has no usable icons; the message says why."""


def _archive(root, rel):
    with open(os.path.join(root, rel), 'rb') as f:
        d = f.read()
    return sarc.read(yaz0.decompress(d) if d[:4] == b'Yaz0' else d)


def _texture(b, name):
    """A BC4 texture as a uint8 array (all icons used here are BC4)."""
    t = bntx.texture(b, name)
    if t['fmt'] >> 8 != 0x1d:
        raise IconError('unexpected format of texture %s' % name)
    w, h = -(-t['w'] // 4), -(-t['h'] // 4)
    lin = bntx.deswizzle(bntx.raw(b, t), w, h, 8, 1 << (t['layout'] & 7))
    return texcodec.bc4_decode(lin, w * 4, h * 4)[:t['h'], :t['w']]


def _over(canvas, rgb, alpha, x, y):
    """Draw a flat colour through `alpha`, centred x, y layout units from the middle (y up)."""
    h, w = alpha.shape
    left = round((CELL / 2 + x) * SCALE - w / 2)
    top = round((CELL / 2 - y) * SCALE - h / 2)
    layer = Image.new('RGBA', canvas.size)
    layer.paste(Image.merge('RGBA', [Image.new('L', (w, h), c) for c in rgb] + [Image.fromarray(alpha)]), (left, top))
    canvas.alpha_composite(layer)


def _circle(size):
    n = round(size * SCALE)
    y, x = np.mgrid[:n, :n] + 0.5
    return np.uint8(np.clip(n / 2 - np.hypot(x - n / 2, y - n / 2) + 0.5, 0, 1) * 255)


def button(lyt, textures, table, block, skip=()):
    """RGBA image of one navigation button at rest, for palette block 0 (light) / 1 (dark), without the panes `skip`."""
    ps = flyt.parts(lyt)
    names, mats = flyt.texture_names(ps), flyt.materials(ps)
    mat1 = next(p for t, p in ps if t == 'mat1')
    canvas = Image.new('RGBA', (CELL * SCALE,) * 2)
    stack, last = [], (0.0, 0.0, 1.0, 1.0, 1.0, True)          # x, y, scale x, scale y, alpha, visible
    for i, (tag, p) in enumerate(ps):
        if tag == 'pas1':
            stack.append(last)
        elif tag == 'pae1':
            stack.pop()
        if tag not in flyt.PANE_TAGS:
            continue
        px, py, sx, sy, a, shown = stack[-1] if stack else (0.0, 0.0, 1.0, 1.0, 1.0, True)
        x, y, _ = flyt.translate(p)
        kx, ky = unpack_from('<2f', p, flyt.SCALE)
        last = (px + x * sx, py + y * sy, sx * kx, sy * ky, a * p[2] / 255, shown and bool(p[0] & 1))
        if tag != 'pic1' or not last[5] or last[4] == 0 or flyt.pane_name(p) in FLASHES + tuple(skip):
            continue
        off = mats[unpack_from('<H', p, flyt.MATERIAL)[0]][1]
        if mat1[off + 29]:                                     # own blending: masks, nothing to see
            continue
        cw = usd.get(usd.parse(bytes(ps[i + 1][1])), 'C_W') if ps[i + 1][0] == 'usd1' else None
        rgb = palette.get(table, block, cw[0])[:3] if cw and cw[0] else mat1[off + 40:off + 43]
        rgb = [c * v // 255 for c, v in zip(rgb, p[flyt.VERTEX_COLORS:flyt.VERTEX_COLORS + 3])]
        tex = names[unpack_from('<H', mat1, off + 44)[0]]
        w, h = flyt.size(p)
        w, h = w * last[2], h * last[3]
        if tex.startswith('White'):
            alpha = _circle(w)                                 # the only plain shape: the round base
        else:
            t = _texture(textures, tex)
            u = flyt.uvs(p)
            if u[2] > 1:                                       # half pictures: mirrored
                t = np.concatenate([t, t[:, ::-1]], 1)
            if u[5] > 1:
                t = np.concatenate([t, t[::-1]], 0)
            alpha = np.asarray(Image.fromarray(np.ascontiguousarray(t)).resize((round(w * SCALE), round(h * SCALE)),
                                                                              Image.BICUBIC))
        _over(canvas, rgb, np.uint8(alpha * last[4]), last[0], last[1])
    return canvas


def _url(im):
    buf = io.BytesIO()
    im.save(buf, 'PNG')
    return 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()


def _symbol(alpha):
    """A button symbol cut to its outline, as a mask (the page colours it)."""
    im = Image.fromarray(np.ascontiguousarray(alpha))
    im = im.crop(im.point(lambda v: 255 * (v > 64)).getbbox())
    return Image.merge('RGBA', [Image.new('L', im.size, 255)] * 3 + [im])


def nav_layouts(files):
    """The navigation button layouts of the stock HOME archive as the build without a successor dump leaves them."""
    files = home_nav.no_base_circles(dict(files))
    files = {k: nav_icon_colour.convert2(k, v)[0] if k.startswith('blyt/RdtBtn') else v for k, v in files.items()}
    return [files['blyt/%s.bflyt' % b] for b in BUTTONS]


# the successor's icons in screen order
NS2 = ('Nso', 'News', 'Shop', 'Album', 'Splay', 'Ctrl', 'Vgc', 'Set', 'Sleep')


def read_ns2(root):
    """{'shapes': [url x 9]}: the successor's navigation icons, 80 x 80, white on transparent."""
    path = os.path.isdir(root) and ns2inputs.find(root, ns2inputs.ICONS_ARCHIVE)
    if not path:
        raise IconError('This folder is not a Switch 2 dump with the HOME icons: %s is missing.' % ns2inputs.ICONS_ARCHIVE)
    try:
        with open(path, 'rb') as f:
            found = ns2inputs.nav_icons(f.read())
    except OSError as e:
        raise IconError('Cannot read %s' % path) from e
    except Exception as e:                                 # a damaged or different archive; the decoders raise their own kinds
        raise IconError('Cannot read the icons in this Switch 2 dump.') from e
    return {'shapes': [_url(Image.fromarray(found[n])) for n in NS2]}


def read(root):
    """{'nav': {'light': [url x 9], 'dark': [...]}, 'logo': url, 'keys': {'a': url, 'plus': url}} from the dump
    folder. logo: the Online button without its round base."""
    try:
        home = _archive(root, HOME)
        with open(os.path.join(root, PALETTE), 'rb') as f:
            table = color_table(f.read(), None)
        tex = home[TEXTURES]
        layouts = nav_layouts(home)
        nav = {m: [_url(button(v, tex, table, b)) for v in layouts] for b, m in enumerate(('light', 'dark'))}
        logo = _url(button(layouts[0], tex, table, 0, ('P_PictBase',)))
        half = _texture(_archive(root, LOCK)[TEXTURES], 'EntIcoBtnARevHalf^s')
        keys = {'a': _url(_symbol(np.concatenate([half[:, ::-1], half], 1))),
                'plus': _url(_symbol(_texture(tex, 'IcoBtnPlusRev_24^s')))}
    except OSError as e:
        raise IconError('No console icons: cannot read %s' % (e.filename or root)) from e
    except (AssertionError, IndexError, KeyError, StopIteration, StructError) as e:
        raise IconError('No console icons: this dump looks different from the tested firmware.') from e
    return {'nav': nav, 'logo': logo, 'keys': keys}
