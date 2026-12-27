"""HOME arrangement and background picture of a custom theme (nothing here runs without one).

Works on the finished Gen2 UI HOME layouts. Every position is the standard one plus the theme's change:

- game row: RdtBtnIconGame's N_Root is scaled (no animation drives its scale), the touch area
  follows, and RdtBase's slots move to the new pitch. The first slot keeps its left edge on the
  scroll window's, as in the stock layout, and the order of the slots never changes.
- title: RdtBalloon hangs from its bottom edge, so a larger font grows upwards, off the tile.
- button bar: N_System holds the buttons and the pill, so it moves as one.
- free placement (layout.free, experimental): also moves the game row, the titles, the profiles and the clock both ways
  and every button on its own, and does not hold the bar on the screen.
- title style: RdtBalloon draws the text as a mask (it writes only the alpha, which P_Color then fills with the
  accent), so the styles are text settings, and an own colour is another palette entry on P_Color.
- picture: in White1x1A128^s, a texture no HOME layout uses. Blurred it is 160 x 90 px: the small size
  does not show, and it takes 60 KB of the HOME program's tight memory. Not blurred (blur 0) it is
  960 x 540 px in BC1, 270 KB. Its colours are mixed
  with the background through two free palette entries (black channel, white channel), so one
  picture suits both the light and the dark theme. A gradient (gen2ui.gradient) is such a small picture in greys,
  and the two entries are its two colours.
"""
from struct import pack_into, unpack_from

import numpy as np

from ..formats import bntx, flan, flyt, texcodec, usd

TILE, GAP = 256.0, 14.0                    # stock: slots 270 apart
SLOTS = 12                                 # games; slot 12 holds All Software
LAUNCHER_W = 214.0
WINDOW_LEFT = -540.0                       # N_ScrollWindow: 1080 wide, centred
TITLE_BOX = 42.0
BAR_STEP, BAR_W = 92.5, 844.0
BAR_ROOM = 620.0                           # the bar stays this far from the screen centre, at most


def bar_width(spacing):
    return BAR_W + 8 * (spacing - BAR_STEP)


def bar_x(x, spacing):
    """The bar's x, held on the screen."""
    room = max(0.0, BAR_ROOM - bar_width(spacing) / 2)
    return max(-room, min(room, x))


def _move(p, dx=0.0, dy=0.0):
    x, y, z = flyt.translate(p)
    flyt.set_translate(p, x + dx, y + dy, z)


def base(lyt, v):
    """RdtBase with the theme's layout values `v` (theme.Theme.layout)."""
    more = v.get                                            # free placement only: not in every theme
    ps = flyt.parts(lyt)
    panes = {flyt.pane_name(p): p for t, p in ps if t in flyt.PANE_TAGS}
    pitch, first = v['tile_size'] + v['tile_gap'], WINDOW_LEFT + (v['tile_size'] + v['tile_gap']) / 2
    for i in range(SLOTS):
        p = panes['N_Icon_%02d' % i]
        _, y, z = flyt.translate(p)
        flyt.set_translate(p, first + i * pitch, y, z)
        flyt.set_size(p, pitch, flyt.size(p)[1])
    p = panes['N_Icon_%02d' % SLOTS]
    _, y, z = flyt.translate(p)
    flyt.set_translate(p, first + (SLOTS - 0.5) * pitch + LAUNCHER_W / 2, y, z)
    _move(panes['L_BtnChangeUser'], dy=-(v['tile_size'] - TILE) / 2)        # the line under a tile
    for name in ('N_ScrollArea', 'N_ScrollWindow', 'T_Blank', 'N_GameRoot'):
        _move(panes[name], more('row_x', 0), v['row_y'])

    _move(panes['N_System'], v['bar_x'] if more('free') else bar_x(v['bar_x'], v['bar_spacing']), v['bar_y'])
    from .custom_icon import BUTTONS
    from .home_nav import ROW
    buttons = {BUTTONS[b][1]: xy for b, xy in more('buttons', {}).items()}
    for name, (slot, _) in ROW.items():
        _, y, z = flyt.translate(panes[name])
        dx, dy = buttons.get(name, (0, 0))
        flyt.set_translate(panes[name], slot * v['bar_spacing'] + dx, y + dy, z)
    pill = panes['P_NavPill']
    flyt.set_size(pill, bar_width(v['bar_spacing']), flyt.size(pill)[1])
    pill[2] = round(255 * v['bar_opacity'] / 100)

    for name in ('N_MyPage', 'L_ChildLock'):
        _move(panes[name], v['top_inset'] + more('faces_x', 0), v['top_y'] + more('faces_y', 0))
    _move(panes['L_Hud'], -v['top_inset'] + more('hud_x', 0), v['top_y'] + more('hud_y', 0))
    return flyt.rebuild(lyt, ps)


