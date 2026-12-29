"""HOME with every part at a place of its own, over a coloured band or a panel (theme section `stage`): buttons in more than
one group, some of them pills with their name, games on their corner, profiles in a row or a column, a title under the game.

Layouts others made for the same program do each of these things on a console, so the program allows them: Careful and JAG
Layout (Migush), Chainsaw Layout (KKerim) and Diamond (Akai), all in ThemezerNX/Layouts. The places here are our own.

- STAGES says where everything is. `resolve` turns a theme's section into plain numbers, `arrange` writes those into the
  layouts. A .g2t file holds the numbers of `resolve` (device.py STAG), so a new stage needs no newer app. The editor's
  stageAt (index.html) does the same arithmetic as `resolve`; tests/test_units.py compares them.
- the band and the panel are new pictures in BgNml, over the plain background and the theme's picture, with palette
  entries of their own (BAND_ID, PANEL_ID). Games that scroll would pass over a panel beside them, so such a one (`over`) is
  drawn a second time between the games and the buttons. HOME fades and zooms all of that when it opens and closes; there the
  second panel would let the games through and its edge would move, so it stands still and only what is on it fades (`steady`);
- a button's background is a copy of the bar's own (P_NavPill), inside N_System, so it is over the games and under the icon;
- a pill is one button whose touch area and cursor are as large as its background. Its name is the tip that otherwise shows
  while the button is selected: the program fades that in and out with two animations, which here keep it visible. They
  belong to all buttons, so the others in such a stage show no name;
- a game on its corner is turned with its picture and its cursor (N_Root). Its touch area is not turned: it is as wide
  and as high as the step to the next game, so that no two overlap;
- the footer (patches.footer) belongs to every screen of the program, so nothing lies on it here: its console picture stands beside a panel
  (`pads`), and where the theme hides it (`footer` off) parts go down or left to the place they would have without it (`bare`);
- games that scroll keep the way of home_layout, only the row's left end can be further in. The others stay in place as in
  home_columns.

- `free` is the stage without places of our own: the theme says where every game, every button, the profiles, the clock and two
  coloured blocks are. What the program needs still holds, so `problem` names what is wrong with a theme's places: something off
  the screen, touch areas that meet, a button the games would scroll for, or a part the cursor cannot get to. The editor keeps
  the same rules while a part is dragged. For the console it is a stage like the others (STAG), so it needs no newer app.

Numbers are px of a 1280 x 720 screen from its middle, y up.
"""
from struct import pack_into, unpack_from

from ..formats import flan, flyt, usd
from ..reach import ROW_Y
from . import home_layout as H
from .home_columns import IMPORTANT, SQUEEZE, WIDE, hit, launcher

BAND_ID, PANEL_ID = 25, 116                # palette entries of the band and the panel; the build takes them off the panes that had them
HUD = (584.0, 298.0)                       # where signal and battery end on the standard HOME
HUD_W = 284.0                              # from there to the left: the battery, the signal and a clock with AM or PM
OUT = 20.0                                 # a band goes this far over the screen's edge
TITLE_ROOM = 68.0                          # from a title over a game to one under it, besides the game's size
TIP = 0.88                                 # a name's scale, as under the standard bar
ICON_ROOM = 87.5                           # size of a button's background for an icon of its own size
FOCUS = 8.0                                # the cursor is this much larger than a button's background
PILL_ICON, PILL_TEXT, PILL_END = 30.0, 54.0, 20.0      # in a pill: middle of the icon, start of the name; after the name
# about how wide the names are in English, at the size in a pill (`names` makes room for longer ones)
NAME_W = {'online': 246.0, 'news': 58.0, 'shop': 166.0, 'album': 66.0, 'share': 116.0, 'controllers': 114.0, 'cards': 202.0,
          'settings': 86.0, 'power': 124.0}
PILLS_LONG = 610.0                         # all pills together are not longer
LAUNCHER = 'launcher'
OVER = 'P_ThemeOver_%02d'
# HOME's animations of everything (group G_Root), and the parts of N_Root that fade one by one over a panel that stands still
ROOT_ANIMS = ('Enter', 'GameIn', 'GameOut', 'GameOutHideCnt', 'StarterEnter', 'SystemAppletIn', 'SystemAppletOut')
FADES = ('N_GameRoot', 'N_System', 'L_ChildLock', 'N_Balloon', 'N_MyPage', 'L_Hud', 'L_BalloonCtrl')
MOVES = ('games', 'bar', 'more', 'faces', 'hud', 'band')         # what a theme can move

