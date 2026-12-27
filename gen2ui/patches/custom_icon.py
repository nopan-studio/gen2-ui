"""A theme's changes to the HOME navigation buttons: own icon, own colour (nothing here runs without one).

Works on the finished buttons, so it does not matter whether the build has the successor's icons or
the console's.

- own icon: a new pane shows the theme's picture from the button's own icon texture; the panes of the
  original icon are hidden. The press animations are drawn for the original shapes (the bag fills up),
  so pressing the button gives a short bounce instead; its flash stays. Only the picture's transparency
  is used. On the Online button the picture sits on the round base.
- icon set: the same with our own drawing from one of our sets (gen2ui.icon_sets), which already has its size and place.
- colour: icon colour = palette entry x vertex colour, so the panes get white vertices and an entry of
  their own (COLOUR_IDS), which holds the light and the dark theme's colour (recipe.colours). On the
  Online button it is the base's colour.
"""
from struct import pack_into, unpack_from

import numpy as np

from .. import icon_sets
from ..formats import bntx, flan, flyt, texcodec, usd
from .nav_icon_colour import PLAN

# button in the theme file: (layout, its part in RdtBase, main texture of its icon); left to right
BUTTONS = {
    'online': ('RdtBtnLR', 'L_BtnLR', 'RdtIcoLR_00^s'),
    'news': ('RdtBtnNtf', 'L_BtnNoti', 'RdtIcoNews_00_Home^s'),
    'shop': ('RdtBtnShop', 'L_BtnShop', 'RdtIcoShop^s'),
    'album': ('RdtBtnPvr', 'L_BtnPvr', 'RdtIcoPvr_00^s'),
    'share': ('RdtBtnSplay', 'L_BtnSplay', 'RdtIcoHomeSplayFrame^s'),
    'controllers': ('RdtBtnCtrl', 'L_BtnCtrl', 'RdtIcoCtrl_00^s'),
    'cards': ('RdtBtnVgc', 'L_BtnVgc', 'RdtIcoHomeVgc^s'),
    'settings': ('RdtBtnSet', 'L_BtnSet', 'RdtIcoSet^s'),
    'power': ('RdtBtnPow', 'L_BtnPow', 'RdtIcoPwrForm^s'),
}
# One palette entry per button. No layout of the finished build uses them, not even for borders or shadows
# (S_...ColorSelect); 10, 42 and 57 are used by stock layouts, but the build moves those to other entries.
COLOUR_IDS = dict(zip(BUTTONS, (26, 50, 59, 69, 108, 114, 10, 42, 57)))
FLASH = 'P_Effect'
OWN = 'P_OwnIcon'

PANE = 40.0                                # layout units, as the stock icon
TEXELS, SHAPE = 60, 54                     # 40 units are 60 px at 1080p; the picture's longer side
BLOCK_HEIGHT = 0                           # log2 GOBs: the texture is 15 blocks high

# scale of the icon over the press: in quickly, a little past its size, back
BOUNCE = [(0.0, 1.0, 0.0), (3.0, 0.8, 0.0), (9.0, 1.1, 0.0), (15.0, 1.0, 0.0)]