def map_keys(anim, pane, target, fn):
    """Every key value of one FLPA curve of `pane` through fn (slopes are left alone: used for
    moves and for stepped curves, whose slopes are 0)."""
    d, found = bytearray(anim), 0
    pai, table, ents = flan.entries(anim)
    offs = unpack_from('<%dI' % len(ents), anim, pai + table)
    for at, e in zip(offs, ents):
        if flan.entry_name(e) != pane or e[29] != 0:
            continue
        for o in unpack_from('<%dI' % e[28], e, 32):
            if e[o:o + 4] != b'FLPA':
                continue
            for c in unpack_from('<%dI' % e[o + 4], e, o + 8):
                _, tg, typ, nk = unpack_from('<BBHH', e, o + c)
                if tg != target:
                    continue
                assert typ == 2, (pane, typ)
                for k in range(nk):
                    q = pai + at + o + c + 12 + 12 * k + 4
                    pack_into('<f', d, q, fn(unpack_from('<f', d, q)[0]))
                    found += 1
    assert found, pane
    return bytes(d)


def tile(lyt, size, title_y, title_x=0.0):
    """RdtBtnIconGame: the tile with everything on it at `size` px, the title above its new edge."""
    ps, k = flyt.parts(lyt), size / TILE
    pack_into('<2f', flyt.pane(ps, 'N_Root', ('pan1',)), flyt.SCALE, k, k)
    hit = flyt.pane(ps, 'B_Hit', ('bnd1',))
    flyt.set_size(hit, *(x * k for x in flyt.size(hit)))
    _move(flyt.pane(ps, 'N_Tip', ('pan1',)), title_x, (size - TILE) / 2 + title_y)
    return flyt.rebuild(lyt, ps)


def title(lyt, font):
    """RdtBalloon: the game title at `font` px (line height 1.5 x), its box grown to fit."""
    ps, h = flyt.parts(lyt), max(TITLE_BOX, font * 1.5)
    for name in ('T_Main', 'T_Sub'):
        pack_into('<2f', flyt.pane(ps, name, ('txt1',)), 104, font, font * 1.5)
    if h != TITLE_BOX:
        for name in ('N_Size', 'N_Scissor', 'N_Offset', 'P_Reset', 'N_Scroll', 'T_Main', 'T_Sub', 'P_Color'):
            p = flyt.pane(ps, name)
            assert flyt.size(p)[1] == TITLE_BOX, name
            flyt.set_size(p, flyt.size(p)[0], h)
        fade = flyt.pane(ps, 'W_Fade', ('wnd1',))          # 1 px high, stretched to the box
        pack_into('<f', fade, flyt.SCALE + 4, h)
    return flyt.rebuild(lyt, ps)


def arrange(files, v):
    """The HOME archive {path: bytes} (edited in place) with the theme's layout values."""
    from .nav_mask import NAV
    k = 'blyt/RdtBase.bflyt'
    files[k] = base(files[k], v)
    pitch = (v['tile_size'] + v['tile_gap']) / (TILE + GAP)
    if pitch != 1:                                          # the line under the game it belongs to
        k = 'anim/RdtBase_BtnChangeUserPos.bflan'
        files[k] = map_keys(files[k], 'N_BtnChangeUser', flan.TX, lambda x: x * pitch)
    inset = v['top_inset'] + v.get('faces_x', 0)
    if inset:
        k = 'anim/RdtBase_MyPage.bflan'
        files[k] = map_keys(files[k], 'L_ChildLock', flan.TX, lambda x: x + inset)
    k = 'blyt/RdtBtnIconGame.bflyt'
    files[k] = tile(files[k], v['tile_size'], v['title_y'], v.get('title_x', 0.0))
    k = 'blyt/RdtBalloon.bflyt'
    files[k] = title(files[k], v['title_size'])
    if v['bar_opacity'] < 100:                              # this ring only suits a solid bar behind it
        for name in NAV:
            k = 'blyt/%s.bflyt' % name
            ps = flyt.parts(files[k])
            flyt.pane(ps, 'P_NavMask', ('pic1',))[0] &= ~1
            files[k] = flyt.rebuild(files[k], ps)


# ---- style of the game titles --------------------------------------------------------------------

TITLE_ID = 15                               # palette entry of an own title colour; no layout uses it
WIDE, NARROW, SPACE = 1.2, 0.82, 0.12       # of the letters' width
BOLD, TILT = 1 / 24, 0.2                    # of the letters' width; of their height