# groups: buttons from `at`, `step` apart, up to `most`; `last`: the last one is at `at`, the others before it.
# k: scale of the icon (40 px); plate: size of the background, 0 none; touch: px; name: where it is, from the button, or None
# pads: the footer's console picture, from its standard place (0 without it); bare: how far parts go when there is no footer.
# faces: the profiles; the first can be somewhere else. move: how far a part can be moved (left, right, down, up)
STAGES = {
    'pills': {
        'games': None, 'size': (220.0, 180.0, 224.0), 'gap': 10.0, 'y': -128.0, 'window': (-540.0, 540.0), 'title': 'below',
        'groups': ({'at': (-490.0, 290.0), 'step': (10.0, 0.0), 'most': 3, 'last': False, 'k': 0.7, 'plate': 58.0, 'pill': True, 'touch': (0.0, 58.0), 'name': None},
                   {'at': (512.0, 226.0), 'step': (55.0, 0.0), 'most': 8, 'last': True, 'k': 0.56, 'plate': 44.0, 'pill': False, 'touch': (53.0, 53.0), 'name': None}),
        'buttons': ('news', 'album', 'shop', 'share', 'cards', 'controllers', 'settings', 'power'),
        'faces': {'on': True, 'k': 0.8, 'first': (-560.0, 290.0), 'at': (577.0, 42.0), 'step': (-66.0, 0.0), 'touch': (56.0, 56.0), 'name': None},
        'hud': (578.0, 290.0), 'status': (270.0, 44.0), 'lock': (-560.0, 226.0),
        'band': (-640.0, -130.0), 'panel': None,
        'move': {'games': (0, 0, -10, 8), 'bar': (0, 30, -8, 10), 'more': (0, 0, -70, 0), 'faces': (0, 0, -4, 55), 'hud': (0, 0, 0, 14), 'band': (0, 0, -100, 100)}},
    'panel': {
        'games': None, 'size': (230.0, 190.0, 250.0), 'gap': 12.0, 'y': -84.0, 'window': (-430.0, 540.0), 'title': 'above',
        'groups': ({'at': (-398.0, 292.0), 'step': (98.0, 0.0), 'most': 4, 'last': False, 'k': 0.64, 'plate': 56.0, 'pill': False, 'touch': (62.0, 62.0), 'name': (0.0, -46.0)},
                   {'at': (-585.0, -305.0), 'step': (0.0, -60.0), 'most': 4, 'last': True, 'k': 0.64, 'plate': 54.0, 'pill': False, 'touch': (58.0, 58.0), 'name': None}),
        'buttons': ('news', 'shop', 'album', 'share', 'cards', 'controllers', 'settings', 'power'),
        'faces': {'on': True, 'k': 0.62, 'first': None, 'at': (-585.0, 308.0), 'step': (0.0, -50.0), 'touch': (48.0, 48.0), 'name': None},
        'hud': (578.0, 292.0), 'status': None, 'lock': (560.0, 228.0),
        'band': (-530.0, 0.0), 'panel': -530.0, 'pads': (84.0, 0.0),
        'move': {'games': (0, 0, -20, 20), 'bar': (0, 366, -60, 20), 'more': (-14, 14, -10, 20), 'faces': (-14, 14, -10, 10), 'hud': (0, 0, -20, 20), 'band': (0, 0, -120, 200)}},
    'ledge': {
        'games': (4, 2, 5), 'size': (140.0, 100.0, 140.0), 'gap': 10.0, 'y': -278.0, 'title': 'above', 'right': 513.0, 'launcher': (575.0, -226.0, 100.0),
        'groups': ({'at': (-585.0, -305.0), 'step': (0.0, -60.0), 'most': 4, 'last': True, 'k': 0.62, 'plate': 54.0, 'pill': False, 'touch': (58.0, 58.0), 'name': (150.0, 0.0)},),
        'buttons': ('album', 'controllers', 'settings', 'power'),
        'faces': {'on': True, 'k': 0.62, 'first': None, 'at': (-585.0, 308.0), 'step': (0.0, -50.0), 'touch': (48.0, 48.0), 'name': (150.0, 0.0)},
        'hud': (-132.0, -323.0), 'status': None, 'lock': (580.0, 300.0),
        'band': (-640.0, -215.0), 'panel': None, 'pads': (84.0, 0.0), 'bare': {'games': (0.0, -62.0), 'band': (0.0, -60.0), 'hud': (-100.0, 0.0)},
        'move': {'games': (0, 0, -6, 180), 'bar': (-14, 14, -10, 20), 'faces': (-14, 14, -10, 10), 'hud': (-10, 0, -8, 16), 'band': (0, 0, -40, 160)}},
    'diamonds': {
        'games': (5, 3, 7), 'size': (95.0, 80.0, 95.0), 'step': (140.0 / 95.0, 73.0 / 95.0), 'y': -195.0, 'title': None, 'turn': 45.0, 'right': 480.0, 'launcher': None,
        'groups': ({'at': (-600.0, -250.0), 'step': (70.0, 0.0), 'most': 8, 'last': False, 'k': 0.75, 'plate': 0.0, 'pill': False, 'touch': (66.0, 66.0), 'name': (0.0, 52.0)},),
        'buttons': ('power', 'controllers', 'settings', 'album'),
        'faces': {'on': False, 'k': 0.72, 'first': None, 'at': (-585.0, 298.0), 'step': (66.0, 0.0), 'touch': (60.0, 60.0), 'name': (0.0, -52.0)},
        'hud': (-214.0, -325.0), 'status': None, 'lock': (580.0, 300.0),
        'band': None, 'panel': None, 'bare': {'hud': (-106.0, 0.0)},
        'move': {'games': (-10, 50, -60, 280), 'bar': (0, 0, -15, 330), 'faces': (0, 200, -40, 20), 'hud': (0, 0, -10, 5)}},
}
FREE = 'free'
STYLES = (*STAGES, FREE)
FREE_NUMBERS = {                           # default, lowest, highest
    'size': (160.0, 90.0, 320.0), 'button': (64.0, 44.0, 100.0), 'face': (48.0, 34.0, 60.0), 'people': (4, 1, 8)}
