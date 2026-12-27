"""Custom themes: a small JSON file that changes the Gen2 UI look at build time.

    {"format": 1, "name": "My theme", "author": "",
     "light": {"background": "#ebebeb", ...}, "dark": {"accent": "#20ccff", ...},
     "cursor": {"colors": ["#ccf7ff", "#8877ff", "#ffcccc", "#0066ff"], "turn_frames": 400},
     "corners": {"tiles": 12, "dialog": 10.7},
     "layout": {"tile_size": 280, "title_size": 30, "bar_y": 10, ...},
     "picture": {"image": "data:image/jpeg;base64,...", "blur": 30, "strength": 60},
     (or "gradient": {"type": "straight", "angle": 160, "light": "#b4d2f0", "dark": "#25507d"},)
     "icon_set": "rounded", "digits": "rounded",
     "icons": {"shop": {"image": "data:image/png;base64,...", "color": {"light": "#c05000", "dark": "#ff8800"}}}}

Every value is optional; what a theme leaves out (or sets to the default) keeps the standard look,
and a build without a theme gives the same bytes as before themes existed. A theme holds settings
and, if the person chose them, their own small pictures; never console files, so it can be shared.

icon_set (a name from gen2ui.icon_sets.NAMES, such as "rounded" or "modern") and digits ("rounded") take our own
drawings for the HOME buttons and for the clock and battery digits; "standard" keeps the ones of the build. An own icon goes before the set.

Two settings of older versions, a moving background ("motion") and hidden buttons (an icon's "hidden"), are
gone: a theme file that still has them opens, and they do nothing.

A picture's blur of 0 shows it sharp; the other values start at 12.

A gradient (gen2ui.gradient) goes from the background colour to its own colour, set for the light and dark console
theme. HOME's background is one colour, a gradient or a picture: a theme cannot have both of the last two.

An icon's image is a PNG or WebP with a transparent background; only its shape counts
(patches.custom_icon). In a theme file read with `load` it can also be a file name, relative to the theme file.
Its color is set for the light and dark console theme separately; one colour alone ("color": "#ff8800") stands for both.

The steps ask `current()` for values while they run; `build.build` sets it.
"""
import base64
import io
import json
import os
import re
from typing import NamedTuple

from . import gradient, icon_sets, rounded

FORMAT = 1
MODES = ('light', 'dark')                  # index = palette block (patches.palette LIGHT, DARK)

# the colours as they show on screen, light / dark (the numbers behind them: recipe.colours)
COLOURS = {
    'background': ('#ebebeb', '#1c1c1c'),
    'plate': ('#f4f4f4', '#2e2e2e'),       # HOME navigation bar and panels
    'dialog': ('#efefef', '#2e2e2e'),
    'card': ('#fefefe', '#444444'),
    'select': ('#f8f8f8', '#3c3c3c'),      # focused rows and dialog buttons
    'text': ('#101010', '#e0e0e0'),
    'subtext': ('#6a6a70', '#b0b0b0'),
    'accent': ('#0266d8', '#20ccff'),
    'line': ('#a2a2a2', '#6c6c6c'),
    'online': ('#20b000', '#18c840'),
}
CURSOR_COLOURS = ('#ccf7ff', '#8877ff', '#ffcccc', '#0066ff')      # right, bottom, left, top
TURN_FRAMES = 400
GRADIENT_COLOURS = ('#b4d2f0', '#25507d')  # light / dark
NUMBERS = {                                # (section, key): (default, lowest, highest)
    ('cursor', 'turn_frames'): (TURN_FRAMES, 60, 3600),
    ('corners', 'tiles'): (12.0, 0.0, 40.0),
    ('corners', 'dialog'): (16.0 / 1.5, 0.0, 28.0),
    # HOME, in px of a 1280 x 720 screen, y up (patches.home_layout)
    ('layout', 'tile_size'): (256.0, 200.0, 280.0),
    ('layout', 'tile_gap'): (14.0, 8.0, 60.0),
    ('layout', 'row_y'): (0.0, -20.0, 30.0),
    ('layout', 'title_size'): (24.0, 18.0, 36.0),
    ('layout', 'title_y'): (0.0, 0.0, 40.0),
    ('layout', 'bar_x'): (0.0, -200.0, 200.0),
    ('layout', 'bar_y'): (0.0, -20.0, 60.0),
    ('layout', 'bar_spacing'): (92.5, 90.0, 130.0),
    ('layout', 'bar_opacity'): (100.0, 0.0, 100.0),
    ('layout', 'top_y'): (0.0, -20.0, 20.0),
    ('layout', 'top_inset'): (0.0, -30.0, 30.0),
    ('gradient', 'angle'): (160.0, 0.0, 360.0),
    ('picture', 'blur'): (30.0, 12.0, 80.0),
    ('picture', 'strength'): (60.0, 10.0, 100.0),
}
LAYOUT = tuple(k for s, k in NUMBERS if s == 'layout')
MAX_PICTURE = 500_000                      # characters of the picture's data URL
_PICTURE = re.compile(r'data:image/(?:jpeg|png|webp);base64,([A-Za-z0-9+/]+={0,2})\Z')
# the HOME buttons, left to right, and their standard icon colours on screen, light / dark
ICONS = {
    'online': ('#e60012', '#e60012'),      # its round base
    'news': ('#44b830', '#29ac38'),
    'shop': ('#e64434', '#e64434'),
    'album': ('#2b85d9', '#4e85f9'),
    'share': ('#08b3bf', '#20aeb1'),
    'controllers': ('#7d7d83', '#b2b2bb'),
    'cards': ('#7d7d83', '#b2b2bb'),
    'settings': ('#7d7d83', '#b2b2bb'),
    'power': ('#7d7d83', '#b2b2bb'),
}
ICON_SETS = ('standard', *icon_sets.NAMES)
DIGIT_SETS = ('standard', 'rounded')
MAX_ICON = 200_000                         # characters of an icon's data URL
_HEX = re.compile(r'#[0-9a-fA-F]{6}\Z')


