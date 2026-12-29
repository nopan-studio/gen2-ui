"""The ready-made themes: mostly the best-known colour schemes of code editors and terminals, for HOME.

The colours are the schemes' own published ones (CREDITS says whose). Where a scheme has no colour for something, or
its own could not be read on the console, there is one mixed from its colours; tests/test_units.py checks how well every
theme can be read. The editor lists them (theme.schema), and those in BUILT_IN are inside Gen2 Installer
(installer/tools/ready_themes.py). Some have a picture behind HOME, drawn in the scheme's colours (gen2ui.scenes),
and all but the standard look have start-up pictures (gen2ui.ready_splash).
"""
import os
from concurrent.futures import ThreadPoolExecutor

from . import ready_splash, scenes, theme
from .patches import home_dock as D

BUILT_IN = ('Catppuccin', 'Dracula', 'Nord', 'Gruvbox', 'Tokyo Night')
SHORT = ('Standard', 'Gen2', 'Material You', 'iOS', 'Nothing OS', *BUILT_IN)     # on the editor's shelf of themes; its dialog has all of them
# behind the names of those with games at fixed places, by where the button bar is (they need Gen2 Installer 1.8.0), and in a dock (1.7.1)
SIDE_BAR = ' (side bar)'
BAR_PLACES = {'top': ' (bar on top)', 'bottom': ' (bar at the bottom)'}
DOCK = ' (dock)'
STAGE = ' (own places)'                     # every part at a place of its own (1.9.0)
CREDITS = {
    'Catppuccin': 'https://catppuccin.com', 'Dracula': 'https://draculatheme.com', 'Nord': 'https://www.nordtheme.com',
    'Gruvbox': 'https://github.com/morhetz/gruvbox', 'Tokyo Night': 'https://github.com/enkia/tokyo-night-vscode-theme',
    'Rosé Pine': 'https://rosepinetheme.com', 'Everforest': 'https://github.com/sainnhe/everforest',
    'Solarized': 'https://ethanschoonover.com/solarized', 'One Dark': 'https://github.com/Binaryify/OneDark-Pro',
    'GitHub': 'https://primer.style', 'Monokai': 'https://monokai.pro', 'Night Owl': 'https://github.com/sdras/night-owl-vscode-theme',
    "SynthWave '84": 'https://github.com/robb0wen/synthwave-vscode', 'Kanagawa': 'https://github.com/rebelot/kanagawa.nvim',
    'Flexoki': 'https://stephango.com/flexoki', 'Ayu': 'https://github.com/ayu-theme/ayu-colors',
    'Palenight': 'https://github.com/whizkydee/vscode-palenight-theme', 'Cobalt2': 'https://github.com/wesbos/cobalt2-vscode',
    'Horizon': 'https://github.com/jolaleye/horizon-theme-vscode', 'Oxocarbon': 'https://github.com/nyoom-engineering/oxocarbon.nvim',
    'Poimandres': 'https://github.com/drcmda/poimandres-theme', 'Iceberg': 'https://github.com/cocopon/iceberg.vim',
    'Zenburn': 'https://github.com/jnurmine/Zenburn', 'Material You': 'https://m3.material.io/styles/color',
    'Shades of Purple': 'https://github.com/ahmadawais/shades-of-purple-vscode', 'Andromeda': 'https://github.com/EliverLara/Andromeda',
    'Vesper': 'https://github.com/raunofreiberg/vesper', 'Everblush': 'https://github.com/Everblush/nvim',
    'iOS': 'https://developer.apple.com/design/human-interface-guidelines/color',
    'Osaka Jade': 'https://github.com/Justikun/omarchy-osaka-jade-theme', 'Miasma': 'https://github.com/xero/miasma.nvim',
    'Ristretto': 'https://monokai.pro', 'Ethereal': 'https://github.com/omacom/omarchy', 'Hackerman': 'https://github.com/omacom/omarchy',
    'Matte Black': 'https://github.com/omacom/omarchy', 'Nightfox': 'https://github.com/EdenEast/nightfox.nvim',
    'Carbonfox': 'https://github.com/EdenEast/nightfox.nvim', 'Eldritch': 'https://github.com/eldritch-theme/eldritch.nvim',
    'Cyberdream': 'https://github.com/scottmckendry/cyberdream.nvim', 'Melange': 'https://github.com/savq/melange-nvim',
    'Challenger Deep': 'https://github.com/challenger-deep-theme/vim', 'Fairyfloss': 'https://github.com/sailorhg/fairyfloss',
    'Firewatch': 'https://github.com/mbadolato/iTerm2-Color-Schemes', 'Decay': 'https://github.com/decaycs/decay.nvim',
    'Aura': 'https://github.com/daltonmenezes/aura-theme'}


def _colours(text):
    """The ten colours in the order of theme.COLOURS: background plate dialog card select text subtext accent line online."""
    return dict(zip(theme.COLOURS, ('#' + c for c in text.split()), strict=True))


def _icons(light, dark, size=None):
    """Colours for the nine buttons: Online (its circle, with a white sign on it) first, the others in turn."""
    out = {}
    for mode, text in (('light', light), ('dark', dark)):
        first, *rest = text.split()
        for i, k in enumerate(theme.ICONS):
            out.setdefault(k, {'color': {}, **({'size': size} if size else {})})['color'][mode] = '#' + (rest[(i - 1) % len(rest)] if i else first)
    return out


# all buttons but Online and the game cards
BUTTONS = ['news', 'shop', 'album', 'share', 'controllers', 'settings', 'power']
# for a bar along the top: seven buttons, as recommended, end right at the clock
TOP_BUTTONS = ['news', 'shop', 'album', 'controllers', 'settings', 'power']


def _grid(x, y, across, down, step_x, step_y=0):
    """Places of games for a free stage, row by row from the first one's middle."""
    return [[x + step_x * i, y - step_y * j] for j in range(down) for i in range(across)]


def _line(names, x, y, step_x, step_y):
    """Places of buttons for a free stage, from the first one's middle."""
    return {n: [x + step_x * i, y + step_y * i] for i, n in enumerate(names)}


def _both(light, dark):
    return {'light': '#' + light, 'dark': '#' + dark}


def _gradient(kind, first, second, angle=None):
    return {'type': kind, **_both(*second.split()), 'from': _both(*first.split()), **({} if angle is None else {'angle': angle})}


def _picture(scene, colours, strength, seed=1):
    return {'image': scenes.picture(scene, colours, seed), 'blur': 0, 'strength': strength}


def _scheme(words, light, dark, cursor, icon_set, icons, **rest):
    return {'words': words, 'light': _colours(light), 'dark': _colours(dark), 'cursor': {'colors': ['#' + c for c in cursor.split()]},
            'icon_set': icon_set, 'icons': _icons(*icons), **rest}


