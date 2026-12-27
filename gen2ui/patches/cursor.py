"""The system cursor (Cursor3) in the successor's style, made straight from the stock layout.

P_Main is the ring, P_Grow the outer glow. The ring is drawn in a four-corner gradient through
its vertex colours (palette binding off, border colour and its palette select 0; material black
= transparent white so the inside stays clear, white = white); the glow is hidden and the ring
has no drop shadow. Variants: corner radius (HOME-family screens 20, programs 14), the HOME
ring 4.5 px instead of 5, and the controller applet without its black-channel binding.
"""
from .. import theme
from ..formats import flyt, usd

GRADIENT = bytes([14, 129, 255, 255, 165, 145, 255, 255, 225, 255, 255, 255, 255, 190, 225, 255])  # TL TR BL BR
RADIUS_HOME, RADIUS_APPS = 20.0, 14.0
BORDER_HOME = 4.5


def cursor3(stock, radius=RADIUS_APPS, border=None, unbind_black=False):
    ps = flyt.parts(stock)
    for t, p in ps:
        if t == 'pic1' and flyt.pane_name(p) in ('P_Main', 'P_Grow'):
            p[flyt.VERTEX_COLORS:flyt.VERTEX_COLORS + 16] = GRADIENT
            if flyt.pane_name(p) == 'P_Grow':
                p[0] &= ~1                                   # no glow
    mat = next(q for t, q in ps if t == 'mat1')
    for nm, off in flyt.materials(ps):
        if nm in ('P_Main', 'P_Grow'):
            mat[off + 36:off + 40] = b'\xff\xff\xff\x00'
            mat[off + 40:off + 44] = b'\xff\xff\xff\xff'
    out = flyt.rebuild(stock, ps)

    def ring(main):
        def fn(e):
            e = usd.setkey(e, 'S_BorderColorSelect0', usd.INT, [0])
            e = usd.setkey(e, 'S_RoundRadius', usd.FLOAT, [radius])
            e = usd.setkey(e, 'C_W', usd.INT, [0, 0, 0, 0])
            e = usd.setkey(e, 'S_BorderColor0', usd.FLOAT, [0.0, 0.0, 0.0, 0.0])
            if unbind_black:
                e = usd.setkey(e, 'C_B', usd.INT, [0, 0, 0, 0])
            if border is not None:
                e = usd.setkey(e, 'S_BorderSize', usd.FLOAT, [border])
            if main and usd.get(e, 'S_DropShadowVolume') is not None:
                e = usd.setkey(e, 'S_DropShadowVolume', usd.FLOAT, [0.0])
            return e
        return fn
    return usd.edit_layout(out, {'P_Main': ring(True), 'P_Grow': ring(False)})


# which variant each program's layout archive gets
HOME_FAMILY = ('0100000000001000/romfs/lyt/Entrance.szs', '0100000000001000/romfs/lyt/Flaunch.szs',
               '0100000000001000/romfs/lyt/Notification.szs',
               '0100000000001000/romfs/lyt/ResidentMenu.szs')
# (v254: common.szs left the HOME family: its lists and sheets, e.g. the language selector, take the
# programs' radius like the Wi-Fi list instead of HOME's rounder one)
HOME = '0100000000001000/romfs/lyt/ResidentMenu.szs'
CONTROLLER = ('0100000000001003/romfs/lyt/Controller.szs', '0100000000001003/romfs/lyt/common.szs')


TILE_GAP = 8.0                     # HOME's ring radius = its game tiles' (home_nav.TILE_RADIUS) + 8


def for_archive(rel, stock):
    tiles = theme.current().tile_radius
    if rel == HOME and tiles is not None:                    # round buttons set their own focus radius
        return cursor3(stock, tiles + TILE_GAP, BORDER_HOME)
    if rel in HOME_FAMILY:
        return cursor3(stock, RADIUS_HOME, BORDER_HOME if rel == HOME else None)
    return cursor3(stock, RADIUS_APPS, unbind_black=rel in CONTROLLER)


# ---- the successor's rotating rainbow ------------------------------------------------------------
# Measured from successor screenshots (docs/NS2-LAYOUT.md "The cursor rainbow, measured"): a
# conic gradient whose angle is taken in the square-normalised rect, turning once per 400 frames
# (the successor's ActiveLoop). NS1's cursor already draws P_Main from a texture whose UVs turn
# (Cursor3_Wait), so the texture becomes that conic gradient and the turn is set to one per 400
# frames: the material maps the texture's colour straight through (black 0 / white 1). The
# texture's alpha is the fill's and stays 0 (v217 had an opaque texture: the inside filled).
# Anchor colours, 90 degrees apart, clockwise (0 deg = +x, y down). The order and angles come from
# the screenshot fit; the colours are Ultrahand's Switch 2 cursor anchors (s2_highlight_color_*,
# github.com/ppkantorski/libultrahand, tuned against a successor recording), which read more
# saturated than the fit (JPEG and the ring's anti-aliased edge paled the measured blue). Ultrahand
# pulses cyan and pink between a bright and a deep value; a turning texture cannot, so they take
# the midpoint.
ANCHORS = [  # (angle, sRGB)
    (0, (0xCC, 0xF7, 0xFF)),       # cyan: EEFFFF / AAEEFF
    (90, (0x88, 0x77, 0xFF)),      # periwinkle
    (180, (0xFF, 0xCC, 0xCC)),     # pink: FFDDDD / FFBBBB
    (270, (0x00, 0x66, 0xFF)),     # electric blue
]


