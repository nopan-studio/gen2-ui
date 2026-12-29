"""HOME with every part at a place of its own (gen2ui.patches.home_stage): where things are, and that all can be reached."""
import itertools
import json
import os
import random
import re
import shutil
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_units  # noqa: E402

from gen2ui import editor, theme  # noqa: E402
from gen2ui.patches import footer, home_stage as S  # noqa: E402


def stages(seed, each):
    """Theme objects over the whole range of every stage: the ends of every movement, some sizes, some buttons."""
    rnd = random.Random(seed)
    for style, s in S.STAGES.items():
        counts = range(s['games'][1], s['games'][2] + 1) if s['games'] else (None,)
        for count, faces, _ in itertools.product(counts, (True, False), range(each)):
            sc = {'style': style, 'faces': faces, 'size': rnd.choice(s['size']), 'names': rnd.choice(S.NAMES),
                  'move': {k: [rnd.choice(m[:2]), rnd.choice(m[2:])] for k, m in s['move'].items()}}
            if count:
                sc['games'] = count
            t = {'stage': sc}
            if rnd.random() < .8:
                t['buttons'] = rnd.sample(list(theme.ICONS), rnd.randint(1, 9))
            if rnd.random() < .3:
                t['footer'] = {'shown': False}
            yield t
        yield {'stage': {'style': style}}