# name: the theme, and `words`: what else the editor's search finds it by
_THEMES = {
    'Standard': {'words': 'default'},
    'Gen2': _scheme(
        'cream black logo modern',
        'f1e9da faf5eb f8f2e7 fffbf3 fffbf3 0d0d0f 5c574e 0d0d0f b8b2a7 20b000',
        '0d0d0f 1c1b1d 1c1b1d 2b2a2b 2b2a2b f1e9da b0a99d dcc9a0 4a4744 18c840',
        'f1e9da 8f8778 dcc9a0 5c574e', 'modern', ('0d0d0f 0d0d0f', '8f7a4c f1e9da'),
        corners={'tiles': 24, 'dialog': 18}, games={'size': 85, 'move': 'bounce'}, bar={'back': 'screen'}),
    'Material You': _scheme(
        'android google pixel material design expressive purple violet',
        'fef7ff f3edf7 ece6f0 ffffff e8def8 1d1b20 49454f 6750a4 79747e 386a20',
        '141218 211f26 2b2930 36343b 4a4458 e6e0e9 cac4d0 d0bcff 938f99 7edb7b',
        'd0bcff efb8c8 eaddff 6750a4', 'shapes', ('6750a4 6750a4 7d5260 625b71', '6750a4 d0bcff efb8c8 ccc2dc', 50),
        picture=_picture('shapes', '8f7fb8 7a68a8 a48fc9 b98a9c 6b5a96 c3a6d6 9a86c4', 51),
        title={'color': _both('46386a', 'e5deea')}, corners={'tiles': 32, 'dialog': 28}, games={'move': 'bounce'}, bar={'thickness': 112},
        columns={'style': 'front', 'size': 206}),
    'iOS': _scheme(
        'apple iphone ios 26 27 liquid glass blue white clear',
        'f2f2f7 ffffff ffffff ffffff e5e5ea 000000 636366 1e6ef4 c7c7cc 008932',
        '000000 1c1c1e 1c1c1e 2c2c2e 3a3a3c ffffff aeaeb2 5cb8ff 48484a 30d158',
        'ffffff 0091ff 6d7cff 3cd3fe', 'tiles',
        ('1e6ef4 e9152d 1e6ef4 b02fc2 008198 6c6c70', '0088ff ff6165 5cb8ff ea8dff 3bddec d1d1d6', 50),
        picture=_picture('ribbons', '3f6fc4 5a5fc0 3fa3b8 a566bd 4a86e0 5f74dc 8a68d0 c06a9c c98a6a', 65),
        title={'color': _both('0e326f', 'cbe8ff')}, corners={'tiles': 30, 'dialog': 26}, games={'size': 88, 'move': 'stretch'}, layout={'bar_opacity': 60},
        bar={'thickness': 116, 'border': 1.5, 'border_color': _both('ffffff', '8e8e93')},
        buttons=['shop', 'album', 'controllers', 'settings', 'power']),
    'Nothing OS': _scheme(
        'phone dot matrix black white red monochrome minimal glyph dots',
        'f2f2f2 ffffff ffffff ffffff e2e2e2 000000 5c5c5c c4161e bcbcbc 1a7a34',
        '000000 161616 161616 262626 2c2c2c ffffff a8a8a8 ff4a50 484848 4cd964',
        'ffffff e0303a ffffff 8c8c8c', 'dots', ('d71921 000000', 'd71921 ffffff', 50),
        picture=_picture('dots', '303030 505050 f0f0f0 ff2030', 30),
        title={'color': _both('000000', 'ffffff'), 'style': 'spaced'}, corners={'tiles': 28, 'dialog': 24}, games={'opacity': 90, 'move': 'stretch'},
        bar={'thickness': 112, 'border': 1.5, 'border_color': _both('c8c8c8', '3c3c3c')}, layout={'bar_opacity': 85},
        columns={'style': 'front', 'side': 'right', 'size': 206}, buttons=['settings', 'album', 'controllers', 'news', 'power']),
    'Catppuccin': _scheme(
        'pastel mauve pink purple latte mocha soft',
        'eff1f5 e6e9ef e6e9ef f8f9fb ccd0da 4c4f69 545770 8839ef 9ca0b0 40a02b',
        '1e1e2e 313244 313244 45475a 45475a cdd6f4 b0b7d3 cba6f7 6c7086 a6e3a1',
        'f5c2e7 cba6f7 fab387 89b4fa', 'cute', ('8839ef d20f39 d9500a 2f8a1f 107c83 1e66f5 8839ef', '8839ef f38ba8 fab387 a6e3a1 94e2d5 89b4fa cba6f7'),
        title={'color': _both('793ece', 'cba6f7')}, corners={'tiles': 28, 'dialog': 20}, gradient=_gradient('mist', 'eff1f5 1e1e2e', 'f0d3ee 4a3c66', 140),
        games={'size': 82, 'opacity': 85, 'tilt': 10, 'move': 'bounce'},
        bar={'border': 3, 'border_color': _both('8839ef', 'cba6f7')}),
    'Dracula': _scheme(
        'vampire purple pink dark alucard',
        'fffbeb efeddc efeddc fffefa dedccf 1f1f1f 645f47 644ac9 bcbab3 14710a',
        '282a36 343746 343746 424450 44475a f8f8f2 bec5dd bd93f9 6272a4 50fa7b',
        'ff79c6 bd93f9 8be9fd ff5555', 'solid', ('a3144d cb3a2a a34d14 846e15 14710a 036a96 644ac9', 'c43a8b ff5555 ffb86c f1fa8c 50fa7b 8be9fd bd93f9'),
        title={'color': _both('644ac9', 'd3b9f6')}, corners={'tiles': 16, 'dialog': 14}, gradient=_gradient('corner', 'fffbeb 282a36', 'e3dbf7 5a4587', 135),
        games={'size': 80, 'opacity': 70, 'tilt': 14, 'move': 'flip'},
        bar={'border': 2, 'border_color': _both('a3144d', 'ff79c6')}),
    'Nord': _scheme(
        'arctic ice blue cold north snow',
        'eceff4 e5e9f0 e5e9f0 f8f9fb d8dee9 2e3440 4c566a 4b6c96 81a1c1 5b8c4a',
        '2e3440 3b4252 3b4252 4c566a 434c5e eceff4 d8dee9 88c0d0 5e81ac a3be8c',
        'eceff4 81a1c1 8fbcbb 5e81ac', 'modern', ('bf616a 5e81ac 4b7f8f', 'bf616a 88c0d0 81a1c1 8fbcbb'),
        title={'color': _both('435d7e', 'bfdae4')}, corners={'tiles': 18, 'dialog': 14}, gradient=_gradient('straight', 'eceff4 2e3440', 'c3d7e6 435f7e', 180),
        games={'size': 88, 'opacity': 75, 'drop': 14, 'move': 'hop'}, bar={'back': 'screen', 'thickness': 108}),
    'Gruvbox': _scheme(
        'retro warm brown orange yellow',
        'fbf1c7 f2e5bc f2e5bc fdf9e4 ebdbb2 3c3836 665c54 af3a03 a89984 79740e',
        '282828 3c3836 3c3836 504945 504945 ebdbb2 c8b99b fabd2f 7c6f64 b8bb26',
        'fbf1c7 fe8019 fabd2f cc241d', 'retro', ('9d0006 9d0006 79740e af3a03 076678 8f3f71 427b58', 'cc241d fb4934 b8bb26 fabd2f 83a598 d3869b 8ec07c'),
        corners={'tiles': 8, 'dialog': 8}, title={'style': 'bold'}, games={'size': 92, 'width': 72, 'opacity': 80, 'move': 'stretch'},
        bar={'border': 4, 'border_color': _both('d65d0e', 'd65d0e')}),
    'Tokyo Night': _scheme(
        'city neon blue purple storm day',
        'e1e2e7 d0d5e3 d0d5e3 f1f2f6 c4c8da 343b58 4b5067 2959aa 8990b3 587539',
        '1a1b26 24283b 24283b 3b4261 292e42 c0caf5 a9b1d6 7aa2f7 565f89 9ece6a',
        '7dcfff bb9af7 f7768e 7aa2f7', 'glass', ('7847bd 2959aa 7847bd 007197 0c7a64', '9d5bd6 7aa2f7 bb9af7 7dcfff f7768e 9ece6a ff9e64'),
        title={'color': _both('2c5193', '8aabf7')}, corners={'tiles': 22, 'dialog': 16}, gradient=_gradient('waves', 'e1e2e7 1a1b26', 'cbbfe8 3d3a73', 160),
        games={'size': 80, 'opacity': 60, 'move': 'swing'}, layout={'bar_opacity': 80}, bar={'border': 2, 'border_color': _both('2959aa', '7aa2f7')}),
    'Rosé Pine': _scheme(
        'rose pink muted dawn soho soft',
        'faf4ed fffaf3 fffaf3 fffdfa f2e9e1 464261 625e7c b4637a 9893a5 286983',
        '191724 26233a 26233a 403d52 403d52 e0def4 aca9c4 ebbcba 6e6a86 9ccfd8',
        'ebbcba c4a7e7 f6c177 eb6f92', 'duotone', ('b4637a b4637a 286983 907aa9', 'b4637a ebbcba 9ccfd8 c4a7e7 f6c177'),
        title={'color': _both('82546f', 'ebbcba')}, corners={'tiles': 24, 'dialog': 18}, gradient=_gradient('glow', 'faf4ed 191724', 'f3d9d3 4a3350'),
        games={'size': 85, 'opacity': 70, 'move': 'bounce'}, bar={'border': 2, 'border_color': _both('d7827e', 'ebbcba')}),
    'Everforest': _scheme(
        'green forest nature trees leaves warm',
        'fdf6e3 f4f0d9 f4f0d9 fffbef efebd4 4f5b62 566365 5d7500 bdc3af 35a77c',
        '2d353b 3d484d 3d484d 4a5459 475258 d3c6aa d2c5aa a7c080 7a8478 83c092',
        'd3c6aa a7c080 dbbc7f 83c092', 'cozy', ('5d7500 5d7500 b8570f 2a8463 2b7ba6', '6d8a3c a7c080 e69875 83c092 7fbbb3 dbbc7f'),
        title={'color': _both('566831', 'bac392')}, corners={'tiles': 20, 'dialog': 16}, gradient=_gradient('sweep', 'fdf6e3 2d353b', 'd9e2b4 425240', 200),
        games={'size': 86, 'tilt': 8, 'drop': 8, 'move': 'hop'}, bar={'thickness': 112}),
    'Solarized': _scheme(
        'classic teal beige blue sun',
        'fdf6e3 eee8d5 eee8d5 fffcf2 eee8d5 073642 546b72 1f74b1 93a1a1 6b7a00',
        '002b36 073642 073642 0f4c5c 0b404d eee8d5 aeb6b1 2aa198 586e75 859900',
        'fdf6e3 2aa198 b58900 268bd2', 'geometric', ('dc322f 8a6800 cb4b16 d33682 6c71c4 1f7fc4 1d8078', 'dc322f b58900 e0683a e0559a 8288d8 268bd2 2aa198'),
        corners={'tiles': 12, 'dialog': 10}, games={'size': 84, 'opacity': 80}, bar={'back': 'screen', 'border': 2, 'border_color': _both('b58900', 'b58900')}),
    'One Dark': _scheme(
        'atom blue grey one light pro',
        'fafafa f0f0f1 f0f0f1 ffffff e5e5e6 383a42 636670 4078f2 a0a1a7 50a14f',
        '282c34 353b45 353b45 4b5263 3e4452 d7dae0 c1c6d0 61afef 5c6370 98c379',
        '61afef c678dd e5c07b e06c75', 'bold', ('e45649 e45649 986801 3f8a3e 0184bc 4078f2 a626a4', 'be5046 e06c75 d19a66 98c379 56b6c2 61afef c678dd'),
        title={'color': _both('3f6dd3', '61afef')}, corners={'tiles': 14, 'dialog': 12}, games={'opacity': 65, 'move': 'tumble'}, bar={'thickness': 96},
        columns={'style': 'grid', 'count': 4, 'rows': 3, 'size': 145}),
    'GitHub': _scheme(
        'code octo blue black white plain',
        'f6f8fa ffffff ffffff ffffff eaeef2 24292f 57606a 0969da 8c959f 1a7f37',
        '0d1117 161b22 161b22 30363d 21262d f0f6fc 98a0aa 58a6ff 484f58 3fb950',
        '79c0ff d2a8ff ffa657 1f6feb', 'formal', ('0969da 24292f', '1f6feb c9d1d9'),
        corners={'tiles': 12, 'dialog': 12}, games={'opacity': 60}, bar={'border': 1.5, 'border_color': _both('afb8c1', '30363d')},
        columns={'style': 'library', 'bar': 'top', 'size': 172}, buttons=TOP_BUTTONS),
    'Monokai': _scheme(
        'green pink yellow sublime classic',
        'faf4f2 ede7e5 ede7e5 fffdfc ded5d3 29242a 605b5f bf2f5e a59fa0 1c7d52',
        '272822 3e3d32 3e3d32 575649 49483e f8f8f2 cfcfc2 a6e22e 75715e a6e22e',
        'f92672 fd971f e6db74 66d9ef', 'everyday', ('c4265e c4265e b5570a 1c7d52 1c8ca8 7058be', 'c4265e ff5a92 fd971f e6db74 a6e22e 66d9ef ae81ff'),
        corners={'tiles': 10, 'dialog': 8}, title={'style': 'bold'}, games={'size': 82, 'width': 85, 'opacity': 75, 'tilt': 6, 'move': 'swing'},
        bar={'border': 3, 'border_color': _both('bf2f5e', 'f92672')}),
    'Night Owl': _scheme(
        'deep navy blue purple light owl',
        'fbfbfb f0f0f0 f0f0f0 ffffff d3e8f8 403f53 636277 994cc3 93a1a1 08916a',
        '011627 0b253a 0b253a 234d70 1d3b53 d6deeb adbccf 82aaff 5f7e97 22da6e',
        '82aaff c792ea f78c6c 21c7a8', 'thin', ('994cc3 994cc3 288ed7 0c969b', '7e57c2 82aaff c792ea 21c7a8 f78c6c'),
        title={'color': _both('8749ad', '82aaff')}, corners={'tiles': 26, 'dialog': 20}, gradient=_gradient('edges', 'fbfbfb 011627', 'd5e4f3 143c63'),
        games={'size': 75, 'opacity': 55, 'tilt': 12, 'drop': 10, 'move': 'spin'}, bar={'names': False}),
    "SynthWave '84": _scheme(
        'synthwave neon retro eighties pink cyan arcade sunset',
        'f4eefb fbf8ff fbf8ff ffffff e9defa 2a2139 62567c b0248c b3a2cf 128a5b',
        '262335 34294f 34294f 4d3d78 463465 ffffff c1bdde ff7edb 7a62a8 72f1b8',
        '36f9f6 ff7edb fede5d fe4450', 'arcade', ('b0248c b0248c 0a7f8c c2410c 7a3fc0', 'c23a9c ff7edb 36f9f6 fede5d 72f1b8 ff8b39'),
        title={'color': _both('a32484', 'ffa1e5')}, corners={'tiles': 4, 'dialog': 4}, gradient=_gradient('straight', 'f4eefb 241b2f', 'f7c9e6 7a2f7d', 180),
        games={'width': 80, 'opacity': 70, 'tilt': 10, 'move': 'flip'},
        bar={'thickness': 92, 'border': 3, 'border_color': _both('0a9fae', '36f9f6')},
        columns={'style': 'hero', 'side': 'right', 'size': 222}),
    'Kanagawa': _scheme(
        'japan wave ink lotus blue sea',
        'f2ecbc e5ddb0 e5ddb0 faf6da dcd5ac 43436c 5b5a66 4d699b a5a183 5c7540',
        '1f1f28 2a2a37 2a2a37 54546d 363646 dcd7ba d3cda8 7e9cd8 727169 98bb6c',
        'dcd7ba 7e9cd8 ffa066 957fb8', 'brush', ('c84053 4d699b b35b79 3b7a90 624c83', 'c34043 7e9cd8 d27e99 7fb4ca 957fb8 e6c384'),
        title={'color': _both('495b89', 'b2bcc8')}, corners={'tiles': 16, 'dialog': 12}, gradient=_gradient('waves', 'f2ecbc 1f1f28', 'c7d7e0 2d4f67', 170),
        games={'opacity': 80, 'drop': -10, 'move': 'hop'}, bar={'thickness': 104},
        columns={'style': 'strip', 'bar': 'bottom', 'size': 172}),
    'Flexoki': _scheme(
        'paper ink warm book reading',
        'fffcf0 f2f0e5 f2f0e5 fffefa e6e4d9 100f0f 666460 24837b b7b5ac 66800b',
        '100f0f 282726 282726 403e3c 343331 cecdc3 acaaa2 3aa99f 575653 879a39',
        'fffcf0 3aa99f d0a215 da702c', 'sharp', ('af3029 af3029 bc5215 66800b 24837b 205ea6 5e409d', 'af3029 d14d41 da702c d0a215 879a39 3aa99f 4385be'),
        title={'color': _both('248078', '3aa99f')}, corners={'tiles': 6, 'dialog': 6}, games={'width': 60, 'opacity': 85, 'move': 'stretch'}, bar={'names': False},
        columns={'style': 'library', 'size': 172}),
    'Ayu': _scheme(
        'orange yellow desert dunes sun sand mirage',
        'f8f9fa fcfcfc fcfcfc ffffff ebeef0 2f3438 5a6673 a6500a adaeb1 4a7a00',
        '0d1017 141821 141821 1e242f 2a313d d9d7ce 9aa3ad e6b450 5a6673 aad94c',
        'ffb454 f07178 d2a6ff 59c2ff', 'rounded', ('c2560c c2410c 2f7fb8 7a4fa8 4a7a00', 'c25e14 ffb454 59c2ff d2a6ff aad94c f07178 95e6cb'),
        picture=_picture('dunes', '5f7a96 a08a90 cf9a6a dcaa6c b98458 a06c4c 875842 6c4a40', 47),
        title={'color': _both('73441e', 'dad4c1')}, corners={'tiles': 18, 'dialog': 14}, games={'size': 86, 'opacity': 90, 'move': 'hop'}, layout={'bar_opacity': 85}),
    'Palenight': _scheme(
        'material purple night mountains moon stars lavender',
        'fafafa f0f0f5 f0f0f5 ffffff e3e3ee 292d3e 5b6080 7e57c2 a6accd 3f7a2a',
        '292d3e 31364a 31364a 444a66 444267 eeffff b4bbdc c792ea 676e95 c3e88d',
        'c792ea 82aaff 89ddff ffcb6b', 'duotone', ('7e57c2 7e57c2 2f62c0 b0305a 1f7a86', '7e57c2 c792ea 82aaff 89ddff c3e88d ffcb6b f78c6c'),
        picture=_picture('peaks', '4a4f78 6d6aa0 a487b8 b4acd0 7f78a8 665f92 504d7a 3f4066', 53, 4),
        title={'color': _both('3d375e', 'edfbfe')}, corners={'tiles': 20, 'dialog': 16}, games={'size': 84, 'opacity': 85, 'move': 'swing'}, layout={'bar_opacity': 85}),
    'Cobalt2': _scheme(
        'blue yellow ocean sea waves wes bos',
        'f3f8fd e4eef8 e4eef8 ffffff cfe2f4 122738 3f5870 0050a4 8fb0cc 1c7a1c',
        '193549 15232d 1f4662 26587c 185294 ffffff b4cfe6 ffc600 4d7ea3 3ad900',
        'ffc600 ff9d00 ff628c 0088ff', 'bold', ('0050a4 0050a4 b83a62 8a5a00', '0068c4 ffc600 ff9d00 80fcff ff628c'),
        picture=_picture('sea', '5f9cc8 8fb8cc 4a8fc0 3a7cb4 2f6aa2 28598c 234a74', 56, 3),
        corners={'tiles': 14, 'dialog': 12}, title={'color': _both('032b53', 'fffefa'), 'style': 'bold'}, games={'opacity': 85, 'drop': 10, 'move': 'hop'},
        bar={'border': 2, 'border_color': _both('0050a4', 'ffc600')}, layout={'bar_opacity': 90},
        stage={'style': 'pills', 'band': _both('d3e4f2', '122738')}),
    'Horizon': _scheme(
        'sunset sun red pink orange warm bright',
        'fdf0ed fadad1 fadad1 fff8f6 f9cbbe 1c1e26 6a4a4c b01f45 c9a49a 0f7a52',
        '1c1e26 232530 2e303e 3c3f52 3f3545 f0e4e2 b9b3bd fab795 6c6f93 29d398',
        'fab795 e95678 b877db 26bbd9', 'modern', ('c2305a c2305a a8501c 1573a0 7a3fa0', 'c43a5c fab795 ec6a88 59e1e3 f075b5 fac29a'),
        picture=_picture('sunset', '5f4a78 9a5480 cf6678 d08468 dc9c78 e0687c 8a5478 4f4468', 51),
        title={'color': _both('721f38', 'f4d1c1')}, corners={'tiles': 22, 'dialog': 18}, games={'size': 85, 'opacity': 85, 'move': 'spin'}, layout={'bar_opacity': 85}),
    'Oxocarbon': _scheme(
        'carbon ibm city night neon skyline pink blue black',
        'ffffff f2f4f8 f2f4f8 ffffff dde1e6 161616 525252 0f62fe a2a9b0 19803a',
        '161616 262626 262626 393939 393939 f2f4f8 b6bcc4 ff7eb6 6f6f6f 42be65',
        'ee5396 be95ff 33b1ff 3ddbd9', 'geometric', ('0f62fe d02670 0f62fe 8a3ffc 007d79', 'd02670 ff7eb6 78a9ff be95ff 3ddbd9 42be65'),
        picture=_picture('city', '4a4668 7a5a90 b8688c d87a9c 6e5f8c 544c74 403e5c 78a9ff ff7eb6 3ddbd9 e8b8a0', 45, 2),
        title={'color': _both('142b56', 'f9b7d5')}, corners={'tiles': 4, 'dialog': 4}, games={'size': 86, 'width': 80, 'opacity': 85, 'move': 'flip'},
        bar={'back': 'screen', 'thickness': 100}, layout={'bar_opacity': 80},
        dock=D.PRESETS['Four large']),
    'Poimandres': _scheme(
        'northern lights aurora mint teal green night pmndrs',
        'f2f7fb e3ecf4 e3ecf4 fcfeff d3e0ec 1b1e28 506477 1c6e60 a6b4c8 1c7a5c',
        '1b1e28 252b37 303340 41475a 3a4254 e4f0fb afb6d4 5de4c7 506477 5de4c7',
        '5de4c7 add7ff fcc5e9 5fb3a1', 'thin', ('1c6e60 1c6e60 2f6796 a83a78', '3f8f80 5de4c7 add7ff 89ddff fffac2 fcc5e9'),
        picture=_picture('aurora', '3c4668 4f6484 c8d8e8 4fb8a4 5c9cc0 9a7cb8 3f5064 35405a', 61, 5),
        title={'color': _both('1b3236', '64e5ca')}, corners={'tiles': 24, 'dialog': 18}, games={'size': 82, 'opacity': 80, 'tilt': 8, 'move': 'bounce'},
        bar={'border': 1.5, 'border_color': _both('5fb3a1', '5fb3a1')}, layout={'bar_opacity': 80}),
    'Iceberg': _scheme(
        'ice blue cold arctic calm grey',
        'e8e9ec dcdfe7 dcdfe7 f7f8fa cad0de 262a3f 515772 2d539e 9fa7bd 4c6e2a',
        '161821 1e2132 1e2132 2e334a 3a4260 d2d4de abb1c5 89b8c2 6b7089 b4be82',
        'c6c8d1 89b8c2 84a0c6 a093c7', 'paper', ('2d539e 2d539e 2f6f8c 7759b4 a8303c', '3f6296 84a0c6 89b8c2 a093c7 b4be82 e2a478'),
        picture=_picture('icebergs', '5a6c94 7486a8 8f9db4 5f86a4 3f5a80 9fb4c4 6f8cae', 43),
        title={'color': _both('2b4782', 'cdd2dc')}, corners={'tiles': 10, 'dialog': 10}, games={'size': 88, 'opacity': 85, 'move': 'stretch'}, layout={'bar_opacity': 85}),
    'Zenburn': _scheme(
        'forest trees fog green low contrast calm warm grey',
        'f4f1e4 e8e5d4 e8e5d4 fcfaf2 dcdfcb 333333 5c5f54 3f6b45 a9ab98 3c7a3c',
        '2f312f 3f3f3f 3f3f3f 555555 4f5a4f dcdccc cdcfbe f0dfaf 7f8f7f 9fd09f',
        'f0dfaf dfaf8f 8fb28f 8cd0d3', 'onecut', ('4f7a55 4f7a55 8c5a2c 2f7078 9a4a4a', '5f7f5f f0dfaf dfaf8f 8cd0d3 dca3a3 ccdc90'),
        picture=_picture('forest', '5a7472 768a7c 8f967c b0a67e 82987f 667f68 4f6a56 3f5548', 45, 2),
        title={'color': _both('39503c', 'f0dfaf')}, corners={'tiles': 16, 'dialog': 14}, games={'size': 87, 'opacity': 90, 'drop': 6, 'move': 'swing'}, layout={'bar_opacity': 90}),
    'Shades of Purple': _scheme(
        'violet yellow triangles low poly crystal gem',
        'f6f4ff ebe7fb ebe7fb ffffff dcd5f7 1e1e3f 5a5488 4d21fc a599e9 1c7a1c',
        '2d2b55 1e1e3f 222244 3c3a70 43407c ffffff b8aef0 fad000 6a62a8 3ad900',
        'fad000 ff9d00 fb94ff 6943ff', 'paper', ('4d21fc 4d21fc b03060 8a5a00 1a6f8a', '6943ff fad000 ff9d00 9effff fb94ff a5ff90 ff628c'),
        picture=_picture('crystal', '4a3a94 6146ac 7a52b8 9a5eb0 b0708c b0885c', 60, 2),
        title={'color': _both('211e49', 'fef2b8')},
        corners={'tiles': 10, 'dialog': 10}, games={'opacity': 90, 'tilt': 6, 'move': 'tumble'}, layout={'bar_opacity': 85},
        stage={'style': 'diamonds', 'games': 7}),
    'Andromeda': _scheme(
        'galaxy space stars spiral cyan pink yellow',
        'f5f4f7 e9e7ed e9e7ed ffffff dcd8e4 23262e 5c5766 00736a a9a3b2 2f7a1c',
        '23262e 1a1c22 2b2e38 373941 4f4355 e8e3ea bab4be 00e8c6 746f77 96e072',
        '00e8c6 7cb7ff ff00aa ffe66d', 'space', ('00736a b0187a 00736a 2f62b0 a0480c', '0a8a78 00e8c6 ffe66d ff6fc0 7cb7ff 96e072 ff9f2e'),
        picture=_picture('galaxy', '3a3c52 453f60 c4c4d4 9460a8 4f90a8 d0a890', 55),
        title={'color': _both('212a31', '00e8c6')},
        corners={'tiles': 22, 'dialog': 16}, games={'size': 82, 'opacity': 85, 'move': 'spin'}, layout={'bar_opacity': 80}),
    'Vesper': _scheme(
        'orange peach mint black minimal map mountains lines topographic',
        'faf8f5 f0ece6 f0ece6 ffffff e6dfd5 161616 5c5852 9c4a10 b0a89c 0c7a5a',
        '101010 1c1c1c 1c1c1c 282828 343434 ffffff a8a8a8 ffc799 505050 99ffe4',
        'ffc799 99ffe4 ff8080 ffcfa8', 'thin', ('9c4a10 9c4a10 0c7a5a b03038', 'a85c28 ffc799 99ffe4 ff8080'),
        picture=_picture('contours', '4c4844 57504a 655a50 746556 84705c d0a078', 65, 3),
        title={'color': _both('281d15', 'fff5ed')},
        corners={'tiles': 8, 'dialog': 8}, games={'opacity': 80}, bar={'names': False}, layout={'bar_opacity': 70},
        columns={'style': 'shelf', 'size': 236}, buttons=['settings', 'album', 'power']),
    'Everblush': _scheme(
        'green leaves jungle plants monstera teal nature',
        'f1f6f3 e2ebe6 e2ebe6 fbfdfc d2dfd8 141b1e 4a5a56 2a6a34 9db0a6 1f7a30',
        '141b1e 232a2d 232a2d 2d3437 404749 e4e8e6 b3b9b8 8ccf7e 5a6b68 8ccf7e',
        '8ccf7e 6cbfbf e5c76b 67b0e8', 'everyday', ('2a6a34 2a6a34 1f6a78 8a5a10 a83a48', '4a8a50 8ccf7e 6cbfbf e5c76b 67b0e8 c47fd5 e57474'),
        picture=_picture('leaves', '557f72 3c6458 8a9c70 3f6f62 4f8068 356050', 65),
        title={'color': _both('162220', 'd0e2cf')},
        corners={'tiles': 26, 'dialog': 20}, games={'opacity': 90, 'tilt': 5, 'move': 'swing'}, layout={'bar_opacity': 85},
        columns={'style': 'front', 'bar': 'bottom', 'size': 200}),
    'Deep Space': _scheme(
        'planet saturn ring stars rocket galaxy universe purple',
        'f3f1fa e6e2f2 e6e2f2 fdfcff d6d0ea 1c1a30 57527a 5a3fa8 a49cc4 2a7a3a',
        '12122a 1e1c3c 1e1c3c 2e2b54 3a3668 eceafa b2aed4 e0b080 625c96 7ed6a0',
        'e0b080 a07ad0 6fa0d8 ece6d0', 'space', ('5a3fa8 5a3fa8 96480c 2f62a8 a02f68', '7a5ac0 e0b080 a8c4f0 d0a0e8 f0d8a0 8fd8d0'),
        picture=_picture('planets', '343760 42396a 503f74 7a5a9c c8c8e0 b07a5c 8a5470 a89a86 6f86a8', 44),
        title={'color': _both('302656', 'e3be9b')},
        corners={'tiles': 28, 'dialog': 20}, games={'opacity': 85, 'move': 'spin'}, layout={'bar_opacity': 80},
        columns={'style': 'hero', 'size': 222}),
    'Deep Sea': _scheme(
        'ocean underwater fish reef coral blue teal anchor ship',
        'eff7f9 dcebef dcebef fafdfe c8dfe6 0f2a38 40606e 0a5a78 90b0bc 1a7a50',
        '0c2230 14303f 14303f 1f4354 28546a e4f2f6 abc7d1 ffb088 4a7486 6fe0b0',
        'ffb088 7fd8e0 3a90b0 f4e0b0', 'sea', ('0a5a78 0a5a78 a8451c 1a7050 7a4a9c', '1f7f9c ffb088 7fd8e0 f4e0b0 8fc0f0 6fe0b0'),
        picture=_picture('reef', '5c97a8 38789a 2c5a78 8cbcc4 34606f 2c4f64 c08a5c', 59),
        title={'color': _both('0c475e', 'e9e5e0')}, corners={'tiles': 24, 'dialog': 18}, games={'size': 86, 'opacity': 90, 'drop': 8, 'move': 'swing'}, layout={'bar_opacity': 80}),
    'Sakura': _scheme(
        'cherry blossom pink japan spring flowers mountain fuji',
        'fdf3f6 f9e3ea f9e3ea fffafb f3d2dd 3a2430 74525f a82e5c cfa4b2 3a7a3a',
        '241a28 33253a 33253a 463450 54405e f8e8ee ccb0c0 ffa8c4 7c6280 9cd89c',
        'ffc0d4 e87ca0 f4e0b0 b088c0', 'cozy', ('b83a68 a82e5c 8a4a7a 96500c 3a6f4a', 'c0507c ffa8c4 f4d090 d0a8e8 a8d8b0'),
        picture=_picture('blossom', '6f7fa8 9a86a8 b48c9c 626c94 a8a4bc 54424c c4809a b06a88 c8a070', 55),
        title={'color': _both('432534', 'f9e2eb')},
        corners={'tiles': 30, 'dialog': 22}, games={'opacity': 90, 'move': 'bounce'}, layout={'bar_opacity': 85},
        columns={'style': 'library', 'bar': 'top', 'size': 172}, buttons=TOP_BUTTONS),
    'Outrun': _scheme(
        'eighties retro grid sunset neon car vaporwave arcade pink cyan',
        'faf0f8 f1dff0 f1dff0 fffaff e6cbe6 2a1440 6a4a7c a01c80 bf9cc4 1a7a5a',
        '1a1030 2a1a48 2a1a48 3e2864 4c3278 ffffff c4aee0 ff8ad8 7a58a8 5af0c0',
        'ffb040 ff4fa0 50e0f0 a050f0', 'retro', ('a01c80 a01c80 0a6f80 b0481c 6a3cb0', 'c03090 ff8ad8 50e0f0 ffc060 b090ff'),
        picture=_picture('grid', '3a2f66 6c3a7a a04e78 c06660 c89860 3c2c5c 4fa4b4', 54),
        corners={'tiles': 6, 'dialog': 6}, title={'color': _both('37113e', 'ffcdee'), 'style': 'slanted'}, games={'width': 85, 'opacity': 90, 'move': 'flip'},
        bar={'back': 'screen', 'border': 2, 'border_color': _both('a01c80', '50e0f0')}, layout={'bar_opacity': 80},
        columns={'style': 'shelf', 'bar': 'bottom', 'size': 216}),
    'Autumn': _scheme(
        'fall leaves trees orange red brown warm hills cozy',
        'fbf5ec f2e7d6 f2e7d6 fffcf7 e8d6bc 3a2818 6c5440 a03c14 c0a486 4a701c',
        '261c14 36281c 36281c 4a3828 5a4430 f6ead8 cab498 ffa860 80664c b0d070',
        'ffa860 d85838 f0d080 8a9c40', 'cozy', ('a03c14 a03c14 8a5a0c 4f6a1c 9c2f3c', 'b85424 ffa860 f0d080 b8d070 f09080'),
        picture=_picture('hills', '6f8298 a09488 b0906c b89468 7e7254 6e5a40 5a4a3a b0683a a85438 b08444 8c7038', 57, 3),
        title={'color': _both('4f220f', 'f8dfc4')},
        corners={'tiles': 18, 'dialog': 14}, games={'opacity': 92, 'tilt': 4, 'move': 'hop'}, layout={'bar_opacity': 88},
        columns={'style': 'shelf', 'bar': 'top', 'size': 216}, buttons=TOP_BUTTONS),
    'Snowfall': _scheme(
        'winter snow christmas cold night cabin trees blue white',
        'f4f7fc e6ecf6 e6ecf6 ffffff d6e0f0 1c2840 4c5c7c 2a56a0 a4b2cc 1f7a4a',
        '141c30 202a44 202a44 2e3a5a 3a486c f0f4fc b4c0d8 a8ccff 5c6c90 90dca8',
        'ffffff a8ccff f0c888 6c90d0', 'duotone', ('2a56a0 2a56a0 a03038 1f6f5a', '4a74b8 a8ccff f0c888 90dca8 f0a0a0'),
        picture=_picture('snow', '3f4d74 52648e 7080a4 a8b0c8 74849f 8490ae 909cb8 3a4c5c c89c64', 58),
        title={'color': _both('1f3254', 'a8ccff')},
        corners={'tiles': 22, 'dialog': 16}, games={'size': 86, 'opacity': 90, 'drop': 6, 'move': 'bounce'}, layout={'bar_opacity': 85}),
    'Seigaiha': _scheme(
        'japanese waves pattern indigo blue traditional sea',
        'f3f5f9 e4e9f1 e4e9f1 fdfdfe d2dbe9 18243c 4a5878 26488c a0aec6 2a704a',
        '121c30 1c2a46 1c2a46 2a3c60 344a74 eef2f8 aebcd4 f0b8a0 586c94 90d0a8',
        'f0f0f0 5a80c0 f0b8a0 26488c', 'brush', ('26488c 26488c a83c34', '3a62a8 eef2f8 f0b8a0'),
        picture=_picture('scales', '3f5a86 34507c 4a6a98 3c5a88 7088ac', 64),
        title={'color': _both('1b2c4d', 'efdbd5')},
        corners={'tiles': 12, 'dialog': 10}, games={'size': 88, 'opacity': 92, 'move': 'stretch'}, bar={'back': 'screen'}, layout={'bar_opacity': 90}),
    'Aurora': _scheme(
        'northern lights green violet night sky polar',
        'f0f8f5 dfeee8 dfeee8 fafefc cce4da 10282a 40605c 0a6650 94b8ac 1a7a44',
        '0c1a24 162a36 162a36 223c4a 2c4c5c e6f6f0 a4c4bc 7cf0b0 4c7078 7cf0b0',
        '7cf0b0 50b0c0 a080e0 d0f8e0', 'glass', ('0a6650 0a6650 6a3ca8 1a5f8c', '1f8a68 7cf0b0 c0a0ff 80d8f0'),
        picture=_picture('aurora', '2f4460 3f5a70 c0d8d8 52b088 4a98a0 7c6cb0 34505c 2c4250', 57, 9),
        title={'color': _both('0f2b2c', '7cf0b0')},
        corners={'tiles': 26, 'dialog': 20}, games={'opacity': 85, 'move': 'swing'}, layout={'bar_opacity': 65},
        columns={'style': 'front', 'side': 'right', 'size': 206}),
    'Osaka Jade': _scheme(
        'omarchy hyprland green japan city night rooftops power lines teal',
        'f4f6e8 e6ecd8 e6ecd8 fcfdf5 d3e0c8 14281e 4a6254 1c6a44 a4b8a4 1c6a44',
        '111c18 1c2e26 1c2e26 2a4236 23372b f6f5dd c1c497 71ceb0 53685b 9eebb3',
        '71ceb0 549e6a d7c995 2dd5b7', 'modern', ('1c6a44 1c6a44 7a5a10 a03c74 1c6470', '3c7f5c 71ceb0 e5c736 d2689c acd4cf 63b07a'),
        picture=_picture('rooftops', '17443a 1f6a54 3f9a78 1c5c4a 1a4f41 153f35 0e241f d0c070', 47),
        title={'color': _both('142b20', 'ccede3')},
        corners={'tiles': 12, 'dialog': 10}, games={'opacity': 90, 'move': 'swing'}, bar={'border': 2, 'border_color': _both('549e6a', '549e6a')}, layout={'bar_opacity': 88},
        stage={'style': 'panel', 'panel': _both('c6dcc0', '16382b'), 'band': _both('dce6d0', '10231c'), 'move': {'band': [0, -120]}}),
    'Miasma': _scheme(
        'omarchy fog swamp trees marsh earthy green brown muted forest',
        'f2f0e4 e4e1d0 e4e1d0 fbfaf3 d6d2bc 2a2a22 5a584a 56602c acaa94 3f6a3f',
        '222222 2e2e2c 2e2e2c 42423e 383838 d7d7c4 b0b09c c9a554 666666 8fb78f',
        'c9a554 78824b bb7744 5f875f', 'cozy', ('56602c 56602c 8a4a1c 3f6a3f 7a5a14', '78824b c9a554 d08a58 8fb78f b8c07c'),
        picture=_picture('marsh', '5a5c4c 74705a 9a9070 5c6050 45493c 2c2f28', 48),
        title={'color': _both('2b2b22', 'd1c294')},
        corners={'tiles': 16, 'dialog': 12}, games={'size': 87, 'opacity': 90, 'drop': 6, 'move': 'swing'}, layout={'bar_opacity': 88}),
    'Ristretto': _scheme(
        'omarchy monokai pro coffee brown retro stripes seventies orange cream',
        'faf4ef f0e5dc f0e5dc fffcfa e6d5c8 2c2525 665656 a8401c c0a898 3f7022',
        '2c2525 3a3030 3a3030 524444 483a3a fff1f3 c3b7b8 f38d70 72696a adda78',
        'f38d70 f9cc6c fd6883 a8a9eb', 'retro', ('a8401c a8401c a83048 8a5a00 3f7022', 'c05a3c f38d70 f9cc6c fd6883 adda78 85dacc a8a9eb'),
        picture=_picture('stripes', '4a3c3a 3c3030 8a4a40 b8604c d08458 d8a860 a8a070', 51),
        title={'color': _both('3b2824', 'feecec')},
        corners={'tiles': 14, 'dialog': 12}, games={'size': 86, 'opacity': 95, 'move': 'stretch'}, bar={'border': 3, 'border_color': _both('a8401c', 'f38d70')}, layout={'bar_opacity': 92}),
    'Ethereal': _scheme(
        'omarchy clouds moon night blue peach dream sky soft',
        'faf4ee eceaf4 eceaf4 fffdfb dcdcf0 141a3a 50587c 4a50b0 a8acd0 3f6a48',
        '060b1e 131a3a 131a3a 283158 252e56 ffcead c9b8a6 a3a8f0 6d7db6 a8c4aa',
        'ffcead 7d82d9 c89dc1 a3bfd1', 'oneline', ('4a50b0 4a50b0 a0481c 8a4080 2c6080', '6468c0 ffcead a3bfd1 c89dc1 f7dc9c a8c4aa'),
        picture=_picture('above', '20285a 3c4484 7d72b0 e8cca8 dcd0e8 6a68a8 5a5c9c 484c88 383e74', 41),
        title={'color': _both('303676', 'f7cbb3')},
        corners={'tiles': 28, 'dialog': 22}, games={'size': 84, 'opacity': 88, 'move': 'bounce'}, layout={'bar_opacity': 78}),
    'Hackerman': _scheme(
        'omarchy matrix green terminal code rain hacker cyber neon',
        'eff8f3 dcefe5 dcefe5 fafefc c8e4d5 0b1c16 3c5c50 0c6a3c 98bcaa 0c6a3c',
        '0b0c16 151828 151828 2a2f48 1f253a ddf7ff b5c5db 82fb9c 4a5478 4fe88f',
        '82fb9c 50f7d4 829dd4 26a269', 'pixel', ('0c6a3c 0c6a3c 0c6470', '1f8a50 82fb9c 7cf8f7'),
        picture=_picture('code', '141c28 182430 2a6a58 50c088 b8ecd0', 36),
        title={'color': _both('0b2018', '82fb9c')},
        corners={'tiles': 0, 'dialog': 0}, games={'opacity': 90, 'move': 'flip'}, bar={'back': 'screen', 'border': 2, 'border_color': _both('26a269', '26a269')}, layout={'bar_opacity': 88},
        columns={'style': 'library', 'bar': 'top', 'size': 172}, buttons=TOP_BUTTONS),
    'Matte Black': _scheme(
        'omarchy minimal dark grey orange amber paper stealth',
        'f4f3f1 e8e6e2 e8e6e2 fdfdfc dcd9d3 1c1a18 5a5650 9a4e00 b0aca4 4a6a1c',
        '121212 1e1e1e 1e1e1e 333333 2a2a2a eaeaea a8a8ab f59e0b 555555 9cc45c',
        'f59e0b e68e0d ffc107 d35f5f', 'formal', ('9a4e00 1c1a18', 'b86a08 eaeaea f59e0b eaeaea'),
        picture=_picture('sheets', '262422 34302c 2c2927 3a3430 302c29 28231f e08a20', 40),
        title={'color': _both('221d17', 'f3ad38')},
        corners={'tiles': 10, 'dialog': 10}, games={'size': 87, 'opacity': 85, 'move': 'stretch'}, layout={'bar_opacity': 88}),
    'Nightfox': _scheme(
        'fox moon night forest blue neovim dayfox dawn animal',
        'f6f2ee ebe3da ebe3da fdfbf9 e7d2be 3d2b5a 64567a 2848a9 b0a89e 396847',
        '192330 212e3f 212e3f 39506d 2b3b51 e4e4e5 c1c2c3 86abdc 71839b 81b29a',
        'f4a261 719cd6 dbc074 63cdcf', 'modern', ('2848a9 a5222f 2848a9 6e33ce 287980 ac5402', '4a72ac dbc074 86abdc e8899c baa1e2 7ad5d6 a0ccb0'),
        picture=_picture('fox', '22304c 34507c 54729c a8a494 c0c8d8 3a5680 2c4266 1e2c46 a05a44 c0b4ac', 42),
        title={'color': _both('343069', 'c2d0e2')},
        corners={'tiles': 20, 'dialog': 16}, games={'opacity': 92, 'move': 'hop'}, layout={'bar_opacity': 85},
        stage={'style': 'free', 'size': 165, 'games': _grid(-480, 130, 3, 2, 192, 215), 'launcher': [100, -85],
                              'places': _line(BUTTONS, -512, -235, 88, 0)}, buttons=BUTTONS),
    'Carbonfox': _scheme(
        'fox carbon black circuit board chip hardware pink blue tech',
        'f4f4f6 e6e6ea e6e6ea fdfdfe d8d8e0 1c1c22 56565f 2a5cb8 a8a8b4 1a7040',
        '161616 252525 252525 353535 2a2a2a f2f4f8 b6b8bb 78a9ff 535353 46c880',
        'ee5396 be95ff 33b1ff 08bdba', 'sharp', ('b8246a 2a5cb8 b8246a 7038c0 0c6a70', 'c43878 78a9ff f16da6 c8a5ff 2dc7c4 46c880'),
        picture=_picture('circuit', '24262c 2c2f38 48505f 5a6a88 8a9cc0 d85a94', 38),
        title={'color': _both('1d1f29', 'c6d9fb')},
        corners={'tiles': 6, 'dialog': 6}, games={'size': 86, 'opacity': 90, 'move': 'flip'}, bar={'back': 'screen', 'border': 1.5, 'border_color': _both('8a9cc0', '535f78')}, layout={'bar_opacity': 88},
        dock={**D.PRESETS['Left side'], 'size': 130.0, 'large': 206.0, 'games_x': -90.0}),
    'Eldritch': _scheme(
        'cthulhu lovecraft tentacles octopus horror sea monster green purple neon',
        'f3f6fb e3e7f3 e3e7f3 fcfdfe d2d8ec 1c1e34 505678 0c6a48 a4acd0 0c6a48',
        '212337 292e42 292e42 414868 3b4261 ebfafa b0b9dc 37f499 7081d0 37f499',
        '37f499 04d1f9 a48cf2 f265b5', 'monsters', ('0c6a48 0c6a48 5c3cb8 0c6484 a82878', '158a5c 37f499 a48cf2 04d1f9 f265b5 f7c67f f1fc79'),
        picture=_picture('tentacles', '1c2444 2c3a68 4a6494 a8d0b0 c0d0e8 2c5474 1c3450 28264c 6a58a0 58b0a0', 47),
        title={'color': _both('163337', 'e2faf5')},
        corners={'tiles': 18, 'dialog': 14}, games={'opacity': 90, 'tilt': 6, 'move': 'swing'}, layout={'bar_opacity': 85},
        stage={'style': 'free', 'size': 180, 'games': [[-480, 40], [-275, 40], [320, 40], [525, 40]], 'launcher': [24, 80],
                              'places': _line(BUTTONS, -264, -200, 88, 0)}, buttons=BUTTONS),
    'Cyberdream': _scheme(
        'cyber futuristic neon hexagon black bright cyan magenta transparent',
        'ffffff eaeaea eaeaea ffffff dcdee2 16181a 50565e 0057d1 acacac 00700a',
        '16181a 1e2124 1e2124 3c4048 2e3238 ffffff b0b6c0 5ef1ff 7b8496 5eff6c',
        '5ef1ff 5ea1ff bd5eff ff5ef1', 'geometric', ('0057d1 0057d1 a800a0 7a18c8 006a74 b01000', '2a68c8 5ef1ff ff7ef4 5eff6c ffbd5e d08cff f1ff5e'),
        picture=_picture('hexagons', '26282e 343840 444a58 5a90d8 a85cc8 58c0c8', 57),
        title={'color': _both('16191c', '5ef1ff')},
        corners={'tiles': 14, 'dialog': 12}, games={'size': 84, 'opacity': 88, 'move': 'spin'}, bar={'border': 2, 'border_color': _both('0057d1', '5ea1ff')}, layout={'bar_opacity': 80}),
    'Melange': _scheme(
        'warm desert canyon mesa brown sand cactus soft earth',
        'f1f1f1 e9e1db e9e1db fbfaf9 dfd0c4 34281f 6b5648 a04a00 a98a78 3a684a',
        '292522 34302c 34302c 4c4540 403a36 ece1d7 c9b19b e49b5d 867462 85b695',
        'e49b5d ebc06d d47766 a3a9ce', 'everyday', ('a04a00 a04a00 8a5a00 3a684a 465aa4 904180', 'a8602c e49b5d ebc06d e88878 85b695 a3a9ce cf9bc2'),
        picture=_picture('canyon', '5c6c84 94786c a8805c b0946c 94645c 84564a 6c443c 4a302c', 46),
        title={'color': _both('6f3a0e', 'eacdb3')},
        corners={'tiles': 18, 'dialog': 14}, games={'size': 87, 'opacity': 92, 'move': 'hop'}, layout={'bar_opacity': 88}),
    'Challenger Deep': _scheme(
        'ocean trench jellyfish deep sea purple blue bright underwater',
        'f5f7fb e4e9f3 e4e9f3 fdfdfe d3dbec 1e1c31 545670 5a34c8 a6b3cc 1c7048',
        '1e1c31 2a2842 2a2842 454368 3a3858 cbe3e7 a9b7ce 91ddff 565575 95ffa4',
        '63f2f1 906cff ff8080 ffe9aa', 'sea', ('5a34c8 5a34c8 0c6484 a83448 1c7048', '7450d8 91ddff c9a1f1 ffb378 aaffe4 ffe9aa ff9a9a'),
        picture=_picture('jellyfish', '3a4478 2c3262 242850 88b8d8 8a70d0 c878b8 58b0c0', 53),
        title={'color': _both('281d4f', 'a0e2ff')},
        corners={'tiles': 24, 'dialog': 18}, games={'opacity': 90, 'drop': 8, 'move': 'swing'}, layout={'bar_opacity': 80},
        stage={'style': 'ledge', 'band': _both('d3d5ea', '1b1836')}),
    'Fairyfloss': _scheme(
        'cotton candy pastel pink purple mint soap bubbles cute sweet',
        'fdf6fb f3e6f2 f3e6f2 fffcfe e8d4ea 3c3452 64597e 8a2c78 c8b0cc 1c6a4c',
        '443f5c 524c6e 524c6e 685f8c 625a84 f8f8f2 e8e2ed ffb8d1 8077a8 c2ffdf',
        'ffb8d1 c5a3ff c2ffdf ffea00', 'cute', ('8a2c78 8a2c78 5c3cb0 1c6a5c a8325c', 'a04c90 ffb8d1 c2ffdf d9c4ff fff08c'),
        picture=_picture('bubbles', '60587c 745f88 86668a a86c8c 6c9c8c 7c6ca8 bcb4bc', 49),
        title={'color': _both('613064', 'f8f5f0')},
        corners={'tiles': 34, 'dialog': 26}, games={'opacity': 92, 'move': 'bounce'}, bar={'border': 3, 'border_color': _both('c5a3ff', 'c5a3ff')}, layout={'bar_opacity': 82},
        columns={'style': 'round', 'count': 3, 'rows': 2, 'bar': 'bottom', 'size': 220}),
    'Firewatch': _scheme(
        'lookout tower forest sunset fire orange mountains wallpaper pine evening',
        'fbf4ee f3e5da f3e5da fffcfa ecd3c2 2c2028 6a5058 a83c0c c8a898 2c6c44',
        '1e2027 2a2d36 2a2d36 424752 2f363e e6e5ff b2b6c9 f0a070 585f6d 5ab977',
        'f0a070 d95360 dfb563 44a8b6', 'solid', ('a83c0c a83c0c a82c44 7a5600 1c6470', 'c4501c f0a070 dfb563 f08088 6cc4d0 7cd094'),
        picture=_picture('lookout', '44446c 845468 ac6850 b4844c c0a068 a06450 844c44 643a38 442830 2c2028 d0a058', 49),
        title={'color': _both('322127', 'e8d9e7')},
        corners={'tiles': 16, 'dialog': 12}, games={'opacity': 92, 'move': 'swing'}, layout={'bar_opacity': 88},
        stage={'style': 'free', 'size': 170, 'games': _grid(-480, 110, 3, 2, 196, 230), 'launcher': [388, -120],
                              'places': _line(['news', 'shop', 'album', 'controllers', 'settings', 'power'], 520, 180, 0, -72)},
        buttons=['news', 'shop', 'album', 'controllers', 'settings', 'power']),
    'Decay': _scheme(
        'decaycs lake mountains moon night blue pastel calm reflection',
        'f1f4f9 e2e8f1 e2e8f1 fcfdfe d2dbea 1c2438 505c78 2c5cb0 a4b0c8 24704c',
        '101419 1a1e23 1a1e23 303640 242931 d0d8e4 9aa6b8 94b4ef 4d5768 78dba9',
        '94b4ef c7a5e5 f9c9cb 91cedf', 'duotone', ('2c5cb0 2c5cb0 6a3ca0 a83450 1c6c74', '4c74bc 94b4ef d4b4f0 f6c9d4 91cedf 8fd8b0 f6e4b6'),
        picture=_picture('lake', '222a48 3c4a78 7884ac d4d4dc c8d0e4 5c6c9c 48547f 363f64 20273f', 47),
        title={'color': _both('182744', 'd0d8e4')},
        corners={'tiles': 22, 'dialog': 16}, games={'opacity': 90, 'move': 'bounce'}, layout={'bar_opacity': 85},
        stage={'style': 'ledge', 'games': 5, 'band': _both('d3dbe8', '131a22')}),
    'Aura': _scheme(
        'purple green orbit planets rings dark star black hole neon',
        'f6f4fb e8e4f4 e8e4f4 fdfcff dad2f0 1c1830 585070 6a34d0 b0a4d0 0c6c54',
        '15141b 211f2c 211f2c 34313f 3d375e edecee b0adb8 a992ff 6d6d6d 61ffca',
        'a277ff 61ffca ffca85 ff6767', 'space', ('6a34d0 6a34d0 0c6c54 9a5000 b02840', '8058d8 b79cff 61ffca ffca85 ff8a8a'),
        picture=_picture('orbits', '1c1a2c 28243c a078f0 60d0b0 e8b080 e87080 dcd8e8', 50),
        title={'color': _both('231a3d', 'dcd6f2')},
        corners={'tiles': 26, 'dialog': 20}, games={'opacity': 88, 'move': 'spin'}, layout={'bar_opacity': 80},
        columns={'style': 'round', 'count': 3, 'rows': 2, 'side': 'right', 'size': 224}),
    'Pixel Meadow': _scheme(
        'pixel art 8 bit 16 bit game house trees flowers clouds green farm',
        'f3f7ec e4edd6 e4edd6 fcfdf8 d3e2c0 22301c 50604a 2c6a2c a4b494 2c6a2c',
        '18241c 24342a 24342a 34483a 42583e f0f6e4 bccbb0 f0c860 607860 90d870',
        'f0c860 e07870 fcfdf8 70a8d8', 'quest', ('2c6a2c 2c6a2c a03c30 2a5c94 8a5a0c', '4a7c38 f0c860 a0dc80 90c8f0 f0a0a8'),
        picture=_picture('meadow', '5c8cb4 7aa4bc a0b8b4 c4ccc4 98aebc 5c8c8c 5a8c70 5c8c50 84a858 5a8a48 3c6844 5c4438 b05c48 bca888 d08890 d8b868', 45),
        title={'color': _both('295927', 'f0f4dd')}, corners={'tiles': 4, 'dialog': 4}, games={'size': 86, 'opacity': 95, 'move': 'hop'}, bar={'border': 3, 'border_color': _both('5c8c50', '84a858')}, layout={'bar_opacity': 90}),
    'Pixel Pocket': _scheme(
        'pixel art 8 bit handheld console four greens retro platform jump run coins',
        'eef4d0 dce6b0 dce6b0 f8fbe6 c8d890 1c3424 44583c 2c5c38 94a868 2c5c38',
        '14241c 20362a 20362a 2e4a38 3c5c40 e4f0b8 c0d196 b8d060 54704c b8d060',
        'e4f0b8 7c9a4c b8d060 4c7448', 'arcade', ('2c5c38 2c5c38', '4c7448 b8d060'),
        picture=_picture('platforms', 'a4b45c 7c9a4c 4c7448 2c4c3c', 48),
        corners={'tiles': 0, 'dialog': 0}, title={'color': _both('1f3c28', 'e4f0b8'), 'style': 'bold'}, games={'opacity': 95, 'move': 'hop'},
        bar={'border': 4, 'border_color': _both('2c5c38', '7c9a4c')}, layout={'bar_opacity': 90},
        columns={'style': 'grid', 'size': 224}),
    'Pixel Castle': _scheme(
        'pixel art 16 bit game fantasy moon night bats forest purple knight',
        'f7f3fa ebe3f1 ebe3f1 fefcff dccfe6 2a1c3c 5e4c70 6c3a90 b09cc0 2c7440',
        '1a1230 281e44 281e44 382c5a 483a70 f6eefc bcaed0 f0c070 6c5c8c 90d8a0',
        'f0c070 c87c80 d8c8f0 8c60b0', 'quest', ('6c3a90 6c3a90 94480c a03058 2c5c90', '7c4c9c f0c070 e0a0d8 f09890 a8b8f8'),
        picture=_picture('castle', '3c3464 5c4480 94588c c87c80 d8c8a4 c0b4c8 6c4a7c 382c54 5c4878 241f40 3c3860 e0a858', 48),
        title={'color': _both('331f47', 'f6edf9')},
        corners={'tiles': 4, 'dialog': 4}, games={'opacity': 90, 'move': 'swing'}, bar={'border': 3, 'border_color': _both('6c3a90', '94588c')}, layout={'bar_opacity': 88},
        columns={'style': 'hero', 'size': 222}),
    'Pixel City': _scheme(
        'pixel art night rain neon street cyberpunk skyline windows pink cyan',
        'f4f2fa e4e0f0 e4e0f0 fdfcff d2cce6 201c3c 544e74 a0246c a8a0c4 0c705c',
        '141228 221e40 221e40 322c58 403870 f0eefc b4aed4 ff80b8 605890 60e0c0',
        'ff80b8 60d8e0 f0c860 8060d0', 'pixel', ('a0246c a0246c 0c6878 5c3cb0', 'b03878 ff80b8 60d8e0 f0c860'),
        picture=_picture('rain', '2c2850 4c3870 7c4c84 4c4070 3a3260 2c2850 242244 d8a868 78b8c8 e06098 58c0c8 d8b058 a0b0d8', 49),
        title={'color': _both('251c3e', 'f3d7ee')},
        corners={'tiles': 2, 'dialog': 2}, games={'opacity': 90, 'move': 'flip'},
        bar={'back': 'screen', 'border': 2, 'border_color': _both('a0246c', '60d8e0')}, layout={'bar_opacity': 85},
        columns={'style': 'shelf', 'bar': 'bottom', 'size': 216}),
    'Pixel Island': _scheme(
        'pixel art beach palm sunset sea summer holiday boat orange pink blue',
        'fdf4ef f8e4da f8e4da fffbf9 f2cfc0 34203c 6c5068 a83850 c8a4a0 1c7464',
        '241a3c 322650 322650 443668 584478 fcf0e8 d1bacb ffb080 74609c 80dcb8',
        'ffb080 e07090 f8dc98 6080d0', 'pixel', ('a83850 a83850 94480c 34589c 1c6c60', 'c04c6c ffb080 f8dc98 98b8f8 80dcb8'),
        picture=_picture('island', '4c4888 8c5490 d07488 e0a078 e8c48c 5c6ca4 466094 3a4c80 a8b4c8 d0ac84 a07c70 4c3850 5c8064 d8ccc0', 46),
        title={'color': _both('5a2742', 'fcece1')},
        corners={'tiles': 4, 'dialog': 4}, games={'size': 86, 'opacity': 92, 'move': 'bounce'}, layout={'bar_opacity': 85},
        dock=D.PRESETS['Top row']),
    'Pixel Moon': _scheme(
        'pixel art space planet rocket stars astronaut saturn galaxy',
        'f3f3fa e2e2f0 e2e2f0 fcfcff d0d0e6 1e1e3a 50507a a83c34 a0a0c0 1c7050',
        '12122a 1e1e40 1e1e40 2e2e58 3c3c70 eeeefc b0b0d4 78d4e4 5c5c90 80e0a8',
        '78d4e4 e07060 eeeefc 8480d0', 'arcade', ('a83c34 a83c34 3a48a0 0c6878', 'b84840 78d4e4 f0a078 b8b0f8 f0d890'),
        picture=_picture('moonbase', '1e1c40 2c2858 44386c c8c4d8 d09070 b06c70 84547c b8a08c 8480a0 aca8bc 58547c c85c60 c8c4cc 70b8c8', 49),
        title={'color': _both('27203a', 'd4eef6')},
        corners={'tiles': 4, 'dialog': 4}, games={'opacity': 90, 'drop': 6, 'move': 'hop'}, bar={'border': 2, 'border_color': _both('8480a0', '8480a0')}, layout={'bar_opacity': 80},
        columns={'style': 'grid', 'side': 'right', 'size': 224}),
    'Single Thread': _scheme(
        'minimal minimalist one line red thread warm white calm simple',
        'f4f1ec ebe6de ebe6de fdfbf8 e0d9ce 1f1d1b 5b564f b23a22 b5ada1 3f7a3a',
        '171615 242220 242220 34312e 3c3834 f1ece4 b9b2a8 ff8a6b 5c5650 8ed08a',
        'ff8a6b b23a22 ff8a6b b23a22', 'oneline', ('b23a22 1f1d1b', 'c4472c f1ece4', 42),
        picture=_picture('thread', '8a8682 ff4a1c', 38),
        title={'color': _both('1f1d1b', 'f1ece4')}, corners={'tiles': 20, 'dialog': 16}, games={'size': 84, 'opacity': 55, 'move': 'stretch'}, layout={'bar_opacity': 0}),
    'Sumi': _scheme(
        'minimal minimalist japan ink brush calligraphy zen circle black white paper vermilion',
        'f6f3ea ede8da ede8da fefcf6 e2dbc8 1a1a18 5c584e a5281b b8b09c 4a7030',
        '131312 201f1d 201f1d 302e2b 393632 f3efe4 b4ada0 ff8d78 5a564e a5cf88',
        'c23a2a 1a1a18 c23a2a 5a564e', 'brush', ('a5281b 1a1a18', 'c23a2a f3efe4', 46),
        picture=_picture('enso', '8a867c 2a2826', 30),
        title={'color': _both('1a1a18', 'f3efe4'), 'style': 'spaced'}, corners={'tiles': 4, 'dialog': 4}, games={'opacity': 80}, layout={'bar_opacity': 0},
        buttons=['album', 'settings', 'power'],
        stage={'style': 'free', 'size': 200, 'games': [[250, -5], [-480, -5], [-265, -5]], 'launcher': [560, -5], 'plates': False,
                              'places': _line(['album', 'settings', 'power'], -433, -200, 88, 0)}),
    'Origami': _scheme(
        'minimal minimalist folded paper planes facets blue grey ochre calm',
        'eef1f4 e1e6eb e1e6eb fafbfc d3dbe3 1c2630 4c5a67 2b5f8c a3b0bc 2f7a4c',
        '151b21 202830 202830 2e3944 36434f eaf0f5 aebbc7 f2c063 566472 86d3a0',
        'f2c063 eaf0f5 f2c063 2b5f8c', 'paper', ('2b5f8c 2b5f8c', '3a74a6 f2c063', 44),
        picture=_picture('folds', '7c8894 98a4b0 64707c 8894a0', 34),
        title={'color': _both('1f4a70', 'f6cf85')}, corners={'tiles': 0, 'dialog': 2}, games={'size': 86, 'opacity': 88, 'move': 'flip'}, layout={'bar_opacity': 92}),
    'Whisper': _scheme(
        'minimal minimalist plain quiet empty white grey monochrome no names',
        'f7f7f5 efefec efefec ffffff e6e6e2 2a2a29 5e5e5b 2a2a29 bdbdb8 3f7a3a',
        '101011 1b1b1d 1b1b1d 29292c 313135 e4e4e2 a6a6a3 e4e4e2 4c4c50 8fce8a',
        '8c8c88 6e6e6a 8c8c88 a8a8a4', 'onecut', ('5e5e5b 6e6e6a', '55555a a6a6a3', 34),
        corners={'tiles': 28, 'dialog': 20}, title={'style': 'narrow'}, games={'size': 72, 'opacity': 35}, bar={'names': False}, layout={'bar_opacity': 0}),
    'Low Sun': _scheme(
        'minimal minimalist sunset evening horizon orange plum flat warm',
        'f8ece0 f1ddca f1ddca fffaf4 e8cdb5 35202a 6a494d a63d1c c4a28f 356a3a',
        '21151f 302030 302030 452f43 523a4d fbeade d0b4b4 ffab7a 73566a 9ad49a',
        'ffab7a e06a4a ffd2a6 a63d1c', 'onecut', ('a63d1c a63d1c 35202a', 'c4552e ffab7a fbeade', 42),
        picture=_picture('lowsun', 'a07880 6c4a60 e08a58', 46),
        title={'color': _both('5c1c14', 'ffd2b4')}, corners={'tiles': 24, 'dialog': 18}, games={'opacity': 90, 'move': 'hop'}, bar={'back': 'screen'}, layout={'bar_opacity': 0},
        stage={'style': 'free', 'size': 170, 'games': _grid(-480, 100, 5, 1, 190), 'launcher': [470, 100], 'plates': False,
                              'places': _line(BUTTONS, -512, -230, 88, 0)}, buttons=BUTTONS),
    'Blueprint': _scheme(
        'minimal minimalist technical drawing plan architect blue white lines',
        'eaf1fb eaf1fb dbe7f7 f8fbff c9daf1 0d2f66 385789 1550b0 94b1da 1a7050',
        '0c2a5c 0c2a5c 123670 1d4688 255199 eef5ff bdd2f1 ffffff 5f86c4 8fe0b8',
        '4f86e6 8fb4ee 4f86e6 2f6ad0', 'oneline', ('1550b0 1550b0', '2f6ad0 eef5ff', 42),
        corners={'tiles': 0, 'dialog': 0}, title={'style': 'spaced'}, games={'size': 86, 'opacity': 65, 'move': 'flip'},
        bar={'border': 1.5, 'border_color': _both('1550b0', 'bdd2f1')}),
    'Night Lamp': _scheme(
        'minimal minimalist reading lamp light evening amber brown cosy dark glow',
        'f6efe2 efe5d2 efe5d2 fffbf3 e5d7bd 2c2116 65553f 8f4c08 c0ad8c 4a7024',
        '14100c 231b14 231b14 352a1f 403225 f8ecd8 c4b196 ffc774 6a5742 b4d088',
        'ffc774 ffe6ba ffc774 b87828', 'paper', ('8f4c08 8f4c08', 'a8640f ffc774', 44),
        title={'color': _both('6e3a06', 'ffd898')}, corners={'tiles': 14, 'dialog': 12}, gradient=_gradient('mist', 'f6efe2 14100c', 'f8dca6 5c3c14', 200),
        games={'size': 82, 'opacity': 60, 'move': 'bounce'}, layout={'bar_opacity': 0}),
    'Matcha': _scheme(
        'minimal minimalist green tea japan cream two colours calm brush',
        'f4f4e6 e6e9cf e6e9cf fdfdf5 d9dfba 25301a 566146 4a6a1c aab38c 4a6a1c',
        '1c2316 293220 293220 3a462e 445238 f0f2dc bcc4a4 c3d98c 657251 c3d98c',
        'c3d98c 7f9c44 f0f2dc 7f9c44', 'brush', ('4a6a1c 4a6a1c', '5f8030 dce8b4', 46),
        title={'color': _both('38520f', 'd4e6a4')}, corners={'tiles': 32, 'dialog': 24}, gradient=_gradient('straight', 'f4f4e6 1c2316', 'd3dcb0 3e4f2a', 180),
        games={'size': 85, 'opacity': 85, 'move': 'swing'}, bar={'thickness': 108}),
    # with the bar at a side (patches.home_columns): themes() says so in their label
    'Archway': _scheme(
        'minimal minimalist terracotta clay arch architecture sand warm shade',
        'f8ebe0 f0dacb f0dacb fffaf5 e6c8b4 3a1f16 6c483a 9c3f1e c8a390 4a6a2c',
        '24150f 35211a 35211a 4a3027 583b30 fbe9dd d2b3a3 ffb08a 7a5848 b4cf8e',
        'ffb08a d9663a fbe9dd d9663a', 'onecut', ('9c3f1e 9c3f1e', 'bf5a34 ffc4a6', 44),
        picture=_picture('archway', 'a8705a 8c5846 7c4636 c88c68', 42), columns={'style': 'strip', 'size': 172},
        title={'color': _both('521a08', 'ffdcc8')}, corners={'tiles': 40, 'dialog': 26}, games={'move': 'hop'}),
    'White Cube': _scheme(
        'minimal minimalist gallery museum wall art white light black exhibition',
        'f5f5f3 ffffff ffffff ffffff e8e8e5 161616 5a5a58 161616 c4c4c0 2f7a3a',
        '151515 1e1e1e 1e1e1e 2d2d2d 363636 f2f2ef b0b0ac f2f2ef 555552 8ed08a',
        '8c8c88 6e6e6a 8c8c88 a8a8a4', 'oneline', ('161616 161616', '4c4c4c f2f2ef', 44),
        columns={'style': 'shelf', 'size': 236}, title={'style': 'slanted'}, corners={'tiles': 0, 'dialog': 2}, gradient=_gradient('corner', 'f5f5f3 151515', 'dfdfdb 2e2e2e', 135),
        games={'opacity': 88}),
    'Stairwell': _scheme(
        'minimal minimalist concrete grey yellow steps architecture brutalist',
        'ececea dededb dededb f8f8f7 d0d0cc 1e1f21 505256 5c4a00 acaca8 2f7040',
        '1d1e20 2a2b2e 2a2b2e 3b3d41 46484d f1f1ee b9bbbe ffd23c 65676c 8ed6a0',
        'ffd23c f1f1ee ffd23c 65676c', 'geometric', ('5c4a00 1e1f21', '7a6200 ffd23c', 42),
        columns={'style': 'shelf', 'side': 'right', 'size': 236}, title={'style': 'bold', 'color': _both('1e1f21', 'ffd23c')}, corners={'tiles': 0, 'dialog': 0},
        gradient=_gradient('straight', 'ececea 1d1e20', 'c9c9c5 3a3c40', 120), games={'move': 'stretch'}),
    'Centre Stage': _scheme(
        'minimal minimalist theatre spotlight red velvet curtain one game over a row',
        'f8f0ee f0e1dd f0e1dd fffaf9 e8d0ca 2a1012 6a4644 a01c28 c8a6a0 2f7040',
        '120a0b 221416 221416 351f22 42272b f8ebe8 c9adab ff8c8c 6e4a4d 8ed6a0',
        'ff8c8c f8ebe8 ff8c8c a01c28', 'modern', ('a01c28 a01c28', 'b82c38 f8d4d0', 42),
        columns={'style': 'strip', 'size': 172}, title={'color': _both('7a121c', 'ffd8d4')}, corners={'tiles': 16, 'dialog': 14}, gradient=_gradient('glow', 'f8f0ee 120a0b', 'f3cfc9 5a1c24'),
        games={'opacity': 70, 'move': 'bounce'}, layout={'bar_opacity': 0}),
    # with the games in a dock (patches.home_dock): themes() says so in their label. The numbers are those of home_dock.PRESETS,
    # in some with larger games
    'Harbour': _scheme(
        'minimal minimalist navy teal sea harbour dock bar under below bottom',
        'eef4f6 dde9ee dde9ee f9fcfd cbdde5 11232c 4a6571 0b6a85 9db5c0 2f7a3a',
        '0e1a22 172833 172833 223a49 2a4658 e6f1f5 9fb6c2 5cc8e6 466272 6fd08a',
        '5cc8e6 8fe3f2 e6f1f5 0b6a85', 'modern', ('0b6a85 0b6a85', 'e6f1f5 5cc8e6'),
        dock=D.PRESETS['Bar below'], title={'color': _both('0b4a5e', 'bfeaf6')}, corners={'tiles': 22, 'dialog': 18},
        gradient=_gradient('straight', 'eef4f6 0e1a22', 'cfe2ea 1c3442', 180), games={'move': 'bounce'}),
    'Marquee': _scheme(
        'minimal minimalist cinema theatre amber black film dock bar under below bottom large',
        'f7f1e4 efe5cf efe5cf fffaee e8d9b8 1f1608 6b5a36 a65f00 c9b88f 2f7a3a',
        '0f0c08 1d1710 1d1710 2e2418 3a2e1e f6ead2 c2b08c ffb53d 6a5a3c 8ed08a',
        'ffb53d ffd98a f6ead2 a65f00', 'geometric', ('a65f00 a65f00', 'f6ead2 ffb53d'),
        dock=D.PRESETS['Cinema'], title={'style': 'bold', 'color': _both('5a3300', 'ffd98a')}, corners={'tiles': 8, 'dialog': 8},
        gradient=_gradient('glow', 'f7f1e4 0f0c08', 'f0dcae 3a2a12'), games={'opacity': 80, 'move': 'stretch'}),
    'Pocket': _scheme(
        'pastel peach apricot cute soft small compact many games dock twelve',
        'fdf3ec fbe4d6 fbe4d6 fffaf6 f6d3bf 3a2418 7a5a4a b04a1c c9a998 2f7a3a',
        '1f1612 2e211b 2e211b 41302a 4d3a32 fbe9de d8b8a8 ff9a6b 755d52 8ed08a',
        'ff9a6b ffc4a6 fbe9de b04a1c', 'cute', ('b04a1c b04a1c', 'fbe9de ff9a6b'),
        dock=D.PRESETS['Compact'], title={'color': _both('7a3a1c', 'ffd2b8')}, corners={'tiles': 40, 'dialog': 26},
        gradient=_gradient('mist', 'fdf3ec 1f1612', 'fbd5bd 5a3a2c', 200), games={'size': 90, 'move': 'hop'}),
    'Slate deck': _scheme(
        'minimal minimalist slate violet indigo deck big selected few games dock',
        'eceef3 dde1ea dde1ea f8f9fc cdd3e0 1b1f2c 535b75 4f46c8 a4adc4 2f7a3a',
        '12141c 1c2030 1c2030 2a3046 343b56 e9ecf6 a9b2cc 9f9aff 535b7a 7ed99a',
        '9f9aff c8c4ff e9ecf6 4f46c8', 'shapes', ('4f46c8 4f46c8', 'e9ecf6 9f9aff'),
        dock=D.PRESETS['Deck'], title={'color': _both('2f2a8a', 'd6d3ff')}, corners={'tiles': 18, 'dialog': 14},
        gradient=_gradient('corner', 'eceef3 12141c', 'd5d9e6 262c44', 135), games={'size': 80, 'opacity': 75}),
    'Quiet shelf': _scheme(
        'minimal minimalist sage grey green calm two buttons dock settings album',
        'f3f4f1 e5e8e1 e5e8e1 fcfdfb d5dacd 1d221b 5a6354 4a7a42 b0b8a6 2f7a3a',
        '151813 20251d 20251d 2f362a 394133 eef1e8 b5bdab 9ccf90 5f6a56 7ed99a',
        '9ccf90 c9e8c1 eef1e8 4a7a42', 'oneline', ('4a7a42 4a7a42', 'eef1e8 9ccf90'),
        dock={**D.PRESETS['Minimal'], 'size': 134.0, 'large': 206.0}, title={'color': _both('2c4a26', 'd4efcc')}, corners={'tiles': 14, 'dialog': 12},
        gradient=_gradient('straight', 'f3f4f1 151813', 'e1e6da 262d22', 170), games={'opacity': 85}),
    'Mid-shelf': _scheme(
        'minimal minimalist rose graphite middle row centre center dock games in the middle',
        'f5eff0 eadcdf eadcdf fdf9fa e0c8cd 2a1519 6e4f55 a8324a c4a4ab 2f7a3a',
        '161012 261a1e 261a1e 38262c 443036 f6e9ec cfb0b7 ff8aa3 6f525a 8ed08a',
        'ff8aa3 ffc0cf f6e9ec a8324a', 'modern', ('a8324a a8324a', 'f6e9ec ff8aa3'),
        dock=D.PRESETS['Middle row'], title={'color': _both('6a1a2e', 'ffd0da')}, corners={'tiles': 26, 'dialog': 20},
        gradient=_gradient('glow', 'f5eff0 161012', 'f0d2d9 4a2630'), games={'move': 'swing'}),
    # with the bar at a side, and the new arrangements of home_columns
    'Tide': _scheme(
        'minimal minimalist sea teal wave sand beach bar bottom columns',
        'f1f5f2 dfe9e6 dfe9e6 fbfdfc cfe0dc 14282a 476264 0c7c7a a8c1bd 2f7a3a',
        '0c1b1d 15292b 15292b 213c3f 2a4a4d e3f2ef 9dbab6 4fd1c5 3f6264 6fd08a',
        '4fd1c5 99ece3 e3f2ef 0c7c7a', 'brush', ('0c7c7a 0c7c7a', 'e3f2ef 4fd1c5'),
        columns={'style': 'strip', 'bar': 'bottom', 'size': 172}, title={'color': _both('0a4a49', 'b8f1ea')}, corners={'tiles': 30, 'dialog': 22},
        gradient=_gradient('straight', 'f1f5f2 0c1b1d', 'cfe3de 1b3a3c', 160), games={'move': 'hop'}, bar={'back': 'screen'}),
    'Atrium': _scheme(
        'minimal minimalist stone terracotta eight games museum side bar columns',
        'f6f1ea e9dfd2 e9dfd2 fdfaf5 dccdb8 2a1f14 6a5846 8a4b1f b9a68c 4a6a2c',
        '1a1410 2a2119 2a2119 3c3126 483b2d f4eadb c9b79c e0a066 6d5b45 b4cf8e',
        'e0a066 f0c89a f4eadb 8a4b1f', 'onecut', ('8a4b1f 8a4b1f', 'f4eadb e0a066'),
        columns={'style': 'front', 'size': 206}, title={'color': _both('4a2610', 'ffd8b0')}, corners={'tiles': 12, 'dialog': 12},
        gradient=_gradient('corner', 'f6f1ea 1a1410', 'e6d8c2 3a2c20', 135), games={'opacity': 85}),
    'Colonnade': _scheme(
        'minimal minimalist grey blue columns two rows ten games bar top',
        'f0f1f3 e1e3e8 e1e3e8 fafbfc d2d5de 1c2029 566075 3a56a8 aab0c0 2f7a3a',
        '111319 1c1f28 1c1f28 2b2f3c 353a4a eaecf2 aeb4c6 8fa8ff 565d72 7ed99a',
        '8fa8ff bccaff eaecf2 3a56a8', 'geometric', ('3a56a8 3a56a8', 'eaecf2 8fa8ff'),
        columns={'style': 'library', 'bar': 'top', 'size': 172}, buttons=TOP_BUTTONS, title={'color': _both('1f3270', 'd3dcff')}, corners={'tiles': 6, 'dialog': 6},
        gradient=_gradient('straight', 'f0f1f3 111319', 'dadde5 232736', 120), games={'move': 'stretch'}, bar={'back': 'screen'}),
    'Triptych': _scheme(
        'minimal minimalist olive khaki moss shelf a row side bar columns',
        'f4f2e6 e8e5d2 e8e5d2 fcfbf3 dcd8bf 24260f 5e5f45 5f6b12 b8b497 2f7a3a',
        '15160c 23251a 23251a 34372a 3f4331 f0eedb c9c7a8 c8d466 6b6e55 8ed08a',
        'c8d466 e6eca0 f0eedb 5f6b12', 'modern', ('5f6b12 5f6b12', 'f0eedb c8d466'),
        columns={'style': 'shelf', 'size': 236}, title={'color': _both('3e4a08', 'e6eca0')}, corners={'tiles': 20, 'dialog': 16},
        gradient=_gradient('glow', 'f4f2e6 15160c', 'e6e8c4 3a4018'), games={'move': 'bounce'}),
    'Signpost': _scheme(
        'minimal minimalist white grey blue named buttons pills band clean',
        'ffffff ececf0 f4f4f7 ffffff dfe1e8 17181c 55585f 0a58c8 b9bcc6 1f7a34',
        '141518 26282e 1d1f24 303239 3b3e47 f2f3f6 b6bac4 6db0ff 5a5e69 6fd98a',
        '6db0ff c9b8ff ffc9d6 0a58c8', 'rounded', ('0a58c8 1f7a34 0a58c8 c0392b 0b7a86 55585f', '2f6fe0 6fd98a 6db0ff ff8a7a 5fd0dc c8ccd6'),
        stage={'style': 'pills', 'band': _both('dcdee6', '23252c')}, corners={'tiles': 10, 'dialog': 14}, games={'move': 'hop'}),
    'Redline': _scheme(
        'red white panel side buttons column profiles bold',
        'ffffff ffffff f6f6f8 ffffff e3e4ea 1b1b1f 55565e c01818 bcbdc6 1f7a34',
        '17171a 2a2a30 1f1f24 303037 3c3c45 f5f5f7 bdbec7 ff8a80 5f606a 74d98c',
        'ff8a80 ffd0c8 ffffff c01818', 'rounded', ('c01818 45464e', 'd83a34 f5f5f7'),
        stage={'style': 'panel', 'panel': _both('ff4539', '8e1f1a'), 'band': _both('dcdce2', '232328')}, corners={'tiles': 8, 'dialog': 12}),
    'Waterline': _scheme(
        'minimal minimalist white black teal band bottom small games four profiles column',
        'fbfcfc eceff0 f3f5f5 ffffff d9e4e6 14191a 50595b 0a6a78 b3bcbe 1f7a34',
        '0f1314 22292b 1a2021 2c3436 37464a eef4f5 b0bcbf 5fd0e0 566265 74d98c',
        '5fd0e0 b8f0f5 ffffff 0a6a78', 'thin', ('0a6a78 0a6a78 50595b', '1f8a9a 5fd0e0 dfe8ea'),
        stage={'style': 'ledge', 'band': _both('cdd6d8', '1f2729')}, corners={'tiles': 18, 'dialog': 16}),
    'Harlequin': _scheme(
        'minimal minimalist white violet diamonds corners turned games empty',
        'ffffff efedf5 f6f5fa ffffff e4e0f0 1c1826 5b5569 6a3fc0 bfb9cc 1f7a34',
        '131118 27232f 1c1923 312c3b 403a4d f4f1fa bcb5ca b79cff 5f586e 74d98c',
        'b79cff ffc9f0 ffffff 6a3fc0', 'modern', ('6a3fc0 6a3fc0 1c1826', '7a4fd8 b79cff f4f1fa'),
        stage={'style': 'diamonds'}, corners={'tiles': 6, 'dialog': 12}),
    'High contrast': _scheme(
        'accessible easy to read black white big text',
        'ffffff e8e8e8 ffffff ffffff ffffff 000000 303030 0040b8 505050 006a1c',
        '000000 1c1c1c 0a0a0a 141414 1c1c1c ffffff dcdcdc ffe000 b4b4b4 40ff70',
        'e05a00 2f7dff e05a00 2f7dff', 'bold', ('0040b8 000000', '2f6fe0 ffffff'),
        games={'size': 80}, layout={'title_size': 32}, bar={'back': 'screen', 'border': 4, 'border_color': _both('000000', 'ffffff')}),
    # a new direction each: print, paper, maps, cloth. The pictures (gen2ui.scenes) are made to leave the middle calm; with one picture for both
    # console themes they are tones and hues that read on the light and on the dark background
    'Broadsheet': _scheme(
        'swiss editorial poster newspaper front page paper black red type grid bold one red',
        'efece4 e4e0d5 e4e0d5 fbf9f4 fbf9f4 141414 55524a c8281c a8a399 141414',
        '121212 1c1c1c 1c1c1c 2a2a2a 2a2a2a f2efe8 a9a69e ff4a3a 5a5a5a f2efe8',
        'd8301f d8301f d8301f d8301f', 'sharp', ('c8281c 141414', 'ff4a3a f2efe8'),
        title={'color': _both('141414', 'f2efe8'), 'style': 'bold'}, corners={'tiles': 0, 'dialog': 0},
        gradient=_gradient('straight', 'f6f3ec 161616', 'e6e2d6 0c0c0c', 180),
        games={'move': 'stretch'}, columns={'style': 'front', 'size': 206},
        bar={'border': 4, 'border_color': _both('c8281c', 'ff4a3a')}),
    'Paperwhite': _scheme(
        'monochrome e-ink eink electronic paper reader grey black white ebook ghost minimal',
        'e2e2dc d6d6cf d6d6cf efefea efefea 111111 444444 111111 8a8a84 2a2a2a',
        '121211 1f1f1d 1f1f1d 2d2d2a 2d2d2a e6e6e0 a3a39c e6e6e0 5a5a55 cfcfc8',
        'f0f0ea 20201e f0f0ea 20201e', 'thin', ('111111 111111', 'e6e6e0 e6e6e0'),
        picture=_picture('ghost', 'e8e8e2 c4c4be', 12), title={'color': _both('111111', 'e6e6e0')}, corners={'tiles': 2, 'dialog': 2},
        games={'opacity': 85}, dock=dict(games=6, size=118.0, large=174.0, gap=40.0, games_y=-70.0, bar_y=-280.0, bar_size=75.0, bar_step=100.0)),
    'Transit': _scheme(
        'night city subway metro rail map lines stations underground navy yellow named',
        'eef0f3 dfe4eb dfe4eb f8f9fb d3dae5 0f1b2d 46556e 0b5fc0 9aa8bd 1f7a34',
        '0e1522 18243a 18243a 24344f 2c3e5c eef3fa a2afc4 f5c542 3a4a66 3ec28f',
        'f5c542 4a8ee8 ef5b5b 3ec28f', 'solid',
        ('c9302c 0b5fc0 9a6a00 1f8a5a 7a3fa0 c9302c', 'ef5b5b 4a8ee8 f5c542 3ec28f c58cf0 ef5b5b'),
        picture=_picture('transit', '6a7a98 7a8aa8 5f8fe0 f5c542 ef5b5b 3ec28f f4f6fa 2a3448', 38),
        title={'color': _both('0b2a55', 'ffe9a0')}, corners={'tiles': 10, 'dialog': 12},
        stage={'style': 'pills', 'band': _both('dfe4eb', '18243a')}),
    'Herbarium': _scheme(
        'botanical print plant herbarium specimen leaves paper green sprig fern olive',
        'ece5d3 e1d9c2 e1d9c2 f6f1e3 f6f1e3 2a2a1c 5d5a44 2f5a2a b9ae8f 2f7a3a',
        '131a14 1c261d 1c261d 2a372b 2a372b e8e5d0 aeb59f a8cf8e 4d5a4c 8fd08a',
        'a8cf8e c9a46c e8e5d0 2f5a2a', 'thin',
        ('2f5a2a 2f5a2a 8a4a2a 6a5a1a 8a3050 3a6a5a', 'a8cf8e a8cf8e e0a878 d8c878 e098b0 8fd0b8'),
        picture=_picture('specimen', 'a89c78 8c8264 6a7a4a 4a5a36 5a4a30 7c8c52 6a5e48', 30),
        title={'color': _both('1f4220', 'cfe6b8')}, corners={'tiles': 6, 'dialog': 8},
        columns={'style': 'hero', 'bar': 'bottom', 'size': 222}),
    'Two Ink': _scheme(
        'risograph duplicator zine print two colour pink blue overprint paper grain',
        'f4efe4 ebe5d6 ebe5d6 fffdf6 fffdf6 15215e 53527a d1157f b5ada0 1f7a34',
        '14131c 1e1d2a 1e1d2a 2c2b3d 2c2b3d f3efe6 aeabc4 ff6bc1 4a4960 5ad0e0',
        'ff48b0 0078bf ff48b0 0078bf', 'everyday', ('d1157f 15215e', 'ff6bc1 5ad0e0'),
        picture=_picture('overprint', 'a0a098 ff4fae 3f86ff', 36), title={'color': _both('1b2f94', 'ff8fd0')}, corners={'tiles': 14, 'dialog': 14},
        columns={'style': 'shelf', 'bar': 'top', 'size': 216}, buttons=TOP_BUTTONS),
    'Unstyled': _scheme(
        'brutalist raw html web default plain black white blue link thick borders hard',
        'ffffff e8e8e8 ffffff ffffff ffff99 000000 262626 0000ee 000000 008000',
        '000000 141414 000000 1c1c1c 333300 ffffff cccccc 7fb0ff ffffff 40ff70',
        '0000ee 551a8b 0000ee 551a8b', 'bold', ('0000ee 000000', '7fb0ff ffffff'),
        title={'color': _both('000000', 'ffffff'), 'style': 'bold'}, corners={'tiles': 0, 'dialog': 0},
        games={'opacity': 100, 'move': 'flip'}, columns={'style': 'grid', 'count': 4, 'rows': 3, 'bar': 'top', 'size': 145}, buttons=TOP_BUTTONS,
        bar={'back': 'screen', 'border': 6, 'border_color': _both('000000', 'ffffff')}),
    'Ceramic': _scheme(
        'soft neutral ceramic glaze pottery bone celadon stoneware plates round calm',
        'e9e4dc ddd6cb ddd6cb f6f2ec f6f2ec 2e2a26 645d55 4a6f63 bdb5a8 3f7a3a',
        '1b1917 262320 262320 34302c 34302c efe9df b0a89c 9cc4b6 57514a 8ed08a',
        '9cc4b6 d9a07c efe9df 4a6f63', 'solid', ('4a6f63 4a6f63 a85a2e 3a5a8a 8a6a1a', '9cc4b6 9cc4b6 e0a37c 8fb0e0 e0c070'),
        picture=_picture('vessels', 'b4ac9c a49c8c 948a7a 6a6458 a8a090 706a5e a88868 7a5a3c 8ca094 5a7066', 24),
        title={'color': _both('2a463c', 'cfe8de')}, corners={'tiles': 40, 'dialog': 22},
        columns={'style': 'round', 'count': 3, 'rows': 2, 'bar': 'bottom', 'size': 224}),
    'Large Print': _scheme(
        'accessible high contrast large text big tiles easy read low vision strongest named buttons',
        'ffffff f0f0f0 ffffff ffffff ffffff 000000 1a1a1a 0033cc 000000 006a1c',
        '000000 111111 000000 1a1a1a 262626 ffffff f0f0f0 ffe600 ffffff 40ff70',
        'ffe600 0033cc ffe600 0033cc', 'bold', ('0033cc 000000', 'ffe600 ffffff'),
        title={'color': _both('000000', 'ffe600'), 'style': 'bold'}, corners={'tiles': 6, 'dialog': 8},
        layout={'title_size': 34, 'tile_size': 272, 'tile_gap': 32, 'row_y': 4}, bar={'thickness': 100, 'border': 6, 'border_color': _both('000000', 'ffe600')}),
    'Selvedge': _scheme(
        'denim indigo jeans cloth twill stitch amber blue textile workwear',
        'dce5f2 cfdaeb cfdaeb f4f7fc f4f7fc 14203c 455a82 a85a00 8da0c4 2f7a3a',
        '10182c 1a2442 1a2442 26335a 26335a e9edf7 9fb0d4 f0a43a 3b4a78 7ed99a',
        'f0a43a e9edf7 f0a43a 5a74b8', 'oneline', ('a85a00 14203c', 'f0a43a e9edf7'),
        picture=_picture('twill', '3a5a96 506fa8 20304f f0a43a', 34), title={'color': _both('14203c', 'ffd48c')}, corners={'tiles': 10, 'dialog': 10},
        games={'move': 'hop'}, bar={'thickness': 104, 'border': 3, 'border_color': _both('a85a00', 'f0a43a')}),
    'Citrus': _scheme(
        'orange lemon lime fruit slice yellow green flat bright fresh summer',
        'f1f4d6 e6ebc0 e6ebc0 fcfdea fcfdea 232a0c 56602a b84a00 c3cc96 3f7a1a',
        '15200f 202d17 202d17 2e3f22 2e3f22 f6f0d0 bdb88a ffa326 4f5e38 9ad94f',
        'ffa326 9ad94f ffe27a b84a00', 'tiles', ('b84a00 2a2410', 'ffa326 f6f0d0'),
        picture=_picture('citrus', '78aa6e f08a24 f6e9c4 f4a640 f8c46a f0d048 faf2c0 f4dc68 fff6c8', 34),
        title={'color': _both('8a3600', 'fff0b8')}, corners={'tiles': 24, 'dialog': 20},
        columns={'style': 'strip', 'bar': 'top', 'bar_y': 14, 'size': 172}, buttons=TOP_BUTTONS),
    'Black': {'words': 'oled dark thin', 'dark': _colours('000000 161616 1b1b1b 262626 2b2b2b e0e0e0 b0b0b0 20ccff 4a4a4a 18c840'),
              'icon_set': 'thin', 'icons': _icons('3a3a3a 3a3a3a', '707070 e0e0e0'), 'games': {'opacity': 30}, 'bar': {'names': False},
              'layout': {'bar_opacity': 0}},
}