FREE_GAP = 14.0                            # between games that scroll
FREE_WINDOW = (-540.0, 540.0)              # and the ends they scroll between, which hold every button
FREE_AT = {                                # where everything is until a theme says otherwise
    'games': tuple((-500.0 + 180 * i, 40.0) for i in range(6)), 'launcher': (556.0, 40.0), 'faces': (-590.0, 300.0), 'hud': HUD,
    'buttons': {n: (-360.0 + 90 * i, -200.0) for i, n in enumerate(NAME_W)}}
FREE_WAYS = {'right': (1, 0), 'left': (-1, 0), 'down': (0, -1), 'up': (0, 1)}          # of the profiles, from the first one
FREE_BLOCKS = {'band': BAND_ID, 'panel': PANEL_ID}
FREE_TITLES = ('above', 'below')
RIM = 3.0                                  # a touch area goes this far over what is drawn
NAMES = (100.0, 80.0, 160.0)               # room for the names in pills, %: default, lowest, highest


def room(style):
    """How many buttons there are places for."""
    return 9 if style == FREE else min(9, sum(g['most'] for g in STAGES[style]['groups']))


def recommended(style):
    return tuple(NAME_W) if style == FREE else STAGES[style]['buttons']


def fit(style, names):
    """The named buttons, without the least important ones if there is no place for all."""
    kept = [n for n in IMPORTANT if n in names][:room(style)]
    return tuple(n for n in names if n in kept)


def layout(v, d):
    """The layout values (theme.Theme.layout) with those the stage decides itself."""
    gap = FREE_GAP if d['style'] == FREE else STAGES[d['style']].get('gap', 14.0)
    return {**v, 'tile_size': d['size'], 'tile_gap': gap, 'row_y': 0.0, 'bar_x': 0.0, 'bar_y': 0.0,
            'bar_spacing': H.BAR_STEP, 'top_y': 0.0, 'top_inset': 0.0}


def pill_width(name, d, plate):
    """As long as the name in it; a circle when the theme shows no names."""
    return PILL_TEXT + NAME_W[name] * d['names'] / 100 + PILL_END if d.get('named', True) else plate


