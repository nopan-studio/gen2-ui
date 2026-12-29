"""Unit tests that need no console files."""
import json
import os
import random
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from gen2ui import __main__ as cli, build, device, editor, gradient, lan, mtp, ns2inputs, theme  # noqa: E402
from gen2ui.formats import texcodec, usd, yaz0  # noqa: E402
from gen2ui.patches import cursor, digits, game_card, palette, toast  # noqa: E402

HEADER = b'Yaz0' + bytes(12)


class Yaz0(unittest.TestCase):
    def test_round_trip(self):
        rnd = random.Random(1)
        for data in (b'', b'a', bytes(1000), bytes(rnd.randrange(4) for _ in range(5000)),
                     bytes(rnd.randrange(256) for _ in range(3000))):
            for pack in (yaz0.compress, yaz0.store):
                self.assertEqual(yaz0.decompress(pack(data, HEADER)), data)

    def test_compress_shrinks_repeats(self):
        data = b'abcdefgh' * 500
        self.assertLess(len(yaz0.compress(data, HEADER)), len(data) // 10)


class UserData(unittest.TestCase):
    def test_round_trip(self):
        ents = [['C_W', usd.INT, [98, 98, 98, 98]], ['S_RoundRadius', usd.FLOAT, [10.5]], ['Name', usd.STRING, 'x']]
        self.assertEqual(usd.parse(usd.build(ents)), ents)

    def test_system_data_kept(self):
        # a stock root pane's usd1: one 'ui2dsys' entry (type 3) holding nested data with its own
        # offsets ("Auto" / "Manual"); it must come back byte for byte, also after an edit
        u = bytes.fromhex('01000000640000000c00000001000300000001000800000000000000020000001000000015000000'
                          '4175746f004d616e75616c00') + bytes(0x34) + b'ui2dsys\0'
        e = usd.parse(u)
        self.assertEqual(e[0][1], 3)
        self.assertEqual(len(e[0][2].data), 0x58)
        self.assertEqual(bytes(usd.build(e)), u)
        e2 = usd.parse(usd.build(usd.round_radius(4.0)(e)))
        self.assertEqual(e2[0], e[0])
        self.assertEqual(usd.get(e2, 'S_RoundRadius'), [4.0])
        self.assertEqual(usd.parse(usd.build_paired(e))[0], e[0])

    def test_setkey(self):
        e = usd.round_radius(7.0)([['C_W', usd.INT, [9, 0, 0, 0]]])
        self.assertEqual(usd.get(e, 'S_RoundRadius'), [7.0])
        self.assertEqual(usd.get(e, 'C_W'), [9, 0, 0, 0])


class Palette(unittest.TestCase):
    def table(self):
        return bytes([1, 0, 2, 4]) + bytes(range(32))

    def test_get_edit(self):
        t = palette.edit(self.table(), {(palette.DARK, 3): (10, 20, 30), (palette.LIGHT, 1): (1, 2, 3, 4)})
        self.assertEqual(palette.get(t, palette.DARK, 3), (10, 20, 30, 255))
        self.assertEqual(palette.get(t, palette.LIGHT, 1), (1, 2, 3, 4))
        self.assertEqual(palette.get(t, palette.LIGHT, 2), palette.get(self.table(), palette.LIGHT, 2))

    def test_bounds(self):
        with self.assertRaises(AssertionError):
            palette.get(self.table(), 2, 1)
        with self.assertRaises(AssertionError):
            palette.get(self.table(), 0, 0)


class Toast(unittest.TestCase):
    def setUp(self):
        from PIL import Image
        self.old = np.array(Image.open(toast.ASSET).convert('L'))
        self.a = toast.edge_atlas(self.old)

    def test_edge_coverage(self):
        x, y, w, h = toast.OUTLINE
        mid = self.a[y:y + h, x + w // 2]
        # 2/3 px, supersampled 8x: within one sample (1/8) of 2/3
        self.assertLessEqual(abs(int(mid[0]) - 255 * toast.EDGE_W), 255 / 8)
        self.assertEqual(mid[1], 0)
        self.assertEqual(mid[-1], mid[0])

    def test_plate_alpha_and_corner(self):
        x, y, w, h = toast.PLATE
        self.assertEqual(self.a[y + h // 2, x + w // 2], toast.TOAST_PLATE_ALPHA)
        self.assertEqual(self.a[y, x], 0)                             # rounded corner is clear

    def test_plate_thinned_under_the_edge(self):
        """Plate x (1 - ring) + ring = the outer coverage: no darker corner under the edge."""
        x, y, w, h = toast.PLATE
        p = self.a[y:y + h, x:x + w] / 255
        x, y = toast.OUTLINE[:2]
        r = self.a[y:y + h, x:x + w] / 255
        o = toast.TOAST_PLATE_ALPHA / 255
        outer = toast._rrect(w, h, 0, 0, w, h, toast.FLOAT_R)
        inner = np.clip(outer - r, 0, 1)
        self.assertLess(abs(p * (1 - r) - o * inner).max(), 0.02)

    def test_battery_cell_kept(self):
        x, y, w, h = toast.BATTERY
        self.assertTrue((self.a[y:y + h, x:x + w] == self.old[y:y + h, x:x + w]).all())


class Ns2Textures(unittest.TestCase):
    def test_bc4_channel_mapping(self):
        """White picture whose alpha comes from the red channel (mapping 1, 1, 1, R)."""
        img = np.zeros((8, 8), np.uint8)
        img[2:6, 1:7] = 255
        data = b''.join(texcodec.bc4_block(img[by:by + 4, bx:bx + 4].reshape(16))
                        for by in (0, 4) for bx in (0, 4))
        t = dict(fmt=0x1d01, w=8, h=8, tile=1, layout=0, size=len(data), data=0, comp=0x02010101)
        try:
            rgba = ns2inputs.decode(data, t)
        except ImportError:
            self.skipTest('texture2ddecoder not installed')
        self.assertTrue((rgba[..., :3] == 255).all())
        self.assertTrue((rgba[..., 3] == img).all())

    def test_find(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, 'x', 'romfs', 'Font2')
            os.makedirs(p)
            open(os.path.join(p, 'Font.Nin_Ounce_NVN2.bfarc.zs'), 'wb').close()
            self.assertTrue(ns2inputs.find(d, ns2inputs.FONT).endswith('Font.Nin_Ounce_NVN2.bfarc.zs'))
            self.assertIsNone(ns2inputs.find(d, ns2inputs.ICONS_ARCHIVE))
            with self.assertRaises(FileNotFoundError):
                ns2inputs.extract(d, os.path.join(d, 'out'))


class PackagedData(unittest.TestCase):
    def test_targets(self):
        t = json.load(open(build.TARGETS))
        paths = [e['path'] for e in t['archives'] + t['files']]
        self.assertEqual(len(paths), len(set(paths)))
        for e in t['archives'] + t['files']:
            self.assertRegex(e['path'], r'^[0-9A-F]{16}/romfs/')
            self.assertRegex(e['stock_sha1'], r'^[0-9a-f]{40}$')
        self.assertTrue(all(e['path'].endswith('.szs') for e in t['archives']))

    def test_digit_corrections(self):
        for w, h in ((14, 240), (28, 480)):
            self.assertEqual(digits.correction(w, h).shape, (h, w))
        self.assertEqual(sorted(digits._place()), list(range(10)))

    def test_rainbow(self):
        img = cursor.rainbow_image(16)
        self.assertEqual(img.shape, (16, 16, 3))
        self.assertEqual(len(cursor.RAINBOW), 36)


class Themes(unittest.TestCase):
    def setUp(self):
        self.addCleanup(theme.use)

    def table(self):
        return palette.edit(bytes([1, 0, 2, 116]) + bytes(2 * 116 * 4),
                            {(palette.DARK, 5): (45, 45, 45), (palette.LIGHT, 5): (235, 235, 235)})

    def colours(self, data=None):
        from gen2ui.recipe.colours import color_table
        theme.use(theme.Theme(data))
        return color_table(self.table(), None)

    def test_defaults_match_the_build(self):
        # the defaults shown in the editor are the colours the standard build writes
        t = self.colours()
        ids = dict(background=5, plate=13, dialog=44, card=95, text=9, subtext=12, accent=92, line=98, online=22)
        for block, mode in enumerate(theme.MODES):
            for k, pid in ids.items():
                self.assertEqual('#%02x%02x%02x' % palette.get(t, block, pid)[:3], theme.COLOURS[k][block], (mode, k))
        self.assertEqual(theme.CURSOR_COLOURS, tuple('#%02x%02x%02x' % c for _, c in cursor.ANCHORS))
        self.assertEqual(theme.TURN_FRAMES, cursor.LOOP_FRAMES)
        from gen2ui.patches import home_nav
        from gen2ui.recipe import dialogs
        self.assertEqual(theme.NUMBERS['corners', 'tiles'][0], home_nav.TILE_RADIUS)
        self.assertEqual(theme.NUMBERS['corners', 'dialog'][0], dialogs.DIALOG_RADIUS)
        self.assertEqual(home_nav.TILE_RADIUS + cursor.TILE_GAP, cursor.RADIUS_HOME)

    def test_spelled_out_defaults_change_nothing(self):
        s = theme.schema()
        data = dict(s['colours'], cursor={'colors': s['cursor'], 'turn_frames': 400}, corners={'tiles': 12, 'dialog': 10.7})
        self.assertEqual(self.colours(data), self.colours())
        th = theme.Theme(data)
        self.assertEqual((th.cursor_colours, th.turn_frames, th.tile_radius, th.dialog_radius), (None,) * 4)

    def test_colours(self):
        std, t = self.colours(), self.colours({'dark': {'background': '#102030', 'accent': '#ff8000'}})
        self.assertEqual(palette.get(t, palette.DARK, 5)[:3], (16, 32, 48))
        self.assertEqual(palette.get(t, palette.DARK, 92)[:3], (255, 128, 0))
        for pid in range(1, 117):
            self.assertEqual(palette.get(t, palette.LIGHT, pid), palette.get(std, palette.LIGHT, pid))
        w = 200 / 255                                       # lock column on screen: background + 10
        for c, col in zip((16, 32, 48), palette.get(t, palette.DARK, 36)):
            self.assertAlmostEqual(col * (1 - w) + c * w, c + 10, delta=0.5)

    def test_selection_solved_for_the_screen(self):
        t = self.colours({'dark': {'background': '#102030', 'select': '#304050'}})
        for c, b, want in zip(palette.get(t, palette.DARK, 6), (16, 32, 48), (48, 64, 80)):
            self.assertAlmostEqual(c * 0.87 + b * 0.13, want, delta=0.5)

    def test_cursor(self):
        std = cursor.rainbow_image(16)
        theme.use(theme.Theme({'cursor': {'colors': ['#ff0000', '#00ff00', '#0000ff', '#ffffff'], 'turn_frames': 200}}))
        self.assertFalse(np.array_equal(cursor.rainbow_image(16), std))
        self.assertEqual(cursor.rainbow_at(90), [0, 255, 0])
        self.assertEqual(cursor.loop_frames(), 200)
        theme.use()
        self.assertTrue(np.array_equal(cursor.rainbow_image(16), std))

    def test_still_gradients(self):
        from struct import pack
        from gen2ui.formats import flyt

        def layout(vtx):
            p = bytes(flyt.VERTEX_COLORS) + vtx + bytes(36)
            return (b'FLYT' + b'\xff\xfe' + pack('<HIIHH', 20, 0, 20 + 8 + len(p), 1, 0)
                    + b'pic1' + pack('<I', 8 + len(p)) + p)

        def corners(lyt):
            p = flyt.parts(lyt)[0][1]
            return bytes(p[flyt.VERTEX_COLORS:flyt.VERTEX_COLORS + 16])
        src = layout(cursor.GRADIENT)
        self.assertEqual(corners(src), cursor.GRADIENT)
        self.assertEqual(cursor.theme_gradient(src), src)                        # standard look
        theme.use(theme.Theme({'cursor': {'colors': ['#ff0000'] * 4}}))
        self.assertEqual(corners(cursor.theme_gradient(src)), b'\xff\0\0\xff' * 4)
        from gen2ui.patches import ring_glow
        self.assertEqual(corners(cursor.theme_gradient(layout(ring_glow.HALO_COLORS))), b'\xff\x80\x80\xff' * 4)
        one = layout(cursor.GRADIENT[:4] + bytes(12))
        self.assertEqual(cursor.theme_gradient(one), one)

    def picture(self, **more):
        import base64
        import io
        from PIL import Image
        b = io.BytesIO()
        Image.new('RGB', (320, 180), (255, 0, 0)).save(b, 'PNG')
        return dict(more, image='data:image/png;base64,' + base64.b64encode(b.getvalue()).decode())

    def test_layout_values(self):
        for bad in ({'x': 1}, {'title_y': -100}):
            self.assertRaises(theme.ThemeError, theme.Theme, {'layout': bad})
        # free placement is gone: an older theme with it opens, within the limits
        old = theme.Theme({'digits': 'rounded', 'layout': {'free': True, 'tile_size': 390, 'row_x': 50, 'title_y': -100, 'buttons': {'shop': [3, -4]}}})
        self.assertEqual((old.layout['tile_size'], old.layout['title_y'], set(old.layout)), (320, 0, set(theme.LAYOUT)))
        self.assertIsNone(theme.Theme({'layout': {'tile_size': 256, 'bar_spacing': 92.5}}).layout)
        v = theme.Theme({'layout': {'bar_y': 12}}).layout
        self.assertEqual((v['bar_y'], v['tile_size'], v['title_size']), (12, 256, 24))
        from gen2ui.patches import home_layout, home_nav
        from gen2ui.recipe import home
        n = theme.NUMBERS
        self.assertEqual(n['layout', 'title_size'][0], home.TITLE_FONT)
        self.assertEqual(n['layout', 'bar_spacing'][0], home_nav.ROW_STEP)
        self.assertEqual(n['layout', 'tile_size'][0] + n['layout', 'tile_gap'][0], home_layout.TILE + home_layout.GAP)
        self.assertEqual(home_layout.bar_x(200, 92.5), 198)                      # stays on the screen
        self.assertEqual(home_layout.bar_x(-200, 130), -48)

    def test_picture(self):
        from gen2ui.patches import home_layout
        th = theme.Theme({'picture': self.picture(strength=50), 'dark': {'background': '#204060'}})
        px = home_layout.picture_pixels(th.picture, th.picture_blur)
        self.assertEqual(px.shape, (90, 160, 4))
        self.assertTrue((px == (255, 0, 0, 255)).all())
        self.assertEqual(home_layout.mix((32, 64, 96), 50), ((16, 32, 48), (144, 160, 176)))
        t = self.colours({'picture': self.picture(strength=50), 'dark': {'background': '#204060'}})
        self.assertEqual(palette.get(t, palette.DARK, home_layout.BLACK_ID)[:3], (16, 32, 48))
        self.assertEqual(palette.get(t, palette.DARK, home_layout.WHITE_ID)[:3], (144, 160, 176))

    def test_sharp_picture(self):
        from gen2ui.formats import bntx, texcodec
        from gen2ui.patches import home_layout
        th = theme.Theme({'picture': self.picture(blur=0)})
        self.assertEqual((th.picture_blur, th.picture_strength), (0, 60))
        self.assertRaises(theme.ThemeError, theme.Theme, {'picture': self.picture(blur=False)})
        self.assertEqual(home_layout.sharp_pixels(th.picture).shape, (540, 960, 3))
        data, w, h, bh, fmt, _ = home_layout._texture(th.picture, 0)
        self.assertEqual((w, h, bh, fmt, len(data)), (960, 540, 1, 0x1a01, 1920 * 144))
        rng = np.random.default_rng(1)                                           # the fast encoder is as good as the plain one
        a = np.uint8(np.clip(rng.normal(0, 9, (32, 64, 3)).cumsum(1) + 128, 0, 255))
        a[:8, :8] = 77
        def error(tex):
            lin, out = bntx.deswizzle(tex, 16, 8, 8, 1), np.zeros((32, 64, 3))
            for n in range(128):
                c0, c1 = (int.from_bytes(lin[8 * n + i:8 * n + i + 2], 'little') for i in (0, 2))
                self.assertGreaterEqual(c0, c1)                                  # opaque
                e, bits = [np.array(texcodec._from565(c), float) for c in (c0, c1)], int.from_bytes(lin[8 * n + 4:8 * n + 8], 'little')
                pal = [e[0], e[1], (2 * e[0] + e[1]) / 3, (e[0] + 2 * e[1]) / 3]
                for k in range(16):
                    out[n // 16 * 4 + k // 4, n % 16 * 4 + k % 4] = pal[bits >> 2 * k & 3]
            return np.abs(out - a).mean()
        self.assertLess(error(texcodec.bc1_picture(a, 1)), error(texcodec.bc1(a, 1)) + .2)

    def test_games_and_bar(self):
        self.assertEqual((theme.Theme({}).games, theme.Theme({'games': {'move': 'none'}, 'bar': {'names': True}}).bar), (None, None))
        th = theme.Theme({'games': {'size': 80}, 'bar': {'names': False}})
        self.assertEqual(th.games, {'size': 80, 'opacity': 100, 'tilt': 0, 'width': 100, 'drop': 0, 'move': 'none'})
        self.assertEqual(th.bar, {'names': False, 'back': 'fitted', 'thickness': 100, 'border': 0, 'border_colours': None})
        self.assertEqual(th.layout, {k: theme.NUMBERS['layout', k][0] for k in theme.LAYOUT})
        gone = theme.Theme({'games': {'angle': 19, 'center': True}, 'bar': {'side': 'left'}})      # they broke the console's scrolling
        self.assertEqual((gone.games, gone.bar, gone.layout), (None, None, None))
        for bad in ({'games': {'size': 10}}, {'games': {'move': 'x'}}, {'bar': {'names': 1}}, {'bar': {'thickness': 20}},
                    {'games': {'width': 10}}, {'bar': {'border': 9}}, {'bar': {'border_color': 'red'}}):
            self.assertRaises(theme.ThemeError, theme.Theme, bad)
        self.assertIsNone(theme.Theme({'games': {'lean': 1}, 'bar': {'border_color': '#010203'}}).games)      # a setting that is gone, no border

    def test_game_movements_in_the_installer(self):
        """Its table of movements is the same."""
        import re
        from gen2ui.patches.home_layout import MOVE_CURVES
        self.assertEqual(tuple(MOVE_CURVES), theme.GAME_MOVES)
        source = open(os.path.join(os.path.dirname(__file__), '..', 'installer', 'source', 'core', 'theme.c'), encoding='utf-8').read()
        keys = lambda text: tuple((float(a), float(b)) for a, b in re.findall(r'\{(-?[\d.]+), (-?[\d.]+)\}', text))
        named = {n: keys(v) for n, v in re.findall(r'#define (OVER|BOUNCE) (.+)', source)}
        table = re.search(r'GAME_CURVES\[TM_COUNT\]\[4\] = \{(.*?)\};', source, re.S)[1]
        found = {}
        for name, body in re.findall(r'\[TM_(\w+)\] = (.*?)(?=\[TM_|\Z)', table, re.S):
            found[name.lower()] = {('turn', 'x', 'y', 'up')[int(i)]: named.get(v.strip(' ,{}\n')) or keys(v)
                                   for i, v in re.findall(r'\[(\d)\] = (.*?)(?=, \[\d\]|\Z)', body, re.S)}
        self.assertEqual(found, {k: v for k, v in MOVE_CURVES.items() if v})

    def test_bar_border(self):
        from gen2ui.patches import home_layout, palette
        data = {'bar': {'border': 3, 'border_color': {'dark': '#010203'}}, 'light': {'line': '#040506'}}
        self.assertEqual(theme.Theme(data).bar['border_colours'], ((4, 5, 6), (1, 2, 3)))        # else the divider lines'
        table = self.colours(data)
        self.assertEqual([palette.get(table, b, home_layout.BORDER_ID)[:3] for b in (0, 1)], [(4, 5, 6), (1, 2, 3)])

    def test_ready_themes(self):
        """Every ready-made theme is right, and can be read in both console themes."""
        from gen2ui import ready

        def light(rgb):
            r, g, b = (v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in (c / 255 for c in rgb))
            return .2126 * r + .7152 * g + .0722 * b

        def contrast(a, b):
            low, high = sorted((light(a), light(b)))
            return (high + .05) / (low + .05)
        names = [t['theme']['name'] or t['label'] for t in ready.themes()]
        self.assertEqual(len(ready.built_in()), 5)
        self.assertLessEqual({*ready.SHORT, *ready.CREDITS}, {*names})
        for t in ready.themes():
            th = theme.Theme(t['theme'])
            for b in (0, 1):
                behind = {k: th.shown(b, k) for k in ('background', 'plate', 'dialog', 'card', 'select')}
                if th.gradient_colours:
                    behind.update(first=th.gradient_from[b], second=th.gradient_colours[b])
                if th.stage and th.stage['band']:                    # behind the footer and titles under the games
                    behind['band'] = th.stage['band'][b]
                for k, rgb in behind.items():
                    self.assertGreaterEqual(contrast(th.shown(b, 'text'), rgb), 4.5, (t['label'], b, k))
                    if k in ('background', 'first', 'second'):
                        self.assertGreaterEqual(contrast(th.shown(b, 'subtext'), rgb), 4.4, (t['label'], b, k))
                    if k != 'plate' and k != 'card':
                        self.assertGreaterEqual(contrast(th.shown(b, 'accent'), rgb), 3, (t['label'], b, k))

    def test_ready_pictures(self):
        """HOME can be read on every ready-made picture, blended as the console does it: its texts anywhere, the game titles at their height."""
        import numpy as np
        from gen2ui import ready
        from gen2ui.patches import home_layout

        def light(rgb):
            c = np.asarray(rgb) / 255
            return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4) @ (.2126, .7152, .0722)

        def contrast(rgb, behind):                          # small bright things, like stars, may be under a letter
            a, b = light(rgb), light(behind)
            return np.percentile((np.maximum(a, b) + .05) / (np.minimum(a, b) + .05), .5)
        found = [(t['label'], theme.Theme(t['theme'])) for t in ready.themes() if 'picture' in t['theme']]
        self.assertGreaterEqual(len(found), 45)
        for name, th in found:
            pixels = home_layout.sharp_pixels(th.picture)[::3, ::3] / 255
            for b in (0, 1):
                black, white = (np.array(c) for c in home_layout.mix(th.shown(b, 'background'), th.picture_strength))
                behind = black + (white - black) * pixels
                self.assertGreaterEqual(contrast(th.shown(b, 'text'), behind), 4.5, (name, b))
                title = th.title_colours[b] if th.title_colours else th.shown(b, 'accent')
                band = behind if th.columns or th.dock or th.stage else behind[26:56]          # a moon at this height: then as well as any text
                self.assertGreaterEqual(contrast(title, band), min(4.4, contrast(th.shown(b, 'text'), band) - .01), (name, b, 'title'))

    def test_ready_start_up(self):
        """Every ready-made theme but the standard look has its own start-up pictures, small enough for the installers there are."""
        from gen2ui import device, ready, ready_splash, splash
        found = {t['label']: t['theme'].get('splash') for t in ready.themes()}
        self.assertIsNone(found.pop('Standard'))
        for name, pictures in found.items():
            self.assertEqual({*pictures}, {*splash.NAMES}, name)
        self.assertEqual(len({p['hekate'] for p in found.values()}), len(found))
        for t in ready.themes():
            for k, im in theme.Theme({'splash': t['theme'].get('splash', {})}).splash.items():
                self.assertEqual(im.size, splash.SIZES[k], t['label'])
                if k == 'logo':                              # the screen around it is black
                    self.assertEqual(im.getpixel((0, 0)), (0, 0, 0), t['label'])
        largest = max(ready.themes(), key=lambda t: sum(map(len, t['theme'].get('splash', {}).values())))
        self.assertLess(len(device.compile_theme(largest['theme'])), 4 << 20)                 # Gen2 Installer 1.5.0 takes no more
        data = {k: v for k, v in ready.built_in()[0].items() if k != 'splash'}
        self.assertEqual(ready_splash.pictures(data), ready.built_in()[0]['splash'])

    def test_gone_arrangements(self):
        """A theme with an arrangement of beta.10 that is gone still opens, with the standard row."""
        for style in theme.GONE_STYLES:
            th = theme.Theme({'columns': {'style': style, 'side': 'right'}, 'buttons': ['album', 'power'], 'dark': {'accent': '#ff0000'}})
            self.assertIsNone(th.columns)
            self.assertEqual((th.buttons, th.shown(1, 'accent')), (('album', 'power'), (255, 0, 0)))

    def test_ready_side_bar(self):
        """Themes with the bar at a side say so, and none is inside the app."""
        from gen2ui import ready
        for t in ready.themes():
            self.assertEqual(any(k in t['label'] for k in (ready.SIDE_BAR, *ready.BAR_PLACES.values())), 'columns' in t['theme'], t['label'])
            self.assertEqual(ready.DOCK in t['label'], 'dock' in t['theme'], t['label'])
            self.assertEqual(ready.STAGE in t['label'], 'stage' in t['theme'], t['label'])
        self.assertFalse(any('columns' in t or 'dock' in t or 'stage' in t for t in ready.built_in()))

    @staticmethod
    def _cursors():
        """Ways the console may choose what a direction selects: its rule is not known, so an arrangement has to work with all.
        Boxes are (x, y, half width, half height)."""
        def ahead(boxes, i, way, wide):
            x, y, w, h = boxes[i]
            for j, (u, v, a, b) in enumerate(boxes):
                along, off = (u - x) * way[0] + (v - y) * way[1], abs((u - x) * way[1]) + abs((v - y) * way[0])
                beside = off < ((h + b) if way[0] else (w + a))      # their touch areas share a line in this direction
                if along > 1 and off <= wide * along:
                    yield j, along, off, beside

        def least(cost, wide):
            return lambda boxes, i, way: min(((cost(along, off, beside), j) for j, along, off, beside in ahead(boxes, i, way, wide)), default=(0, None))[1]
        weighted, straight = least(lambda along, off, _: along + 2 * off, 2), least(lambda along, off, _: along * along + off * off, 2)
        in_line = least(lambda along, off, beside: (not beside, along + off), 2)
        return {'weighted': weighted, 'straight': straight, 'in line': in_line}

    def test_columns_reach(self):
        """What is selected can go to every game and button and back, with any of the cursor's possible rules; nothing overlaps, and
        a title of usual length above a selected game of the open styles meets no other game. Seen on a console: up and down
        never reach the first and the last button of a bar at a side, so here they do not either, and still all is reached."""
        from gen2ui import reach
        from gen2ui.patches import home_columns as C
        styles = [{'style': g, 'count': n, 'rows': r} for g in C.GRIDS for r in C.MOST for n in range(1, C.MOST[r] + 1)]
        styles += [{'style': s} for s in C.STYLES if s not in C.GRIDS]
        rnd = random.Random(3)
        for cols, own in (({**s, 'side': side, 'bar': bar, 'bar_y': rnd.uniform(-70, 70)}, own) for s in styles for side in ('left', 'right') for bar in C.BARS for own in range(1, 10)):
            cols['size'] = rnd.choice((90, 100, 300, 400, None, rnd.uniform(100, 260))) or C.shape({**{'count': 3, 'rows': 2}, **cols})['size']
            th = theme.Theme({'columns': cols, 'buttons': rnd.sample(list(theme.ICONS), own)})
            cols = th.columns
            look, (games, last), along, step = C.shape(cols), C.places(cols), C.bar_sign(cols), C.step(cols)
            n = len(cols['buttons'])
            self.assertEqual(n, min(own, C.room(cols)))
            self.assertTrue(step >= 46 and len(games) <= 12, cols)
            self.assertEqual({w for _, _, w in games}, {look['size']}, cols)     # the console gives no game a size of its own
            self.assertAlmostEqual(min(x for x, _, _ in games), -max(x for x, _, _ in games))
            boxes = [(x, y, w * reach.HIT, w * reach.HIT) for x, y, w in games] + [(last[0], last[1], last[2] / 2, last[2] / 2)]
            first = len(boxes)
            boxes += [(*C.button_at(cols, i), *((step / 2 - 1, 28) if along else (28, min(step, C.BUTTON_H) / 2 - 1))) for i in range(n)]
            self.assertTrue(all(abs(x) + w <= 640 and abs(y) + h <= 360 for x, y, w, h in boxes), cols)
            for i, (x, y, w, h) in enumerate(boxes):
                for u, v, a, b in boxes[:i]:
                    self.assertTrue(abs(x - u) >= w + a - .01 or abs(y - v) >= h + b - .01, (cols, i))
            for name, goes in self._cursors().items():
                to = []
                for i in range(len(boxes)):
                    to.append({goes(boxes, i, way) for way in ((1, 0), (-1, 0))} - {None})
                    to[-1] |= {goes(boxes, i, way) for way in ((0, 1), (0, -1))} - {None} - (set() if along else {first, first + n - 1})
                for i in range(len(boxes)):
                    seen, todo = {i}, [i]
                    while todo:
                        more = to[todo.pop()] - seen
                        seen |= more
                        todo += more
                    self.assertEqual({*range(len(boxes))} - seen, set(), (name, cols, i))
            if cols['style'] in ('grid', 'round'):
                continue
            for i, (x, y, w) in enumerate(games):
                k = w / look['size']
                middle, half, room = y + k * (look['size'] / 2 + 34 + look['title_y']), k * look['font'] / 2, 85 * k
                self.assertLess(middle + half, 331 if along else 255, (cols, i))      # under the profiles; on the screen
                for u, v, a, b in boxes[:i] + boxes[i + 1:]:
                    self.assertTrue(abs(x - u) >= room + a or abs(middle - v) >= half + b, (cols, i))

    @staticmethod
    def _arrangements(count):
        """Themes with places anywhere the settings allow."""
        import random
        rnd = random.Random(7)
        for _ in range(count):
            yield {'layout': {k: round(rnd.uniform(*theme.NUMBERS['layout', k][1:]), 1) for k in theme.LAYOUT if rnd.random() < .7}}

    def test_reach(self):
        """Nothing the D-pad selects overlaps or makes the games scroll, for any theme; what is right stays as it is."""
        from gen2ui import reach
        for data in self._arrangements(1500):
            v = theme.Theme(data).layout or {k: theme.NUMBERS['layout', k][0] for k in theme.LAYOUT}
            hit, y, room = v['tile_size'] * reach.HIT, reach.ROW_Y + v['row_y'], 4 * v['bar_spacing'] + 45
            self.assertGreaterEqual(v['tile_size'] + v['tile_gap'], 2 * hit - 1e-6)               # tiles, buttons side by side
            self.assertGreaterEqual(v['bar_spacing'], 90)
            self.assertGreaterEqual(295 + v['top_y'] - 40, y + hit, data)                         # profiles, games, bar: no overlap
            self.assertGreaterEqual(y - hit, -201 + v['bar_y'] + 50 - 1e-6, data)
            self.assertLessEqual(abs(v['bar_x']) + room, 540.1, data)                             # between the ends of N_ScrollWindow
            for k, x in v.items():
                self.assertTrue(theme.NUMBERS['layout', k][1] <= x <= theme.NUMBERS['layout', k][2], (k, x))      # the console checks it
        for plain in ({'tile_size': 280, 'tile_gap': 20, 'bar_y': 8}, {'tile_size': 228, 'bar_spacing': 98}, {'tile_size': 200, 'tile_gap': 60, 'row_y': 5}):
            lay = theme.Theme({'layout': plain}).layout
            self.assertEqual({k: lay[k] for k in plain}, plain)

    def test_reach_in_the_editor(self):
        """The page's copy of the limits gives the same numbers."""
        import json
        import shutil
        import subprocess
        node = shutil.which('node')
        if not node:
            self.skipTest('needs node')
        page = open(os.path.join(os.path.dirname(theme.__file__), 'assets', 'editor', 'index.html'), encoding='utf-8').read()
        code = page[page.index('function reach(t) {'):]
        code = code[:code.index('\n}\n') + 3]
        todo, want = [], []
        for data in self._arrangements(600):
            todo.append({'layout': {**{k: theme.NUMBERS['layout', k][0] for k in theme.LAYOUT}, **data['layout']}})
            want.append(theme.Theme(data).layout or {})
        run = subprocess.run([node, '-'], input='%s; const all = %s; all.forEach(reach); console.log(JSON.stringify(all));' % (
            code, json.dumps(todo)), capture_output=True, text=True, check=True)
        for data, got, lay in zip(todo, json.loads(run.stdout), want):
            for k, x in lay.items():
                self.assertAlmostEqual(got['layout'][k], x, delta=.06, msg=k)

    def test_bad_layout_and_picture(self):
        for bad in ({'layout': {'tile_size': 500}}, {'layout': {'bar': 1}}, {'picture': {'image': 'x.png'}},
                    {'picture': {'image': None}}, {'picture': self.picture(blur=1)},
                    {'picture': {'image': 'data:image/png;base64,AAAA'}},
                    {'picture': {'image': 'data:image/jpeg;base64,' + 'A' * theme.MAX_PICTURE}}):
            with self.assertRaises(theme.ThemeError, msg=str(bad)[:80]):
                theme.Theme(bad)

    def test_removed_settings(self):
        """Theme files with a moving background or hidden buttons still open; both are ignored."""
        old = theme.Theme({'motion': {'wave': 'ribbon', 'dots': True}, 'icons': {'news': {'hidden': True}, 'shop': {'hidden': True, 'color': '#010203'}}})
        self.assertEqual(old.icons, theme.Theme({'icons': {'shop': {'color': '#010203'}}}).icons)
        self.assertFalse(hasattr(old, 'motion'))

    def icon(self, background=(0, 0, 0, 0), size=(100, 50)):
        import base64
        import io
        from PIL import Image
        im, b = Image.new('RGBA', (200, 200), background), io.BytesIO()
        im.paste((255, 0, 0, 255), (10, 20, 10 + size[0], 20 + size[1]))
        im.save(b, 'PNG')
        return 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()

    def test_icon(self):
        import base64
        import tempfile
        from gen2ui.patches import custom_icon
        self.assertEqual(list(theme.ICONS), list(custom_icon.BUTTONS))
        self.assertEqual(theme.Theme().icons, {})
        icons = theme.Theme({'icons': {'shop': {'image': self.icon(), 'color': '#010203'}, 'news': {}}}).icons
        self.assertEqual((set(icons), icons['shop'].colours), ({'shop'}, ((1, 2, 3),) * 2))
        a = custom_icon.pixels(icons['shop'].image)
        ys, xs = np.where(a > 128)
        self.assertEqual((xs.min(), xs.max(), ys.min(), ys.max()), (3, 56, 16, 42))   # fitted, centred
        with tempfile.TemporaryDirectory() as d:                                      # a file next to the theme
            with open(os.path.join(d, 'my.png'), 'wb') as f:
                f.write(base64.b64decode(self.icon().split(',')[1]))
            for name, good in (('my.png', True), ('none.png', False)):
                with open(os.path.join(d, 't.json'), 'w') as f:
                    json.dump({'icons': {'shop': {'image': name}}}, f)
                if good:
                    self.assertIn('shop', theme.load(f.name).icons)
                else:
                    self.assertRaises(theme.ThemeError, theme.load, f.name)
        for bad in ('my.png', None, 'data:image/png;base64,AAAA', self.icon((0, 0, 0, 255)), self.icon(size=(0, 0))):
            with self.assertRaises(theme.ThemeError, msg=str(bad)[:60]):
                theme.Theme({'icons': {'shop': {'image': bad}}})
        for bad in ({'shpo': {}}, {'shop': 'x'}, {'shop': {'color': 'red'}}, {'shop': {'color': {'dark': 'red'}}}, {'shop': {'color': {'night': '#010203'}}}, {'shop': {'color': None}}, {'shop': {'size': 1}}):
            with self.assertRaises(theme.ThemeError, msg=str(bad)):
                theme.Theme({'icons': bad})

    def test_icon_options(self):
        t = {'icon_set': 'cute', 'icons': {'shop': {'set': 'thin', 'press': 'flip', 'size': 50}, 'news': {'set': 'standard', 'press': 'flip'},
                                           'power': {'press': 'push', 'size': 40}}}
        icons = theme.Theme(t).icons
        self.assertEqual((icons['shop'].set, icons['shop'].press, icons['shop'].size), ('thin', 'flip', 50))
        self.assertNotIn('news', icons)                                               # the console's own icon keeps its animation
        self.assertEqual(icons['power'], theme.Icon(set='cute'))
        for bad in ({'set': 'x'}, {'press': 'x'}, {'size': 90}, {'size': '40'}):
            self.assertRaises(theme.ThemeError, theme.Theme, {'icons': {'shop': bad}})

    def test_title(self):
        from gen2ui import device
        from gen2ui.patches import home_layout, palette
        self.assertEqual(theme.Theme({'title': {'style': 'regular', 'color': {}}}).title_colours, None)
        data = {'title': {'style': 'bold', 'color': {'dark': '#010203'}}, 'light': {'accent': '#040506'}}
        self.assertEqual(theme.Theme(data).title_colours, ((4, 5, 6), (1, 2, 3)))      # else the theme's accent
        table = self.colours(data)
        self.assertEqual([palette.get(table, b, home_layout.TITLE_ID)[:3] for b in (0, 1)], [(4, 5, 6), (1, 2, 3)])
        for bad in ({'style': 'x'}, {'color': {'dark': 'red'}}, {'size': 1}):
            self.assertRaises(theme.ThemeError, theme.Theme, {'title': bad})
        for t, version in ((data, 2), ({}, 1), ({'icon_set': 'cute', 'layout': {'row_y': 5}}, 1), ({'games': {'size': 80}}, 3), ({'bar': {'back': 'screen'}}, 3), ({'bar': {'border': 2}}, 4), ({'games': {'tilt': 5, 'drop': 3}}, 4), ({'games': {'move': 'hop'}}, 4),

                           ({'icon_set': 'cute', 'icons': {'shop': {'size': 50}}}, 2)):
            self.assertEqual(device.compile_theme(t)[4], version, t)

    def test_splash(self):
        import base64
        import io
        import zlib
        from PIL import Image
        from gen2ui import device, splash

        def url(im):
            b = io.BytesIO()
            im.save(b, 'PNG')
            return 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()
        im = Image.new('RGB', (1280, 720), (0, 0, 255))
        im.paste((255, 0, 0), (0, 0, 40, 40))                                 # the corner at the top left
        up = Image.frombytes('RGB', (720, 1280), splash.pixels(im, 'hekate'))
        self.assertEqual((up.getpixel((5, 1270)), up.getpixel((5, 5))), ((255, 0, 0), (0, 0, 255)))      # a quarter to the left
        wide = Image.frombytes('RGB', splash.LOGO, splash.pixels(im, 'logo'))
        self.assertEqual((wide.getpixel((154, 5)), wide.getpixel((154, 175))), ((0, 0, 0), (0, 0, 255)))      # whole, on black
        clear = Image.new('RGBA', splash.LOGO, (255, 255, 255, 0))
        data = {'splash': {'atmosphere': url(im), 'logo': url(clear)}}
        self.assertEqual(set(theme.Theme(data).splash), {'atmosphere', 'logo'})
        self.assertEqual(theme.Theme(data).splash['logo'].getextrema(), ((0, 0),) * 3)
        out = device.compile_theme(data)
        at = out.index(b'SPLA')
        n = int.from_bytes(out[at + 4:at + 8], 'little')
        self.assertEqual((out[at + 8], zlib.decompress(out[at + 9:at + 8 + n])), (1, splash.pixels(im, 'atmosphere')))
        self.assertEqual(out[4], 1)                          # optional: an older app does without
        self.assertEqual(device.compile_theme({'splash': {}})[4], 1)
        for bad in ({'fusee': url(im)}, {'logo': 'x'}, {'hekate': url(Image.new('RGB', (1300, 20)))}):
            self.assertRaises(theme.ThemeError, theme.Theme, {'splash': bad})

    def test_press_movements(self):
        """Every button has one, at rest at both ends, and the installer's table is the same."""
        import re
        from gen2ui.formats import flan
        from gen2ui.patches.custom_icon import MOVES, PRESS
        self.assertEqual((list(PRESS), list(PRESS.values())), (list(theme.ICONS), list(MOVES)[:9]))
        for k, curves in MOVES.items():
            self.assertTrue(1 <= len(curves) <= 2, k)
            for target, keys in curves.items():
                frames, rest = [f for f, _ in keys], 1 if target in (flan.SX, flan.SY) else 0
                self.assertEqual((frames[0], frames), (0, sorted(set(frames))), k)
                self.assertTrue(frames[-1] < 28 and len(keys) <= 6, k)
                self.assertEqual((keys[0][1], keys[-1][1] % 360), (rest, rest), k)
        with open(os.path.join(os.path.dirname(__file__), '..', 'installer', 'source', 'core', 'theme.c'), encoding='utf8') as f:
            table = f.read().split('MOVES[THEME_MOVES][2] = {\n')[1].split('\n};')[0]
        numbers = [float(v) for v in re.findall(r'-?[0-9.]+', re.sub('//.*', '', table))]
        self.assertEqual(numbers, [v for c in MOVES.values() for t, k in c.items() for v in (t, len(k), *sum(k, ()))])

    def test_icon_colours_per_theme(self):
        from gen2ui.patches import custom_icon
        data = {'icons': {'album': {'color': {'dark': '#010203'}}}}
        light = theme._rgb(theme.ICONS['album'][0], '')
        self.assertEqual(theme.Theme(data).icons['album'].colours, (light, (1, 2, 3)))      # light keeps its own
        table = self.colours(data)
        self.assertEqual([palette.get(table, b, custom_icon.COLOUR_IDS['album'])[:3] for b in (0, 1)], [light, (1, 2, 3)])
        std = {'icons': {'album': {'color': dict(zip(theme.MODES, theme.ICONS['album']))}}}
        self.assertEqual(theme.Theme(std).icons, {})
        self.assertEqual(len(set(custom_icon.COLOUR_IDS.values())), len(theme.ICONS))

    def test_rounded_set(self):
        from gen2ui import icon_sets, rounded
        from gen2ui.patches import custom_icon
        self.assertEqual(list(rounded.ICONS), list(theme.ICONS))
        for k in rounded.ICONS:                                                        # drawn, not cut off at the edge
            for style in icon_sets.NAMES:
                px = icon_sets.icon(k, custom_icon.TEXELS, style)
                self.assertEqual((px.shape, px.max()), ((60, 60), 255), (k, style))
                self.assertFalse(px[[0, -1]].any() or px[:, [0, -1]].any(), (k, style))
                rows, cols = (np.where(icon_sets.icon(k, 400, style).max(a) > 127)[0] / 10 for a in (1, 0))
                self.assertLess(abs(rows[0] + rows[-1] - 40), 2.6, (k, style))         # one size, on one line
                size = rows[-1] - rows[0], cols[-1] - cols[0]
                self.assertTrue(29 <= max(size) <= 36, (k, style, size))
                self.assertTrue(style in icon_sets.SETS or min(size) >= 28, (k, style, size))
        self.assertEqual(len({icon_sets.icon(k, 60, s).tobytes() for k in rounded.ICONS for s in icon_sets.NAMES}), 9 * len(icon_sets.NAMES))
        t = theme.Theme({'icon_set': 'rounded', 'digits': 'rounded', 'icons': {
            'shop': {'image': self.icon()}, 'news': {'color': '#010203'}}})
        self.assertEqual({k for k, i in t.icons.items() if i.set == 'rounded'}, set(theme.ICONS) - {'shop'})
        self.assertEqual(t.icons['news'].colours, ((1, 2, 3),) * 2)
        std = theme.Theme({'icon_set': 'standard'})
        self.assertEqual(std.icons, {})
        for bad in ({'icon_set': 'round'}, {'icon_set': None}):
            self.assertRaises(theme.ThemeError, theme.Theme, bad)

    def test_bad_themes(self):
        for bad in ([], {'x': 1}, {'format': 2}, {'dark': {'accnt': '#000000'}}, {'dark': {'accent': 'red'}},
                    {'dark': []}, {'cursor': {'colors': ['#000000']}}, {'corners': {'tiles': 99}},
                    {'corners': {'tiles': True}}, {'corners': {'dialog': float('nan')}}, {'name': 3}):
            with self.assertRaises(theme.ThemeError, msg=bad):
                theme.Theme(bad)


class Gradient(unittest.TestCase):
    def test_shapes(self):
        for kind in gradient.TYPES:
            seen = [gradient.shade(kind, a) for a in (0, 45, 90, 200, 360)]
            for s in seen:
                self.assertEqual(s.shape, (90, 160))
                self.assertTrue(s.min() >= -1e-9 and s.max() <= 1 + 1e-9 and np.ptp(s) > .5, kind)
            self.assertEqual(kind in gradient.TURNS, not np.allclose(seen[0], seen[2]), kind)
            self.assertTrue(np.allclose(seen[0], seen[4]), kind)

    def test_theme(self):
        t = theme.Theme({'gradient': {'type': 'glow', 'dark': '#102030'}, 'dark': {'background': '#010203'}})
        theme.use(t)
        try:
            from gen2ui.patches import home_layout as H
            from gen2ui.recipe import colours
            c = colours.theme_colours(.5)
        finally:
            theme.use()
        self.assertEqual((c[1, H.BLACK_ID], c[1, H.WHITE_ID]), ((1, 2, 3), (16, 32, 48)))
        self.assertEqual(c[0, H.WHITE_ID], theme._rgb(theme.GRADIENT_COLOURS[0], ''))
        self.assertIn(b'GRAD\x06\0\0\0', device.compile_theme({'gradient': {}}))
        own = theme.Theme({'gradient': {'from': {'dark': '#040506'}}, 'light': {'background': '#070809'}})
        self.assertEqual(own.gradient_from, ((7, 8, 9), (4, 5, 6)))                  # else the background colour
        self.assertIn(b'GRA0\x06\0\0\0\7\x08\x09\4\5\6', device.compile_theme({'gradient': {'from': {'light': '#070809', 'dark': '#040506'}}}))
        for bad in ({'type': 'spiral'}, {'from': {'dark': 'red'}}, {'type': []}, {'angle': 361}, {'dark': 'red'}, {'x': 1}, 3):
            with self.assertRaises(theme.ThemeError, msg=bad):
                theme.Theme({'gradient': bad})


class Lan(unittest.TestCase):
    def test_local_addresses_only(self):
        self.assertEqual(lan.address_of(' 192.168.1.20 '), '192.168.1.20')
        for bad in ('8.8.8.8', '0.0.0.0', 'switch.local', '192.168.1', '192.168.1.20:80', '', None):
            with self.assertRaises(lan.LanError, msg=bad):
                lan.address_of(bad)

    def test_nothing_there(self):
        with self.assertRaises(lan.LanError):
            lan.ask('127.0.0.1')
        log = []
        self.assertFalse(lan.send({'a.g2t': b'x'}, 'lan:127.0.0.1', log.append))
        self.assertIn('connection was lost', log[-1])


class Editor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        editor.schema()                                                  # draws the icon sets once, so no request waits for it

    def setUp(self):
        import tempfile
        import threading
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.presets = os.path.join(d.name, 'presets')
        self.server = editor.make_server(folder=self.presets)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def ask(self, method, path, body=None, token=None, host=None):
        import http.client
        port = self.server.server_address[1]
        c = http.client.HTTPConnection('127.0.0.1', port, timeout=10)
        self.addCleanup(c.close)
        c.request(method, path, None if body is None else json.dumps(body),
                  {'Host': host or '127.0.0.1:%d' % port, 'X-Token': self.server.token if token is None else token})
        r = c.getresponse()
        return r.status, r.read().decode()

    def test_page(self):
        code, page = self.ask('GET', '/')
        self.assertEqual(code, 200)
        self.assertIn(self.server.token, page)
        self.assertNotIn('/*BOOT*/null', page)
        self.assertEqual(self.ask('GET', '/?x')[0], 200)
        for host, code in (('localhost:9', 200), ('127.0.0.1', 200), ('evil.example', 403), ('localhost.evil.example', 403), ('127.0.0.1:80.evil.example', 403)):
            self.assertEqual(self.ask('GET', '/', host=host)[0], code, host)

    def test_page_does_not_wait_for_the_pictures(self):
        """Drawing the ready-made themes takes half a minute the first time."""
        import subprocess
        code = ("import sys, threading; from gen2ui import editor, theme; from unittest import mock\n"
                "with mock.patch.object(theme, 'schema', return_value={}), mock.patch.object(editor, '_cache'), mock.patch.object(editor, '_cached', return_value=('', None)):\n"
                "    editor.schema()\nprint('gen2ui.ready' in sys.modules)")
        run = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, check=True,
                             cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.assertEqual(run.stdout.strip(), 'False')
        from unittest import mock
        with mock.patch.object(editor, 'ready_made', return_value=[{'label': 'A'}]):
            self.assertEqual(json.loads(self.ask('GET', '/api/ready')[1]), [{'label': 'A'}])
        self.assertEqual(self.ask('GET', '/api/ready', token='')[0], 403)

    def test_columns(self):
        """The page gets the places of every side bar arrangement, and a theme takes each of them."""
        from gen2ui.patches import home_columns as C
        got = editor.columns()
        self.assertEqual(tuple(got['styles']), C.STYLES)
        for style, found in got['styles'].items():
            self.assertEqual(sum(v['standard'] for v in found), 1)
            for v in found:
                for side in ('left', 'right'):
                    ask = {'style': style, 'side': side, **{k: v[k] for k in ('count', 'rows') if k in v}}
                    cols = theme.Theme({'columns': ask}).columns
                    self.assertEqual((v[side]['games'], v[side]['launcher']), C.places(cols))
                    all_, lo, hi = C.along_raw(cols)         # along the top or the bottom: as drawn, the page puts them between the bar and the edge
                    self.assertEqual((v['along'][side]['games'], v['along'][side]['launcher'], v['along'][side]['lo'], v['along'][side]['hi']), (all_[:-1], all_[-1], lo, hi))
        self.assertEqual(got['bars'], list(C.BARS))
        for bad in ({'bar': 'left'}, {'bar': 3}):
            with self.assertRaises(theme.ThemeError):
                theme.Theme({'columns': bad})
        self.assertNotIn('bar', theme.Theme({'columns': {'bar': 'side'}}).columns)

    def test_columns_bar_height(self):
        """A bar along an edge can be moved up and down, and is held where the games and the screen's edge allow."""
        from gen2ui.patches import home_columns as C
        for bar, sign in (('top', 1), ('bottom', -1)):
            ask = {'style': 'grid', 'count': 4, 'rows': 3, 'bar': bar}
            low, high = C.along_limits(theme.Theme({'columns': ask}).columns)
            self.assertLess(low, high)
            for y in (low - 500, low, 0, high, high + 500):
                cols = theme.Theme({'columns': {**ask, 'bar_y': y}}).columns
                self.assertAlmostEqual(cols.get('bar_y', 0), max(low, min(high, y)))
                self.assertIsNotNone(C.places(cols))
                self.assertLessEqual(abs(C.bar_center(cols)), 360 - C.H_HALF)
            self.assertGreater(sign * C.bar_center({**ask, 'side': 'left'}), 0)
        self.assertNotIn('bar_y', theme.Theme({'columns': {'style': 'library', 'bar_y': 30}}).columns)      # at a side it means nothing
        with self.assertRaises(theme.ThemeError):
            theme.Theme({'columns': {'style': 'library', 'bar': 'top', 'bar_y': 'high'}})

    def test_columns_page_matches_build(self):
        """The page puts the games and the bar along an edge where the build does, and holds the bar where it does."""
        import re
        import shutil
        import subprocess
        from gen2ui.patches import home_columns as C
        node = shutil.which('node')
        if not node:
            self.skipTest('node is not installed')
        html = open(os.path.join(os.path.dirname(editor.__file__), 'assets', 'editor', 'index.html'), encoding='utf-8').read()
        code = re.search(r'const SIDE = S.columns, .*?\nconst where = ', html, re.S).group(0)[:-len('const where = ')]
        rnd, cases = random.Random(9), []
        for style in ('grid', 'round', 'hero', 'library', 'front', 'shelf', 'strip'):
            for side in ('left', 'right'):
                for bar in ('top', 'bottom'):
                    for y in (-80, -30, 0, 17.5, 55, 90):
                        cols = {'style': style, 'side': side, 'bar': bar, 'bar_y': y}
                        if style in C.GRIDS:
                            cols.update(count=rnd.randint(1, 3), rows=rnd.randint(2, 3))
                        if rnd.random() < .7:
                            low, high = C.size_limits({'count': 3, 'rows': 2, **cols})
                            cols['size'] = rnd.uniform(low, high)
                        cases.append(cols)
        script = ('const S = {columns: %s}, stage = null;\n%s\n'
                  'const cases = JSON.parse(require("fs").readFileSync(0, "utf8")); console.log(JSON.stringify(cases.map(c => { const lim = alongLimits(c); return [lim, lieAt({ ...c, bar_y: Math.max(lim[0], Math.min(lim[1], c.bar_y)) })]; })));'
                  % (json.dumps(editor.columns()), code))
        got = json.loads(subprocess.run([node, '-e', script], input=json.dumps(cases), capture_output=True, text=True, check=True).stdout)
        for ask, (limits, lay) in zip(cases, got):
            cols = theme.Theme({'columns': {k: v for k, v in ask.items() if k != 'bar_y'}}).columns
            for want, page in zip(C.along_limits(cols), limits):
                self.assertAlmostEqual(want, page, places=6, msg=ask)
            held = {**cols, 'bar_y': max(limits[0], min(limits[1], ask['bar_y']))}
            games, last = C.places(held)
            self.assertIsNotNone(lay, ask)
            for want, page in zip((*games, last), (*lay['games'], lay['launcher'])):
                for a, b in zip(want, page):
                    self.assertAlmostEqual(a, b, places=6, msg=ask)

    def test_buttons(self):
        """The HOME buttons a theme names, in its order; without any, all nine in the row and the recommended ones beside games at fixed places."""
        from gen2ui.patches import home_columns as C
        every = tuple(theme.ICONS)
        self.assertEqual(every, C.STANDARD)
        self.assertEqual({*every}, {*C.IMPORTANT})
        self.assertIsNone(theme.Theme({}).buttons)
        self.assertIsNone(theme.Theme({'buttons': list(every)}).buttons)                  # as it is anyway: no layout, the same files as before
        self.assertIsNone(theme.Theme({'buttons': list(every)}).layout)
        self.assertEqual(theme.Theme({'buttons': ['power', 'album']}).buttons, ('power', 'album'))
        for style in C.STYLES:
            cols = theme.Theme({'columns': {'style': style}}).columns
            self.assertEqual(cols['buttons'], C.recommended(cols))
            self.assertTrue({'settings', 'album', 'power'} <= {*cols['buttons']} and 5 <= len(cols['buttons']) <= C.room(cols), style)
            full = theme.Theme({'columns': {'style': style}, 'buttons': list(every[::-1])}).columns['buttons']
            self.assertEqual(full, tuple(b for b in every[::-1] if b in C.IMPORTANT[:C.room(cols)]))
            self.assertEqual(theme.Theme({'columns': {'style': style, 'bar': 'top'}, 'buttons': list(every)}).columns['buttons'], every)
        for bad in ([], ['x'], ['power', 'power'], 'power', [1]):
            with self.assertRaises(theme.ThemeError, msg=bad):
                theme.Theme({'buttons': bad})

    def test_buttons_file(self):
        """The console gets the place of every button before the arrangement; an app that would ignore them says that it is too old."""
        from struct import unpack_from

        def chunks(data):
            d, at = device.compile_theme(data), 16
            out = {'format': unpack_from('<H', d, 4)[0], 'order': []}
            while at < len(d):
                n = unpack_from('<I', d, at + 4)[0]
                out[d[at:at + 4].decode()] = d[at + 8:at + 8 + n]
                out['order'].append(d[at:at + 4].decode())
                at += 8 + n
            return out
        got = chunks({'buttons': ['power', 'online']})
        self.assertEqual((got['format'], got['SHOW']), (7, bytes([1, *[255] * 7, 0])))
        self.assertIn('LAYO', got)
        got = chunks({'columns': {}})
        self.assertEqual((got['format'], sorted(got['SHOW'])), (7, [0, 1, 2, 3, 4, 5, 6, 255, 255]))
        self.assertLess(got['order'].index('SHOW'), got['order'].index('COLS'))
        got = chunks({'dock': {}, 'buttons': ['shop']})                                    # a dock has a list of its own
        self.assertEqual((got['format'], 'SHOW' in got), (6, False))
        self.assertNotIn('SHOW', chunks({'games': {'size': 80}}))

    def test_buttons_page_matches_build(self):
        """The page shows the buttons a build does, at the same places, whatever the arrangement."""
        import shutil
        import subprocess
        from gen2ui.patches import home_columns as C, home_layout as H
        node = shutil.which('node')
        if not node:
            self.skipTest('node is not installed')
        html = open(os.path.join(os.path.dirname(editor.__file__), 'assets', 'editor', 'index.html'), encoding='utf-8').read()
        code = html[html.index('const KEYS = '):html.index('const gamesOf = ')]
        place = html[html.index('function place(t, sel = 0) {'):]
        rnd, cases, want = random.Random(4), [], []
        styles = [None, {}, *({'style': s, **({'count': n, 'rows': r} if s in C.GRIDS else {})} for s in C.STYLES for r, n in ((2, 2), (3, 4))[:1 + (s in C.GRIDS)])]
        for style in styles:
            for bar in C.BARS:
                for _ in range(6):
                    own = rnd.sample(list(theme.ICONS), rnd.randint(1, 9)) if rnd.random() < .8 else None
                    data = {'columns': {'style': 'grid', **style, 'side': rnd.choice(('left', 'right')), 'bar': bar}} if style is not None else {}
                    if style is not None and rnd.random() < .6:
                        data['columns']['size'] = rnd.uniform(90, 270)
                    if own:
                        data['buttons'] = own
                    th = theme.Theme(data)
                    shown = th.buttons or tuple(theme.ICONS)
                    cases.append(data)
                    at = [C.button_at(th.columns, i) if th.columns else ((i - (len(shown) - 1) / 2) * H.BAR_STEP, -201.0) for i in range(len(shown))]
                    want.append(dict(zip(shown, at)))
        script = ('const S = %s, num = k => S.numbers[k], standard = sect => Object.fromEntries(Object.entries(S.numbers).filter(([k]) => k.startsWith(sect + ".")).map(([k, v]) => [k.slice(sect.length + 1), v[0]]));\n%s\n%s\n'
                  'const cases = JSON.parse(require("fs").readFileSync(0, "utf8")); console.log(JSON.stringify(cases.map(c => { const t = { columns: sideBar(c.columns), dock: null, buttons: buttonList(c.buttons), layout: standard("layout"), corners: standard("corners"), bar: standard("bar") }, p = place(t);'
                  ' return Object.fromEntries(KEYS.map((k, i) => [k, p.button(i)]).filter(([, b]) => b).map(([k, b]) => [k, [b.x - 640, 360 - b.y]])); })));'
                  % (json.dumps({k: v for k, v in editor.schema().items() if k in ('columns', 'dock', 'stage', 'footer', 'numbers', 'icons')}), code, place[:place.index('\n}\n') + 3].replace('function place', 'const GAMES_DRAWN = 6; function place')))
        got = json.loads(subprocess.run([node, '-'], input=script.replace('JSON.parse(require("fs").readFileSync(0, "utf8"))', json.dumps(cases)), capture_output=True, text=True, check=True).stdout)
        for ask, built, page in zip(cases, want, got):
            self.assertEqual({*built}, {*page}, ask)
            for k, at in built.items():
                for a, b in zip(at, page[k]):
                    self.assertAlmostEqual(a, b, places=6, msg=(ask, k))

    def test_columns_bar_file(self):
        """A theme file says where the bar is, in flags an older Gen2 Installer refuses (more than 3)."""
        from struct import unpack
        from gen2ui.patches import home_columns as C
        flags = {}
        for bar in C.BARS:
            cols = theme.Theme({'columns': {'style': 'library', 'bar': bar}}).columns
            flags[bar] = device._columns(cols)[0]
        self.assertEqual(flags, {'side': 0, 'top': 4, 'bottom': 8})
        for bar, sign in (('top', 1), ('bottom', -1)):
            cols = theme.Theme({'columns': {'style': 'library', 'bar': bar, 'side': 'right'}}).columns
            data = device._columns(cols)
            self.assertEqual((data[0], unpack('<dd', data[2:18])), (5 if sign > 0 else 9, (C.step(cols), sign * C.H_Y)))
        self.assertIn(b'COLS', device.compile_theme({'columns': {'style': 'shelf', 'bar': 'bottom'}}))

    def test_dock(self):
        """The page draws the dock from the numbers of the build, and is sent the buttons a theme without any gets."""
        from gen2ui.patches import home_dock as D
        got = editor.dock()
        self.assertEqual(theme.Theme({'dock': {}}).dock['buttons'], tuple(got['buttons']))
        numbers = editor.schema()['numbers']
        self.assertEqual({k: v for k, v in numbers.items() if k.startswith('dock.')}, {'dock.' + k: v for k, v in D.NUMBERS.items()})
        self.assertEqual(json.loads(json.dumps(editor.schema()))['dock']['buttons'], list(D.STANDARD))
        self.assertEqual(theme.Theme({'dock': {'buttons': ['shop', 'power']}}).dock['buttons'], ('shop', 'power'))

    def test_dock_reach(self):
        """Whatever the sliders ask for, the cursor can go from every game, button and profile to every other and back,
        and no two touch areas overlap: the bar over the games and under them alike."""
        from gen2ui.patches import home_dock as D
        ways = (1, 0), (-1, 0), (0, 1), (0, -1)

        def next_to(boxes, i, dx, dy):
            x, y, _, _ = boxes[i]
            found = [(along + 2 * off, j) for j, (u, v, _, _) in enumerate(boxes)
                     for along, off in [((u - x) * dx + (v - y) * dy, abs((u - x) * dy) + abs((v - y) * dx))] if along > 1 and off <= 2 * along]
            return min(found)[1] if found else None
        rnd, seen = random.Random(11), set()
        for n in range(1500):
            ask = {k: round(rnd.uniform(lo, hi), 1) for k, (_, lo, hi) in D.NUMBERS.items() if rnd.random() < .7 and k != 'games'}
            if rnd.random() < .6:
                ask['games'] = rnd.randint(4, 12)
            ask['buttons'] = rnd.sample(list(D.STANDARD) + ['shop', 'news'], rnd.randint(1, 5))
            d = theme.Theme({'dock': ask}).dock
            seen.add(D.under(d))
            size, k, step = d['size'], d['bar_size'] / 100, d['size'] + d['gap']
            low, x0 = d['games_y'] + size / 2, D.first(d)
            boxes = [(x0 + i * step, low, step - 2, size) for i in range(d['games'])]
            all_ = size * D.LAUNCHER
            boxes.append((x0 + (d['games'] - 1) * step + size / 2 + D.LAUNCHER_GAP + all_ / 2, low, all_, all_))
            boxes += [(d['bar_x'] + (i - (len(d['buttons']) - 1) / 2) * d['bar_step'], d['bar_y'], d['bar_step'] - 2, 96 * k) for i in range(len(d['buttons']))]
            boxes += [(D.FACE_X, d['faces_y'] - i * D.FACE_STEP, D.FACE_STEP - 2, D.FACE_STEP - 2) for i in range(2)]
            boxes = [(x, y, w / 2, h / 2) for x, y, w, h in boxes]
            for i, (x, y, w, h) in enumerate(boxes):
                for u, v, a, b in boxes[:i]:
                    self.assertTrue(abs(x - u) >= w + a - .01 or abs(y - v) >= h + b - .01, (n, d, i))
            to = [{next_to(boxes, i, *way) for way in ways} - {None} for i in range(len(boxes))]
            for i in range(len(boxes)):
                found, todo = {i}, [i]
                while todo:
                    new = to[todo.pop()] - found
                    found |= new
                    todo += new
                self.assertEqual(len(found), len(boxes), (n, d, i))
        self.assertEqual(seen, {True, False})             # the draws had the bar both over and under the games

    def test_dock_page_matches_build(self):
        """The page keeps the dock where the build does: its dockReach and Python's `within` give the same numbers."""
        import re
        import shutil
        import subprocess
        from gen2ui.patches import home_dock as D
        node = shutil.which('node')
        if not node:
            self.skipTest('node is not installed')
        html = open(os.path.join(os.path.dirname(editor.__file__), 'assets', 'editor', 'index.html'), encoding='utf-8').read()
        code = re.search(r'const dockWide = .*?\n}\n', html, re.S).group(0)
        rnd, cases = random.Random(5), []
        for _ in range(300):
            ask = {k: round(rnd.uniform(lo, hi), 1) for k, (_, lo, hi) in D.NUMBERS.items() if rnd.random() < .7 and k != 'games'}
            ask['games'] = rnd.randint(4, 12)
            ask['buttons'] = rnd.sample(list(D.STANDARD) + ['shop', 'news'], rnd.randint(1, 5))
            cases.append({**{k: v[0] for k, v in D.NUMBERS.items()}, **ask})
        script = ('const DOCK = {launcher: [%r, %r]}, num = () => [0, %r];\n%s\n'
                  'const out = JSON.parse(require("fs").readFileSync(0, "utf8")).map(d => { dockReach(d); return d; }); console.log(JSON.stringify(out));'
                  % (D.LAUNCHER, D.LAUNCHER_GAP, D.NUMBERS['bar_y'][1], code))
        got = json.loads(subprocess.run([node, '-e', script], input=json.dumps(cases), capture_output=True, text=True, check=True).stdout)
        for ask, page in zip(cases, got):
            want = D.within({**ask, 'buttons': ask['buttons']})
            for k in D.NUMBERS:
                self.assertAlmostEqual(want[k], page[k], places=6, msg=(k, ask))

    def test_strange_requests(self):
        """Every request gets an answer in plain words, never a closed connection."""
        import http.client
        port = self.server.server_address[1]

        def raw(body, length=None):
            c = http.client.HTTPConnection('127.0.0.1', port, timeout=20)
            self.addCleanup(c.close)
            c.putrequest('POST', '/api/check')
            c.putheader('X-Token', self.server.token)
            c.putheader('Content-Length', length or str(len(body)))
            c.endheaders(body)
            r = c.getresponse()
            return r.status, json.loads(r.read())['error']
        for body in (b'', b'[1]', b'{"theme":', b'\xff\xfe', b'[' * 100000):
            self.assertEqual(raw(body)[0], 400, body[:20])
        self.assertEqual(raw(b'{}', 'x')[0], 400)
        self.assertIn('too large', raw(b' ' * (editor.MAX_BODY + 1))[1])
        code, d = self.ask('POST', '/api/presets', {'theme': {'name': '\ud800'}})
        self.assertEqual((code, 'cannot be saved' in d), (400, True))
        self.assertFalse(os.path.exists(self.presets) and os.listdir(self.presets))                # nothing half written
        self.assertEqual(editor._folder(' "%s" ' % self.presets), self.presets)

    def test_preset_with_a_mark(self):
        """A preset that Notepad saved again starts with a byte order mark."""
        os.makedirs(self.presets)
        with open(os.path.join(self.presets, 'a.json'), 'w', encoding='utf-8-sig') as f:
            f.write('{"name": "A"}')
        d = self.save(theme={'name': 'B'})
        self.assertEqual(([p['id'] for p in d['list']], d['bad']), (['a', 'b'], []))
        self.assertEqual(theme.load(os.path.join(self.presets, 'a.json')).name, 'A')

    def test_other_sites_kept_out(self):
        self.assertEqual(self.ask('GET', '/', host='evil.example')[0], 403)
        self.assertEqual(self.ask('POST', '/api/build', {'theme': {}}, token='')[0], 403)
        self.assertEqual(self.ask('GET', '/api/build', token='wrong')[0], 403)

    def save(self, **body):
        code, d = self.ask('POST', '/api/presets', body)
        self.assertEqual(code, 200, d)
        return json.loads(d)

    def test_presets(self):
        first = self.save(theme={'name': 'Blue Hour', 'dark': {'accent': '#112233'}})
        self.assertEqual(first['id'], 'blue-hour')
        self.assertEqual(theme.load(os.path.join(self.presets, 'blue-hour.json')).colour(1, 'accent'), (17, 34, 51))
        self.assertEqual(self.save(theme={'name': 'Blue hour'})['id'], 'blue-hour-2')      # never over another one
        self.assertEqual(self.save(theme={'name': 'Con'})['id'], 'con-theme')
        d = self.save(id='blue-hour', theme={'name': 'Renamed'})                           # same file
        self.assertEqual({p['id']: p['theme']['name'] for p in d['list']},
                         {'blue-hour': 'Renamed', 'blue-hour-2': 'Blue hour', 'con-theme': 'Con'})
        self.assertIn('Renamed', self.ask('GET', '/')[1])
        d = json.loads(self.ask('POST', '/api/presets/remove', {'id': 'blue-hour'})[1])
        self.assertEqual([p['id'] for p in d['list']], ['blue-hour-2', 'con-theme'])

    def test_presets_stay_in_their_folder(self):
        self.save(theme={'name': 'A'})
        outside = os.path.join(os.path.dirname(self.presets), 'outside.json')
        with open(outside, 'w') as f:
            f.write('{}')
        self.assertEqual(self.ask('POST', '/api/presets/remove', {'id': '../outside'})[0], 200)
        self.assertEqual(self.save(id='../outside', theme={'name': '../../x'})['id'], 'x')
        with open(outside) as f:
            self.assertEqual(f.read(), '{}')
        self.assertEqual(sorted(os.listdir(self.presets)), ['a.json', 'x.json'])
        self.assertEqual(self.ask('POST', '/api/presets', {'theme': {}}, token='')[0], 403)
        self.assertEqual(self.ask('POST', '/api/presets', {'theme': {'dark': {'accent': 'red'}}})[0], 400)

    def test_ns2_icons(self):
        from unittest import mock
        from gen2ui import icons
        self.assertEqual(self.ask('POST', '/api/icons/ns2', {'ns2': self.presets})[0], 400)
        p = os.path.join(self.presets, ns2inputs.ICONS_ARCHIVE)
        os.makedirs(os.path.dirname(p))
        open(p, 'wb').close()
        self.assertEqual(self.ask('POST', '/api/icons/ns2', {'ns2': self.presets})[0], 400)        # damaged
        self.assertLessEqual(set(icons.NS2), set(ns2inputs.ICONS))
        with mock.patch.object(ns2inputs, 'nav_icons', return_value={n: np.zeros((80, 80, 4), np.uint8) for n in ns2inputs.ICONS}):
            code, d = self.ask('POST', '/api/icons/ns2', {'ns2': self.presets})
        self.assertEqual((code, len(json.loads(d)['shapes'])), (200, 9))

    def test_icons_need_a_dump(self):
        code, d = self.ask('POST', '/api/icons', {'ns1': os.path.dirname(self.presets)})
        self.assertEqual(code, 400)
        self.assertIn('ResidentMenu.szs', d)

    def test_unreadable_preset_is_named(self):
        self.save(theme={'name': 'A'})
        with open(os.path.join(self.presets, 'broken.json'), 'w') as f:
            f.write('{')
        d = self.save(theme={'name': 'B'})
        self.assertEqual((len(d['list']), d['bad']), (2, ['broken.json']))

    def test_check_and_failed_build(self):
        import tempfile
        import time
        self.assertEqual(self.ask('POST', '/api/check', {'theme': {'dark': {'accent': '#112233'}}})[0], 200)
        code, msg = self.ask('POST', '/api/check', {'theme': {'dark': {'accent': 'red'}}})
        self.assertEqual(code, 400)
        self.assertIn('dark.accent', msg)
        with tempfile.TemporaryDirectory() as d:                         # an empty dump: the build says what is missing
            self.assertEqual(self.ask('POST', '/api/build', {'theme': {}, 'ns1': d, 'out': d})[0], 200)
            for _ in range(200):
                s = json.loads(self.ask('GET', '/api/build')[1])
                if not s['running']:
                    break
                time.sleep(0.1)
            self.assertFalse(s['running'])
            self.assertFalse(s['ok'])
            self.assertIn('stock files missing, nothing built', s['log'])


    def test_devices_and_install(self):
        import time
        from unittest import mock
        self.assertEqual(self.ask('POST', '/api/devices', {}, token='')[0], 403)
        near = [{'id': 'lan:192.168.1.20', 'name': 'x', 'ready': False, 'themes': True}]
        with mock.patch.object(mtp, '_powershell', return_value=None), mock.patch.object(lan, 'find', return_value=near):
            code, d = self.ask('POST', '/api/devices', {})
        self.assertEqual((code, json.loads(d)['list']), (200, near))     # no USB is no reason not to show the others
        self.assertIn('needs Windows', json.loads(d)['why'])
        self.assertEqual(self.ask('POST', '/api/devices', {'address': '8.8.8.8'})[0], 400)
        dump = os.path.dirname(self.presets)
        self.assertEqual(self.ask('POST', '/api/build', {'theme': {}, 'ns1': dump, 'device': ''})[0], 400)
        with mock.patch.object(mtp, 'install') as install:               # the build fails: nothing is installed
            self.assertEqual(self.ask('POST', '/api/build', {'theme': {}, 'ns1': dump, 'device': 'x'})[0], 200)
            for _ in range(200):
                s = json.loads(self.ask('GET', '/api/build')[1])
                if not s['running']:
                    break
                time.sleep(0.1)
        self.assertEqual((s['running'], s['ok'], s['step']), (False, False, 'build'))
        install.assert_not_called()

    def test_send(self):
        import io
        import time
        import zipfile
        from unittest import mock
        themes = [{'name': 'Blue Hour', 'dark': {'accent': '#112233'}}, {'name': 'Blue hour'}]
        self.assertEqual(self.ask('POST', '/api/send', {'themes': themes, 'device': 'x'}, token='')[0], 403)
        for bad in ({'themes': [], 'device': 'x'}, {'themes': themes}, {'themes': [{'x': 1}], 'device': 'x'}, {'device': 'x'}):
            self.assertEqual(self.ask('POST', '/api/send', bad)[0], 400, bad)
        with mock.patch.object(mtp, 'send', return_value=True) as send:
            self.assertEqual(self.ask('POST', '/api/send', {'themes': themes, 'device': 'x'})[0], 200)
            for _ in range(200):
                s = json.loads(self.ask('GET', '/api/build')[1])
                if not s['running']:
                    break
                time.sleep(0.05)
        self.assertEqual((s['ok'], s['step']), (True, 'send'), s)
        files, to = send.call_args.args
        self.assertEqual((list(files), to), (['blue-hour.g2t', 'blue-hour-2.g2t'], 'x'))
        packed = editor.card_zip(themes)
        with zipfile.ZipFile(io.BytesIO(packed)) as z:
            self.assertEqual({n: z.read(n) for n in z.namelist()}, {'switch/gen2/themes/' + n: d for n, d in files.items()})

    def test_close_waits_for_an_installation(self):
        import threading
        from unittest import mock
        started, go, done = threading.Event(), threading.Event(), []

        def install(*args, **kw):
            started.set()
            go.wait(10)
            done.append(True)
            return True
        b, dump = editor.Builder(), os.path.dirname(self.presets)
        with mock.patch.object(mtp, 'install', install), \
                mock.patch.object(editor, 'command', return_value=[sys.executable, '-c', '']):
            b.start({}, dump, None, None, 'x')
            self.assertTrue(started.wait(10))
            t = threading.Thread(target=b.close)
            t.start()
            t.join(0.2)
            self.assertTrue(t.is_alive())
            go.set()
            t.join(10)
        self.assertEqual((t.is_alive(), done, b.status()['ok']), (False, [True], True))
        with self.assertRaises(theme.ThemeError):
            b.start({}, dump, None, dump)

        b, code = editor.Builder(), 'import time; print("up", flush=True); time.sleep(60)'
        with mock.patch.object(mtp, 'install') as never, \
                mock.patch.object(editor, 'command', return_value=[sys.executable, '-c', code]):
            b.start({}, dump, None, None, 'x')                           # still building: stopped, not installed
            for _ in range(200):
                if 'up' in b.status()['log']:
                    break
                threading.Event().wait(0.05)
            process = b._process
            b.close()
        never.assert_not_called()
        self.assertIsNotNone(process.returncode)
        self.assertEqual((b.status()['running'], b.status()['ok']), (False, False))

    def test_app(self):
        import subprocess
        import urllib.request
        taken = self.server.server_address[1]                            # so it has to choose another port
        p = subprocess.Popen(editor.command() + ['editor', '--app', '--port', str(taken), '--out', self.presets,
                                                   '--presets', self.presets + '-app'],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
                             cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.addCleanup(p.stdout.close)
        self.addCleanup(p.kill)
        url = json.loads(p.stdout.readline())['url']
        self.assertNotIn(':%d/' % taken, url)
        with urllib.request.urlopen(url, timeout=60) as r:
            page = r.read().decode()
        self.assertIn(json.dumps(self.presets), page)
        self.assertIn(json.dumps(self.presets + '-app'), page)
        p.stdin.close()
        self.assertEqual(p.wait(10), 0)


class Install(unittest.TestCase):
    TITLE = 'atmosphere/contents/0100000000001000/'

    def put(self, root, rel, data):
        p = os.path.join(root, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f:
            f.write(data)

    def test_only_build_files(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            for rel in (self.TITLE + 'romfs/lyt/Set.szs', self.TITLE + 'fsmitm.flag', self.TITLE + 'exefs/main',
                        'atmosphere/contents/0100000000009999/romfs/a', 'atmosphere/package3'):
                self.put(d, rel, b'x')
            self.assertEqual(mtp.files(d), [self.TITLE + 'romfs/lyt/Set.szs', self.TITLE + 'fsmitm.flag'])

    def test_same_names_are_numbered(self):
        from unittest import mock
        p = mock.Mock(returncode=0)
        p.communicate.return_value = (json.dumps([{'id': i, 'name': 'Switch', 'ready': True} for i in 'ab']), None)
        with mock.patch.object(mtp, '_start', return_value=(p, '')):
            self.assertEqual([d['name'] for d in mtp.devices()], ['Switch', 'Switch (2)'])

    @unittest.skipUnless(mtp._powershell(), 'needs Windows')
    def test_copy(self):                                                 # a plain folder as the SD card
        import re
        import shutil
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            new, sd = os.path.join(d, 'new'), os.path.join(d, 'sd')
            same, old, extra = (self.TITLE + 'romfs/lyt/' + n for n in ('Set.szs', 'common.szs', 'Vgc.szs'))
            deep = 'atmosphere/contents/010000000000081E/romfs/lyt/ColorTable'
            for rel in (same, old, extra, deep):
                self.put(new, rel, rel.encode())
            self.put(new, self.TITLE + 'fsmitm.flag', b'')
            self.put(sd, same, same.encode())
            self.put(sd, old, b'before')
            log = []
            self.assertTrue(mtp.install(new, sd=sd, log=log.append), log)
            for rel in (same, old, extra, deep):
                with open(os.path.join(sd, rel), 'rb') as f:
                    self.assertEqual(f.read(), rel.encode())
            self.assertTrue(os.path.exists(os.path.join(sd, self.TITLE, 'fsmitm.flag')))
            self.assertIn('4 file(s) copied and checked, 1 already', log[-1])
            backup = mtp.local_path(re.search(r'saved in (.*)', '\n'.join(log)).group(1))
            self.addCleanup(shutil.rmtree, backup)
            self.assertEqual(mtp.files(backup), [old])                   # only what was replaced
            with open(os.path.join(backup, old), 'rb') as f:
                self.assertEqual(f.read(), b'before')
            log.clear()
            self.assertTrue(mtp.install(new, sd=sd, log=log.append))
            self.assertIn('nothing to copy', log[-1])

    @unittest.skipUnless(mtp._powershell(), 'needs Windows')
    def test_send(self):                                                 # a plain folder as the SD card
        import tempfile
        with tempfile.TemporaryDirectory() as sd:
            log = []
            self.assertTrue(mtp.send({'a.g2t': b'one', 'b.g2t': b'two'}, sd=sd, log=log.append), log)
            self.assertTrue(mtp.send({'a.g2t': b'new', 'b.g2t': b'two'}, sd=sd, log=log.append), log)
            self.assertIn('1 theme(s) copied and checked, 1 already', log[-1])
            self.assertFalse([line for line in log if 'saved in' in line or 'eboot' in line])
            for name, data in (('a.g2t', b'new'), ('b.g2t', b'two')):
                with open(os.path.join(sd, 'switch', 'gen2', 'themes', name), 'rb') as f:
                    self.assertEqual(f.read(), data)

    def test_command_line_sends(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'sea.json')
            with open(path, 'w') as f:
                json.dump({'dark': {'accent': '#112233'}}, f)
            self.assertEqual(cli.main(['send', path, '--to', d]), 0)
            with open(os.path.join(d, 'switch', 'gen2', 'themes', 'sea.g2t'), 'rb') as f:
                self.assertIn(b'NAME\x03\0\0\0sea', f.read())          # an unnamed theme is called after its file
            self.assertEqual(cli.main(['send', os.path.join(d, 'none.json'), '--to', d]), 1)


class GameCard(unittest.TestCase):
    def test_round_solid(self):
        a = np.zeros((64, 64), np.uint8)
        a[8:56, 12:52] = 255
        r = game_card.round_mono(a)
        self.assertEqual(r[8, 12], 0)                                  # corner cut
        self.assertEqual(r[32, 32], 255)
        self.assertEqual(r[8, 32], 255)                                # straight edge kept

    def test_round_stroke(self):
        a = np.zeros((64, 64), np.uint8)
        a[8:56, 12:52] = 255
        a[12:52, 16:48] = 0                                            # 4 px frame
        r = game_card.round_mono(a)
        self.assertEqual(r[8, 12], 0)
        self.assertEqual(r[32, 32], 0)                                 # inside stays clear
        self.assertEqual(r[8, 32], 255)

    def test_bc4_round_trip(self):
        from gen2ui.formats import texcodec
        a = np.zeros((8, 8), np.uint8)
        a[2:6, 1:7] = 255
        lin = b''.join(texcodec.bc4_block(a[y:y + 4, x:x + 4].reshape(16)) for y in (0, 4) for x in (0, 4))
        self.assertTrue((texcodec.bc4_decode(lin, 8, 8) == a).all())


class CommandLine(unittest.TestCase):
    def test_check_missing_stock(self):
        import contextlib
        import io
        import tempfile
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(['check', '--ns1', d]), 1)


if __name__ == '__main__':
    unittest.main()


class OverlayIcons(unittest.TestCase):
    def test_bc5_round_trip_and_white_only(self):
        import numpy as np
        from gen2ui.formats import texcodec
        from gen2ui.patches import overlay_icons
        r = np.zeros((8, 8), np.uint8); r[2:6, 2:6] = 255
        g = np.zeros((8, 8), np.uint8); g[1:7, 1:7] = 255
        lin = b''.join(texcodec.bc4_block(r[y:y + 4, x:x + 4]) + texcodec.bc4_block(g[y:y + 4, x:x + 4])
                       for y in (0, 4) for x in (0, 4))
        r2, g2 = texcodec.bc5_decode(lin, 8, 8)
        self.assertTrue((r2 == r).all() and (g2 == g).all())
        c, a = overlay_icons.white_only(r2, g2)
        self.assertTrue((c == 255).all())
        self.assertEqual(int(a[1, 1]), 0)        # the black rim: transparent
        self.assertEqual(int(a[3, 3]), 255)      # the white shape: kept