def pixels(alpha):
    """PIL 'L' image -> (60, 60) uint8: the drawn part, centred, its longer side SHAPE texels."""
    from PIL import Image
    im = alpha.crop(alpha.point(lambda v: 255 * (v > 16)).getbbox())
    k = SHAPE / max(im.size)
    im = im.resize([max(1, round(v * k)) for v in im.size], Image.Resampling.LANCZOS)
    out = Image.new('L', (TEXELS, TEXELS))
    out.paste(im, ((TEXELS - im.width) // 2, (TEXELS - im.height) // 2))
    return np.asarray(out)


def _icon_panes(ps):
    """Positions of the picture panes that draw from an icon texture."""
    names, m = flyt.texture_names(ps), next(p for t, p in ps if t == 'mat1')
    mats = flyt.materials(ps)
    return [i for i, (t, p) in enumerate(ps) if t == 'pic1' and
            names[unpack_from('<H', m, mats[unpack_from('<H', p, flyt.MATERIAL)[0]][1] + 44)[0]].startswith('RdtIco')]


def _clear_icon(files, name):
    """Hide the original icon and drop its press animation (the flash and the news glow stay)."""
    k, a = 'blyt/%s.bflyt' % name, 'anim/%s_Effect.bflan' % name
    ps = flyt.parts(files[k])
    for i in _icon_panes(ps):
        ps[i][1][0] &= ~1
    files[k] = flyt.rebuild(files[k], ps)
    pai, table, ents = flan.entries(files[a])
    files[a] = flan.with_entries(files[a], pai, table, [e for e in ents if flan.entry_name(e) in (FLASH, 'N_ActiveEffect')])


def set_icon(files, button, px):
    """`px` (60 x 60 uint8) as the icon of `button`."""
    name, _, texture = BUTTONS[button]
    k, a, b = 'blyt/%s.bflyt' % name, 'anim/%s_Effect.bflan' % name, 'timg/__Combined.bntx'
    ps = flyt.parts(files[k])
    names, m, mats = flyt.texture_names(ps), next(p for t, p in ps if t == 'mat1'), flyt.materials(ps)
    src = next(i for i in _icon_panes(ps) if names[unpack_from(
        '<H', m, mats[unpack_from('<H', ps[i][1], flyt.MATERIAL)[0]][1] + 44)[0]] == texture)
    base = flyt.find(ps, 'pic1', 'P_PictBase')
    p = bytearray(ps[src][1])
    flyt.set_name(p, OWN)
    p[0], p[1], p[2] = ps[base][1][0] | 1, ps[base][1][1], 255          # shown, centred like the base, opaque
    flyt.set_translate(p, 0.0, 0.0)
    pack_into('<3f', p, 48, 0.0, 0.0, 0.0)                              # rotation
    pack_into('<2f', p, flyt.SCALE, 1.0, 1.0)
    flyt.set_size(p, PANE, PANE)
    flyt.set_uvs(p, 0, 0, 1, 0, 0, 1, 1, 1)
    data = ps[src + 1][1] if ps[src + 1][0] == 'usd1' else usd.build([])
    at = base + 2 if ps[base + 1][0] == 'usd1' else base + 1
    ps[at:at] = [('pic1', p), ('usd1', bytearray(data))]                # right over the base
    flyt.group_add(ps, 'G_Effect', [OWN])
    files[k] = flyt.rebuild(files[k], ps)
    _clear_icon(files, name)
    ps = flyt.parts(files[k])
    flyt.pane(ps, OWN, ('pic1',))[0] |= 1
    files[k] = flyt.rebuild(files[k], ps)
    pai, table, ents = flan.entries(files[a])
    files[a] = flan.with_entries(files[a], pai, table, ents + [flan.flpa(OWN, [(flan.SX, BOUNCE), (flan.SY, BOUNCE)])])
    # BC4: white, the one channel as alpha
    files[b] = bntx.repack(files[b], {texture: (texcodec.bc4(px, 1 << BLOCK_HEIGHT), TEXELS, TEXELS,
                                                BLOCK_HEIGHT, 0x1d01, 0x02010101)})


def set_colour(files, button):
    """The icon and its flash in the button's own palette entry; for the Online button its round base."""
    name = BUTTONS[button][0]
    k = 'blyt/%s.bflyt' % name
    ps = flyt.parts(files[k])
    if button == 'online':
        chosen = {'P_PictBase', FLASH}
    else:
        standard, chosen = PLAN[name][1], {FLASH}
        for i, (t, p) in enumerate(ps):
            if t == 'pic1' and ps[i + 1][0] == 'usd1' and usd.get(usd.parse(bytes(ps[i + 1][1])), 'C_W', [0])[0] == standard:
                chosen.add(flyt.pane_name(p))
    for t, p in ps:
        if t == 'pic1' and flyt.pane_name(p) in chosen:
            for c in range(4):                                          # the corners keep their alpha
                p[flyt.VERTEX_COLORS + 4 * c:flyt.VERTEX_COLORS + 4 * c + 3] = b'\xff\xff\xff'
    own = [COLOUR_IDS[button]]
    bind = usd.bind(own, own)                                           # both channels: no dark fringe
    files[k] = usd.edit_layout(flyt.rebuild(files[k], ps), {n: bind for n in chosen})


def apply(files, icons):
    """The HOME archive {path: bytes} (edited in place) with a theme's {button: theme.Icon}."""
    for button, icon in icons.items():
        if icon.image:
            set_icon(files, button, pixels(icon.image))
        elif icon.set:
            set_icon(files, button, icon_sets.icon(button, TEXELS, icon.set))
        if icon.colours:
            set_colour(files, button)