def resolve(d):
    """The places of everything on HOME for a theme's stage section with every value filled in."""
    if d['style'] == FREE:
        return _resolve_free(d)
    s, own, size = STAGES[d['style']], list(d['buttons']), d['size']
    bare = {} if d.get('footer', True) else s.get('bare', {})

    def moved(part, x, y):
        (dx, dy), (bx, by) = d['move'].get(part, (0.0, 0.0)), bare.get(part, (0.0, 0.0))
        return x + bx + dx, y + by + dy
    out = {'scroll': s['games'] is None, 'turn': s.get('turn', 0.0), 'title': s['title'], 'size': size, 'games': [], 'buttons': {}, 'plates': [], 'backs': [],
           'held': any(g['pill'] for g in s['groups'])}

    # the games: (x, y) each, and (x, y, size) of All Software
    if out['scroll']:
        left, right = s['window']
        out['window'], out['games'] = (left, right), [moved('games', left + size / 2, s['y'])]
        out['touch'] = None
    elif s['launcher']:                                     # a row that ends before All Software, all on one line
        step, n = size + s['gap'], d['games']
        out['games'] = [moved('games', s['right'] - size / 2 - (n - 1 - i) * step, s['y'] + size / 2) for i in range(n)]
        x, y, w = s['launcher']
        out['launcher'], out['touch'] = (*moved('games', x, y), w), (step - 2, size)
    else:                                                   # on their corners in two rows, All Software at the end of the upper one
        across, up = (size * k for k in s['step'])
        cells = d['games'] + 1
        low = (cells + 1) // 2
        first = s['right'] - (low - 1) * across
        spots = [moved('games', first + i * across, s['y']) for i in range(low)] + [
            moved('games', first + (i + 0.5) * across, s['y'] + up) for i in range(cells - low)]
        out['games'], out['launcher'], out['touch'] = spots[:-1], (*spots[-1], size * 0.7), (across - 2, up - 2)

    # the buttons: (x, y of the icon, scale, background x, y from there, w, h, touch area w, h, name x, y or None)
    for part, g in zip(('bar', 'more'), s['groups']):
        most = g['most']
        if g['pill']:                                       # as many as there is room for, one after the other
            wide = [pill_width(n, d, g['plate']) for n in own[:most]]
            while wide and sum(wide) + (len(wide) - 1) * g['step'][0] > PILLS_LONG:
                wide.pop()
            x, y = moved(part, *g['at'])
            for n, w in zip(own, wide):
                icon = min(PILL_ICON, w / 2)
                out['buttons'][n] = (x + icon, y, g['k'], w / 2 - icon, 0.0, w, g['plate'], w, g['touch'][1],
                                     (PILL_TEXT + w - PILL_END) / 2 - icon, 0.0)
                x += w + g['step'][0]
            own = own[len(wide):]
            continue
        here, own = own[:most], own[most:]
        for i, n in enumerate(here):
            k = i - (len(here) - 1) if g['last'] else i
            x, y = moved(part, g['at'][0] + k * g['step'][0], g['at'][1] + k * g['step'][1])
            out['buttons'][n] = (x, y, g['k'], 0.0, 0.0, g['plate'], g['plate'], *g['touch'], *(g['name'] or (None, None)))
    out['plates'] = [(x + dx, y + dy, w, h) for x, y, _, dx, dy, w, h, *_ in out['buttons'].values() if w]

    out['hud'], out['lock'] = moved('hud', *s['hud']), s['lock']
    if s['status']:                                         # behind the clock and the battery, over the edge of the screen
        left, high = s['status']
        out['plates'].append(((left + 640 + high) / 2, out['hud'][1], 640 + high - left, high))
    f = s['faces']
    out['faces'] = None
    if d['faces']:
        spots = [(f['at'][0] + i * f['step'][0], f['at'][1] + i * f['step'][1]) for i in range(8)]
        if f['first']:
            spots = [f['first'], *(moved('faces', *p) for p in spots[:7])]
        else:
            spots = [moved('faces', *p) for p in spots]
        out['faces'] = {'k': f['k'], 'at': spots, 'touch': f['touch'], 'name': f['name']}

    if s['band']:                                           # (x, y, w, h, palette entry), from here to the right and down
        left, (_, top) = s['band'][0], moved('band', *s['band'])
        left, right, low = left - OUT * (s['panel'] is None and left <= -640), 640 + OUT, -360 - OUT
        out['backs'].append(((left + right) / 2, (top + low) / 2, right - left, top - low, BAND_ID))
    if s['panel'] is not None:
        out['backs'].append(((s['panel'] - 640 - OUT) / 2, 0.0, s['panel'] + 640 + OUT, 720 + 2 * OUT, PANEL_ID))
    return out


def _resolve_free(d):
    size, w, face = d['size'], d['button'], d['face']
    out = {'scroll': d['scroll'], 'turn': 0.0, 'title': d['title'], 'size': size, 'buttons': {}, 'plates': [], 'held': False,
           'touch': None if d['scroll'] else (size + 2 * RIM,) * 2}
    if d['scroll']:
        out['window'], out['games'] = FREE_WINDOW, [(FREE_WINDOW[0] + size / 2, d['games'][0][1])]
    else:
        out['games'], out['launcher'] = [tuple(p) for p in d['games']], (*d['launcher'], launcher_size(size))
    for n in d['buttons']:
        x, y = d['places'][n]
        half = NAME_W[n] / 2 + 14                           # its name, under it or over it, stays on the screen
        name = (max(half - 640, min(640 - half, x)) - x, (w / 2 + 20) * (1 if y < -270 else -1)) if d['named'] else (None, None)
        plate = w if d['plates'] else 0.0
        out['buttons'][n] = (x, y, w / ICON_ROOM, 0.0, 0.0, plate, plate, w + 2 * RIM, w + 2 * RIM, *name)
    out['plates'] = [(b[0], b[1], b[5], b[6]) for b in out['buttons'].values() if b[5]]
    x, y = out['hud'] = d['hud']
    out['lock'] = (x - HUD_W - 22 if x - HUD_W - 22 > -620 else min(x + 22, 620.0), y)
    out['faces'] = None
    if d['faces']:
        (x, y), (dx, dy), step = d['faces_at'], FREE_WAYS[d['way']], face + 12
        # those there is no room for stay on the screen
        spots = [(x + i * step * dx, y + i * step * dy) for i in range(8)]
        spots[d['people']:] = [(max(-610.0, min(610.0, u)), max(-330.0, min(330.0, v))) for u, v in spots[d['people']:]]
        out['faces'] = {'k': face / 60, 'at': spots, 'touch': (face + 2 * RIM,) * 2,
                        'name': None if dy or not d['named'] else (0.0, (face / 2 + 20) * (1 if y < 0 else -1))}
    out['backs'] = [(*d['blocks'][k], FREE_BLOCKS[k]) for k in FREE_BLOCKS if d['blocks'].get(k)]
    return out


