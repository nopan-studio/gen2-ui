"""Tests on the user's own console files (skipped when they are not given).

  GEN2UI_NS1      first-gen stock files, <title id>/romfs/<path> (see gen2ui/targets.json)
  GEN2UI_NS2      the successor's system applet dump (extracted RomFS folders)
  GEN2UI_EXPECT   optional: a release zip the build must reproduce byte for byte
"""
import os
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from gen2ui import build, device, icons, ns2inputs, theme  # noqa: E402
from gen2ui.formats import bntx, flan, flyt, sarc, usd, yaz0  # noqa: E402

NS1 = os.environ.get('GEN2UI_NS1')
NS2 = os.environ.get('GEN2UI_NS2')
EXPECT = os.environ.get('GEN2UI_EXPECT')


def _dec(raw):
    return yaz0.decompress(raw) if raw[:4] == b'Yaz0' else raw


@unittest.skipUnless(NS1, 'needs GEN2UI_NS1')
class StockFormats(unittest.TestCase):
    """Reading and writing every stock archive without changes gives the same bytes."""

    def archives(self):
        for a in build.targets()['archives']:
            yield a['path'], _dec(open(os.path.join(NS1, a['path']), 'rb').read())

    def test_sarc(self):
        for rel, raw in self.archives():
            self.assertEqual(sarc.repack(raw, sarc.read(raw)), raw, rel)

    def test_layouts_and_animations(self):
        for rel, raw in self.archives():
            for name, data in sarc.read(raw).items():
                if name.endswith('.bflyt'):
                    ps = flyt.parts(data)
                    self.assertEqual(flyt.rebuild(data, ps), data, (rel, name))
                    for t, p in ps:
                        if t == 'usd1':
                            self.assertEqual(usd.parse(usd.build(usd.parse(p))), usd.parse(p), (rel, name))
                elif name.endswith('.bflan'):
                    pai, table, ents = flan.entries(data)
                    self.assertEqual(flan.with_entries(data, pai, table, ents), data, (rel, name))


@unittest.skipUnless(NS1, 'needs GEN2UI_NS1')
class PreviewIcons(unittest.TestCase):
    def test_read(self):
        d = icons.read(NS1)
        self.assertEqual([len(v) for v in d['nav'].values()], [9, 9])
        self.assertEqual(sorted(d['keys']), ['a', 'plus'])


@unittest.skipUnless(NS1, 'needs GEN2UI_NS1')
class BasicBuild(unittest.TestCase):
    """Without the successor files: the successor's icons, digits and sounds stay stock."""

    def test_build(self):
        stock_tex = ('RdtIcoNews_00_Home^s', 'RdtIcoSet^s', 'IcoSet_64^t', 'EntIcoNews_00^s', 'OceanFontNumL^d',
                     'IcoGameCard_P_In^w', 'IcoGameCard_P_OutLine^t')
        with tempfile.TemporaryDirectory() as out:
            written = build.build(NS1, None, out)
            self.assertFalse(any(w.endswith(('.raw', 'qlaunch.bfsar')) for w in written))
            for rel in written:
                if not rel.endswith('.szs'):
                    continue
                got = sarc.read(_dec(open(os.path.join(out, rel), 'rb').read()))
                st = sarc.read(_dec(open(os.path.join(NS1, rel[len('atmosphere/contents/'):]), 'rb').read()))
                for k in ('blyt/Hud.bflyt', 'blyt/HudTime.bflyt', 'blyt/HudBatteryNum.bflyt'):
                    if k in got:                                 # clock and battery % untouched
                        geo = lambda d: [(flyt.pane_name(p), bytes(p[36:76])) for t, p in flyt.parts(d)
                                         if t in flyt.PANE_TAGS]
                        self.assertEqual(geo(got[k]), geo(st[k]), (rel, k))
                if rel.endswith('/Notification.szs'):           # the header icon's panes stay stock
                    pg, ps = flyt.parts(got['blyt/TextH1Ntf.bflyt']), flyt.parts(st['blyt/TextH1Ntf.bflyt'])
                    for n in ('P_PictNtf_00', 'P_PictNtf_01'):
                        a, b = flyt.pane(pg, n, ('pic1',)), flyt.pane(ps, n, ('pic1',))
                        self.assertEqual((a[0] & 1, a[2], flyt.size(a), bytes(a[96:128])),
                                         (b[0] & 1, b[2], flyt.size(b), bytes(b[96:128])), n)
                for k, v in got.items():
                    if k.endswith('.bntx'):
                        for t in bntx.textures(v):
                            if t['name'] in stock_tex:
                                s = next(x for x in bntx.textures(st[k]) if x['name'] == t['name'])
                                self.assertEqual(bntx.raw(v, t), bntx.raw(st[k], s), (rel, t['name']))