class ThemeError(ValueError):
    """A theme file that cannot be used; the message says why."""


def _rgb(text, where):
    if not isinstance(text, str) or not _HEX.match(text):
        raise ThemeError('%s: expected a colour like #20ccff, got %r' % (where, text))
    return tuple(int(text[i:i + 2], 16) for i in (1, 3, 5))


def _section(data, name, known):
    d = data.get(name, {})
    if not isinstance(d, dict):
        raise ThemeError('%s: expected an object' % name)
    for k in d:
        if k not in known:
            raise ThemeError('%s: unknown setting %r (known: %s)' % (name, k, ', '.join(sorted(known))))
    return d


def _number(d, section, key):
    default, low, high = NUMBERS[section, key]
    v = d.get(key, default)
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not low <= v <= high:
        raise ThemeError('%s.%s: expected a number from %g to %g, got %r' % (section, key, low, high, v))
    return None if abs(v - default) < 0.05 else v


def _picture(text):
    """The theme's picture (a data URL) as a PIL image."""
    from PIL import Image
    m = _PICTURE.match(text) if isinstance(text, str) and len(text) <= MAX_PICTURE else None
    if not m:
        raise ThemeError('picture.image: expected a small JPEG, PNG or WebP as a data URL')
    try:
        im = Image.open(io.BytesIO(base64.b64decode(m[1])), formats=('JPEG', 'PNG', 'WEBP'))
        if im.width > 1280 or im.height > 1280:
            raise ThemeError('picture.image: at most 1280 px wide and high')
        return im.convert('RGB')
    except (OSError, ValueError, SyntaxError) as e:       # what Pillow raises for damaged files
        if isinstance(e, ThemeError):
            raise
        raise ThemeError('picture.image: cannot read the picture') from e


def _icon(text, where):
    """An icon (a data URL) as its transparency, a PIL 'L' image."""
    from PIL import Image
    m = _PICTURE.match(text) if isinstance(text, str) and len(text) <= MAX_ICON else None
    if not m:
        raise ThemeError('%s: expected a small PNG or WebP with a transparent background' % where)
    try:
        im = Image.open(io.BytesIO(base64.b64decode(m[1])), formats=('PNG', 'WEBP'))
        if im.width > 1024 or im.height > 1024:
            raise ThemeError('%s: at most 1024 px wide and high' % where)
        alpha = im.convert('RGBA').getchannel('A')
    except (OSError, ValueError, SyntaxError) as e:       # what Pillow raises for damaged files
        if isinstance(e, ThemeError):
            raise
        raise ThemeError('%s: cannot read the picture' % where) from e
    low, high = alpha.getextrema()
    if high < 128:
        raise ThemeError('%s: the picture is empty' % where)
    if low > 127:
        raise ThemeError('%s: the picture needs a transparent background; only its shape is used' % where)
    return alpha


