"""A theme compiled for the console: what Gen2 Installer (installer/) reads from its themes folder.

The console builds the look from its own system files, so nothing here needs a dump. This side only does
what depends on the theme alone: colours are turned into palette entries, and pictures, icons and
the cursor's rainbow into texture blocks. installer/source/core/theme.c puts them into the system files
and must give the same bytes as a build on this computer (installer/tests/theme_check.py).

    'G2TH', u16 format, u16 number of chunks, u32 length and u32 CRC-32 of all that follows
    chunks: 4 letters, u32 length, data      (little-endian; the console skips letters it does not know)

    NAME AUTH   text (UTF-8)
    JSON        the theme file, zlib; for the editor, the console ignores it
    LOOK        for the console's preview: the ten colours (light, dark), the cursor's four, the nine icon
                colours (light, dark), 3 bytes each; f64 tile corner radius
    PREV        the picture, 160 x 90 RGB, then u8 strength
    GRAD        the picture is a gradient's greys: the colour white stands for (light, dark), 3 bytes each
    GRA0        the colour black stands for, the same way; the background colour without it
    PALT        palette entries: u8 block, u8 id, r, g, b
    RADT RADD   f64 corner radius of the tiles / the dialogs
    CURS        u16 frames of a turn, u8 own colours, the eight still colours (RGBA), the rainbow texture
                (64 x 64 BC3), the FLVC block of the overlay's cursors
    COLS        side bar, before LAYO: u8 flags (1 bar on the right, 2 games are circles, 4 bar along the top, 8 along the
                bottom), u8 number of games, f64 from button to button, f64 height of the middle button (along the top or
                the bottom: the height of the bar), then f64 x, y, size of each game and of All Software
                (patches.home_columns; the places themselves, so that new styles need no newer app)
    SHOW        the HOME buttons of the standard row or of COLS, before both: the nine buttons, a u8 each: its place from the
                left or the top, 255 when it is not on HOME
    DOCK        games at the bottom, chosen buttons at the top, before LAYO: the nine buttons, a u8 each: its place from the
                left, 255 when it is not on HOME; then f64 for every name of patches.home_dock.NUMBERS
    STAG        every part at a place of its own, before LAYO: the numbers of patches.home_stage.resolve, so that new stages need no newer
                app. u8 flags (1 the games scroll, 2 title under the game, 4 no title, 8 the names in the pills stay, 16 profiles,
                32 their names), u8 number of games, of button backgrounds and of backs; f64 left and right end of the scroll window, touch
                area of a game (w, h), All Software (x, y, size), turn of the games, signal and battery (x, y), parental controls (x, y);
                the profiles: f64 scale, touch area (w, h), name (x, y), then x, y of the eight; for each of the nine buttons: u8 flags
                (1 on HOME, 2 name), eleven f64 as in `resolve`; for each game f64 x, y; for each background f64 x, y, w, h; for each back (the band,
                the panel) f64 x, y, w, h, u8 palette id, its colour (light, dark; 3 bytes each) for the preview
    FOOT        the footer of the HOME program: f64 x, y of the console picture from its standard place, u8 0 when there is no footer
    LAYO        f64 for every name of theme.LAYOUT
    GAME        the game row: f64 0, f64 size, opacity and tilt, u8 0, u8 number in theme.GAME_MOVES (the zeros: settings that are gone)
    BARS        the button bar: u8 0, u8 flags (1 background over the whole width, 2 no names), f64 thickness
    GAM2        more of it, after GAME: f64 width, f64 drop, u8 0 (was: lean)
    BARB        the bar's border: f64 px, its colour (light, dark; 3 bytes each)
    TITL        game titles: u8 number in theme.TITLE_STYLES, u8 own colour, that colour (light, dark; 3 bytes each)
    BTNS        for each of the nine buttons: u8 number in custom_icon.MOVES (255: none), f64 icon size
    PICT        u16 width, u16 height, u8 format (0 RGBA8, 1 BC1), pixels
    SPLA        a picture shown while the console starts: u8 number in splash.NAMES, zlib of its pixels (splash.pixels)
    ICON        u8 button, u8 flags (1 picture, 2 colour), 60 x 60 BC4 when it has a picture

A file with TITL or BTNS has format 2, one with GAME or BARS format 3, one with GAM2, BARB
or a movement after "bounce" format 4, one with COLS format 5, one with DOCK format 6, one with SHOW format 7,
one with STAG or FOOT format 8, so that an app that does not know them
says that it is too old.
SPLA changes no format: these pictures are only used when the person chooses them, an older app does without.
Textures are linear here (not block-linear): the console knows each texture's block height.
"""
import json
import re
import threading
import zlib
from struct import pack