def over(r):
    """The backs beside the row of games that scrolls: the games go under them."""
    return [b for b in r['backs'] if r['scroll'] and (b[0] + b[2] / 2 <= r['window'][0] or b[0] - b[2] / 2 >= r['window'][1])]


def launcher_size(size):
    """The size of All Software beside games of this size."""
    return max(80.0, min(160.0, 0.7 * size))


def cursors():
    """Ways the console may choose what a direction selects: its rule is not known, so an arrangement has to work with all.
    Each takes the boxes [(x, y, half width, half height)], the selected one and the direction."""
    def ahead(boxes, i, way, wide):
        x, y, w, h = boxes[i]
        for j, (u, v, a, b) in enumerate(boxes):
            along, off = (u - x) * way[0] + (v - y) * way[1], abs((u - x) * way[1]) + abs((v - y) * way[0])
            beside = off < ((h + b) if way[0] else (w + a))      # their touch areas share a line in this direction
            if along > 1 and off <= wide * along:
                yield j, along, off, beside

    def least(cost, wide):
        return lambda boxes, i, way: min(((cost(along, off, beside), j) for j, along, off, beside in ahead(boxes, i, way, wide)), default=(0, None))[1]
    return {'weighted': least(lambda along, off, _: along + 2 * off, 2), 'straight': least(lambda along, off, _: along * along + off * off, 2),
            'in line': least(lambda along, off, beside: (not beside, along + off), 2)}


def lost(boxes):
    """The first box that cannot be reached from another one, or cannot get back, with one of the cursor's possible rules; or None."""
    for goes in cursors().values():
        to = [{goes(boxes, i, way) for way in ((1, 0), (-1, 0), (0, 1), (0, -1))} - {None} for i in range(len(boxes))]
        back = [{i for i, t in enumerate(to) if j in t} for j in range(len(boxes))]
        for ways in (to, back):                             # all from the first one, and the first one from all
            seen, todo = {0}, [0]
            while todo:
                more = ways[todo.pop()] - seen
                seen |= more
                todo += more
            if len(seen) < len(boxes):
                return min({*range(len(boxes))} - seen)
    return None


def problem(d, icon=(0.0, 0.0)):
    """What is wrong with the places of a free stage, in words, or None. icon: how far the footer's console picture is moved."""
    from .footer import HINTS, ICON
    parts = [b for b in touch(d) if not (b[0].startswith('profile') and int(b[0][8:]) >= d['people'])]
    x, y = d['hud']
    still = [('the clock', x - HUD_W / 2, y, HUD_W, 30.0)]
    if d['footer']:
        for name, (left, low, w, h), (dx, dy) in (('the controller icon', ICON, icon), ('the button hints', HINTS, (0.0, 0.0))):
            still.append((name, left + w / 2 - 640 + dx, low + h / 2 - 360 + dy, w, h))
    if d['scroll']:                                         # the row goes over the whole screen
        parts = [b for b in parts if not b[0].startswith('game')] + [('the games', 0.0, d['games'][0][1], 1280.0, d['size'] * 33 / 32)]
    every = parts + still
    for i, (n, x, y, w, h) in enumerate(every):
        if abs(x) + w / 2 > 640.01 or abs(y) + h / 2 > 360.01:
            return '%s is not on the screen' % n
        for m, u, v, a, b in every[:i]:
            if abs(x - u) < (w + a) / 2 - .01 and abs(y - v) < (h + b) / 2 - .01:
                return '%s covers %s' % (n, m)
        if d['scroll'] and n in NAME_W and not FREE_WINDOW[0] <= x - w / 2 <= x + w / 2 <= FREE_WINDOW[1]:
            return 'the games would scroll when %s is selected: it has to be %g px from the side' % (n, 640 - FREE_WINDOW[1])
    boxes = [b for b in touch(d) if not (b[0].startswith('profile') and int(b[0][8:]) >= d['people'])]
    i = lost([(x, y, w / 2, h / 2) for _, x, y, w, h in boxes])
    return None if i is None else 'the D-pad cannot get to %s and back' % boxes[i][0]