def title_look(files, style, coloured):
    """The HOME archive (edited in place) with the game titles in a style of theme.TITLE_STYLES and, if `coloured`,
    in palette entry TITLE_ID. Runs after `arrange`: it works on the size set there."""
    k = 'blyt/RdtBtnIconGame.bflyt'
    if style == 'hidden':
        ps = flyt.parts(files[k])
        flyt.pane(ps, 'N_Tip', ('pan1',))[0] &= ~1
        files[k] = flyt.rebuild(files[k], ps)
    k = 'blyt/RdtBalloon.bflyt'
    ps = flyt.parts(files[k])
    mat, at = next(p for t, p in ps if t == 'mat1'), dict(flyt.materials(ps))
    for name in ('T_Main', 'T_Sub'):
        p = flyt.pane(ps, name, ('txt1',))
        w = unpack_from('<f', p, 104)[0]
        if style in ('wide', 'narrow'):
            pack_into('<f', p, 104, w * (WIDE if style == 'wide' else NARROW))
        elif style == 'spaced':
            pack_into('<f', p, 112, w * SPACE)
        elif style == 'slanted':
            pack_into('<f', p, 88, TILT)
        elif style == 'bold':                               # its shadow, in the same white, a little to the right
            pack_into('<H', p, 86, unpack_from('<H', p, 86)[0] | 1)
            pack_into('<4f', p, 124, w * BOLD, 0.0, 1.0, 1.0)
            p[140:148] = b'\xff' * 8
        if style in ('bold', 'slanted'):                    # letters overlap now: add up in the mask, do not replace
            assert mat[at[name] + 48:at[name] + 52] == b'\x01\x01\x00\x00', name
            mat[at[name] + 50] = 1
    files[k] = flyt.rebuild(files[k], ps)
    if coloured:
        files[k] = usd.edit_layout(files[k], {'P_Color': usd.bind([TITLE_ID])})


# ---- background picture ------------------------------------------------------------------------

PICTURE_TEX = 'White1x1A128^s'
PICTURE_W, PICTURE_H = 160, 90
SHARP_W, SHARP_H = 960, 540
# Palette entries no layout of the finished build uses (stock layouts use 66, the build moves those to another).
BLACK_ID, WHITE_ID = 66, 68


def picture_pixels(image, blur):
    """PIL image -> (90, 160, 4) uint8: cropped to 16:9, blurred by `blur` px of the 1280 px screen
    (None: a gradient, already of this size)."""
    from PIL import Image, ImageFilter, ImageOps
    if blur is None:
        assert image.size == (PICTURE_W, PICTURE_H)
        return np.asarray(image.convert('RGBA'))
    im = ImageOps.fit(image.convert('RGB'), (PICTURE_W, PICTURE_H), Image.Resampling.LANCZOS)
    im = im.filter(ImageFilter.GaussianBlur(blur * PICTURE_W / 1280))
    return np.dstack([np.asarray(im), np.full((PICTURE_H, PICTURE_W), 255, np.uint8)])


def sharp_pixels(image):
    """PIL image -> (540, 960, 3) uint8: cropped to 16:9, not blurred."""
    from PIL import Image, ImageOps
    return np.array(ImageOps.fit(image.convert('RGB'), (SHARP_W, SHARP_H), Image.Resampling.LANCZOS))


def _texture(image, blur):
    """The picture for bntx.repack: (data, width, height, block height, format, channels)."""
    if blur == 0:
        return texcodec.bc1_picture(sharp_pixels(image), 1 << 1), SHARP_W, SHARP_H, 1, 0x1a01, 0x05040302
    data = bntx.swizzle(picture_pixels(image, blur).tobytes(), PICTURE_W, PICTURE_H, 4, 1 << 2)
    return data, PICTURE_W, PICTURE_H, 2, 0x0b01, 0x05040302


def mix(background, strength):
    """(colour of a black, colour of a white picture pixel) at `strength` % over the background."""
    s = strength / 100
    dark = [c * (1 - s) for c in background]
    return tuple(round(c) for c in dark), tuple(round(c + 255 * s) for c in dark)


def picture(files, image, blur):
    """The HOME archive (edited in place) with the picture or gradient drawn over the plain background."""
    for k, v in files.items():
        assert not k.startswith('blyt/') or PICTURE_TEX.encode() + b'\0' not in v, k
    t = 'timg/__Combined.bntx'
    b = bntx.repack(files[t], {PICTURE_TEX: _texture(image, blur)})
    files[t] = bntx.set_header(b, PICTURE_TEX, flags=0x01, access=0x20)

    # the material is the nav pill's plain one: one texture, linear, clamped at the edges
    base_ps = flyt.parts(files['blyt/RdtBase.bflyt'])
    pill = flyt.pane(base_ps, 'P_NavPill', ('pic1',))
    e = flyt.material_entry(base_ps, unpack_from('<H', pill, flyt.MATERIAL)[0])
    e[:28] = b'P_ThemePicture'.ljust(28, b'\0')
    k = 'blyt/BgNml.bflyt'
    ps = flyt.parts(files[k])
    pack_into('<H', e, 44, flyt.add_texture(ps, PICTURE_TEX))
    mi = flyt.add_material(ps, e)
    i = flyt.find(ps, 'pic1', 'P_Bg_00')
    p = bytearray(ps[i][1])
    flyt.set_name(p, 'P_ThemePicture')
    pack_into('<HH', p, flyt.MATERIAL, mi, 1)
    flyt.set_uvs(p, 0, 0, 1, 0, 0, 1, 1, 1)
    j = i + 2 if ps[i + 1][0] == 'usd1' else i + 1
    ps[j:j] = [('pic1', p), ('usd1', bytearray(usd.build(usd.bind([WHITE_ID], [BLACK_ID])([]))))]
    files[k] = flyt.rebuild(files[k], ps)