class Icon(NamedTuple):
    """A theme's change to one HOME button; at least one field is set."""
    image: object = None                   # its transparency, a PIL 'L' image
    colours: tuple = None                  # ((r, g, b), (r, g, b)): light, dark
    set: str = None                        # our own drawing from this set (gen2ui.icon_sets.NAMES)


def _chosen(data, key, known):
    """The set a theme names, or None for the standard one."""
    v = data.get(key, known[0])
    if v not in known:
        raise ThemeError('%s: expected %s, got %r' % (key, ' or '.join(known), v))
    return None if v == known[0] else v


def _icon_colours(d, k):
    """(light, dark) of a button's own colour, the standard one where only the other is set, or None."""
    v, where = d.get('color', {}), 'icons.%s.color' % k
    if isinstance(v, str):
        v = dict.fromkeys(MODES, v)
    v = _section({where: v}, where, MODES)
    standard = tuple(_rgb(c, k) for c in ICONS[k])
    got = tuple(_rgb(v[m], '%s.%s' % (where, m)) if m in v else c for m, c in zip(MODES, standard))
    return None if got == standard else got


def _icons(data, icon_set):
    """{button: Icon} of the changed buttons."""
    out, all_ = {}, _section(data, 'icons', ICONS)
    for k in ICONS:
        d = _section({'icons.' + k: all_.get(k, {})}, 'icons.' + k, ('image', 'color', 'hidden'))
        icon = Icon(_icon(d['image'], 'icons.%s.image' % k) if 'image' in d else None,
                    _icon_colours(d, k), None if 'image' in d else icon_set)
        if icon != Icon():
            out[k] = icon
    return out


class Theme:
    """A checked theme. Settings equal to the default count as not set."""

    def __init__(self, data=None):
        data = {} if data is None else data
        if not isinstance(data, dict):
            raise ThemeError('a theme file holds one JSON object')
        for k in data:
            if k not in ('format', 'name', 'author', 'light', 'dark', 'cursor', 'corners', 'layout', 'picture', 'gradient', 'motion', 'icons',
                         'icon_set', 'digits'):
                raise ThemeError('unknown section %r' % k)
        if data.get('format', FORMAT) != FORMAT:
            raise ThemeError('theme format %r is not supported (this version reads %d)' % (data['format'], FORMAT))
        for k in ('name', 'author'):
            if not isinstance(data.get(k, ''), str):
                raise ThemeError('%s: expected text' % k)
        self.name = data.get('name', '')
        self._colours = {}
        for block, mode in enumerate(MODES):
            for k, v in _section(data, mode, COLOURS).items():
                rgb = _rgb(v, '%s.%s' % (mode, k))
                if rgb != _rgb(COLOURS[k][block], k):
                    self._colours[block, k] = rgb
        cur = _section(data, 'cursor', ('colors', 'turn_frames'))
        stops = cur.get('colors', list(CURSOR_COLOURS))
        if not isinstance(stops, list) or len(stops) != 4:
            raise ThemeError('cursor.colors: expected four colours (right, bottom, left, top)')
        stops = [_rgb(c, 'cursor.colors') for c in stops]
        self.cursor_colours = None if stops == [_rgb(c, '') for c in CURSOR_COLOURS] else stops
        frames = _number(cur, 'cursor', 'turn_frames')
        self.turn_frames = None if frames is None else round(frames)
        cor = _section(data, 'corners', ('tiles', 'dialog'))
        self.tile_radius = _number(cor, 'corners', 'tiles')
        self.dialog_radius = _number(cor, 'corners', 'dialog')
        lay = _section(data, 'layout', LAYOUT)
        lay = {k: _number(lay, 'layout', k) for k in LAYOUT}
        # every value filled in, or None when the arrangement is the standard one
        self.layout = None if set(lay.values()) == {None} else {
            k: NUMBERS['layout', k][0] if v is None else v for k, v in lay.items()}
        pic = _section(data, 'picture', ('image', 'blur', 'strength'))
        sharp = type(pic.get('blur')) in (int, float) and pic['blur'] == 0
        num = {k: _number({} if sharp and k == 'blur' else pic, 'picture', k) for k in ('blur', 'strength')}
        self.picture = _picture(pic['image']) if 'image' in pic else None
        self.picture_blur, self.picture_strength = (
            NUMBERS['picture', k][0] if v is None else v for k, v in num.items())
        if sharp:
            self.picture_blur = 0
        self.gradient_colours = None
        if 'gradient' in data:
            if self.picture:
                raise ThemeError('gradient: a theme has a gradient or a picture, not both')
            g = _section(data, 'gradient', ('type', 'angle', *MODES))
            _chosen({'gradient.type': g.get('type', gradient.TYPES[0])}, 'gradient.type', gradient.TYPES)
            angle = _number(g, 'gradient', 'angle')
            self.gradient_colours = tuple(_rgb(g.get(m, c), 'gradient.' + m) for m, c in zip(MODES, GRADIENT_COLOURS))
            self.picture = gradient.picture(g.get('type', gradient.TYPES[0]),
                                            NUMBERS['gradient', 'angle'][0] if angle is None else angle)
            self.picture_blur, self.picture_strength = None, 100   # as it is; its greys stand for the two colours
        self.icons = _icons(data, _chosen(data, 'icon_set', ICON_SETS))
        self.rounded_digits = _chosen(data, 'digits', DIGIT_SETS) == 'rounded'

    def colour(self, block, name):
        """(r, g, b) the theme sets for palette block 0 (light) / 1 (dark), or None."""
        return self._colours.get((block, name))

    @staticmethod
    def shown_default(block, name):
        return _rgb(COLOURS[name][block], name)

    def shown(self, block, name):
        """(r, g, b) on screen: the theme's colour or the standard one."""
        return self.colour(block, name) or self.shown_default(block, name)


