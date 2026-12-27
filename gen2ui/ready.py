"""The ready-made themes: mostly the best-known colour schemes of code editors and terminals, for HOME.

The colours are the schemes' own published ones (CREDITS says whose). Where a scheme has no colour for something, or
its own could not be read on the console, there is one mixed from its colours; tests/test_units.py checks how well every
theme can be read. The editor lists them (theme.schema), and those in BUILT_IN are inside Gen2 Installer
(installer/tools/ready_themes.py).
"""
from . import theme

BUILT_IN = ('Catppuccin', 'Dracula', 'Nord', 'Gruvbox', 'Tokyo Night')
SHORT = ('Standard', 'Gen2', *BUILT_IN)                    # in the editor's side panel; its dialog has all of them
CREDITS = {
    'Catppuccin': 'https://catppuccin.com', 'Dracula': 'https://draculatheme.com', 'Nord': 'https://www.nordtheme.com',
    'Gruvbox': 'https://github.com/morhetz/gruvbox', 'Tokyo Night': 'https://github.com/enkia/tokyo-night-vscode-theme',
    'Rosé Pine': 'https://rosepinetheme.com', 'Everforest': 'https://github.com/sainnhe/everforest',
    'Solarized': 'https://ethanschoonover.com/solarized', 'One Dark': 'https://github.com/Binaryify/OneDark-Pro',
    'GitHub': 'https://primer.style', 'Monokai': 'https://monokai.pro', 'Night Owl': 'https://github.com/sdras/night-owl-vscode-theme',
    "SynthWave '84": 'https://github.com/robb0wen/synthwave-vscode', 'Kanagawa': 'https://github.com/rebelot/kanagawa.nvim',
    'Flexoki': 'https://stephango.com/flexoki'}


def _colours(text):
    """The ten colours in the order of theme.COLOURS: background plate dialog card select text subtext accent line online."""
    return dict(zip(theme.COLOURS, ('#' + c for c in text.split()), strict=True))


def _icons(light, dark):
    """Colours for the nine buttons: Online (its circle, with a white sign on it) first, the others in turn."""
    out = {}
    for mode, text in (('light', light), ('dark', dark)):
        first, *rest = text.split()
        for i, k in enumerate(theme.ICONS):
            out.setdefault(k, {'color': {}})['color'][mode] = '#' + (rest[(i - 1) % len(rest)] if i else first)
    return out


def _both(light, dark):
    return {'light': '#' + light, 'dark': '#' + dark}