class Stage(unittest.TestCase):
    def test_nothing_overlaps(self):
        """Touch areas are on the screen and apart, and no background, band, clock or title covers another part."""
        for t in stages(1, 200):
            th = theme.Theme(t)
            d = th.stage
            boxes = S.touch(d)
            for i, (n, x, y, w, h) in enumerate(boxes):
                if not (n.startswith('game') and S.STAGES[d['style']]['games'] is None):       # a row that scrolls goes on past the edge
                    self.assertTrue(abs(x) + w / 2 <= 640 and abs(y) + h / 2 <= 360, (t, n, x, y, w, h))
                for m, u, v, a, b in boxes[:i]:
                    self.assertTrue(abs(x - u) >= (w + a) / 2 - .01 or abs(y - v) >= (h + b) / 2 - .01, (t, n, m))
            r = S.resolve(d)
            end, middle = r['hud']                          # clock, signal and battery: HUD_W px, 30 high
            for n, x, y, w, h in boxes:
                self.assertTrue(x - w / 2 >= end - 1 or x + w / 2 <= end - S.HUD_W or abs(y - middle) >= h / 2 + 15, (t, n, 'clock'))
            if not d['footer']:
                continue
            for name, (left, low, w, h), (dx, dy) in (('controllers', footer.ICON, th.footer['icon'] if th.footer else (0, 0)), ('hints', footer.HINTS, (0, 0))):
                x, y = left + w / 2 - 640 + dx, low + h / 2 - 360 + dy
                self.assertTrue(x - w / 2 >= end or x + w / 2 <= end - S.HUD_W or abs(y - middle) >= h / 2 + 13, (t, 'clock', name))
                for n, u, v, a, b in boxes:
                    self.assertTrue(abs(x - u) >= (w + a) / 2 or abs(y - v) >= (h + b) / 2, (t, n, name))

    def test_footer(self):
        """The console picture stands beside a panel, unless the theme moves it; it stays on the screen."""
        self.assertIsNone(theme.Theme({'stage': {'style': 'pills'}}).footer)
        self.assertEqual(theme.Theme({'stage': {'style': 'panel'}}).footer, {'icon': (84.0, 0.0), 'shown': True})
        self.assertIsNone(theme.Theme({'stage': {'style': 'panel'}, 'footer': {'icon': [0, 0]}}).footer)
        left, right, down, up = footer.MOVE
        self.assertEqual(theme.Theme({'footer': {'icon': [-9999, 9999]}}).footer['icon'], (left, up))
        self.assertEqual(theme.Theme({'footer': {'shown': False}}).footer, {'icon': (0.0, 0.0), 'shown': False})
        x, y, w, h = footer.ICON
        self.assertTrue(x + left >= 0 and x + w + right <= 1280 and y + down >= 0 and y + h + up <= 720)
        for bad in ({'icon': 1}, {'icon': [1]}, {'icon': [True, 0]}, {'shown': 0}, {'nope': 1}, []):
            with self.assertRaises(theme.ThemeError, msg=bad):
                theme.Theme({'footer': bad})

    def test_window(self):
        """Where the games scroll, the buttons beside or above them are between the ends the program scrolls to, or stand still
        in the panel, as in the layouts this follows."""
        for t in stages(2, 40):
            d = theme.Theme(t).stage
            r = S.resolve(d)
            if r['scroll']:
                left, right = r['window']
                for n, x, _, w, _ in S.touch(d):
                    if n in theme.ICONS and not (r['backs'][-1][4] == S.PANEL_ID and x < left):
                        self.assertTrue(left <= x - w / 2 and x + w / 2 <= right, (t, n))

    def test_reach(self):
        """Every game, button and profile leads to every other one, with any of the cursor's possible rules."""
        for t in stages(3, 25):
            boxes = [(x, y, w / 2, h / 2) for _, x, y, w, h in S.touch(theme.Theme(t).stage)]
            for name, goes in test_units.Themes._cursors().items():
                to = [{goes(boxes, i, way) for way in ((1, 0), (-1, 0), (0, 1), (0, -1))} - {None} for i in range(len(boxes))]
                for i in range(len(boxes)):
                    seen, todo = {i}, [i]
                    while todo:
                        more = to[todo.pop()] - seen
                        seen |= more
                        todo += more
                    self.assertEqual({*range(len(boxes))} - seen, set(), (name, t, i))

    def test_buttons(self):
        """All named buttons that have a place are there once, in the order given; the least important ones go first."""
        for style in S.STYLES:
            th = theme.Theme({'stage': {'style': style}, 'buttons': list(theme.ICONS)})
            self.assertEqual(list(S.resolve(th.stage)['buttons']), list(th.buttons))
            self.assertEqual(len(th.buttons), S.room(style))
        self.assertEqual(theme.Theme({'stage': {'style': 'ledge'}, 'buttons': ['power', 'cards', 'online', 'news', 'album', 'settings']}).buttons,
                         ('power', 'news', 'album', 'settings'))

    def test_bad(self):
        for bad in ({'style': 'nope'}, {'style': 'pills', 'games': 4}, {'style': 'ledge', 'games': 9}, {'size': 20}, {'faces': 1}, {'move': {'games': [1]}},
                    {'move': {'clock': [0, 0]}}, {'band': 'red'}, {'nope': 1}, [], {'style': ['pills']}):
            with self.assertRaises(theme.ThemeError, msg=bad):
                theme.Theme({'stage': bad})
        for other in ({'dock': {}}, {'columns': {}}):
            with self.assertRaises(theme.ThemeError):
                theme.Theme({'stage': {}, **other})
        self.assertEqual(theme.Theme({'stage': {'style': 'pills', 'move': {'games': [500, -500]}}}).stage['move']['games'], (0.0, -10.0))

    @staticmethod
    def _free(seed, count):
        """Stage sections with parts anywhere: most cannot be used, some can."""
        rnd = random.Random(seed)
        for i in range(count):
            d = {'style': S.FREE, 'size': rnd.choice((90, 120, 160)), 'button': rnd.choice((44, 64)), 'people': rnd.randint(1, 8), 'way': rnd.choice(tuple(S.FREE_WAYS)),
                 'scroll': rnd.random() < .4, 'faces': rnd.random() < .6, 'plates': rnd.random() < .5}
            if i % 3:
                d['games'] = [[rnd.randint(-560, 560), rnd.randint(-60, 200)] for _ in range(rnd.randint(1, 3))]
                d['launcher'] = [rnd.randint(-600, 600), rnd.randint(-100, 200)]
            if i % 4 == 0:
                d['places'] = {n: [rnd.randint(-560, 560), rnd.choice((-200, -150, 230))] for n in rnd.sample(list(theme.ICONS), 3)}
            if i % 5 == 0:
                d['hud'], d['faces_at'] = [rnd.randint(-400, 640), rnd.choice((298, -260))], [rnd.randint(-600, 600), rnd.choice((300, -240))]
            if rnd.random() < .4:
                d['blocks'], d['band'] = {'band': [0, -280, 1320, 200]}, {'light': '#112233'}
            yield {'stage': d, 'buttons': rnd.sample(list(theme.ICONS), rnd.randint(1, 9)), **({'footer': {'shown': False}} if rnd.random() < .3 else {})}

    def test_free(self):
        """A theme that places every part itself opens only if the console can use it; then it is as sound as the other stages."""
        good = 0
        for t in [{'stage': {'style': S.FREE}}, *self._free(5, 700)]:
            try:
                d = theme.Theme(t).stage
            except theme.ThemeError as e:
                self.assertTrue(str(e).startswith('stage: '), e)
                continue
            good += 1
            boxes = [b for b in S.touch(d) if not (b[0].startswith('profile') and int(b[0][8:]) >= d['people'])]
            for i, (n, x, y, w, h) in enumerate(boxes):
                self.assertTrue(d['scroll'] and n.startswith('game') or abs(x) + w / 2 <= 640.1 and abs(y) + h / 2 <= 360.1, (t, n))
                for m, u, v, a, b in boxes[:i]:
                    self.assertTrue(abs(x - u) >= (w + a) / 2 - .02 or abs(y - v) >= (h + b) / 2 - .02, (t, n, m))
        self.assertGreater(good, 60)
        for wrong, why in (({'games': [[0, 0], [10, 0]]}, 'covers'), ({'hud': [900, 0]}, 'screen'), ({'games': []}, '1 to 12'), ({'people': 2.5}, 'whole'), ({'way': 'in'}, 'way'),
                           ({'size': 20}, 'size'), ({'games': [[float('nan'), 0]]}, 'numbers'), ({'blocks': {'band': [0, 0, 0, 0]}}, 'width'), ({'move': {}}, 'move'),
                           ({'scroll': True, 'places': {'news': [-590, -200]}}, 'scroll')):
            with self.assertRaisesRegex(theme.ThemeError, why, msg=wrong):
                theme.Theme({'stage': {'style': S.FREE, **wrong}})

    def test_free_page(self):
        """The page allows what a build allows, draws it at the same places, and finds room for what is in the way."""
        node = shutil.which('node')
        if not node:
            self.skipTest('node is not installed')
        with open(os.path.join(os.path.dirname(editor.__file__), 'assets', 'editor', 'index.html'), encoding='utf-8') as f:
            code = re.search(r'const STAGE = .*?\n}\n(?=const backColour)', f.read(), re.S).group(0)
        asked = [{'stage': {'style': S.FREE}, 'buttons': list(theme.ICONS)}, *self._free(6, 500)]
        script = ('const [S, ask] = JSON.parse(require("fs").readFileSync(0, "utf8")), barKeys = t => t.buttons, iconColour = c => ({light: null, dark: null, ...c});\n%s\n'
                  'console.log(JSON.stringify(ask.map(t => { const all = {...t, stage: stageOf(t.stage), bar: {names: true}, footer: {icon: null, shown: t.footer?.shown ?? true}};'
                  'const bad = freeProblem(all), at = stageAt(all), slim = stageSlim(all.stage); return {bad, at, slim, room: makeRoom(all), made: stageSlim(all.stage)}; })));' % code)
        schema = {'stage': editor.stage(), 'footer': {'icon': footer.ICON, 'hints': footer.HINTS, 'move': footer.MOVE}}
        got = json.loads(subprocess.run([node, '-e', script], input=json.dumps([schema, asked]), capture_output=True, text=True, check=True).stdout)
        made = 0
        for t, page in zip(asked, got, strict=True):
            try:
                r = S.resolve(theme.Theme(t).stage)
            except theme.ThemeError as e:
                self.assertIsNotNone(page['bad'], (t, e))
            else:
                self.assertIsNone(page['bad'], t)
                self.assertEqual(S.resolve(theme.Theme({**t, 'stage': page['slim']}).stage), r)
                pairs = [(page['at']['games'], r['games']), ([page['at']['launcher'] or []], [r.get('launcher', ())]), ([[b['x'], b['y'], b['k'], b['w']] for b in page['at']['buttons'].values()], [(*b[:3], b[5]) for b in r['buttons'].values()]),
                         ([[f['x'], f['y'], f['w'] / 60] for f in page['at']['faces'] or []], [(*p, r['faces']['k']) for p in r['faces']['at']] if r['faces'] else []),
                         ([[b[k] for k in 'xywh'] for b in page['at']['backs']], [b[:4] for b in r['backs']])]
                for mine, want in pairs:
                    self.assertEqual([len(p) for p in mine], [len(p) for p in want], t)
                    for a, b in zip([n for p in mine for n in p], [n for p in want for n in p]):
                        self.assertAlmostEqual(a, b, places=6, msg=t)
            if page['room']:
                made += 1
                theme.Theme({**t, 'stage': page['made']})
        self.assertGreater(made, 400)

    def test_page_matches_build(self):
        """The page draws everything where the build puts it, and what it saves of a stage means the same."""
        node = shutil.which('node')
        if not node:
            self.skipTest('node is not installed')
        with open(os.path.join(os.path.dirname(editor.__file__), 'assets', 'editor', 'index.html'), encoding='utf-8') as f:
            code = re.search(r'const STAGE = .*?\n}\n(?=const backColour)', f.read(), re.S).group(0)
        asked, given = list(stages(4, 12)), []
        for t in asked:
            th = theme.Theme(t)
            given.append({'stage': t['stage'], 'keys': th.buttons, 'names': th.stage['named'], 'footer': {'icon': None, 'shown': th.stage['footer']}})
        script = ('const [S, ask] = JSON.parse(require("fs").readFileSync(0, "utf8")), barKeys = t => t.keys, iconColour = c => ({light: null, dark: null, ...c});\n%s\n'
                  'console.log(JSON.stringify(ask.map(t => { const d = stageOf(t.stage), all = {...t, stage: d, bar: {names: t.names}}; return [stageAt(all), stageSlim(d), padsOf(all)]; })));' % code)
        schema = {'stage': editor.stage(), 'footer': {'icon': footer.ICON, 'hints': footer.HINTS, 'move': footer.MOVE}}
        got = json.loads(subprocess.run([node, '-e', script], input=json.dumps([schema, given]), capture_output=True, text=True, check=True).stdout)

        def flat(v):
            return [n for x in v for n in flat(x)] if isinstance(v, (list, tuple)) else [v]
        for t, (page, slim, pads) in zip(asked, got, strict=True):
            th = theme.Theme(t)
            r = S.resolve(th.stage)
            self.assertEqual(S.resolve(theme.Theme({**t, 'stage': slim}).stage), r)
            self.assertEqual(tuple(pads), th.footer['icon'] if th.footer else (0, 0))
            self.assertEqual(list(page['buttons']), list(r['buttons']))
            pairs = [(page['games'], r['games']), (page['launcher'] or [], r.get('launcher', ())), (page['hud'], r['hud']), (page['turn'], r['turn']),
                     ([[b[k] for k in ('x', 'y', 'k', 'dx', 'w', 'h')] for b in page['buttons'].values()], [(*b[:4], *b[5:7]) for b in r['buttons'].values()]),
                     ([[p[k] for k in 'xywh'] for p in page['plates']], r['plates']), ([[p[k] for k in 'xywh'] for p in page['backs']], [b[:4] for b in r['backs']]),
                     ([[f['x'], f['y'], f['w']] for f in page['faces'] or []], [(*p, 60 * r['faces']['k']) for p in r['faces']['at']] if r['faces'] else [])]
            for mine, want in pairs:
                mine, want = flat([mine]), flat([want])
                self.assertEqual(len(mine), len(want), t)
                for a, b in zip(mine, want):
                    self.assertAlmostEqual(a, b, places=6, msg=t)


if __name__ == '__main__':
    unittest.main()