def _made(names):
    """The theme objects, with the start-up pictures that go with them; the standard look has none."""
    def one(name):
        t = {'format': theme.FORMAT, 'name': '' if name == 'Standard' else name, **{k: v for k, v in _THEMES[name].items() if k != 'words'}}
        return t if name == 'Standard' else {**t, 'splash': ready_splash.pictures(t)}
    # the first time each takes half a second and about 80 MB; more than four at once are no faster
    with ThreadPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
        return dict(zip(names, pool.map(one, names)))


def label_of(t):
    """What stands behind the name of a theme that needs a newer Gen2 Installer: its arrangement."""
    return (BAR_PLACES.get(t['columns'].get('bar'), SIDE_BAR) if 'columns' in t else '') + DOCK * ('dock' in t) + STAGE * ('stage' in t)


def themes():
    """[{'label', 'words', 'short', 'theme'}], the theme as in a theme file. Those with `columns`, a `dock` or a `stage` need a newer
    Gen2 Installer: their label says it."""
    return [{'label': name + label_of(t),
             'words': _THEMES[name]['words'] + ' side bar columns fixed places' * ('columns' in t) + ' dock layout' * ('dock' in t) + ' own places' * ('stage' in t),
             'short': name in SHORT, 'theme': t} for name, t in _made([*_THEMES]).items()]


def built_in():
    """The theme objects that are inside Gen2 Installer."""
    return [*_made(BUILT_IN).values()]
