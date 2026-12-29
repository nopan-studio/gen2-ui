"""Custom themes: a small JSON file that changes the Gen2 UI look at build time.

    {"format": 1, "name": "My theme", "author": "",
     "light": {"background": "#ebebeb", ...}, "dark": {"accent": "#20ccff", ...},
     "cursor": {"colors": ["#ccf7ff", "#8877ff", "#ffcccc", "#0066ff"], "turn_frames": 400},
     "corners": {"tiles": 12, "dialog": 10.7},
     "layout": {"tile_size": 280, "title_size": 30, "bar_y": 10, ...},
     "games": {"size": 70, "width": 80, "opacity": 40, "tilt": 8, "drop": 12, "move": "flip"},
     "bar": {"back": "screen", "thickness": 120, "names": false, "border": 3, "border_color": {"light": "#c05000", "dark": "#ff8800"}},
     "columns": {"style": "grid", "count": 3, "rows": 2, "side": "left"},
     "buttons": ["album", "shop", "settings", "power"],
     "dock": {"buttons": ["power", "album", "settings", "controllers"]},
     (or "stage": {"style": "panel", "panel": {"light": "#ff4539", "dark": "#a02018"}, "move": {"games": [0, 10]}},)
     "footer": {"icon": [84, 0], "shown": true},
     "title": {"style": "bold", "color": {"light": "#c05000", "dark": "#ff8800"}},
     "picture": {"image": "data:image/jpeg;base64,...", "blur": 30, "strength": 60},
     (or "gradient": {"type": "straight", "angle": 160, "light": "#b4d2f0", "dark": "#25507d",
                  "from": {"light": "#f0e0ff", "dark": "#101820"}},)
     "splash": {"hekate": "data:image/jpeg;base64,...", "atmosphere": "data:...", "logo": "data:image/png;base64,..."},
     "icon_set": "rounded",
     "icons": {"shop": {"image": "data:image/png;base64,...", "color": {"light": "#c05000", "dark": "#ff8800"}},
               "news": {"set": "cute", "press": "swing", "size": 46}}}

Every value is optional; what a theme leaves out (or sets to the default) keeps the standard look,
and a build without a theme gives the same bytes as before themes existed. A theme holds settings
and, if the person chose them, their own small pictures; never console files, so it can be shared.

icon_set (a name from gen2ui.icon_sets.NAMES, such as "rounded" or "modern") takes our own drawings for the HOME buttons;
"standard" keeps the ones of the build. An own icon goes before the set.

A button can also take its icon from another set ("set"; "standard" is the build's own), move in another way when it is
pressed ("press", a name of patches.custom_icon.MOVES or "none") and be larger or smaller ("size"). The last two are for
our icons and own pictures: the build's own icons keep their animation and size.

title is the style (TITLE_STYLES) and the colour of the game titles, by default the accent.

Settings of older versions that are gone: a moving background ("motion"), hidden buttons (an icon's "hidden"), rounded
digits ("digits"), free placement (layout "free" and its places), games leaning on the selected one (games "lean") and some arrangements of
columns (GONE_STYLES: HOME then has the standard row). A theme file that still has them opens, and they do nothing.

A picture's blur of 0 shows it sharp; the other values start at 12.

A gradient (gen2ui.gradient) goes from its first colour ("from", by default the background colour) to its second
("light", "dark"), each set for the light and dark console theme. HOME's background is one colour, a gradient or a picture: a theme cannot have both of the last two.

games is the look of games that are not selected (patches.home_layout.pick). The bar's border is drawn on the bar, so it is as see-through as that; its colour is
by default the one of the divider lines.

columns puts the first games at fixed places that do not scroll, and the button bar at a side, along the top or along the bottom
(patches.home_columns); the size and place settings of games and bar do nothing then: its own "size", in px, is that of all games.

buttons are the HOME buttons to show, in this order; the others are not on HOME. Without it the standard row has all nine, and
an arrangement of columns the ones recommended for it. When more are named than fit beside the games, the least important
ones are left out. A dock has a list of its own.

dock puts a row of small games and a bar with the named buttons, in that order, on HOME (the bar over the games, or under them
when bar_y is lower than games_y); the other buttons are not on HOME. Its numbers place the game row, the bar, the profiles, the clock and the battery (patches.home_dock
NUMBERS). Not together with columns.

stage puts every part at a place of its own (patches.home_stage STAGES: pills, panel, ledge, diamonds, free), over a band and a
panel with colours of their own (by default the plate's). games is the number of games where they do not scroll, size theirs in px,
names how much room pills have for their names in %, faces whether the profiles are on HOME, and move how far a part is moved
to the right and up in px, held within the stage's limits. Not together with columns or dock.

The stage "free" has no places of its own: {"style": "free", "size": 160, "games": [[x, y], ...], "launcher": [x, y], "button": 64, "places":
{"news": [x, y], ...}, "plates": true, "title": "above", "faces": true, "faces_at": [x, y], "way": "right", "people": 4, "face": 48, "hud": [x, y],
"blocks": {"band": [x, y, width, height]}, "band": {"light": ..., "dark": ...}}, in px from the middle of the screen, y up. With "scroll": true the
games are one row that scrolls, and only the height of the first one counts. A theme whose parts meet, are off the screen or
cannot be reached with the D-pad does not open.

footer moves the picture of the console with its controllers, bottom left (icon: px to the right and up from its standard place; a stage
can have a place of its own for it), or hides it and the button hints (shown). It is the same file for every screen of the HOME
program (patches.footer), so System Settings changes with it.

splash holds the pictures shown while the console starts (gen2ui.splash). Only Gen2 Installer puts them on the
console; a build on this computer leaves them out.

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

from . import gradient, icon_sets, reach, splash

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
    ('layout', 'tile_size'): (256.0, 200.0, 320.0),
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
    ('games', 'size'): (100.0, 40.0, 100.0),
    ('games', 'opacity'): (100.0, 0.0, 100.0),
    ('games', 'tilt'): (0.0, -45.0, 45.0),
    ('games', 'width'): (100.0, 30.0, 100.0),               # of the height
    ('games', 'drop'): (0.0, -40.0, 40.0),                  # px lower than the selected one
    ('bar', 'thickness'): (100.0, 84.0, 300.0),
    ('bar', 'border'): (0.0, 0.0, 8.0),
    ('gradient', 'angle'): (160.0, 0.0, 360.0),
    ('picture', 'blur'): (30.0, 12.0, 80.0),
    ('picture', 'strength'): (60.0, 10.0, 100.0),
}
LAYOUT = tuple(k for s, k in NUMBERS if s == 'layout')
GAMES = tuple(k for s, k in NUMBERS if s == 'games')
GAME_MOVES = ('none', 'flip', 'tumble', 'spin', 'bounce', 'hop', 'swing', 'stretch')      # of a game when it is selected
BAR_BACKS = ('fitted', 'screen')
GONE_STYLES = ['stagger', 'split', 'diamond', 'stairs', 'arc', 'gallery']         # of columns; in themes made with v0.1.0-beta.9 and beta.10
GONE_LAYOUT = ('free', 'buttons', 'row_x', 'title_x', 'faces_x', 'faces_y', 'hud_x', 'hud_y')      # of free placement
TITLE_STYLES = ('regular', 'bold', 'slanted', 'wide', 'narrow', 'spaced', 'hidden')
ICON_SIZE = (40.0, 24.0, 60.0)             # default, lowest, highest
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
    return _within(d.get(key, default), default, low, high, '%s.%s' % (section, key))


def _within(v, default, low, high, where):
    """The checked number, None for the default."""
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not low <= v <= high:
        raise ThemeError('%s: expected a number from %g to %g, got %r' % (where, low, high, v))
    return None if abs(v - default) < 0.05 else v


def _picture(text, where='picture.image'):
    """A picture of the theme (a data URL) as a PIL image; what is transparent in a start-up picture is black."""
    from PIL import Image
    m = _PICTURE.match(text) if isinstance(text, str) and len(text) <= MAX_PICTURE else None
    if not m:
        raise ThemeError('%s: expected a small JPEG, PNG or WebP as a data URL' % where)
    try:
        im = Image.open(io.BytesIO(base64.b64decode(m[1])), formats=('JPEG', 'PNG', 'WEBP'))
        if im.width > 1280 or im.height > 1280:
            raise ThemeError('%s: at most 1280 px wide and high' % where)
        if where.startswith('splash.'):
            im = im.convert('RGBA')
            return Image.alpha_composite(Image.new('RGBA', im.size, 'black'), im).convert('RGB')
        return im.convert('RGB')
    except (OSError, ValueError, SyntaxError) as e:       # what Pillow raises for damaged files
        if isinstance(e, ThemeError):
            raise
        raise ThemeError('%s: cannot read the picture' % where) from e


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
    press: str = None                      # how a picture or drawing moves (patches.custom_icon.MOVES), None: the button's way
    size: float = None                     # its size in px of a 1280 x 720 screen, None: the standard one


def _chosen(data, key, known):
    """The set a theme names, or None for the standard one."""
    v = data.get(key, known[0])
    if v not in known:
        raise ThemeError('%s: expected %s, got %r' % (key, ' or '.join(known), v))
    return None if v == known[0] else v


def _icon_colours(d, k):
    return _two_colours(d, 'icons.%s.color' % k, tuple(_rgb(c, k) for c in ICONS[k]))


def _two_colours(d, where, standard):
    """(light, dark) of an own colour, the standard one where only the other is set, or None."""
    v = d.get('color', {})
    if isinstance(v, str):
        v = dict.fromkeys(MODES, v)
    v = _section({where: v}, where, MODES)
    got = tuple(_rgb(v[m], '%s.%s' % (where, m)) if m in v else c for m, c in zip(MODES, standard))
    return None if got == standard else got


def _icons(data, icon_set):
    """{button: Icon} of the changed buttons."""
    from .patches.custom_icon import MOVES, PRESS, STILL
    out, all_ = {}, _section(data, 'icons', ICONS)
    for k in ICONS:
        d = _section({'icons.' + k: all_.get(k, {})}, 'icons.' + k, ('image', 'color', 'hidden', 'set', 'press', 'size'))
        chosen, press = 'icons.%s.set' % k, 'icons.%s.press' % k
        set_ = _chosen({chosen: d['set']}, chosen, ICON_SETS) if 'set' in d else icon_set
        press = _chosen({press: d.get('press', PRESS[k])}, press, (PRESS[k], *(m for m in (*MOVES, STILL) if m != PRESS[k])))
        size = _within(d.get('size', ICON_SIZE[0]), *ICON_SIZE, 'icons.%s.size' % k)
        icon = Icon(_icon(d['image'], 'icons.%s.image' % k) if 'image' in d else None,
                    _icon_colours(d, k), None if 'image' in d else set_)
        if icon.image or icon.set:
            icon = icon._replace(press=press, size=size)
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
                         'icon_set', 'digits', 'title', 'games', 'bar', 'columns', 'dock', 'stage', 'footer', 'buttons', 'splash'):
                raise ThemeError('unknown section %r' % k)
        if isinstance(data.get('columns'), dict) and data['columns'].get('style') in GONE_STYLES:
            data = {k: v for k, v in data.items() if k != 'columns'}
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
        self.layout = self._layout(_section(data, 'layout', (*LAYOUT, *GONE_LAYOUT)))
        self.games, self.bar, self.buttons = self._games(data), self._bar(data), self._buttons(data)
        if 'columns' not in data and 'stage' not in data and self.buttons == tuple(ICONS):
            self.buttons = None                            # the standard row as it is
        if self.games or self.bar or self.layout or self.buttons:          # they are worked out together
            self._within_reach()
        self.columns = self._columns(data)
        if self.columns:
            from .patches import home_columns
            self.buttons = home_columns.fit(self.columns, self.buttons) if self.buttons else home_columns.recommended(self.columns)
            self.columns['buttons'] = self.buttons
            self.layout = home_columns.layout(self.layout or {k: NUMBERS['layout', k][0] for k in LAYOUT}, self.columns)
        self.dock = self._dock(data)
        if self.dock:
            from .patches import home_dock
            self.layout = home_dock.layout(self.layout or {k: NUMBERS['layout', k][0] for k in LAYOUT}, self.dock)
        self.stage = self._stage(data)
        self.footer = self._footer(data, self.stage)
        if self.stage:
            from .patches import home_stage
            self.stage['footer'] = not self.footer or self.footer['shown']
            self.buttons = home_stage.fit(self.stage['style'], self.buttons) if self.buttons else home_stage.recommended(self.stage['style'])
            self.stage['buttons'] = self.buttons
            if self.stage['style'] == home_stage.FREE:
                wrong = home_stage.problem(self.stage, self.footer['icon'] if self.footer else (0.0, 0.0))
                if wrong:
                    raise ThemeError('stage: ' + wrong)
            self.layout = home_stage.layout(self.layout or {k: NUMBERS['layout', k][0] for k in LAYOUT}, self.stage)
        title = _section(data, 'title', ('style', 'color'))
        self.title_style = _chosen({'title.style': title.get('style', TITLE_STYLES[0])}, 'title.style', TITLE_STYLES)
        self.title_colours = _two_colours(title, 'title.color', tuple(self.shown(b, 'accent') for b in (0, 1)))
        pic = _section(data, 'picture', ('image', 'blur', 'strength'))
        sharp = type(pic.get('blur')) in (int, float) and pic['blur'] == 0
        num = {k: _number({} if sharp and k == 'blur' else pic, 'picture', k) for k in ('blur', 'strength')}
        self.picture = _picture(pic['image']) if 'image' in pic else None
        self.picture_blur, self.picture_strength = (
            NUMBERS['picture', k][0] if v is None else v for k, v in num.items())
        if sharp:
            self.picture_blur = 0
        self.gradient_colours = self.gradient_from = None
        if 'gradient' in data:
            if self.picture:
                raise ThemeError('gradient: a theme has a gradient or a picture, not both')
            g = _section(data, 'gradient', ('type', 'angle', 'from', *MODES))
            _chosen({'gradient.type': g.get('type', gradient.TYPES[0])}, 'gradient.type', gradient.TYPES)
            angle = _number(g, 'gradient', 'angle')
            self.gradient_colours = tuple(_rgb(g.get(m, c), 'gradient.' + m) for m, c in zip(MODES, GRADIENT_COLOURS))
            first = _section({'gradient.from': g.get('from', {})}, 'gradient.from', MODES)
            self.gradient_from = tuple(_rgb(first[m], 'gradient.from.' + m) if m in first else self.shown(b, 'background') for b, m in enumerate(MODES))
            self.picture = gradient.picture(g.get('type', gradient.TYPES[0]),
                                            NUMBERS['gradient', 'angle'][0] if angle is None else angle)
            self.picture_blur, self.picture_strength = None, 100   # as it is; its greys stand for the two colours
        self.icons = _icons(data, _chosen(data, 'icon_set', ICON_SETS))
        self.splash = {k: _picture(v, 'splash.' + k) for k, v in _section(data, 'splash', splash.NAMES).items()}

    @staticmethod
    def _layout(d):
        """Every value filled in, or None for the standard arrangement."""
        if d.get('free'):                                  # an older theme with free placement: as far as it goes now
            d = {k: max(NUMBERS['layout', k][1], min(NUMBERS['layout', k][2], v)) if k in LAYOUT and type(v) in (int, float) else v for k, v in d.items()}
        lay = {k: _number(d, 'layout', k) for k in LAYOUT}
        if set(lay.values()) == {None}:
            return None
        return {k: NUMBERS['layout', k][0] if v is None else v for k, v in lay.items()}

    def _within_reach(self):
        standard = {k: NUMBERS['layout', k][0] for k in LAYOUT}
        lay = self.layout or standard
        lay = dict(lay)
        reach.apply(lay)
        self.layout = lay if self.games or self.bar or self.buttons or lay != standard else None

    @staticmethod
    def _games(data):
        """Every value of the games section filled in, or None for the standard row."""
        d = _section(data, 'games', (*GAMES, 'move', 'lean', 'angle', 'center'))
        num = {k: _number(d, 'games', k) for k in GAMES}
        move = _chosen({'games.move': d.get('move', GAME_MOVES[0])}, 'games.move', GAME_MOVES)
        if not move and set(num.values()) == {None}:
            return None
        return {**{k: NUMBERS['games', k][0] if v is None else v for k, v in num.items()},
                'move': move or GAME_MOVES[0]}

    @staticmethod
    def _names(names, where):
        """A list of HOME buttons."""
        if not isinstance(names, list) or not names or any(not isinstance(n, str) or n not in ICONS for n in names) or len(set(names)) < len(names):
            raise ThemeError('%s: expected at least one of %s, each once' % (where, ', '.join(ICONS)))
        return tuple(names)

    def _buttons(self, data):
        """The buttons the theme names, or None."""
        return self._names(data['buttons'], 'buttons') if 'buttons' in data else None

    @staticmethod
    def _columns(data):
        """Every value of the columns section filled in, or None for the standard arrangement."""
        if 'columns' not in data:
            return None
        from .patches import home_columns as C
        d = _section(data, 'columns', ('style', 'count', 'rows', 'side', 'bar', 'bar_y', 'size'))
        style = d.get('style', C.STYLES[0])
        if style not in C.STYLES:
            raise ThemeError('columns.style: expected %s, got %r' % (' or '.join(C.STYLES), style))
        if style not in C.GRIDS and ('count' in d or 'rows' in d):
            raise ThemeError('columns: count and rows are only for %s' % ' and '.join(C.GRIDS))
        out = {'style': style}
        for k, (default, low, high) in (('count', C.COUNT), ('rows', C.ROWS)):
            v = d.get(k, default)
            if type(v) is not int or not low <= v <= high:
                raise ThemeError('columns.%s: expected a whole number from %d to %d, got %r' % (k, low, high, v))
            out[k] = v
        if out['count'] > C.MOST[out['rows']]:
            raise ThemeError('columns.count: at most %d with %d rows' % (C.MOST[out['rows']], out['rows']))
        side = d.get('side', 'left')
        if side not in ('left', 'right'):
            raise ThemeError('columns.side: expected left or right, got %r' % (side,))
        bar = d.get('bar', 'side')
        if bar not in C.BARS:
            raise ThemeError('columns.bar: expected %s, got %r' % (' or '.join(C.BARS), bar))
        out = {**out, 'side': side, **({'bar': bar} if bar != 'side' else {})}
        size = d.get('size', C.shape(out)['size'])
        if type(size) not in (int, float) or not size == size:
            raise ThemeError('columns.size: expected a number, got %r' % (size,))
        low, high = C.size_limits(out)                     # held where the games, their titles and the bar have room
        size = max(low, min(high, float(size)))
        if size != C.shape(out)['size']:
            out['size'] = size
        if C.places(out) is None:
            raise ThemeError('columns.bar: there is no room for %s with the bar at the %s' % (style, bar))
        y = d.get('bar_y', 0)
        if type(y) not in (int, float) or isinstance(y, bool):
            raise ThemeError('columns.bar_y: expected a number, got %r' % (y,))
        if bar != 'side':                                  # held where the games and the bar do not meet
            low, high = C.along_limits(out)
            y = max(low, min(high, float(y)))
            out = {**out, **({'bar_y': y} if y else {})}
        return out

    def _dock(self, data):
        """Every value of the dock section filled in and within reach, or None without it."""
        if 'dock' not in data:
            return None
        if 'columns' in data:
            raise ThemeError('dock: a theme has a dock or columns, not both')
        from .patches import home_dock
        d = _section(data, 'dock', ('buttons', *home_dock.NUMBERS))
        out = {'buttons': self._names(d.get('buttons', list(home_dock.STANDARD)), 'dock.buttons')}
        for k, (default, low, high) in home_dock.NUMBERS.items():
            v = _within(d.get(k, default), default, low, high, 'dock.' + k)
            out[k] = default if v is None else v
        if out['games'] != int(out['games']):
            raise ThemeError('dock.games: expected a whole number')
        return home_dock.within({**out, 'games': int(out['games'])})

    def _stage(self, data):
        """Every value of the stage section but the buttons filled in, or None without it."""
        if 'stage' not in data:
            return None
        if 'columns' in data or 'dock' in data:
            raise ThemeError('stage: a theme has a stage, columns or a dock, only one of them')
        from .patches import home_stage as S
        if isinstance(data['stage'], dict) and data['stage'].get('style') == S.FREE:
            return self._free(data)
        d = _section(data, 'stage', ('style', 'games', 'size', 'names', 'faces', 'move', 'band', 'panel'))
        style = d.get('style', S.STYLES[0])
        if style not in S.STYLES:
            raise ThemeError('stage.style: expected %s, got %r' % (' or '.join(S.STYLES), style))
        s, out = S.STAGES[style], {'style': style, 'named': not self.bar or self.bar['names']}
        for k, limits in (('size', s['size']), ('names', S.NAMES)):
            v = _within(d.get(k, limits[0]), *limits, 'stage.' + k)
            out[k] = limits[0] if v is None else v
        if s['games']:
            default, low, high = s['games']
            out['games'] = d.get('games', default)
            if type(out['games']) is not int or not low <= out['games'] <= high:
                raise ThemeError('stage.games: expected a whole number from %d to %d, got %r' % (low, high, out['games']))
        elif 'games' in d:
            raise ThemeError('stage.games: the games of %s scroll, all of them are there' % style)
        out['faces'] = d.get('faces', s['faces']['on'])
        if not isinstance(out['faces'], bool):
            raise ThemeError('stage.faces: expected true or false')
        out['move'] = {}
        for k, v in _section({'stage.move': d.get('move', {})}, 'stage.move', S.MOVES).items():
            if not isinstance(v, list) or len(v) != 2 or any(type(n) not in (int, float) or n != n for n in v):
                raise ThemeError('stage.move.%s: expected two numbers, right and up' % k)
            left, right, down, up = s['move'].get(k, (0, 0, 0, 0))             # held where nothing meets
            out['move'][k] = (float(max(left, min(right, v[0]))), float(max(down, min(up, v[1]))))
        for k, standard in (('band', 'plate'), ('panel', 'plate')):
            own = tuple(self.shown(b, standard) for b in (0, 1))
            out[k] = (_two_colours({'color': d.get(k, {})}, 'stage.' + k, own) or own) if s[k] is not None else None
        return out

    def _free(self, data):
        """The stage whose places are the theme's own; `home_stage.problem` says later whether they can be used."""
        from .patches import home_stage as S
        d = _section(data, 'stage', ('style', *S.FREE_NUMBERS, 'scroll', 'games', 'launcher', 'places', 'plates', 'title', 'faces', 'faces_at', 'way', 'hud', 'blocks',
                                     'band', 'panel'))

        def numbers(v, where, n=2):
            if not isinstance(v, (list, tuple)) or len(v) != n or any(type(x) not in (int, float) or not -2000 <= x <= 2000 for x in v):
                raise ThemeError('stage.%s: expected %d numbers' % (where, n))
            return tuple(float(x) for x in v)
        out = {'style': S.FREE, 'named': not self.bar or self.bar['names']}
        for k, limits in S.FREE_NUMBERS.items():
            v = _within(d.get(k, limits[0]), *limits, 'stage.' + k)
            out[k] = limits[0] if v is None else v
        if out['people'] != int(out['people']):
            raise ThemeError('stage.people: expected a whole number')
        out['people'] = int(out['people'])
        for k, standard in (('scroll', False), ('plates', True), ('faces', True)):
            out[k] = d.get(k, standard)
            if not isinstance(out[k], bool):
                raise ThemeError('stage.%s: expected true or false' % k)
        for k, known in (('title', S.FREE_TITLES), ('way', tuple(S.FREE_WAYS))):
            out[k] = d.get(k, known[0])
            if out[k] not in known:
                raise ThemeError('stage.%s: expected %s' % (k, ' or '.join(known)))
        games = d.get('games', S.FREE_AT['games'])
        if not isinstance(games, (list, tuple)) or not 1 <= len(games) <= 12:
            raise ThemeError('stage.games: expected the places of 1 to 12 games')
        out['games'] = [numbers(p, 'games') for p in games]
        out['launcher'], out['faces_at'], out['hud'] = (numbers(d.get(k, S.FREE_AT[at]), k) for k, at in (('launcher', 'launcher'), ('faces_at', 'faces'), ('hud', 'hud')))
        own = _section({'stage.places': d.get('places', {})}, 'stage.places', tuple(S.NAME_W))
        out['places'] = {n: numbers(own.get(n, at), 'places.' + n) for n, at in S.FREE_AT['buttons'].items()}
        out['blocks'] = {}
        for k, v in _section({'stage.blocks': d.get('blocks', {})}, 'stage.blocks', tuple(S.FREE_BLOCKS)).items():
            out['blocks'][k] = numbers(v, 'blocks.' + k, 4)
            if not all(abs(x) <= 1000 for x in out['blocks'][k][:2]) or not all(1 <= x <= 2000 for x in out['blocks'][k][2:]):
                raise ThemeError('stage.blocks.%s: expected its middle, width and height' % k)
        plain = tuple(self.shown(b, 'plate') for b in (0, 1))
        for k in S.FREE_BLOCKS:
            own = _two_colours({'color': d.get(k, {})}, 'stage.' + k, plain) or plain
            out[k] = own if k in out['blocks'] else None
        return out

    @staticmethod
    def _footer(data, stage):
        """Where the footer's console picture is and whether there is a footer, or None for the standard one."""
        from .patches import footer, home_stage
        d = _section(data, 'footer', ('icon', 'shown'))
        shown, icon = d.get('shown', True), d.get('icon', list(home_stage.STAGES.get(stage['style'], {}).get('pads', (0.0, 0.0)) if stage else (0.0, 0.0)))
        if not isinstance(shown, bool):
            raise ThemeError('footer.shown: expected true or false')
        if not isinstance(icon, list) or len(icon) != 2 or any(type(n) not in (int, float) or n != n for n in icon):
            raise ThemeError('footer.icon: expected two numbers, right and up')
        left, right, down, up = footer.MOVE
        out = {'icon': (float(max(left, min(right, icon[0]))), float(max(down, min(up, icon[1])))), 'shown': shown}
        return None if shown and out['icon'] == (0.0, 0.0) else out

    def _bar(self, data):
        """Every value of the bar section filled in, or None for the standard bar."""
        d = _section(data, 'bar', ('back', 'thickness', 'names', 'side', 'border', 'border_color'))
        names = d.get('names', True)
        if not isinstance(names, bool):
            raise ThemeError('bar.names: expected true or false')
        back = _chosen({'bar.back': d.get('back', BAR_BACKS[0])}, 'bar.back', BAR_BACKS)
        thickness, border = _number(d, 'bar', 'thickness'), _number(d, 'bar', 'border')
        line = tuple(self.shown(b, 'line') for b in (0, 1))
        colours = _two_colours({'color': d.get('border_color', {})}, 'bar.border_color', line) or line
        if names and not back and thickness is None and border is None:
            return None
        return {'names': names, 'back': back or BAR_BACKS[0],
                'thickness': NUMBERS['bar', 'thickness'][0] if thickness is None else thickness,
                'border': border or 0, 'border_colours': colours if border else None}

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
        with open(path, encoding='utf-8-sig') as f:        # some Windows editors put a mark before the text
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