import numpy as np

from . import icon_sets, splash, theme
from .formats import bntx, texcodec
from .patches import cursor, custom_icon, home_columns, home_dock, home_layout, home_stage, min_cursor
from .recipe import colours
from .recipe.common import LOCK_TEXEL

MAGIC, FORMAT, FORMAT_2, FORMAT_3, FORMAT_4, FORMAT_5, FORMAT_6, FORMAT_7, FORMAT_8 = b'G2TH', 1, 2, 3, 4, 5, 6, 7, 8
SUFFIX = '.g2t'
CONSOLE_FOLDER = 'switch/gen2/themes'      # on the SD card (THEMES_DIR in installer/source/core/library.h)
PREVIEW = (160, 90)
_lock = threading.Lock()                   # the theme in use (theme.use) is global


def _chunk(name, data):
    return name.encode() + pack('<I', len(data)) + data


def _linear(data, wb, hb, bpe, bh):
    return bntx.deswizzle(data, wb, hb, bpe, 1 << bh)


def _rgb(text):
    return bytes(int(text[i:i + 2], 16) for i in (1, 3, 5))


def _look(th):
    out = b''.join(bytes(th.shown(b, k)) for b in (0, 1) for k in theme.COLOURS)
    out += b''.join(bytes(c) for c in th.cursor_colours or [_rgb(c) for c in theme.CURSOR_COLOURS])
    for b in (0, 1):
        for k, standard in theme.ICONS.items():
            icon = th.icons.get(k)
            out += bytes(icon.colours[b]) if icon and icon.colours else _rgb(standard[b])
    return out + pack('<d', theme.NUMBERS['corners', 'tiles'][0] if th.tile_radius is None else th.tile_radius)