def _read_icons(data, folder):
    """File names in the icons section -> data URLs."""
    icons = data.get('icons') if isinstance(data, dict) else None
    for k, d in icons.items() if isinstance(icons, dict) else ():
        v = d.get('image') if isinstance(d, dict) else None
        if isinstance(v, str) and not v.startswith('data:'):
            p = os.path.join(folder, os.path.expanduser(v))
            try:
                with open(p, 'rb') as f:
                    raw = f.read(MAX_ICON)
            except (OSError, ValueError) as e:             # ValueError: a zero byte in the name
                raise ThemeError('icons.%s: cannot read %s' % (k, p)) from e
            kind = 'webp' if raw[8:12] == b'WEBP' else 'png'
            d['image'] = 'data:image/%s;base64,%s' % (kind, base64.b64encode(raw).decode())


def read(path):
    """The theme object in a file, with the pictures it names read into it."""
    try:
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
    except (OSError, ValueError) as e:                 # ValueError: not JSON / not UTF-8
        raise ThemeError('cannot read theme %s: %s' % (path, e)) from e
    _read_icons(data, os.path.dirname(os.path.abspath(path)))
    return data


def load(path):
    return Theme(read(path))


def _mask(coverage):
    """A drawing as a white PNG data URL, for the editor."""
    from PIL import Image
    im, b = Image.fromarray(coverage.copy()), io.BytesIO()
    Image.merge('LA', (Image.new('L', im.size, 255), im)).save(b, 'PNG')
    return 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()


def schema():
    """Defaults and limits for the editor."""
    return {'format': FORMAT,
            'colours': {m: {k: v[i] for k, v in COLOURS.items()} for i, m in enumerate(MODES)},
            'cursor': list(CURSOR_COLOURS),
            'gradient': dict(zip(MODES, GRADIENT_COLOURS)), 'gradients': list(gradient.TYPES),
            'gradient_turns': list(gradient.TURNS), 'mist': gradient.MIST,
            'icons': {m: {k: v[i] for k, v in ICONS.items()} for i, m in enumerate(MODES)},
            'icon_sets': {s: {k: _mask(icon_sets.icon(k, 90, s)) for k in ICONS} for s in icon_sets.NAMES},
            'digits': [_mask(rounded.digit(n, 6)) for n in range(10)],
            'numbers': {'%s.%s' % k: v for k, v in NUMBERS.items()}}


_current = Theme()


def current():
    """The theme of the running build (the standard look when none was given)."""
    return _current


def use(theme=None):
    """Make `theme` current (None: the standard look)."""
    global _current
    _current = theme or Theme()