def _table(stops):
    """Four colours 90 degrees apart -> one every 10 degrees, linear between them."""
    return [tuple(round(stops[i][c] + (stops[(i + 1) % 4][c] - stops[i][c]) * (k % 9) / 9) for c in range(3))
            for k in range(36) for i in [k // 9]]


RAINBOW = _table([rgb for _, rgb in ANCHORS])
RAINBOW_TEX, RAINBOW_SIZE = 'CursorEff_08^w', 64
LOOP_FRAMES = 400                  # one turn, as the successor's ActiveLoop
TEX_SCALE = 0.7071                 # rotated UVs stay inside the texture (the gradient only depends on the angle)
WHITE4 = b'\xff' * 16


def rainbow_table():
    """The 36 ring colours of this build: RAINBOW, or the theme's."""
    stops = theme.current().cursor_colours
    return _table(stops) if stops else RAINBOW


def loop_frames():
    return theme.current().turn_frames or LOOP_FRAMES


def rainbow_at(deg):
    """Ring colour [r, g, b] (floats) at an angle."""
    tab = rainbow_table()
    a = (deg % 360) / 10
    i = int(a) % 36
    f = a - int(a)
    c0, c1 = tab[i], tab[(i + 1) % 36]
    return [c0[k] + (c1[k] - c0[k]) * f for k in range(3)]


def rainbow_image(n=RAINBOW_SIZE):
    import numpy as np
    yy, xx = np.mgrid[0:n, 0:n]
    a = (np.degrees(np.arctan2(yy + .5 - n / 2, xx + .5 - n / 2)) % 360) / 10
    tab = rainbow_table()
    tab = np.array(tab + tab[:1], float)
    i = np.floor(a).astype(int)
    f = (a - i)[..., None]
    return (tab[i] * (1 - f) + tab[i + 1] * f + .5).astype(np.uint8)


def rainbow_texture(b):
    """__Combined.bntx with the cursor texture replaced by the conic rainbow (BC3). The colour
    tints the ring (the border is drawn by the shape parameters); the alpha stays 0 like the stock
    texture's, since it is the cursor's fill and the inside must stay clear."""
    import numpy as np
    from ..formats import bntx, texcodec
    t = bntx.texture(b, RAINBOW_TEX)
    bh = t['layout'] & 7
    clear = np.zeros((RAINBOW_SIZE, RAINBOW_SIZE), np.uint8)
    return bntx.repack(b, {RAINBOW_TEX: (texcodec.bc3(rainbow_image(), clear, 1 << bh), RAINBOW_SIZE, RAINBOW_SIZE, bh,
                                         0x1c01, 0x05040302)})


def rainbow_layout(lyt):
    """Cursor3 (already made by cursor3): P_Main white vertices, material passes the texture
    colour through (black 0 / white 1, palette bindings off), texture scaled into its inscribed
    circle."""
    from struct import pack_into
    ps = flyt.parts(lyt)
    flyt.pane(ps, 'P_Main', ('pic1',))[flyt.VERTEX_COLORS:flyt.VERTEX_COLORS + 16] = WHITE4
    mat = next(q for t, q in ps if t == 'mat1')
    off = dict(flyt.materials(ps))['P_Main']
    mat[off + 36:off + 40] = bytes(4)
    mat[off + 40:off + 44] = b'\xff' * 4
    pack_into('<2f', mat, off + 60, TEX_SCALE, TEX_SCALE)
    # the black channel was bound to palette 37 (C_B), which replaced the material black and
    # washed the rainbow out (v218 / v219 looked pale): unbound, the texture colour passes through
    return usd.edit_layout(flyt.rebuild(lyt, ps), {'P_Main': lambda e: usd.setkey(e, 'C_B', usd.INT, [0, 0, 0, 0])})


def rainbow_wait(anim):
    """Cursor3_Wait: the texture turns once per LOOP_FRAMES (stock: twice per 720), same sense."""
    from ..formats import flan
    frames = loop_frames()
    slope = -360.0 / frames
    anim = flan.set_curve(anim, 'P_Main', b'FLTS', 2, [(0.0, -90.0, slope), (float(frames), -90.0 - 360.0, slope)])
    return flan.set_frame_count(anim, frames)


# ---- theme: the still gradients ------------------------------------------------------------------
# Panes that never turn (halo behind HOME's round buttons, the controller applet's find button, Mii
# Maker's cursor) carry the gradient as vertex colours, in the corner order TL TR BL BR.
CORNER_ANGLES = (225, 315, 135, 45)


def theme_gradient(lyt):
    """The standard gradient's and halo's corner colours -> the theme's. Pictures with fewer than two
    of them are left alone (one could be a coincidence)."""
    from .ring_glow import HALO_COLORS
    if not theme.current().cursor_colours:
        return lyt
    swap = {}
    for i, angle in enumerate(CORNER_ANGLES):
        c = rainbow_at(angle)
        swap[GRADIENT[4 * i:4 * i + 4]] = bytes([round(v) for v in c] + [255])
        swap[HALO_COLORS[4 * i:4 * i + 4]] = bytes([round((v + 255) / 2) for v in c] + [255])
    ps = flyt.parts(lyt)
    hit = False
    for t, p in ps:
        if t != 'pic1':
            continue
        at = [flyt.VERTEX_COLORS + 4 * k for k in range(4)]
        old = [bytes(p[o:o + 4]) for o in at]
        if sum(c in swap for c in old) >= 2:
            for o, c in zip(at, old):
                p[o:o + 4] = swap.get(c, c)
            hit = True
    return flyt.rebuild(lyt, ps) if hit else lyt