def _cursor():
    """Uses the current theme (theme.use)."""
    n = cursor.RAINBOW_SIZE
    still = [[round(v) for v in cursor.rainbow_at(a)] for a in cursor.CORNER_ANGLES]
    halo = [[round((v + 255) / 2) for v in cursor.rainbow_at(a)] for a in cursor.CORNER_ANGLES]
    tex = _linear(texcodec.bc3(cursor.rainbow_image(), np.zeros((n, n), np.uint8), 1), n // 4, n // 4, 16, 0)
    frames = cursor.loop_frames()
    entry = min_cursor.rainbow_entry('P', frames)           # 28 name, 4 counts, 4 offset, then the block
    return (pack('<HB', frames, theme.current().cursor_colours is not None) +
            b''.join(bytes(c + [255]) for c in still + halo) + tex + entry[36:])


def _picture(th):
    data, w, h, bh, fmt, _ = home_layout._texture(th.picture, th.picture_blur)
    bc1 = fmt >> 8 == 0x1a
    lin = _linear(data, w // 4, h // 4, 8, bh) if bc1 else _linear(data, w, h, 4, bh)
    return pack('<HHB', w, h, bc1) + lin


def _icon(number, button, icon):
    px = custom_icon.pixels(icon.image) if icon.image else (
        icon_sets.icon(button, custom_icon.TEXELS, icon.set) if icon.set else None)
    head = pack('<BB', number, (px is not None) | (icon.colours is not None) << 1)
    if px is None:
        return head
    n = custom_icon.TEXELS // 4
    return head + _linear(texcodec.bc4(px, 1), n, n, 8, 0)


def _columns(cols):
    games, launcher = home_columns.places(cols)
    sign = home_columns.bar_sign(cols)
    step, middle = home_columns.step(cols), home_columns.bar_center(cols) if sign else home_columns.middle(cols)      # along: the bar's height
    flags = (cols['side'] == 'right') | (cols['style'] == 'round') << 1 | (sign > 0) << 2 | (sign < 0) << 3
    return (pack('<BBdd', flags, len(games), step, middle) +
            b''.join(pack('<3d', *p) for p in (*games, launcher)))


def _places(own):
    return bytes(own.index(k) if k in own else 255 for k in theme.ICONS)


def _dock(dock):
    return (_places(dock['buttons']) +
            pack('<%dd' % len(home_dock.NUMBERS), *(dock[k] for k in home_dock.NUMBERS)))


def _stage(stage):
    r = home_stage.resolve(stage)
    f = r['faces'] or {'k': 1.0, 'touch': (0.0, 0.0), 'name': None, 'at': [(0.0, 0.0)] * 8}
    flags = (r['scroll'] | (r['title'] == 'below') << 1 | (r['title'] is None) << 2 | r['held'] << 3 | (r['faces'] is not None) << 4 |
             (f['name'] is not None) << 5)
    out = pack('<4B', flags, len(r['games']), len(r['plates']), len(r['backs']))
    out += pack('<12d', *r.get('window', (0.0, 0.0)), *(r['touch'] or (0.0, 0.0)), *r.get('launcher', (0.0, 0.0, 0.0)), r['turn'], *r['hud'], *r['lock'])
    out += pack('<21d', f['k'], *f['touch'], *(f['name'] or (0.0, 0.0)), *(v for p in f['at'] for v in p))
    for k in theme.ICONS:
        b = r['buttons'].get(k)
        out += pack('<B11d', b is not None and 1 | (b[9] is not None) << 1, *(v or 0.0 for v in b or (0.0,) * 11))
    out += b''.join(pack('<2d', *p) for p in r['games']) + b''.join(pack('<4d', *p) for p in r['plates'])
    colour = {home_stage.BAND_ID: stage['band'], home_stage.PANEL_ID: stage['panel']}
    return out + b''.join(pack('<4dB', *b) + bytes(c for m in colour[b[4]] for c in m) for b in r['backs'])


def _button(button, icon):
    move = icon and icon.press or custom_icon.PRESS[button]
    return pack('<Bd', 255 if move == custom_icon.STILL else list(custom_icon.MOVES).index(move), icon and icon.size or custom_icon.PANE)


def compile_theme(data):
    """The bytes of a .g2t file for the theme object `data` (a theme file's JSON). Raises theme.ThemeError."""
    th = theme.Theme(data)
    with _lock:
        return _compile(th, data)


def _compile(th, data):
    before = theme.current()
    theme.use(th)
    try:
        chunks = [_chunk('NAME', th.name.strip().encode()[:120].decode(errors='ignore').encode()),
                  _chunk('AUTH', data.get('author', '').strip().encode()[:120].decode(errors='ignore').encode()),
                  _chunk('JSON', zlib.compress(json.dumps(data, ensure_ascii=False, sort_keys=True).encode(), 9)),
                  _chunk('LOOK', _look(th))]
        palette = colours.theme_colours(LOCK_TEXEL / 255)
        if palette:
            chunks.append(_chunk('PALT', b''.join(bytes([b, i, *rgb]) for (b, i), rgb in sorted(palette.items()))))
        for name, r in (('RADT', th.tile_radius), ('RADD', th.dialog_radius)):
            if r is not None:
                chunks.append(_chunk(name, pack('<d', r)))
        if th.cursor_colours or th.turn_frames:
            chunks.append(_chunk('CURS', _cursor()))
        plain = len(chunks)
        if th.title_style or th.title_colours:
            own = th.title_colours or ((0, 0, 0),) * 2
            chunks.append(_chunk('TITL', bytes([theme.TITLE_STYLES.index(th.title_style or theme.TITLE_STYLES[0]), bool(th.title_colours),
                                                *own[0], *own[1]])))
        if any(i.press or i.size for i in th.icons.values()):
            chunks.append(_chunk('BTNS', b''.join(_button(k, th.icons.get(k)) for k in theme.ICONS)))
        version = FORMAT if len(chunks) == plain else FORMAT_2
        if th.games:
            chunks.append(_chunk('GAME', pack('<4dBB', 0, *(th.games[k] for k in ('size', 'opacity', 'tilt')), 0,
                                              theme.GAME_MOVES.index(th.games['move']))))
            if th.games['width'] != 100 or th.games['drop']:
                chunks.append(_chunk('GAM2', pack('<2dB', th.games['width'], th.games['drop'], 0)))
                version = FORMAT_4
            if theme.GAME_MOVES.index(th.games['move']) > theme.GAME_MOVES.index('bounce'):
                version = FORMAT_4
        if th.bar:
            chunks.append(_chunk('BARS', pack('<BBd', 0, (th.bar['back'] == 'screen') | (not th.bar['names']) << 1,
                                              th.bar['thickness'])))
            if th.bar['border']:
                chunks.append(_chunk('BARB', pack('<d', th.bar['border']) + b''.join(bytes(c) for c in th.bar['border_colours'])))
                version = FORMAT_4
        if th.games or th.bar:
            version = max(version, FORMAT_3)
        if th.buttons and not th.dock and not th.stage:
            chunks.append(_chunk('SHOW', _places(th.buttons)))
        if th.columns:
            chunks.append(_chunk('COLS', _columns(th.columns)))
            version = FORMAT_5
        if th.dock:
            chunks.append(_chunk('DOCK', _dock(th.dock)))
            version = FORMAT_6
        elif th.stage:
            chunks.append(_chunk('STAG', _stage(th.stage)))
            version = FORMAT_8
        elif th.buttons:
            version = FORMAT_7
        if th.footer:
            chunks.append(_chunk('FOOT', pack('<2dB', *th.footer['icon'], th.footer['shown'])))
            version = FORMAT_8
        if th.layout:
            chunks.append(_chunk('LAYO', pack('<%dd' % len(theme.LAYOUT), *(th.layout[k] for k in theme.LAYOUT))))
        if th.picture:
            small = home_layout.picture_pixels(th.picture, th.picture_blur)[..., :3]
            chunks += [_chunk('PREV', small.tobytes() + bytes([round(th.picture_strength)])), _chunk('PICT', _picture(th))]
        if th.gradient_colours:
            chunks.append(_chunk('GRAD', b''.join(bytes(c) for c in th.gradient_colours)))
            if th.gradient_from != (th.shown(0, 'background'), th.shown(1, 'background')):
                chunks.append(_chunk('GRA0', b''.join(bytes(c) for c in th.gradient_from)))
        chunks += [_chunk('ICON', _icon(n, k, th.icons[k])) for n, k in enumerate(theme.ICONS) if k in th.icons]
        for n, k in enumerate(splash.NAMES):
            if k in th.splash:
                chunks.append(_chunk('SPLA', bytes([n]) + zlib.compress(splash.pixels(th.splash[k], k), 9)))
    finally:
        theme.use(before)
    body = b''.join(chunks)
    return MAGIC + pack('<HHII', version, len(chunks), len(body), zlib.crc32(body)) + body


def file_name(name, taken=()):
    """A name for the theme's file on the SD card: plain letters, not one of `taken`."""
    stem = re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')[:40] or 'theme'
    n, out = 1, stem
    while out + SUFFIX in taken:
        n += 1
        out = '%s-%d' % (stem, n)
    return out + SUFFIX


def compile_all(themes, say=lambda name: None):
    """{file name: bytes} for several theme objects; two with the same name get different file names."""
    out = {}
    for data in themes:
        name = theme.Theme(data).name.strip()
        say(name or 'Untitled')
        out[file_name(name, out)] = compile_theme(data)
    return out
