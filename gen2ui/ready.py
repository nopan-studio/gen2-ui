"""The ready-made themes: mostly the best-known colour schemes of code editors and terminals, for HOME.

The colours are the schemes' own published ones (CREDITS says whose). Where a scheme has no colour for something, or
its own could not be read on the console, there is one mixed from its colours; tests/test_units.py checks how well every
theme can be read. The editor lists them (theme.schema), and those in BUILT_IN are inside Gen2 Installer
(installer/tools/ready_themes.py). Some have a picture behind HOME, drawn in the scheme's colours (gen2ui.scenes).
"""
from . import scenes, theme

BUILT_IN = ('Catppuccin', 'Dracula', 'Nord', 'Gruvbox', 'Tokyo Night')
SHORT = ('Standard', 'Gen2', 'Material You', 'iOS', 'Nothing OS', *BUILT_IN)     # in the editor's side panel; its dialog has all of them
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
        corners={'tiles': 32, 'dialog': 28}, games={'size': 84, 'move': 'bounce'}, bar={'thickness': 112}),
    'iOS': _scheme(
        'apple iphone ios 26 27 liquid glass blue white clear',
        'f2f2f7 ffffff ffffff ffffff e5e5ea 000000 636366 1e6ef4 c7c7cc 008932',
        '000000 1c1c1e 1c1c1e 2c2c2e 3a3a3c ffffff aeaeb2 5cb8ff 48484a 30d158',
        'ffffff 0091ff 6d7cff 3cd3fe', 'tiles',
        ('1e6ef4 e9152d 1e6ef4 b02fc2 008198 6c6c70', '0088ff ff6165 5cb8ff ea8dff 3bddec d1d1d6', 50),
        picture=_picture('ribbons', '3f6fc4 5a5fc0 3fa3b8 a566bd 4a86e0 5f74dc 8a68d0 c06a9c c98a6a', 65),
        title={'color': _both('14489f', '7dc6ff')}, corners={'tiles': 30, 'dialog': 26}, games={'size': 88, 'move': 'stretch'}, layout={'bar_opacity': 60},
        bar={'thickness': 116, 'border': 1.5, 'border_color': _both('ffffff', '8e8e93')}),
    'Nothing OS': _scheme(
        'phone dot matrix black white red monochrome minimal glyph dots',
        'f2f2f2 ffffff ffffff ffffff e2e2e2 000000 5c5c5c c4161e bcbcbc 1a7a34',
        '000000 161616 161616 262626 2c2c2c ffffff a8a8a8 ff4a50 484848 4cd964',
        'ffffff e0303a ffffff 8c8c8c', 'dots', ('d71921 000000', 'd71921 ffffff', 50),
        picture=_picture('dots', '303030 505050 f0f0f0 ff2030', 38),
        title={'color': _both('000000', 'ffffff'), 'style': 'spaced'}, corners={'tiles': 28, 'dialog': 24}, games={'size': 84, 'opacity': 90, 'move': 'stretch'},
        bar={'thickness': 112, 'border': 1.5, 'border_color': _both('c8c8c8', '3c3c3c')}, layout={'bar_opacity': 85}),
    'Catppuccin': _scheme(
        'pastel mauve pink purple latte mocha soft',
        'eff1f5 e6e9ef e6e9ef f8f9fb ccd0da 4c4f69 6c6f85 8839ef 9ca0b0 40a02b',
        '1e1e2e 313244 313244 45475a 45475a cdd6f4 a6adc8 cba6f7 6c7086 a6e3a1',
        'f5c2e7 cba6f7 fab387 89b4fa', 'cute', ('8839ef d20f39 fe640b 40a02b 179299 1e66f5 8839ef', '8839ef f38ba8 fab387 a6e3a1 94e2d5 89b4fa cba6f7'),
        corners={'tiles': 28, 'dialog': 20}, gradient=_gradient('mist', 'eff1f5 1e1e2e', 'f0d3ee 4a3c66', 140),
        games={'size': 82, 'opacity': 85, 'tilt': 10, 'move': 'bounce'},
        bar={'border': 3, 'border_color': _both('8839ef', 'cba6f7')}),
    'Dracula': _scheme(
        'vampire purple pink dark alucard',
        'fffbeb efeddc efeddc fffefa dedccf 1f1f1f 6c664b 644ac9 bcbab3 14710a',
        '282a36 343746 343746 424450 44475a f8f8f2 a9b2d6 bd93f9 6272a4 50fa7b',
        'ff79c6 bd93f9 8be9fd ff5555', 'solid', ('a3144d cb3a2a a34d14 846e15 14710a 036a96 644ac9', 'c43a8b ff5555 ffb86c f1fa8c 50fa7b 8be9fd bd93f9'),
        corners={'tiles': 16, 'dialog': 14}, gradient=_gradient('corner', 'fffbeb 282a36', 'e3dbf7 5a4587', 135),
        games={'size': 80, 'opacity': 70, 'tilt': 14, 'move': 'flip'},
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
        games={'size': 86, 'tilt': 8, 'drop': 8, 'move': 'hop'}, bar={'thickness': 112}),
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
        games={'size': 75, 'opacity': 55, 'tilt': 12, 'drop': 10, 'move': 'spin'}, bar={'names': False}),
    "SynthWave '84": _scheme(
        'synthwave neon retro eighties pink cyan arcade sunset',
        'f4eefb fbf8ff fbf8ff ffffff e9defa 2a2139 6a5d86 b0248c b3a2cf 128a5b',
        '262335 34294f 34294f 4d3d78 463465 ffffff b6b1d8 ff7edb 7a62a8 72f1b8',
        '36f9f6 ff7edb fede5d fe4450', 'arcade', ('b0248c b0248c 0a7f8c c2410c 7a3fc0', 'c23a9c ff7edb 36f9f6 fede5d 72f1b8 ff8b39'),
        corners={'tiles': 4, 'dialog': 4}, gradient=_gradient('straight', 'f4eefb 241b2f', 'f7c9e6 7a2f7d', 180),
        games={'size': 85, 'width': 80, 'opacity': 70, 'tilt': 10, 'move': 'flip'},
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
    'Ayu': _scheme(
        'orange yellow desert dunes sun sand mirage',
        'f8f9fa fcfcfc fcfcfc ffffff ebeef0 2f3438 5a6673 a6500a adaeb1 4a7a00',
        '0d1017 141821 141821 1e242f 2a313d d9d7ce 9aa3ad e6b450 5a6673 aad94c',
        'ffb454 f07178 d2a6ff 59c2ff', 'rounded', ('fa8532 c2410c 2f7fb8 7a4fa8 4a7a00', 'c25e14 ffb454 59c2ff d2a6ff aad94c f07178 95e6cb'),
        picture=_picture('dunes', '5f7a96 a08a90 cf9a6a dcaa6c b98458 a06c4c 875842 6c4a40', 47),
        title={'color': _both('a04f0c', 'e6b450')}, corners={'tiles': 18, 'dialog': 14}, games={'size': 86, 'opacity': 90, 'move': 'hop'}, layout={'bar_opacity': 85}),
    'Palenight': _scheme(
        'material purple night mountains moon stars lavender',
        'fafafa f0f0f5 f0f0f5 ffffff e3e3ee 292d3e 5b6080 7e57c2 a6accd 3f7a2a',
        '292d3e 31364a 31364a 444a66 444267 eeffff b4bbdc c792ea 676e95 c3e88d',
        'c792ea 82aaff 89ddff ffcb6b', 'duotone', ('7e57c2 7e57c2 2f62c0 b0305a 1f7a86', '7e57c2 c792ea 82aaff 89ddff c3e88d ffcb6b f78c6c'),
        picture=_picture('peaks', '4a4f78 6d6aa0 a487b8 b4acd0 7f78a8 665f92 504d7a 3f4066', 53, 4),
        title={'color': _both('5c468d', 'dccef6')}, corners={'tiles': 20, 'dialog': 16}, games={'size': 84, 'opacity': 85, 'move': 'swing'}, layout={'bar_opacity': 85}),
    'Cobalt2': _scheme(
        'blue yellow ocean sea waves wes bos',
        'f3f8fd e4eef8 e4eef8 ffffff cfe2f4 122738 3f5870 0050a4 8fb0cc 1c7a1c',
        '193549 15232d 1f4662 26587c 185294 ffffff b4cfe6 ffc600 4d7ea3 3ad900',
        'ffc600 ff9d00 ff628c 0088ff', 'bold', ('0050a4 0050a4 b83a62 8a5a00', '0068c4 ffc600 ff9d00 80fcff ff628c'),
        picture=_picture('sea', '5f9cc8 8fb8cc 4a8fc0 3a7cb4 2f6aa2 28598c 234a74', 56, 3),
        corners={'tiles': 14, 'dialog': 12}, title={'color': _both('0050a4', 'ffd133'), 'style': 'bold'}, games={'size': 85, 'opacity': 85, 'drop': 10, 'move': 'hop'},
        bar={'border': 2, 'border_color': _both('0050a4', 'ffc600')}, layout={'bar_opacity': 90}),
    'Horizon': _scheme(
        'sunset sun red pink orange warm bright',
        'fdf0ed fadad1 fadad1 fff8f6 f9cbbe 1c1e26 6a4a4c b01f45 c9a49a 0f7a52',
        '1c1e26 232530 2e303e 3c3f52 3f3545 f0e4e2 b9b3bd fab795 6c6f93 29d398',
        'fab795 e95678 b877db 26bbd9', 'modern', ('c2305a c2305a a8501c 1573a0 7a3fa0', 'c43a5c fab795 ec6a88 59e1e3 f075b5 fac29a'),
        picture=_picture('sunset', '5f4a78 9a5480 cf6678 d08468 dc9c78 e0687c 8a5478 4f4468', 51),
        title={'color': _both('a11f42', 'fab795')}, corners={'tiles': 22, 'dialog': 18}, games={'size': 85, 'opacity': 85, 'move': 'spin'}, layout={'bar_opacity': 85}),
    'Oxocarbon': _scheme(
        'carbon ibm city night neon skyline pink blue black',
        'ffffff f2f4f8 f2f4f8 ffffff dde1e6 161616 525252 0f62fe a2a9b0 19803a',
        '161616 262626 262626 393939 393939 f2f4f8 b6bcc4 ff7eb6 6f6f6f 42be65',
        'ee5396 be95ff 33b1ff 3ddbd9', 'geometric', ('0f62fe d02670 0f62fe 8a3ffc 007d79', 'd02670 ff7eb6 78a9ff be95ff 3ddbd9 42be65'),
        picture=_picture('city', '4a4668 7a5a90 b8688c d87a9c 6e5f8c 544c74 403e5c 78a9ff ff7eb6 3ddbd9 e8b8a0', 63, 2),
        title={'color': _both('124096', 'ff7eb6')}, corners={'tiles': 4, 'dialog': 4}, games={'size': 86, 'width': 80, 'opacity': 85, 'move': 'flip'},
        bar={'back': 'screen', 'thickness': 100}, layout={'bar_opacity': 80}),
    'Poimandres': _scheme(
        'northern lights aurora mint teal green night pmndrs',
        'f2f7fb e3ecf4 e3ecf4 fcfeff d3e0ec 1b1e28 506477 1c6e60 a6b4c8 1c7a5c',
        '1b1e28 252b37 303340 41475a 3a4254 e4f0fb a6accd 5de4c7 506477 5de4c7',
        '5de4c7 add7ff fcc5e9 5fb3a1', 'thin', ('1c6e60 1c6e60 2f6796 a83a78', '3f8f80 5de4c7 add7ff 89ddff fffac2 fcc5e9'),
        picture=_picture('aurora', '3c4668 4f6484 c8d8e8 4fb8a4 5c9cc0 9a7cb8 3f5064 35405a', 61, 5),
        title={'color': _both('1c4e4a', '5de4c7')}, corners={'tiles': 24, 'dialog': 18}, games={'size': 82, 'opacity': 80, 'tilt': 8, 'move': 'bounce'},
        bar={'border': 1.5, 'border_color': _both('5fb3a1', '5fb3a1')}, layout={'bar_opacity': 80}),
    'Iceberg': _scheme(
        'ice blue cold arctic calm grey',
        'e8e9ec dcdfe7 dcdfe7 f7f8fa cad0de 262a3f 565c78 2d539e 9fa7bd 4c6e2a',
        '161821 1e2132 1e2132 2e334a 3a4260 d2d4de a3a9c0 89b8c2 6b7089 b4be82',
        'c6c8d1 89b8c2 84a0c6 a093c7', 'sharp', ('2d539e 2d539e 2f6f8c 7759b4 a8303c', '3f6296 84a0c6 89b8c2 a093c7 b4be82 e2a478'),
        picture=_picture('icebergs', '5a6c94 7486a8 8f9db4 5f86a4 3f5a80 9fb4c4 6f8cae', 43),
        corners={'tiles': 10, 'dialog': 10}, games={'size': 88, 'opacity': 85, 'move': 'stretch'}, layout={'bar_opacity': 85}),
    'Zenburn': _scheme(
        'forest trees fog green low contrast calm warm grey',
        'f4f1e4 e8e5d4 e8e5d4 fcfaf2 dcdfcb 333333 5c5f54 3f6b45 a9ab98 3c7a3c',
        '2f312f 3f3f3f 3f3f3f 555555 4f5a4f dcdccc b8bdaa f0dfaf 7f8f7f 9fd09f',
        'f0dfaf dfaf8f 8fb28f 8cd0d3', 'cozy', ('4f7a55 4f7a55 8c5a2c 2f7078 9a4a4a', '5f7f5f f0dfaf dfaf8f 8cd0d3 dca3a3 ccdc90'),
        picture=_picture('forest', '5a7472 768a7c 8f967c b0a67e 82987f 667f68 4f6a56 3f5548', 45, 2),
        corners={'tiles': 16, 'dialog': 14}, games={'size': 87, 'opacity': 90, 'drop': 6, 'move': 'swing'}, layout={'bar_opacity': 90}),
    'Shades of Purple': _scheme(
        'violet yellow triangles low poly crystal gem',
        'f6f4ff ebe7fb ebe7fb ffffff dcd5f7 1e1e3f 5a5488 4d21fc a599e9 1c7a1c',
        '2d2b55 1e1e3f 222244 3c3a70 43407c ffffff b8aef0 fad000 6a62a8 3ad900',
        'fad000 ff9d00 fb94ff 6943ff', 'geometric', ('4d21fc 4d21fc b03060 8a5a00 1a6f8a', '6943ff fad000 ff9d00 9effff fb94ff a5ff90 ff628c'),
        picture=_picture('crystal', '4a3a94 6146ac 7a52b8 9a5eb0 b0708c b0885c', 60, 2),
        title={'color': _both('3820a7', 'fad000')},
        corners={'tiles': 10, 'dialog': 10}, games={'size': 85, 'opacity': 90, 'tilt': 6, 'move': 'tumble'}, layout={'bar_opacity': 85}),
    'Andromeda': _scheme(
        'galaxy space stars spiral cyan pink yellow',
        'f5f4f7 e9e7ed e9e7ed ffffff dcd8e4 23262e 5c5766 00736a a9a3b2 2f7a1c',
        '23262e 1a1c22 2b2e38 373941 4f4355 e8e3ea b3adb8 00e8c6 746f77 96e072',
        '00e8c6 7cb7ff ff00aa ffe66d', 'space', ('00736a b0187a 00736a 2f62b0 a0480c', '0a8a78 00e8c6 ffe66d ff6fc0 7cb7ff 96e072 ff9f2e'),
        picture=_picture('galaxy', '3a3c52 453f60 c4c4d4 9460a8 4f90a8 d0a890', 55),
        title={'color': _both('134949', '00e8c6')},
        corners={'tiles': 22, 'dialog': 16}, games={'size': 82, 'opacity': 85, 'move': 'spin'}, layout={'bar_opacity': 80}),
    'Vesper': _scheme(
        'orange peach mint black minimal map mountains lines topographic',
        'faf8f5 f0ece6 f0ece6 ffffff e6dfd5 161616 5c5852 9c4a10 b0a89c 0c7a5a',
        '101010 1c1c1c 1c1c1c 282828 343434 ffffff a8a8a8 ffc799 505050 99ffe4',
        'ffc799 99ffe4 ff8080 ffcfa8', 'thin', ('9c4a10 9c4a10 0c7a5a b03038', 'a85c28 ffc799 99ffe4 ff8080'),
        picture=_picture('contours', '4c4844 57504a 655a50 746556 84705c d0a078', 65, 3),
        title={'color': _both('593013', 'ffc799')},
        corners={'tiles': 8, 'dialog': 8}, games={'size': 88, 'opacity': 80}, bar={'names': False}, layout={'bar_opacity': 70}),
    'Everblush': _scheme(
        'green leaves jungle plants monstera teal nature',
        'f1f6f3 e2ebe6 e2ebe6 fbfdfc d2dfd8 141b1e 4a5a56 2a6a34 9db0a6 1f7a30',
        '141b1e 232a2d 232a2d 2d3437 404749 e4e8e6 b3b9b8 8ccf7e 5a6b68 8ccf7e',
        '8ccf7e 6cbfbf e5c76b 67b0e8', 'everyday', ('2a6a34 2a6a34 1f6a78 8a5a10 a83a48', '4a8a50 8ccf7e 6cbfbf e5c76b 67b0e8 c47fd5 e57474'),
        picture=_picture('leaves', '557f72 3c6458 8a9c70 3f6f62 4f8068 356050', 65),
        title={'color': _both('1f4229', '8ccf7e')},
        corners={'tiles': 26, 'dialog': 20}, games={'size': 86, 'opacity': 90, 'tilt': 5, 'move': 'swing'}, layout={'bar_opacity': 85}),
    'Deep Space': _scheme(
        'planet saturn ring stars rocket galaxy universe purple',
        'f3f1fa e6e2f2 e6e2f2 fdfcff d6d0ea 1c1a30 57527a 5a3fa8 a49cc4 2a7a3a',
        '12122a 1e1c3c 1e1c3c 2e2b54 3a3668 eceafa b2aed4 e0b080 625c96 7ed6a0',
        'e0b080 a07ad0 6fa0d8 ece6d0', 'space', ('5a3fa8 5a3fa8 96480c 2f62a8 a02f68', '7a5ac0 e0b080 a8c4f0 d0a0e8 f0d8a0 8fd8d0'),
        picture=_picture('planets', '343760 42396a 503f74 7a5a9c c8c8e0 b07a5c 8a5470 a89a86 6f86a8', 52),
        title={'color': _both('4a368a', 'e0b080')},
        corners={'tiles': 28, 'dialog': 20}, games={'size': 84, 'opacity': 85, 'move': 'spin'}, layout={'bar_opacity': 80}),
    'Deep Sea': _scheme(
        'ocean underwater fish reef coral blue teal anchor ship',
        'eff7f9 dcebef dcebef fafdfe c8dfe6 0f2a38 40606e 0a5a78 90b0bc 1a7a50',
        '0c2230 14303f 14303f 1f4354 28546a e4f2f6 a6c4ce ffb088 4a7486 6fe0b0',
        'ffb088 7fd8e0 3a90b0 f4e0b0', 'sea', ('0a5a78 0a5a78 a8451c 1a7050 7a4a9c', '1f7f9c ffb088 7fd8e0 f4e0b0 8fc0f0 6fe0b0'),
        picture=_picture('reef', '5c97a8 38789a 2c5a78 8cbcc4 34606f 2c4f64 c08a5c', 59),
        corners={'tiles': 24, 'dialog': 18}, games={'size': 86, 'opacity': 90, 'drop': 8, 'move': 'swing'}, layout={'bar_opacity': 80}),
    'Sakura': _scheme(
        'cherry blossom pink japan spring flowers mountain fuji',
        'fdf3f6 f9e3ea f9e3ea fffafb f3d2dd 3a2430 74525f a82e5c cfa4b2 3a7a3a',
        '241a28 33253a 33253a 463450 54405e f8e8ee ccb0c0 ffa8c4 7c6280 9cd89c',
        'ffc0d4 e87ca0 f4e0b0 b088c0', 'cozy', ('b83a68 a82e5c 8a4a7a 96500c 3a6f4a', 'c0507c ffa8c4 f4d090 d0a8e8 a8d8b0'),
        picture=_picture('blossom', '6f7fa8 9a86a8 b48c9c 626c94 a8a4bc 54424c c4809a b06a88 c8a070', 55),
        title={'color': _both('762a48', 'ffa8c4')},
        corners={'tiles': 30, 'dialog': 22}, games={'size': 85, 'opacity': 90, 'move': 'bounce'}, layout={'bar_opacity': 85}),
    'Outrun': _scheme(
        'eighties retro grid sunset neon car vaporwave arcade pink cyan',
        'faf0f8 f1dff0 f1dff0 fffaff e6cbe6 2a1440 6a4a7c a01c80 bf9cc4 1a7a5a',
        '1a1030 2a1a48 2a1a48 3e2864 4c3278 ffffff c4aee0 ff8ad8 7a58a8 5af0c0',
        'ffb040 ff4fa0 50e0f0 a050f0', 'retro', ('a01c80 a01c80 0a6f80 b0481c 6a3cb0', 'c03090 ff8ad8 50e0f0 ffc060 b090ff'),
        picture=_picture('grid', '3a2f66 6c3a7a a04e78 c06660 c89860 3c2c5c 4fa4b4', 54),
        corners={'tiles': 6, 'dialog': 6}, title={'color': _both('77196a', 'ff96dc'), 'style': 'slanted'}, games={'size': 85, 'width': 85, 'opacity': 90, 'move': 'flip'},
        bar={'back': 'screen', 'border': 2, 'border_color': _both('a01c80', '50e0f0')}, layout={'bar_opacity': 80}),
    'Autumn': _scheme(
        'fall leaves trees orange red brown warm hills cozy',
        'fbf5ec f2e7d6 f2e7d6 fffcf7 e8d6bc 3a2818 6c5440 a03c14 c0a486 4a701c',
        '261c14 36281c 36281c 4a3828 5a4430 f6ead8 cab498 ffa860 80664c b0d070',
        'ffa860 d85838 f0d080 8a9c40', 'cozy', ('a03c14 a03c14 8a5a0c 4f6a1c 9c2f3c', 'b85424 ffa860 f0d080 b8d070 f09080'),
        picture=_picture('hills', '6f8298 a09488 b0906c b89468 7e7254 6e5a40 5a4a3a b0683a a85438 b08444 8c7038', 57, 3),
        title={'color': _both('a03c14', 'ffab66')},
        corners={'tiles': 18, 'dialog': 14}, games={'size': 87, 'opacity': 92, 'tilt': 4, 'move': 'hop'}, layout={'bar_opacity': 88}),
    'Snowfall': _scheme(
        'winter snow christmas cold night cabin trees blue white',
        'f4f7fc e6ecf6 e6ecf6 ffffff d6e0f0 1c2840 4c5c7c 2a56a0 a4b2cc 1f7a4a',
        '141c30 202a44 202a44 2e3a5a 3a486c f0f4fc b4c0d8 a8ccff 5c6c90 90dca8',
        'ffffff a8ccff f0c888 6c90d0', 'duotone', ('2a56a0 2a56a0 a03038 1f6f5a', '4a74b8 a8ccff f0c888 90dca8 f0a0a0'),
        picture=_picture('snow', '3f4d74 52648e 7080a4 a8b0c8 74849f 8490ae 909cb8 3a4c5c c89c64', 58),
        title={'color': _both('264883', 'a8ccff')},
        corners={'tiles': 22, 'dialog': 16}, games={'size': 86, 'opacity': 90, 'drop': 6, 'move': 'bounce'}, layout={'bar_opacity': 85}),
    'Seigaiha': _scheme(
        'japanese waves pattern indigo blue traditional sea',
        'f3f5f9 e4e9f1 e4e9f1 fdfdfe d2dbe9 18243c 4a5878 26488c a0aec6 2a704a',
        '121c30 1c2a46 1c2a46 2a3c60 344a74 eef2f8 aebcd4 f0b8a0 586c94 90d0a8',
        'f0f0f0 5a80c0 f0b8a0 26488c', 'formal', ('26488c 26488c a83c34', '3a62a8 eef2f8 f0b8a0'),
        picture=_picture('scales', '3f5a86 34507c 4a6a98 3c5a88 7088ac', 64),
        title={'color': _both('244380', 'f0b8a0')},
        corners={'tiles': 12, 'dialog': 10}, games={'size': 88, 'opacity': 92, 'move': 'stretch'}, bar={'back': 'screen'}, layout={'bar_opacity': 90}),
    'Aurora': _scheme(
        'northern lights green violet night sky polar',
        'f0f8f5 dfeee8 dfeee8 fafefc cce4da 10282a 40605c 0a6650 94b8ac 1a7a44',
        '0c1a24 162a36 162a36 223c4a 2c4c5c e6f6f0 a4c4bc 7cf0b0 4c7078 7cf0b0',
        '7cf0b0 50b0c0 a080e0 d0f8e0', 'glass', ('0a6650 0a6650 6a3ca8 1a5f8c', '1f8a68 7cf0b0 c0a0ff 80d8f0'),
        picture=_picture('aurora', '2f4460 3f5a70 c0d8d8 52b088 4a98a0 7c6cb0 34505c 2c4250', 57, 9),
        title={'color': _both('0c5345', '7cf0b0')},
        corners={'tiles': 26, 'dialog': 20}, games={'size': 84, 'opacity': 85, 'move': 'swing'}, layout={'bar_opacity': 65}),
    'Osaka Jade': _scheme(
        'omarchy hyprland green japan city night rooftops power lines teal',
        'f4f6e8 e6ecd8 e6ecd8 fcfdf5 d3e0c8 14281e 4a6254 1c6a44 a4b8a4 1c6a44',
        '111c18 1c2e26 1c2e26 2a4236 23372b f6f5dd c1c497 71ceb0 53685b 9eebb3',
        '71ceb0 549e6a d7c995 2dd5b7', 'modern', ('1c6a44 1c6a44 7a5a10 a03c74 1c6470', '3c7f5c 71ceb0 e5c736 d2689c acd4cf 63b07a'),
        picture=_picture('rooftops', '17443a 1f6a54 3f9a78 1c5c4a 1a4f41 153f35 0e241f d0c070', 47),
        title={'color': _both('184931', '71ceb0')},
        corners={'tiles': 12, 'dialog': 10}, games={'size': 86, 'opacity': 90, 'move': 'swing'}, bar={'border': 2, 'border_color': _both('549e6a', '549e6a')}, layout={'bar_opacity': 88}),
    'Miasma': _scheme(
        'omarchy fog swamp trees marsh earthy green brown muted forest',
        'f2f0e4 e4e1d0 e4e1d0 fbfaf3 d6d2bc 2a2a22 5a584a 56602c acaa94 3f6a3f',
        '222222 2e2e2c 2e2e2c 42423e 383838 d7d7c4 a8a894 c9a554 666666 8fb78f',
        'c9a554 78824b bb7744 5f875f', 'cozy', ('56602c 56602c 8a4a1c 3f6a3f 7a5a14', '78824b c9a554 d08a58 8fb78f b8c07c'),
        picture=_picture('marsh', '5a5c4c 74705a 9a9070 5c6050 45493c 2c2f28', 48),
        title={'color': _both('404527', 'c9a554')},
        corners={'tiles': 16, 'dialog': 12}, games={'size': 87, 'opacity': 90, 'drop': 6, 'move': 'swing'}, layout={'bar_opacity': 88}),
    'Ristretto': _scheme(
        'omarchy monokai pro coffee brown retro stripes seventies orange cream',
        'faf4ef f0e5dc f0e5dc fffcfa e6d5c8 2c2525 665656 a8401c c0a898 3f7022',
        '2c2525 3a3030 3a3030 524444 483a3a fff1f3 c3b7b8 f38d70 72696a adda78',
        'f38d70 f9cc6c fd6883 a8a9eb', 'retro', ('a8401c a8401c a83048 8a5a00 3f7022', 'c05a3c f38d70 f9cc6c fd6883 adda78 85dacc a8a9eb'),
        picture=_picture('stripes', '4a3c3a 3c3030 8a4a40 b8604c d08458 d8a860 a8a070', 51),
        title={'color': _both('703420', 'f9bfb2')},
        corners={'tiles': 14, 'dialog': 12}, games={'size': 86, 'opacity': 95, 'move': 'stretch'}, bar={'border': 3, 'border_color': _both('a8401c', 'f38d70')}, layout={'bar_opacity': 92}),
    'Ethereal': _scheme(
        'omarchy clouds moon night blue peach dream sky soft',
        'faf4ee eceaf4 eceaf4 fffdfb dcdcf0 141a3a 50587c 4a50b0 a8acd0 3f6a48',
        '060b1e 131a3a 131a3a 283158 252e56 ffcead c9b8a6 a3a8f0 6d7db6 a8c4aa',
        'ffcead 7d82d9 c89dc1 a3bfd1', 'thin', ('4a50b0 4a50b0 a0481c 8a4080 2c6080', '6468c0 ffcead a3bfd1 c89dc1 f7dc9c a8c4aa'),
        picture=_picture('above', '20285a 3c4484 7d72b0 e8cca8 dcd0e8 6a68a8 5a5c9c 484c88 383e74', 41),
        title={'color': _both('42489e', 'acace9')},
        corners={'tiles': 28, 'dialog': 22}, games={'size': 84, 'opacity': 88, 'move': 'bounce'}, layout={'bar_opacity': 78}),
    'Hackerman': _scheme(
        'omarchy matrix green terminal code rain hacker cyber neon',
        'eff8f3 dcefe5 dcefe5 fafefc c8e4d5 0b1c16 3c5c50 0c6a3c 98bcaa 0c6a3c',
        '0b0c16 151828 151828 2a2f48 1f253a ddf7ff b5c5db 82fb9c 4a5478 4fe88f',
        '82fb9c 50f7d4 829dd4 26a269', 'pixel', ('0c6a3c 0c6a3c 0c6470', '1f8a50 82fb9c 7cf8f7'),
        picture=_picture('code', '141c28 182430 2a6a58 50c088 b8ecd0', 51),
        title={'color': _both('0b3f27', '82fb9c')},
        corners={'tiles': 0, 'dialog': 0}, games={'size': 85, 'opacity': 90, 'move': 'flip'}, bar={'back': 'screen', 'border': 2, 'border_color': _both('26a269', '26a269')}, layout={'bar_opacity': 88}),
    'Matte Black': _scheme(
        'omarchy minimal dark grey orange amber paper stealth',
        'f4f3f1 e8e6e2 e8e6e2 fdfdfc dcd9d3 1c1a18 5a5650 9a4e00 b0aca4 4a6a1c',
        '121212 1e1e1e 1e1e1e 333333 2a2a2a eaeaea a8a8ab f59e0b 555555 9cc45c',
        'f59e0b e68e0d ffc107 d35f5f', 'formal', ('9a4e00 1c1a18', 'b86a08 eaeaea f59e0b eaeaea'),
        picture=_picture('sheets', '262422 34302c 2c2927 3a3430 302c29 28231f e08a20', 52),
        title={'color': _both('4e2f0e', 'f59e0b')},
        corners={'tiles': 10, 'dialog': 10}, games={'size': 87, 'opacity': 85, 'move': 'stretch'}, layout={'bar_opacity': 88}),
    'Nightfox': _scheme(
        'fox moon night forest blue neovim dayfox dawn animal',
        'f6f2ee ebe3da ebe3da fdfbf9 e7d2be 3d2b5a 66587c 2848a9 b0a89e 396847',
        '192330 212e3f 212e3f 39506d 2b3b51 e4e4e5 aeafb0 86abdc 71839b 81b29a',
        'f4a261 719cd6 dbc074 63cdcf', 'modern', ('2848a9 a5222f 2848a9 6e33ce 287980 ac5402', '4a72ac dbc074 86abdc e8899c baa1e2 7ad5d6 a0ccb0'),
        picture=_picture('fox', '22304c 34507c 54729c a8a494 c0c8d8 3a5680 2c4266 1e2c46 a05a44 c0b4ac', 42),
        title={'color': _both('2848a9', '8fb1dd')},
        corners={'tiles': 20, 'dialog': 16}, games={'size': 85, 'opacity': 92, 'move': 'hop'}, layout={'bar_opacity': 85}),
    'Carbonfox': _scheme(
        'fox carbon black circuit board chip hardware pink blue tech',
        'f4f4f6 e6e6ea e6e6ea fdfdfe d8d8e0 1c1c22 56565f 2a5cb8 a8a8b4 1a7040',
        '161616 252525 252525 353535 2a2a2a f2f4f8 b6b8bb 78a9ff 535353 46c880',
        'ee5396 be95ff 33b1ff 08bdba', 'sharp', ('b8246a 2a5cb8 b8246a 7038c0 0c6a70', 'c43878 78a9ff f16da6 c8a5ff 2dc7c4 46c880'),
        picture=_picture('circuit', '24262c 2c2f38 48505f 5a6a88 8a9cc0 d85a94', 52),
        title={'color': _both('223966', '8ab4fe')},
        corners={'tiles': 6, 'dialog': 6}, games={'size': 86, 'opacity': 90, 'move': 'flip'}, bar={'back': 'screen', 'border': 1.5, 'border_color': _both('8a9cc0', '535f78')}, layout={'bar_opacity': 88}),
    'Eldritch': _scheme(
        'cthulhu lovecraft tentacles octopus horror sea monster green purple neon',
        'f3f6fb e3e7f3 e3e7f3 fcfdfe d2d8ec 1c1e34 505678 0c6a48 a4acd0 0c6a48',
        '212337 292e42 292e42 414868 3b4261 ebfafa abb4da 37f499 7081d0 37f499',
        '37f499 04d1f9 a48cf2 f265b5', 'monsters', ('0c6a48 0c6a48 5c3cb8 0c6484 a82878', '158a5c 37f499 a48cf2 04d1f9 f265b5 f7c67f f1fc79'),
        picture=_picture('tentacles', '1c2444 2c3a68 4a6494 a8d0b0 c0d0e8 2c5474 1c3450 28264c 6a58a0 58b0a0', 47),
        title={'color': _both('115342', '37f499')},
        corners={'tiles': 18, 'dialog': 14}, games={'size': 85, 'opacity': 90, 'tilt': 6, 'move': 'swing'}, layout={'bar_opacity': 85}),
    'Cyberdream': _scheme(
        'cyber futuristic neon hexagon black bright cyan magenta transparent',
        'ffffff eaeaea eaeaea ffffff dcdee2 16181a 50565e 0057d1 acacac 00700a',
        '16181a 1e2124 1e2124 3c4048 2e3238 ffffff b0b6c0 5ef1ff 7b8496 5eff6c',
        '5ef1ff 5ea1ff bd5eff ff5ef1', 'geometric', ('0057d1 0057d1 a800a0 7a18c8 006a74 b01000', '2a68c8 5ef1ff ff7ef4 5eff6c ffbd5e d08cff f1ff5e'),
        picture=_picture('hexagons', '26282e 343840 444a58 5a90d8 a85cc8 58c0c8', 57),
        title={'color': _both('0d3163', '5ef1ff')},
        corners={'tiles': 14, 'dialog': 12}, games={'size': 84, 'opacity': 88, 'move': 'spin'}, bar={'border': 2, 'border_color': _both('0057d1', '5ea1ff')}, layout={'bar_opacity': 80}),
    'Melange': _scheme(
        'warm desert canyon mesa brown sand cactus soft earth',
        'f1f1f1 e9e1db e9e1db fbfaf9 dfd0c4 34281f 6e584a a04a00 a98a78 3a684a',
        '292522 34302c 34302c 4c4540 403a36 ece1d7 c1a78e e49b5d 867462 85b695',
        'e49b5d ebc06d d47766 a3a9ce', 'everyday', ('a04a00 a04a00 8a5a00 3a684a 465aa4 904180', 'a8602c e49b5d ebc06d e88878 85b695 a3a9ce cf9bc2'),
        picture=_picture('canyon', '5c6c84 94786c a8805c b0946c 94645c 84564a 6c443c 4a302c', 46),
        title={'color': _both('9b4802', 'e5a269')},
        corners={'tiles': 18, 'dialog': 14}, games={'size': 87, 'opacity': 92, 'move': 'hop'}, layout={'bar_opacity': 88}),
    'Challenger Deep': _scheme(
        'ocean trench jellyfish deep sea purple blue bright underwater',
        'f5f7fb e4e9f3 e4e9f3 fdfdfe d3dbec 1e1c31 545670 5a34c8 a6b3cc 1c7048',
        '1e1c31 2a2842 2a2842 454368 3a3858 cbe3e7 a6b3cc 91ddff 565575 95ffa4',
        '63f2f1 906cff ff8080 ffe9aa', 'sea', ('5a34c8 5a34c8 0c6484 a83448 1c7048', '7450d8 91ddff c9a1f1 ffb378 aaffe4 ffe9aa ff9a9a'),
        picture=_picture('jellyfish', '3a4478 2c3262 242850 88b8d8 8a70d0 c878b8 58b0c0', 53),
        title={'color': _both('4b2ea2', '91ddff')},
        corners={'tiles': 24, 'dialog': 18}, games={'size': 85, 'opacity': 90, 'drop': 8, 'move': 'swing'}, layout={'bar_opacity': 80}),
    'Fairyfloss': _scheme(
        'cotton candy pastel pink purple mint soap bubbles cute sweet',
        'fdf6fb f3e6f2 f3e6f2 fffcfe e8d4ea 3c3452 6a5e84 8a2c78 c8b0cc 1c6a4c',
        '443f5c 524c6e 524c6e 685f8c 625a84 f8f8f2 d8cce8 ffb8d1 8077a8 c2ffdf',
        'ffb8d1 c5a3ff c2ffdf ffea00', 'cute', ('8a2c78 8a2c78 5c3cb0 1c6a5c a8325c', 'a04c90 ffb8d1 c2ffdf d9c4ff fff08c'),
        picture=_picture('bubbles', '60587c 745f88 86668a a86c8c 6c9c8c 7c6ca8 bcb4bc', 49),
        title={'color': _both('8a2c78', 'ffbbd3')},
        corners={'tiles': 34, 'dialog': 26}, games={'size': 84, 'opacity': 92, 'move': 'bounce'}, bar={'border': 3, 'border_color': _both('c5a3ff', 'c5a3ff')}, layout={'bar_opacity': 82}),
    'Firewatch': _scheme(
        'lookout tower forest sunset fire orange mountains wallpaper pine evening',
        'fbf4ee f3e5da f3e5da fffcfa ecd3c2 2c2028 6a5058 a83c0c c8a898 2c6c44',
        '1e2027 2a2d36 2a2d36 424752 2f363e e6e5ff 9ba2b2 f0a070 585f6d 5ab977',
        'f0a070 d95360 dfb563 44a8b6', 'solid', ('a83c0c a83c0c a82c44 7a5600 1c6470', 'c4501c f0a070 dfb563 f08088 6cc4d0 7cd094'),
        picture=_picture('lookout', '44446c 845468 ac6850 b4844c c0a068 a06450 844c44 643a38 442830 2c2028 d0a058', 49),
        title={'color': _both('6a2e1a', 'eeaa85')},
        corners={'tiles': 16, 'dialog': 12}, games={'size': 86, 'opacity': 92, 'move': 'swing'}, layout={'bar_opacity': 88}),
    'Decay': _scheme(
        'decaycs lake mountains moon night blue pastel calm reflection',
        'f1f4f9 e2e8f1 e2e8f1 fcfdfe d2dbea 1c2438 505c78 2c5cb0 a4b0c8 24704c',
        '101419 1a1e23 1a1e23 303640 242931 d0d8e4 9aa6b8 94b4ef 4d5768 78dba9',
        '94b4ef c7a5e5 f9c9cb 91cedf', 'duotone', ('2c5cb0 2c5cb0 6a3ca0 a83450 1c6c74', '4c74bc 94b4ef d4b4f0 f6c9d4 91cedf 8fd8b0 f6e4b6'),
        picture=_picture('lake', '222a48 3c4a78 7884ac d4d4dc c8d0e4 5c6c9c 48547f 363f64 20273f', 47),
        title={'color': _both('264886', 'bbcbe8')},
        corners={'tiles': 22, 'dialog': 16}, games={'size': 86, 'opacity': 90, 'move': 'bounce'}, layout={'bar_opacity': 85}),
    'Aura': _scheme(
        'purple green orbit planets rings dark star black hole neon',
        'f6f4fb e8e4f4 e8e4f4 fdfcff dad2f0 1c1830 585070 6a34d0 b0a4d0 0c6c54',
        '15141b 211f2c 211f2c 34313f 3d375e edecee b0adb8 a992ff 6d6d6d 61ffca',
        'a277ff 61ffca ffca85 ff6767', 'space', ('6a34d0 6a34d0 0c6c54 9a5000 b02840', '8058d8 b79cff 61ffca ffca85 ff8a8a'),
        picture=_picture('orbits', '1c1a2c 28243c a078f0 60d0b0 e8b080 e87080 dcd8e8', 50),
        title={'color': _both('472788', 'bdadfa')},
        corners={'tiles': 26, 'dialog': 20}, games={'size': 83, 'opacity': 88, 'move': 'spin'}, layout={'bar_opacity': 80}),
    'Pixel Meadow': _scheme(
        'pixel art 8 bit 16 bit game house trees flowers clouds green farm',
        'f3f7ec e4edd6 e4edd6 fcfdf8 d3e2c0 22301c 50604a 2c6a2c a4b494 2c6a2c',
        '18241c 24342a 24342a 34483a 42583e f0f6e4 b8c8ac f0c860 607860 90d870',
        'f0c860 e07870 fcfdf8 70a8d8', 'quest', ('2c6a2c 2c6a2c a03c30 2a5c94 8a5a0c', '4a7c38 f0c860 a0dc80 90c8f0 f0a0a8'),
        picture=_picture('meadow', '5c8cb4 7aa4bc a0b8b4 c4ccc4 98aebc 5c8c8c 5a8c70 5c8c50 84a858 5a8a48 3c6844 5c4438 b05c48 bca888 d08890 d8b868', 45),
        corners={'tiles': 4, 'dialog': 4}, games={'size': 86, 'opacity': 95, 'move': 'hop'}, bar={'border': 3, 'border_color': _both('5c8c50', '84a858')}, layout={'bar_opacity': 90}),
    'Pixel Pocket': _scheme(
        'pixel art 8 bit handheld console four greens retro platform jump run coins',
        'eef4d0 dce6b0 dce6b0 f8fbe6 c8d890 1c3424 44583c 2c5c38 94a868 2c5c38',
        '14241c 20362a 20362a 2e4a38 3c5c40 e4f0b8 a8bc80 b8d060 54704c b8d060',
        'e4f0b8 7c9a4c b8d060 4c7448', 'arcade', ('2c5c38 2c5c38', '4c7448 b8d060'),
        picture=_picture('platforms', 'a4b45c 7c9a4c 4c7448 2c4c3c', 48),
        corners={'tiles': 0, 'dialog': 0}, title={'color': _both('2a5635', 'b8d060'), 'style': 'bold'}, games={'size': 85, 'opacity': 95, 'move': 'hop'},
        bar={'back': 'screen', 'border': 4, 'border_color': _both('2c5c38', '7c9a4c')}, layout={'bar_opacity': 90}),
    'Pixel Castle': _scheme(
        'pixel art 16 bit game fantasy moon night bats forest purple knight',
        'f7f3fa ebe3f1 ebe3f1 fefcff dccfe6 2a1c3c 5e4c70 6c3a90 b09cc0 2c7440',
        '1a1230 281e44 281e44 382c5a 483a70 f6eefc bcaed0 f0c070 6c5c8c 90d8a0',
        'f0c070 c87c80 d8c8f0 8c60b0', 'quest', ('6c3a90 6c3a90 94480c a03058 2c5c90', '7c4c9c f0c070 e0a0d8 f09890 a8b8f8'),
        picture=_picture('castle', '3c3464 5c4480 94588c c87c80 d8c8a4 c0b4c8 6c4a7c 382c54 5c4878 241f40 3c3860 e0a858', 48),
        title={'color': _both('5f347f', 'f0c277')},
        corners={'tiles': 4, 'dialog': 4}, games={'size': 86, 'opacity': 90, 'move': 'swing'}, bar={'border': 3, 'border_color': _both('6c3a90', '94588c')}, layout={'bar_opacity': 88}),
    'Pixel City': _scheme(
        'pixel art night rain neon street cyberpunk skyline windows pink cyan',
        'f4f2fa e4e0f0 e4e0f0 fdfcff d2cce6 201c3c 544e74 a0246c a8a0c4 0c705c',
        '141228 221e40 221e40 322c58 403870 f0eefc b4aed4 ff80b8 605890 60e0c0',
        'ff80b8 60d8e0 f0c860 8060d0', 'pixel', ('a0246c a0246c 0c6878 5c3cb0', 'b03878 ff80b8 60d8e0 f0c860'),
        picture=_picture('rain', '2c2850 4c3870 7c4c84 4c4070 3a3260 2c2850 242244 d8a868 78b8c8 e06098 58c0c8 d8b058 a0b0d8', 49),
        title={'color': _both('662056', 'faa1cc')},
        corners={'tiles': 2, 'dialog': 2}, games={'size': 86, 'opacity': 90, 'move': 'flip'},
        bar={'back': 'screen', 'border': 2, 'border_color': _both('a0246c', '60d8e0')}, layout={'bar_opacity': 85}),
    'Pixel Island': _scheme(
        'pixel art beach palm sunset sea summer holiday boat orange pink blue',
        'fdf4ef f8e4da f8e4da fffbf9 f2cfc0 34203c 6c5068 a83850 c8a4a0 1c7464',
        '241a3c 322650 322650 443668 584478 fcf0e8 ccb4c8 ffb080 74609c 80dcb8',
        'ffb080 e07090 f8dc98 6080d0', 'pixel', ('a83850 a83850 94480c 34589c 1c6c60', 'c04c6c ffb080 f8dc98 98b8f8 80dcb8'),
        picture=_picture('island', '4c4888 8c5490 d07488 e0a078 e8c48c 5c6ca4 466094 3a4c80 a8b4c8 d0ac84 a07c70 4c3850 5c8064 d8ccc0', 46),
        title={'color': _both('91334c', 'ffba90')},
        corners={'tiles': 4, 'dialog': 4}, games={'size': 86, 'opacity': 92, 'move': 'bounce'}, layout={'bar_opacity': 85}),
    'Pixel Moon': _scheme(
        'pixel art space planet rocket stars astronaut saturn galaxy',
        'f3f3fa e2e2f0 e2e2f0 fcfcff d0d0e6 1e1e3a 50507a a83c34 a0a0c0 1c7050',
        '12122a 1e1e40 1e1e40 2e2e58 3c3c70 eeeefc b0b0d4 78d4e4 5c5c90 80e0a8',
        '78d4e4 e07060 eeeefc 8480d0', 'arcade', ('a83c34 a83c34 3a48a0 0c6878', 'b84840 78d4e4 f0a078 b8b0f8 f0d890'),
        picture=_picture('moonbase', '1e1c40 2c2858 44386c c8c4d8 d09070 b06c70 84547c b8a08c 8480a0 aca8bc 58547c c85c60 c8c4cc 70b8c8', 49),
        title={'color': _both('632d37', '78d4e4')},
        corners={'tiles': 4, 'dialog': 4}, games={'size': 85, 'opacity': 90, 'drop': 6, 'move': 'hop'}, bar={'border': 2, 'border_color': _both('8480a0', '8480a0')}, layout={'bar_opacity': 80}),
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