def touch(d):
    """[(name, x, y, w, h)] of the touch areas on the screen; games that scroll as they are at first."""
    r = resolve(d)
    out = [('game %d' % i, x, y, *(r['touch'] or (d['size'] * 33 / 32,) * 2)) for i, (x, y) in enumerate(r['games'])]
    if r['scroll']:
        step = d['size'] + (FREE_GAP if d['style'] == FREE else STAGES[d['style']]['gap'])
        out += [('game %d' % i, out[0][1] + i * step, *out[0][2:]) for i in range(1, 12) if out[0][1] + i * step < 640]
    else:
        x, y, w = r['launcher']
        out.append((LAUNCHER, x, y, w, w))
    out += [(n, x + dx, y + dy, w, h) for n, (x, y, _, dx, dy, _, _, w, h, *_) in r['buttons'].items()]
    return out + [('profile %d' % i, *p, *r['faces']['touch']) for i, p in enumerate(r['faces']['at'] if r['faces'] else ())]


# ---- into the layouts ------------------------------------------------------------------------------


def _scale(p, x, y=None):
    pack_into('<2f', p, flyt.SCALE, x, x if y is None else y)


def base(lyt, r):
    """RdtBase, arranged by home_layout.base with the values of `layout`."""
    from .custom_icon import BUTTONS
    ps = flyt.parts(lyt)
    panes = {flyt.pane_name(p): p for t, p in ps if t in flyt.PANE_TAGS}
    x0, y0 = r['games'][0]
    if r['scroll']:
        left, right = r['window']
        shift = left - H.WINDOW_LEFT
        for name, x, w in (('N_ScrollWindow', (left + right) / 2, right - left), ('N_ScrollArea', (left + 640) / 2, 640 - left)):
            flyt.set_translate(panes[name], x, y0)
            flyt.set_size(panes[name], w, flyt.size(panes[name])[1])
        flyt.set_translate(panes['N_GameRoot'], flyt.translate(panes['N_GameRoot'])[0] + shift, y0)
        H._move(panes['T_Blank'], shift, y0 - ROW_Y)
        if r['title'] == 'below':
            panes['L_BtnChangeUser'][0] &= ~1               # it is where the title goes
    else:                                                   # as in home_columns.base
        all_ = [(x, y, r['touch'][0], r['touch'][1]) for x, y in r['games']] + [(*r['launcher'], r['launcher'][2])]
        left, right = min(x - w / 2 for x, _, w, _ in all_), max(x + w / 2 for x, _, w, _ in all_)
        low, high = min(y - h / 2 for _, y, _, h in all_), max(y + h / 2 for _, y, _, h in all_)
        flyt.set_translate(panes['N_ScrollWindow'], 0.0, 0.0)
        flyt.set_size(panes['N_ScrollWindow'], WIDE, 720.0)
        flyt.set_translate(panes['N_ScrollArea'], (left + right) / 2, (low + high) / 2)
        flyt.set_size(panes['N_ScrollArea'], right - left, high - low)
        flyt.set_translate(panes['N_GameRoot'], x0, y0)
        _scale(panes['N_GameRoot'], SQUEEZE, 1.0)
        _scale(panes['N_Game'], 1 / SQUEEZE, 1.0)
        for i in range(H.SLOTS):
            p = panes['N_Icon_%02d' % i]
            if i < len(r['games']):
                flyt.set_translate(p, r['games'][i][0] - x0, r['games'][i][1] - y0)
            else:
                H.off(p)
        flyt.set_translate(panes['N_Icon_%02d' % H.SLOTS], r['launcher'][0] - x0, r['launcher'][1] - y0)
        flyt.set_translate(panes['L_BtnFlc'], 0.0, 0.0)
        panes['L_BtnChangeUser'][0] &= ~1

    flyt.set_translate(panes['N_System'], 0.0, 0.0)
    for name, (_, part, _) in BUTTONS.items():
        if name in r['buttons']:
            x, y, k = r['buttons'][name][:3]
            flyt.set_translate(panes[part], x, y)
            _scale(panes[part], k)
        else:
            H.off(panes[part])
    flyt.set_translate(panes['N_MyPage'], 0.0, 0.0)
    for i in range(8):
        p = panes['L_BtnAccount_%02d' % i]
        if r['faces']:
            flyt.set_translate(p, *r['faces']['at'][i])
            _scale(p, r['faces']['k'])
        else:
            H.off(p)
    flyt.set_translate(panes['L_ChildLock'], *r['lock'])
    flyt.set_translate(panes['L_Hud'], *r['hud'])

    # the bar's own background is not shown; every button's and the clock's is a copy of it
    pill = panes['P_NavPill']
    i = flyt.find(ps, 'pic1', 'P_NavPill')
    data = ps[i + 1][1] if ps[i + 1][0] == 'usd1' else None
    new = []
    for n, (x, y, w, h) in enumerate(r['plates']):
        p = bytearray(pill)
        flyt.set_name(p, 'P_ThemePlate_%02d' % n)
        flyt.set_translate(p, x, y)
        flyt.set_size(p, w, h)
        new += [('pic1', p), ('usd1', bytearray(usd.build(usd.round_radius(h / 2)(usd.parse(bytes(data)) if data else []))))]
    above = []
    for n, back in enumerate(over(r)):
        above += _back(pill, OVER % n, back, unpack_from('<H', pill, flyt.MATERIAL)[0])
    pill[0] &= ~1
    j = i + 1 + (data is not None)
    ps[j:j] = new
    if above:
        j = flyt.find(ps, 'pan1', 'N_System')
        ps[j:j] = above
        flyt.group_add(ps, 'G_Root', [*FADES, *(OVER % n for n in range(len(above) // 2))])
    return flyt.rebuild(lyt, ps)


def button(lyt, b, held):
    """A button's layout: its touch area, its cursor around its background, its name."""
    _, _, k, dx, dy, w, h, touch_w, touch_h, name_x, name_y = b
    ps = flyt.parts(lyt)
    area = flyt.pane(ps, 'B_Hit', ('bnd1',))
    hit(area, touch_w, touch_h, k)
    flyt.set_translate(area, dx / k, dy / k)
    flyt.pane(ps, 'P_NavMask', ('pic1',))[0] &= ~1          # this ring suits the standard bar only
    tip = flyt.pane(ps, 'N_Tip', ('pan1',))
    if name_x is None:
        tip[0] &= ~1
    else:
        flyt.set_translate(tip, name_x / k, name_y / k)
        _scale(tip, TIP / k)
    if not w:
        return flyt.rebuild(lyt, ps)
    flyt.pane(ps, 'P_NavRing', ('pic1',))[0] &= ~1          # and this one a round cursor of the standard size
    focus = flyt.pane(ps, 'N_BtnFocusKey', ('pan1',))
    flyt.set_translate(focus, dx / k, dy / k)
    flyt.set_size(focus, (w + FOCUS) / k, (h + FOCUS) / k)
    return usd.edit_layout(flyt.rebuild(lyt, ps), {'N_BtnFocusKey': usd.round_radius((h + FOCUS) / 2 / k)})


def _hold(anim, pane):
    """An animation that keeps `pane` visible: every key of its transparency 255."""
    d = bytearray(anim)
    pai, table, ents = flan.entries(anim)
    for at, e in zip(unpack_from('<%dI' % len(ents), anim, pai + table), ents):
        if flan.entry_name(e) != pane:
            continue
        for o in unpack_from('<%dI' % e[28], e, 32):
            if e[o:o + 4] != b'FLVC':
                continue
            for c in unpack_from('<%dI' % e[o + 4], e, o + 8):
                _, target, kind, n = unpack_from('<BBHH', e, o + c)
                if target == flan.ALPHA and kind == 2:
                    for i in range(n):
                        pack_into('<2f', d, pai + at + o + c + 16 + 12 * i, 255.0, 0.0)
    return bytes(d)


def steady(anim, panels):
    """An animation of everything on HOME in which N_Root neither fades nor zooms: its parts fade instead, and the panels over
    the games do what the background does."""
    d = bytearray(anim)
    pai, table, ents = flan.entries(anim)
    fades = {}
    for at, e in zip(unpack_from('<%dI' % len(ents), anim, pai + table), ents):
        name = flan.entry_name(e)
        for o in unpack_from('<%dI' % e[28], e, 32):
            for c in unpack_from('<%dI' % e[o + 4], e, o + 8):
                _, target, kind, n = unpack_from('<BBHH', e, o + c)
                if kind != 2:
                    continue
                fade = e[o:o + 4] == b'FLVC' and target == flan.ALPHA
                if fade:
                    fades[name] = [unpack_from('<3f', e, o + c + 12 + 12 * i) for i in range(n)]
                if name == 'N_Root' and (fade or e[o:o + 4] == b'FLPA' and target in (flan.SX, flan.SY)):
                    for i in range(n):
                        pack_into('<2f', d, pai + at + o + c + 16 + 12 * i, 255.0 if fade else 1.0, 0.0)
    ents = flan.entries(bytes(d))[2]
    for name, like in [(n, 'N_Root') for n in FADES] + [(OVER % n, 'L_BgNml') for n in range(panels)]:
        ents.append(flan.entry(name, [flan.tag(b'FLVC', [flan.hermite_curve(flan.ALPHA, fades[like])])]))
    return flan.with_entries(bytes(d), pai, table, ents)


def _back(like, name, back, material):
    """A band or a panel: a pane with a material like the bar's, and what gives it its colour."""
    x, y, w, h, colour = back
    p = bytearray(like)
    flyt.set_name(p, name)
    p[2] = 255
    flyt.set_translate(p, x, y)
    flyt.set_size(p, w, h)
    pack_into('<HH', p, flyt.MATERIAL, material, 1)
    flyt.set_uvs(p, 0, 0, 1, 0, 0, 1, 1, 1)
    p[flyt.VERTEX_COLORS:flyt.VERTEX_COLORS + 16] = b'\xff' * 16
    return [('pic1', p), ('usd1', bytearray(usd.build(usd.bind([colour])([]))))]


def _behind(files, backs):
    """The band and the panel, in BgNml."""
    from_ps = flyt.parts(files['blyt/RdtBase.bflyt'])
    pill = flyt.pane(from_ps, 'P_NavPill', ('pic1',))
    e = flyt.material_entry(from_ps, unpack_from('<H', pill, flyt.MATERIAL)[0])
    texture = flyt.texture_names(from_ps)[unpack_from('<H', e, 44)[0]]
    e[:28] = b'P_ThemeBack'.ljust(28, b'\0')
    k = 'blyt/BgNml.bflyt'
    ps = flyt.parts(files[k])
    pack_into('<H', e, 44, flyt.add_texture(ps, texture))
    mi = flyt.add_material(ps, e)
    i = flyt.find(ps, 'pic1', 'P_Bg_00')
    like = ps[i][1]
    names = [flyt.pane_name(p) if t == 'pic1' else None for t, p in ps]
    if 'P_ThemePicture' in names:
        i = names.index('P_ThemePicture')
    j = i + 2 if ps[i + 1][0] == 'usd1' else i + 1
    new = []
    for n, back in enumerate(backs):
        new += _back(like, 'P_ThemeBack_%02d' % n, back, mi)
    ps[j:j] = new
    files[k] = flyt.rebuild(files[k], ps)


def arrange(files, r):
    """The HOME archive (edited in place) after home_layout.arrange with the values of `layout`; r is from `resolve`."""
    from .custom_icon import BUTTONS

    def edit(name, fn):
        k = 'blyt/%s.bflyt' % name
        files[k] = fn(files[k])
    edit('RdtBase', lambda lyt: base(lyt, r))
    if r['backs']:
        _behind(files, r['backs'])
    if over(r):
        for n in ROOT_ANIMS:
            k = 'anim/RdtBase_%s.bflan' % n
            files[k] = steady(files[k], len(over(r)))
    for name, b in r['buttons'].items():
        edit(BUTTONS[name][0], lambda lyt, b=b: button(lyt, b, r['held']))

    def game(lyt):
        ps = flyt.parts(lyt)
        if r['touch']:
            flyt.set_size(flyt.pane(ps, 'B_Hit', ('bnd1',)), *r['touch'])
        if r['turn']:
            pack_into('<f', flyt.pane(ps, 'N_Root', ('pan1',)), flyt.ROTATE + 8, r['turn'])
        tip = flyt.pane(ps, 'N_Tip', ('pan1',))
        if r['title'] is None:
            tip[0] &= ~1
        elif r['title'] == 'below':
            H._move(tip, dy=-(r['size'] + TITLE_ROOM))
        return flyt.rebuild(lyt, ps)
    edit('RdtBtnIconGame', game)

    def all_software(lyt):
        lyt = launcher(lyt, r['launcher'][2])
        if not r['turn']:
            return lyt
        ps = flyt.parts(lyt)                                # its four squares on their corners, without the circle
        pack_into('<f', flyt.pane(ps, 'N_Root', ('pan1',)), flyt.ROTATE + 8, r['turn'])
        flyt.pane(ps, 'P_PictBase', ('pic1',))[0] &= ~1
        return flyt.rebuild(lyt, ps)
    if not r['scroll']:
        edit('RdtBtnFullLauncher', all_software)

    def face(lyt):
        ps, f = flyt.parts(lyt), r['faces']
        hit(flyt.pane(ps, 'B_Hit', ('bnd1',)), *f['touch'], f['k'])
        tip = flyt.pane(ps, 'N_Tip', ('pan1',))
        if f['name']:
            flyt.set_translate(tip, *(v / f['k'] for v in f['name']))
        else:
            tip[0] &= ~1
        return flyt.rebuild(lyt, ps)
    if r['faces']:
        edit('RdtBtnMyPage', face)
    if r['held']:                                           # the names in the pills stay
        def shown(lyt):
            ps = flyt.parts(lyt)
            flyt.pane(ps, 'N_Root', ('pan1',))[2] = 255
            return flyt.rebuild(lyt, ps)
        edit('RdtBalloonSystemApplet', shown)
        for way in ('In', 'Out'):
            k = 'anim/RdtBalloonSystemApplet_%s.bflan' % way
            files[k] = _hold(files[k], 'N_Root')