@unittest.skipUnless(NS1, 'needs GEN2UI_NS1')
class ThemedBuild(unittest.TestCase):
    def test_build(self):
        look = theme.Theme({'dark': {'background': '#102030', 'select': '#304050'},
                            'cursor': {'colors': ['#ff0000', '#00ff00', '#0000ff', '#ffffff'], 'turn_frames': 200},
                            'corners': {'tiles': 30, 'dialog': 20}})
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b, tempfile.TemporaryDirectory() as c:
            std, themed = build.build(NS1, None, a), build.build(NS1, None, b, theme=look)
            self.assertEqual(set(themed), set(std))
            self.assertEqual(set(build.build(NS1, None, c)), set(std))
            same = lambda x, y, rel: open(os.path.join(x, rel), 'rb').read() == open(os.path.join(y, rel), 'rb').read()
            self.assertTrue(all(same(a, c, rel) for rel in std))                  # a theme leaves nothing behind
            for end in ('/ColorTable', '/ResidentMenu.szs', '/Layout.bin.cmp'):
                self.assertFalse(same(a, b, next(r for r in std if r.endswith(end))), end)


@unittest.skipUnless(NS1, 'needs GEN2UI_NS1')
class HomeLayout(unittest.TestCase):
    def home(self, look=None):
        with tempfile.TemporaryDirectory() as d:
            rel = next(r for r in build.build(NS1, None, d, theme=look) if r.endswith('/ResidentMenu.szs'))
            return sarc.read(_dec(open(os.path.join(d, rel), 'rb').read()))

    def test_layout(self):
        from gen2ui.patches import home_layout
        std = self.home()
        same = dict(std)
        home_layout.arrange(same, {k: theme.NUMBERS['layout', k][0] for k in theme.LAYOUT})
        self.assertEqual(same, std)                                    # standard values change nothing
        import base64
        import io
        from PIL import Image
        b = io.BytesIO()
        Image.linear_gradient('L').save(b, 'PNG')
        look = theme.Theme({'layout': {'tile_size': 280, 'tile_gap': 20, 'bar_y': 8, 'bar_opacity': 50},
                            'picture': {'image': 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()}})
        f = self.home(look)
        ps = flyt.parts(f['blyt/RdtBase.bflyt'])
        self.assertEqual([flyt.translate(flyt.pane(ps, 'N_Icon_%02d' % i))[0] for i in (0, 1, 11)], [-390, -90, 2910])
        self.assertEqual(flyt.translate(flyt.pane(ps, 'N_System'))[1], -178)
        self.assertEqual(flyt.pane(ps, 'P_NavPill')[2], 128)
        t = bntx.texture(f['timg/__Combined.bntx'], home_layout.PICTURE_TEX)
        got = bntx.deswizzle(bntx.raw(f['timg/__Combined.bntx'], t), t['w'], t['h'], 4, 1 << t['layout'])
        self.assertEqual(got, home_layout.picture_pixels(look.picture, look.picture_blur).tobytes())
        self.assertIn(home_layout.PICTURE_TEX, flyt.texture_names(flyt.parts(f['blyt/BgNml.bflyt'])))

    def test_games_and_bar(self):
        """Where the parts end up on the screen, through all the panes around them."""
        from math import cos, radians, sin
        from struct import unpack_from
        from gen2ui.patches import home_layout as H

        def places(lyt):
            out, stack, last = {}, [], (0.0, 0.0, 0.0, 1.0)
            for t, p in flyt.parts(lyt):
                if t == 'pas1':
                    stack.append(last)
                elif t == 'pae1':
                    stack.pop()
                elif t in flyt.PANE_TAGS:
                    X, Y, R, S = stack[-1] if stack else (0.0, 0.0, 0.0, 1.0)
                    (x, y, _), c, s = flyt.translate(p), cos(radians(R)), sin(radians(R))
                    last = (X + S * (x * c - y * s), Y + S * (x * s + y * c), R + unpack_from('<f', p, flyt.ROTATE + 8)[0],
                            S * unpack_from('<f', p, flyt.SCALE)[0])
                    out[flyt.pane_name(p)] = last
            self.assertEqual(stack, [])
            return out
        std = self.home()

        def home(data):
            th, f = theme.Theme(data), dict(std)
            H.arrange(f, th.layout, th.games, th.bar)
            return f, places(f['blyt/RdtBase.bflyt'])
        f, at = home({'games': {'opacity': 0, 'tilt': 10, 'size': 50, 'move': 'spin'}, 'bar': {'names': False, 'back': 'screen'}, 'layout': {'bar_x': 30}})
        for lyt, _, focus, unfocus in H.PICKS:
            ps = flyt.parts(f['blyt/%s.bflyt' % lyt])
            self.assertEqual(flyt.pane(ps, H.PICK)[2], 0)
            for a in (focus, unfocus):
                a = f['anim/%s_%s.bflan' % (lyt, a)]
                self.assertEqual(flan.entry_name(flan.entries(a)[2][-1]), H.PICK)
                self.assertIn(b'G_BtnKey', a)
        self.assertEqual(flan.frame_count(f['anim/RdtBtnIconGame_FocusKey.bflan']), H.MOVE_FRAMES)
        std_at = places(std['blyt/RdtBase.bflyt'])
        self.assertEqual(at['N_Icon_01'], std_at['N_Icon_01'])
        self.assertEqual(at['N_ScrollWindow'], std_at['N_ScrollWindow'])               # the program's scrolling hangs on it
        self.assertEqual((at['L_BtnSplay'][0], at['P_NavPill'][0]), (30, 0))
        self.assertFalse(flyt.pane(flyt.parts(f['blyt/RdtBtnShop.bflyt']), 'N_Tip')[0] & 1)

    @staticmethod
    def boxes(f, scrolled=0.0):
        """{pane: (left, bottom, right, top)} on the screen of the touch areas in use."""
        from struct import unpack_from
        hits = {}
        names = {'L_BtnLR': 'LR', 'L_BtnNoti': 'Ntf', 'L_BtnShop': 'Shop', 'L_BtnPvr': 'Pvr', 'L_BtnSplay': 'Splay',
                 'L_BtnCtrl': 'Ctrl', 'L_BtnVgc': 'Vgc', 'L_BtnSet': 'Set', 'L_BtnPow': 'Pow', 'L_BtnFlc': 'FullLauncher',
                 **{'N_Icon_%02d' % i: 'IconGame' for i in range(12)}, **{'L_BtnAccount_%02d' % i: 'MyPage' for i in range(8)}}
        stack, last = [], (0.0, 0.0, 1.0, 1.0)
        for t, p in flyt.parts(f['blyt/RdtBase.bflyt']):
            if t == 'pas1':
                stack.append(last)
            elif t == 'pae1':
                stack.pop()
            elif t in flyt.PANE_TAGS:
                X, Y, SX, SY = stack[-1] if stack else (0.0, 0.0, 1.0, 1.0)
                (x, y, _), (sx, sy), n = flyt.translate(p), unpack_from('<2f', p, flyt.SCALE), flyt.pane_name(p)
                x += scrolled if n == 'N_Game' else 0
                last = (X + SX * x, Y + SY * y, SX * sx, SY * sy)
                if n in names and (p[0] & 1 or 'Account' in n):          # the program shows the profiles there are
                    hit = flyt.pane(flyt.parts(f['blyt/RdtBtn%s.bflyt' % names[n]]), 'B_Hit', ('bnd1',))
                    (hx, hy, _), (w, h), (kx, ky) = flyt.translate(hit), flyt.size(hit), unpack_from('<2f', hit, flyt.SCALE)
                    cx, cy, w, h = last[0] + last[2] * hx, last[1] + last[3] * hy, w * kx * last[2] / 2, h * ky * last[3] / 2
                    hits[n] = (cx - w, cy - h, cx + w, cy + h)
        return hits

    def test_columns(self):
        """Every touch area on the screen, none on another, and no game moves when the program scrolls."""
        from gen2ui.patches import footer, home_columns as C, home_layout as H
        std = self.home()
        grids = [{'style': g, 'count': n, 'rows': r} for g in C.GRIDS for r in (2, 3) for n in range(1, C.MOST[r] + 1)]
        for where in ({**c, 'side': side} for side in ('left', 'right') for c in (*grids, *({'style': x} for x in C.STYLES if x not in C.GRIDS))):
            th, f = theme.Theme({'columns': where}), dict(std)
            H.arrange(f, th.layout, th.games, th.bar)
            C.arrange(f, th.columns, th.bar)
            at = self.boxes(f)
            self.assertEqual(len(at), len(C.places(th.columns)[0]) + 1 + len(th.buttons) + 8, where)
            for n, (x0, y0, x1, y1) in at.items():
                self.assertTrue(-640 <= x0 and x1 <= 640 and footer.ICON[1] + footer.ICON[3] - 360 <= y0 and y1 <= 360, (where, n, at[n]))      # over the footer
                for m, (u0, v0, u1, v1) in at.items():
                    self.assertFalse(n < m and x0 < u1 - .01 and u0 < x1 - .01 and y0 < v1 - .01 and v0 < y1 - .01, (where, n, m))
            bar = [(b[1] + b[3]) / 2 for n, b in at.items() if n[:5] == 'L_Btn' and n[5:8] not in ('Acc', 'Flc')]
            self.assertEqual(len(bar), len(th.buttons))
            beside = [(b[1] + b[3]) / 2 for n, b in at.items() if n[:6] == 'N_Icon' or n == 'L_BtnFlc']
            for y in (min(bar), max(bar)):                 # the first and the last button have a game or All Software beside them
                self.assertLess(min(abs(y - g) for g in beside), 0.01, where)
            for n, (x0, y0, x1, y1) in at.items():         # the bar within the window the program scrolls
                if n[:5] == 'L_Btn' and n != 'L_BtnFlc' and 'Account' not in n:
                    self.assertTrue(C.WINDOW_Y - C.WINDOW_H / 2 <= y0 and y1 <= C.WINDOW_Y + C.WINDOW_H / 2, (where, n, y0, y1))
            for n, b in self.boxes(f, 3000.0).items():
                self.assertTrue(all(abs(x - y) < 0.1 for x, y in zip(b, at[n])), n)
            window = flyt.pane(flyt.parts(f['blyt/RdtBase.bflyt']), 'N_ScrollWindow')
            self.assertEqual(flyt.size(window)[0], C.WIDE)
        for bad in ({'count': 5}, {'rows': 4}, {'count': 4, 'rows': 2}, {'side': 'top'}, {'count': True}, {'style': 'x'}, {'style': 'hero', 'count': 2}):
            self.assertRaises(theme.ThemeError, theme.Theme, {'columns': bad})

    def test_dock(self):
        """Touch areas on the screen and apart, the left-out buttons and games switched off, no game moves with the program's scrolling."""
        from gen2ui.patches import home_dock as D, home_layout as H
        std = self.home()
        every = list(theme.ICONS)
        for dock in ({}, {'buttons': ['settings']}, {'buttons': every}):
            th, f = theme.Theme({'dock': dock}), dict(std)
            H.arrange(f, th.layout, None, th.bar)
            D.arrange(f, th.dock, th.games, th.bar)
            at = self.boxes(f)
            self.assertEqual(len(at), th.dock['games'] + 1 + len(th.dock['buttons']) + 8, dock)
            for n, (x0, y0, x1, y1) in at.items():
                self.assertTrue(-640 <= x0 and x1 <= 640 and -287 <= y0 and y1 <= 360, (n, at[n]))
                for m, (u0, v0, u1, v1) in at.items():
                    self.assertFalse(n < m and x0 < u1 - .01 and u0 < x1 - .01 and y0 < v1 - .01 and v0 < y1 - .01, (n, m, at[n], at[m]))
            for n, b in self.boxes(f, 3000.0).items():
                self.assertTrue(all(abs(x - y) < 0.1 for x, y in zip(b, at[n])), n)
        for bad in ({'dock': {'buttons': []}}, {'dock': {'buttons': ['x']}}, {'dock': {'buttons': ['power'] * 2}}, {'dock': {}, 'columns': {}}):
            self.assertRaises(theme.ThemeError, theme.Theme, bad)
        self.assertIn(b'DOCK', device.compile_theme({'dock': {}}))

    def test_icons(self):
        """Every button with an own icon and colour, on the built archive."""
        import base64
        import io
        from PIL import Image
        from gen2ui.patches import custom_icon, nav_icon_colour, palette
        from gen2ui.recipe.colours import color_table
        table = color_table(open(os.path.join(NS1, icons.PALETTE), 'rb').read(), None)
        for k, (name, _, _) in custom_icon.BUTTONS.items():            # the editor's standard colours are the build's
            _, pid, vtx = nav_icon_colour.PLAN.get(name, (0, 32, (255, 255, 255)))
            for block in (0, 1):
                want = [p * v / 255 for p, v in zip(palette.get(table, block, pid), vtx)]
                got = theme._rgb(theme.ICONS[k][block], k)
                self.assertLess(max(abs(x - y) for x, y in zip(want, got)), 1.5, (k, block))

        im, b = Image.new('RGBA', (64, 64)), io.BytesIO()
        im.paste((0, 0, 0, 255), (10, 0, 30, 64))
        im.save(b, 'PNG')
        url = 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()
        std, tex = self.home(), 'timg/__Combined.bntx'
        for k, (name, _, texture) in custom_icon.BUTTONS.items():
            lyt, anim = 'blyt/%s.bflyt' % name, 'anim/%s_Effect.bflan' % name
            f, look = dict(std), theme.Theme({'icons': {k: {'image': url, 'color': {'light': '#654321', 'dark': '#123456'}}}})
            theme.use(look)
            table = color_table(open(os.path.join(NS1, icons.PALETTE), 'rb').read(), None)
            custom_icon.apply(f, look.icons)
            self.assertEqual({n for n in f if f[n] != std[n]}, {lyt, anim, tex}, k)
            got = icons._texture(f[tex], texture).astype(int)
            self.assertLessEqual(abs(got - custom_icon.pixels(look.icons[k].image)).max(), 12, k)  # BC4 is not exact
            old = {t['name']: t for t in bntx.textures(std[tex])}
            for t in bntx.textures(f[tex]):                            # every other texture is untouched
                if t['name'] != texture:
                    self.assertEqual(bntx.raw(f[tex], t), bntx.raw(std[tex], old[t['name']]), t['name'])
            names = [flan.entry_name(e) for e in flan.entries(f[anim])[2]]
            self.assertEqual((names[-1], 'P_Pict' in names), (custom_icon.OWN, False), k)
            self.assertLessEqual(max(keys[-1][0] for keys in custom_icon.MOVES[custom_icon.PRESS[k]].values()), flan.frame_count(f[anim]), k)
            shot = icons.button(f[lyt], f[tex], table, 1)
            px = shot.getpixel((108, 108) if k != 'online' else (108, 24))
            self.assertEqual(px[:3], (0x12, 0x34, 0x56), k)
            px = icons.button(f[lyt], f[tex], table, 0).getpixel((108, 108) if k != 'online' else (108, 24))
            self.assertEqual(px[:3], (0x65, 0x43, 0x21), k)
            f = dict(std)                                              # colour alone: the shape stays
            custom_icon.apply(f, {k: look.icons[k]._replace(image=None)})
            self.assertEqual({n for n in f if f[n] != std[n]}, {lyt}, k)
            a, c = (icons.button(x[lyt], std[tex], table, 0) for x in (std, f))
            self.assertEqual(a.getchannel('A').tobytes(), c.getchannel('A').tobytes(), k)
            seen = {v[:3] for v in c.getdata() if v[3] == 255}
            self.assertIn((0x65, 0x43, 0x21), seen, k)
        theme.use()

    def test_icon_colour_entries_are_free(self):
        """In a whole build only the coloured buttons and the picture use their palette entries."""
        import base64
        import io
        from PIL import Image
        from gen2ui.patches import custom_icon, home_layout, home_stage
        b = io.BytesIO()
        Image.linear_gradient('L').save(b, 'PNG')
        pic = {'image': 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode(), 'blur': 0}
        ids, users = custom_icon.COLOUR_IDS, {}
        look = theme.Theme({'icons': {b: {'color': {'dark': '#123456'}} for b in ids}, 'picture': pic, 'title': {'color': {'dark': '#123456'}}, 'bar': {'border': 2}})
        mine = {*ids.values(), home_layout.BLACK_ID, home_layout.WHITE_ID, home_layout.TITLE_ID, home_layout.BORDER_ID, home_stage.BAND_ID, home_stage.PANEL_ID}
        with tempfile.TemporaryDirectory() as d:
            for rel in build.build(NS1, None, d, theme=look):
                raw = _dec(open(os.path.join(d, rel), 'rb').read())
                if rel.endswith('/ResidentMenu.szs'):
                    t = bntx.texture(sarc.read(raw)['timg/__Combined.bntx'], home_layout.PICTURE_TEX)
                    self.assertEqual((t['w'], t['h'], t['fmt'], t['layout'] & 7), (960, 540, 0x1a01, 1))
                for k, v in sarc.read(raw).items() if raw[:4] == b'SARC' else ():
                    at = v.find(b'usd1') if k.endswith('.bflyt') else -1       # part overrides hold some too
                    while at >= 0:
                        size = int.from_bytes(v[at + 4:at + 8], 'little')
                        for name, typ, vals in usd.parse(v[at + 8:at + size]):
                            if typ == usd.INT and (name in ('C_W', 'C_B') or 'ColorSelect' in name):
                                for n in set(vals) & mine:
                                    users.setdefault(n, set()).add(k)
                        at = v.find(b'usd1', at + 4)
        self.assertEqual(users, {ids[b]: {'blyt/%s.bflyt' % v[0]} for b, v in custom_icon.BUTTONS.items()}
                         | dict.fromkeys((home_layout.BLACK_ID, home_layout.WHITE_ID), {'blyt/BgNml.bflyt'})
                         | {home_layout.TITLE_ID: {'blyt/RdtBalloon.bflyt'}, home_layout.BORDER_ID: {'blyt/RdtBase.bflyt'}})

    def test_rounded_set(self):
        """The rounded icons in a whole build: only HOME changes, only as asked."""
        from gen2ui import rounded
        from gen2ui.patches import custom_icon
        tex = 'timg/__Combined.bntx'
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            std = build.build(NS1, None, a, compress=False)
            self.assertEqual(set(build.build(NS1, None, b, compress=False, theme=theme.Theme({'icon_set': 'rounded'}))), set(std))
            read = lambda d, rel: open(os.path.join(d, rel), 'rb').read()
            changed = {r for r in std if read(a, r) != read(b, r)}
            self.assertEqual({r.rsplit('/', 1)[-1] for r in changed}, {'ResidentMenu.szs'})
            for r in changed:
                old, new = (sarc.read(_dec(read(d, r))) for d in (a, b))
                icon_tex = {v[2] for v in custom_icon.BUTTONS.values()}
                for t in bntx.textures(old[tex]):
                    if t['name'] not in icon_tex:
                        self.assertEqual(bntx.raw(old[tex], t), bntx.raw(new[tex], bntx.texture(new[tex], t['name'])), t['name'])
            home = sarc.read(_dec(read(b, next(r for r in changed if r.endswith('/ResidentMenu.szs')))))
            for k, (_, _, texture) in custom_icon.BUTTONS.items():
                got = icons._texture(home[tex], texture).astype(int)
                self.assertLessEqual(abs(got - rounded.icon(k, 60)).max(), 40, k)           # BC4 is not exact


@unittest.skipUnless(NS1 and NS2, 'needs GEN2UI_NS1 and GEN2UI_NS2')
class FullBuild(unittest.TestCase):
    def test_build(self):
        with tempfile.TemporaryDirectory() as d:
            inputs = os.path.join(d, 'inputs') + os.sep
            ns2inputs.extract(NS2, inputs)
            out = os.path.join(d, 'out')
            written = build.build(NS1, inputs, out)
            self.assertTrue(any(w.endswith('ResidentMenu.szs') for w in written))
            if EXPECT:
                z = zipfile.ZipFile(EXPECT)
                want = {n for n in z.namelist() if n.startswith('atmosphere/') and not n.endswith('/')}
                self.assertEqual(set(written), want)
                for rel in written:
                    self.assertEqual(open(os.path.join(out, rel), 'rb').read(), z.read(rel), rel)


if __name__ == '__main__':
    unittest.main()