def _gradient(kind, first, second, angle=None):
    return {'type': kind, **_both(*second.split()), 'from': _both(*first.split()), **({} if angle is None else {'angle': angle})}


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
    'Catppuccin': _scheme(
        'pastel mauve pink purple latte mocha soft',
        'eff1f5 e6e9ef e6e9ef f8f9fb ccd0da 4c4f69 6c6f85 8839ef 9ca0b0 40a02b',
        '1e1e2e 313244 313244 45475a 45475a cdd6f4 a6adc8 cba6f7 6c7086 a6e3a1',
        'f5c2e7 cba6f7 fab387 89b4fa', 'cute', ('8839ef d20f39 fe640b 40a02b 179299 1e66f5 8839ef', '8839ef f38ba8 fab387 a6e3a1 94e2d5 89b4fa cba6f7'),
        corners={'tiles': 28, 'dialog': 20}, gradient=_gradient('mist', 'eff1f5 1e1e2e', 'f0d3ee 4a3c66', 140),
        games={'size': 82, 'opacity': 85, 'tilt': 10, 'lean': True, 'move': 'bounce'},
        bar={'border': 3, 'border_color': _both('8839ef', 'cba6f7')}),
    'Dracula': _scheme(
        'vampire purple pink dark alucard',
        'fffbeb efeddc efeddc fffefa dedccf 1f1f1f 6c664b 644ac9 bcbab3 14710a',
        '282a36 343746 343746 424450 44475a f8f8f2 a9b2d6 bd93f9 6272a4 50fa7b',
        'ff79c6 bd93f9 8be9fd ff5555', 'solid', ('a3144d cb3a2a a34d14 846e15 14710a 036a96 644ac9', 'c43a8b ff5555 ffb86c f1fa8c 50fa7b 8be9fd bd93f9'),
        corners={'tiles': 16, 'dialog': 14}, gradient=_gradient('corner', 'fffbeb 282a36', 'e3dbf7 5a4587', 135),
        games={'size': 80, 'opacity': 70, 'tilt': 14, 'lean': True, 'move': 'flip'},
        bar={'border': 2, 'border_color': _both('a3144d', 'ff79c6')}),
    'Nord': _scheme(
        'arctic ice blue cold north snow',
        'eceff4 e5e9f0 e5e9f0 f8f9fb d8dee9 2e3440 4c566a 4b6c96 81a1c1 5b8c4a',
        '2e3440 3b4252 3b4252 4c566a 434c5e eceff4 d8dee9 88c0d0 5e81ac a3be8c',
        'eceff4 81a1c1 8fbcbb 5e81ac', 'modern', ('bf616a 5e81ac 4b7f8f', 'bf616a 88c0d0 81a1c1 8fbcbb'),
        corners={'tiles': 18, 'dialog': 14}, gradient=_gradient('straight', 'eceff4 2e3440', 'c3d7e6 435f7e', 180),
        games={'size': 88, 'opacity': 75, 'drop': 14, 'move': 'hop'}, bar={'back': 'screen', 'thickness': 108}),
    'Gruvbox': _scheme(
        'retro warm brown orange yellow',
        'fbf1c7 f2e5bc f2e5bc fdf9e4 ebdbb2 3c3836 665c54 af3a03 a89984 79740e',
        '282828 3c3836 3c3836 504945 504945 ebdbb2 bdae93 fabd2f 7c6f64 b8bb26',
        'fbf1c7 fe8019 fabd2f cc241d', 'retro', ('9d0006 9d0006 79740e af3a03 076678 8f3f71 427b58', 'cc241d fb4934 b8bb26 fabd2f 83a598 d3869b 8ec07c'),
        corners={'tiles': 8, 'dialog': 8}, title={'style': 'bold'}, games={'size': 92, 'width': 72, 'opacity': 80, 'move': 'stretch'},
        bar={'border': 4, 'border_color': _both('d65d0e', 'd65d0e')}),
    'Tokyo Night': _scheme(
        'city neon blue purple storm day',
        'e1e2e7 d0d5e3 d0d5e3 f1f2f6 c4c8da 343b58 565a6e 2959aa 8990b3 587539',
        '1a1b26 24283b 24283b 3b4261 292e42 c0caf5 a9b1d6 7aa2f7 565f89 9ece6a',
        '7dcfff bb9af7 f7768e 7aa2f7', 'glass', ('7847bd 2959aa 7847bd 007197 118c74', '9d5bd6 7aa2f7 bb9af7 7dcfff f7768e 9ece6a ff9e64'),
        corners={'tiles': 22, 'dialog': 16}, gradient=_gradient('waves', 'e1e2e7 1a1b26', 'cbbfe8 3d3a73', 160),
        games={'size': 80, 'opacity': 60, 'move': 'swing'}, layout={'bar_opacity': 80}, bar={'border': 2, 'border_color': _both('2959aa', '7aa2f7')}),
    'Rosé Pine': _scheme(
        'rose pink muted dawn soho soft',
        'faf4ed fffaf3 fffaf3 fffdfa f2e9e1 464261 797593 b4637a 9893a5 286983',
        '191724 26233a 26233a 403d52 403d52 e0def4 908caa ebbcba 6e6a86 9ccfd8',
        'ebbcba c4a7e7 f6c177 eb6f92', 'duotone', ('b4637a b4637a 286983 907aa9', 'b4637a ebbcba 9ccfd8 c4a7e7 f6c177'),
        corners={'tiles': 24, 'dialog': 18}, gradient=_gradient('glow', 'faf4ed 191724', 'f3d9d3 4a3350'),
        games={'size': 85, 'opacity': 70, 'move': 'bounce'}, bar={'border': 2, 'border_color': _both('d7827e', 'ebbcba')}),
    'Everforest': _scheme(
        'green forest nature trees leaves warm',
        'fdf6e3 f4f0d9 f4f0d9 fffbef efebd4 4f5b62 708070 5d7500 bdc3af 35a77c',
        '2d353b 3d484d 3d484d 4a5459 475258 d3c6aa 9da9a0 a7c080 7a8478 83c092',
        'd3c6aa a7c080 dbbc7f 83c092', 'cozy', ('5d7500 5d7500 b8570f 2a8463 2b7ba6', '6d8a3c a7c080 e69875 83c092 7fbbb3 dbbc7f'),
        corners={'tiles': 20, 'dialog': 16}, gradient=_gradient('sweep', 'fdf6e3 2d353b', 'd9e2b4 425240', 200),
        games={'size': 86, 'tilt': 8, 'lean': True, 'drop': 8, 'move': 'hop'}, bar={'thickness': 112}),
    'Solarized': _scheme(
        'classic teal beige blue sun',
        'fdf6e3 eee8d5 eee8d5 fffcf2 eee8d5 073642 586e75 1f74b1 93a1a1 6b7a00',
        '002b36 073642 073642 0f4c5c 0b404d eee8d5 93a1a1 2aa198 586e75 859900',
        'fdf6e3 2aa198 b58900 268bd2', 'geometric', ('dc322f b58900 cb4b16 d33682 6c71c4 268bd2 2aa198', 'dc322f b58900 cb4b16 d33682 6c71c4 268bd2 2aa198'),
        corners={'tiles': 12, 'dialog': 10}, games={'size': 84, 'opacity': 80}, bar={'back': 'screen', 'border': 2, 'border_color': _both('b58900', 'b58900')}),
    'One Dark': _scheme(
        'atom blue grey one light pro',
        'fafafa f0f0f1 f0f0f1 ffffff e5e5e6 383a42 696c77 4078f2 a0a1a7 50a14f',
        '282c34 353b45 353b45 4b5263 3e4452 d7dae0 abb2bf 61afef 5c6370 98c379',
        '61afef c678dd e5c07b e06c75', 'bold', ('e45649 e45649 986801 50a14f 0184bc 4078f2 a626a4', 'be5046 e06c75 d19a66 98c379 56b6c2 61afef c678dd'),
        corners={'tiles': 14, 'dialog': 12}, games={'size': 85, 'opacity': 65, 'move': 'tumble'}, bar={'thickness': 96}),
    'GitHub': _scheme(
        'code octo blue black white plain',
        'f6f8fa ffffff ffffff ffffff eaeef2 24292f 57606a 0969da 8c959f 1a7f37',
        '0d1117 161b22 161b22 30363d 21262d f0f6fc 8b949e 58a6ff 484f58 3fb950',
        '79c0ff d2a8ff ffa657 1f6feb', 'formal', ('0969da 24292f', '1f6feb c9d1d9'),
        corners={'tiles': 12, 'dialog': 12}, games={'opacity': 60}, bar={'border': 1.5, 'border_color': _both('afb8c1', '30363d')}),
    'Monokai': _scheme(
        'green pink yellow sublime classic',
        'faf4f2 ede7e5 ede7e5 fffdfc ded5d3 29242a 706b6e bf2f5e a59fa0 1c7d52',
        '272822 3e3d32 3e3d32 575649 49483e f8f8f2 cfcfc2 a6e22e 75715e a6e22e',
        'f92672 fd971f e6db74 66d9ef', 'everyday', ('c4265e c4265e b5570a 1c7d52 1c8ca8 7058be', 'c4265e f92672 fd971f e6db74 a6e22e 66d9ef ae81ff'),
        corners={'tiles': 10, 'dialog': 8}, title={'style': 'bold'}, games={'size': 82, 'width': 85, 'opacity': 75, 'tilt': 6, 'move': 'swing'},
        bar={'border': 3, 'border_color': _both('bf2f5e', 'f92672')}),
    'Night Owl': _scheme(
        'deep navy blue purple light owl',
        'fbfbfb f0f0f0 f0f0f0 ffffff d3e8f8 403f53 6b6a80 994cc3 93a1a1 08916a',
        '011627 0b253a 0b253a 234d70 1d3b53 d6deeb 8ba0b8 82aaff 5f7e97 22da6e',
        '82aaff c792ea f78c6c 21c7a8', 'thin', ('994cc3 994cc3 288ed7 0c969b', '7e57c2 82aaff c792ea 21c7a8 f78c6c'),
        corners={'tiles': 26, 'dialog': 20}, gradient=_gradient('edges', 'fbfbfb 011627', 'd5e4f3 143c63'),
        games={'size': 75, 'opacity': 55, 'tilt': 12, 'lean': True, 'drop': 10, 'move': 'spin'}, bar={'names': False}),
    "SynthWave '84": _scheme(
        'synthwave neon retro eighties pink cyan arcade sunset',
        'f4eefb fbf8ff fbf8ff ffffff e9defa 2a2139 6a5d86 b0248c b3a2cf 128a5b',
        '262335 34294f 34294f 4d3d78 463465 ffffff b6b1d8 ff7edb 7a62a8 72f1b8',
        '36f9f6 ff7edb fede5d fe4450', 'arcade', ('b0248c b0248c 0a7f8c c2410c 7a3fc0', 'c23a9c ff7edb 36f9f6 fede5d 72f1b8 ff8b39'),
        corners={'tiles': 4, 'dialog': 4}, gradient=_gradient('straight', 'f4eefb 241b2f', 'f7c9e6 7a2f7d', 180),
        games={'size': 85, 'width': 80, 'opacity': 70, 'tilt': 10, 'lean': True, 'move': 'flip'},
        bar={'back': 'screen', 'thickness': 92, 'border': 3, 'border_color': _both('0a9fae', '36f9f6')}),
    'Kanagawa': _scheme(
        'japan wave ink lotus blue sea',
        'f2ecbc e5ddb0 e5ddb0 faf6da dcd5ac 43436c 716e61 4d699b a5a183 5c7540',
        '1f1f28 2a2a37 2a2a37 54546d 363646 dcd7ba c8c093 7e9cd8 727169 98bb6c',
        'dcd7ba 7e9cd8 ffa066 957fb8', 'rounded', ('c84053 4d699b b35b79 4e8ca2 624c83', 'c34043 7e9cd8 d27e99 7fb4ca 957fb8 e6c384'),
        corners={'tiles': 16, 'dialog': 12}, gradient=_gradient('waves', 'f2ecbc 1f1f28', 'c7d7e0 2d4f67', 170),
        games={'size': 86, 'opacity': 80, 'drop': -10, 'move': 'hop'}, bar={'thickness': 104}),
    'Flexoki': _scheme(
        'paper ink warm book reading',
        'fffcf0 f2f0e5 f2f0e5 fffefa e6e4d9 100f0f 6f6e69 24837b b7b5ac 66800b',
        '100f0f 282726 282726 403e3c 343331 cecdc3 9f9d96 3aa99f 575653 879a39',
        'fffcf0 3aa99f d0a215 da702c', 'sharp', ('af3029 af3029 bc5215 66800b 24837b 205ea6 5e409d', 'af3029 d14d41 da702c d0a215 879a39 3aa99f 4385be'),
        corners={'tiles': 6, 'dialog': 6}, games={'size': 90, 'width': 60, 'opacity': 85, 'move': 'stretch'}, bar={'names': False}),
    'High contrast': _scheme(
        'accessible easy to read black white big text',
        'ffffff e8e8e8 ffffff ffffff ffffff 000000 303030 0040b8 505050 006a1c',
        '000000 1c1c1c 0a0a0a 141414 1c1c1c ffffff dcdcdc ffe000 b4b4b4 40ff70',
        'e05a00 2f7dff e05a00 2f7dff', 'bold', ('0040b8 000000', '2f6fe0 ffffff'),
        games={'size': 80}, layout={'title_size': 32}, bar={'back': 'screen', 'border': 4, 'border_color': _both('000000', 'ffffff')}),
    'Black': {'words': 'oled dark thin', 'dark': _colours('000000 161616 1b1b1b 262626 2b2b2b e0e0e0 b0b0b0 20ccff 4a4a4a 18c840'),
              'icon_set': 'thin', 'icons': _icons('3a3a3a 3a3a3a', '707070 e0e0e0'), 'games': {'opacity': 30}, 'bar': {'names': False},
              'layout': {'bar_opacity': 0}},
}


def themes():
    """[{'label', 'words', 'short', 'theme'}], the theme as in a theme file."""
    return [{'label': name, 'words': t['words'], 'short': name in SHORT,
             'theme': {'format': theme.FORMAT, 'name': '' if name == 'Standard' else name, **{k: v for k, v in t.items() if k != 'words'}}}
            for name, t in _THEMES.items()]


def built_in():
    """The theme objects that are inside Gen2 Installer."""
    return [t['theme'] for t in themes() if t['label'] in BUILT_IN]