def schema(ready_made=True):
    """Defaults and limits for the editor. The ready-made themes can be left out: drawing their pictures takes long."""
    from .patches import custom_icon, home_layout
    return {'format': FORMAT,
            'colours': {m: {k: v[i] for k, v in COLOURS.items()} for i, m in enumerate(MODES)},
            'cursor': list(CURSOR_COLOURS),
            'gradient': dict(zip(MODES, GRADIENT_COLOURS)), 'gradients': list(gradient.TYPES),
            'gradient_turns': list(gradient.TURNS), 'mist': gradient.MIST,
            'icons': {m: {k: v[i] for k, v in ICONS.items()} for i, m in enumerate(MODES)},
            'icon_sets': {s: {k: _mask(icon_sets.icon(k, 90, s)) for k in ICONS} for s in icon_sets.NAMES},
            'moves': {m: [[t, k] for t, k in c.items()] for m, c in custom_icon.MOVES.items()}, 'press': custom_icon.PRESS,
            'splash': splash.SIZES, 'icon_size': ICON_SIZE, 'titles': list(TITLE_STYLES), 'game_moves': list(GAME_MOVES),
            'game_curves': home_layout.MOVE_CURVES, 'game_frames': home_layout.MOVE_FRAMES,
            'numbers': {'%s.%s' % k: v for k, v in NUMBERS.items()}, **(_ready() if ready_made else {})}


def _ready():
    from . import ready
    return {'ready': ready.themes()}


_current = Theme()


def current():
    """The theme of the running build (the standard look when none was given)."""
    return _current


def use(theme=None):
    """Make `theme` current (None: the standard look)."""
    global _current
    _current = theme or Theme()
