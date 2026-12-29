"""The console's theme engine against a build on this computer: same bytes, for themes that together use
everything a theme can change. Needs a console dump, the pack and host_pack (see Makefile).

usage (in the repository's folder):
    python installer/tests/theme_check.py <stock dir> <host_pack> <work dir> [names ...]
"""
import base64
import io
import json
import os
import random
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from gen2ui import build, device, gradient, icon_sets, ready, theme  # noqa: E402
from gen2ui.patches import custom_icon, home_columns  # noqa: E402

PACK = os.path.join(HERE, '..', 'packs', 'basic.pack')


def data_url(im, fmt):
    b = io.BytesIO()
    im.save(b, fmt)
    return 'data:image/%s;base64,%s' % (fmt.lower(), base64.b64encode(b.getvalue()).decode())


def photo(rnd, size=(1280, 720)):
    from PIL import Image
    small = Image.frombytes('RGB', (16, 9), rnd.randbytes(16 * 9 * 3))
    return data_url(small.resize(size, Image.Resampling.BICUBIC), 'JPEG')


def drawing(rnd):
    from PIL import Image, ImageDraw
    im = Image.new('RGBA', (96, 96))
    d = ImageDraw.Draw(im)
    for i in range(4):
        x, y, r = (rnd.randrange(12, 84), rnd.randrange(12, 84), rnd.randrange(6, 30))
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, rnd.randrange(60, 256) if i else 255))     # one opaque: a faint icon is refused
    return data_url(im, 'PNG')


def colour(rnd):
    return '#%06x' % rnd.randrange(1 << 24)


def both(rnd):
    return {'light': colour(rnd), 'dark': colour(rnd)}


def options(rnd):
    return {'set': rnd.choice(theme.ICON_SETS), 'press': rnd.choice([*custom_icon.MOVES, custom_icon.STILL]), 'size': round(rnd.uniform(24, 60), 1)}


def anything(seed):
    """A theme with about half of all settings at random values."""
    rnd = random.Random(seed)
    t = {'format': 1, 'name': 'Random %d' % seed}
    for mode in theme.MODES:
        t[mode] = {k: colour(rnd) for k in theme.COLOURS if rnd.random() < .5}
    for (section, key), (_, lo, hi) in theme.NUMBERS.items():
        if section not in ('picture', 'gradient') and rnd.random() < .6:
            v = rnd.uniform(lo, hi)
            t.setdefault(section, {})[key] = round(v) if key == 'turn_frames' else round(v, 2)
    if rnd.random() < .5:
        t.setdefault('cursor', {})['colors'] = [colour(rnd) for _ in range(4)]
    if rnd.random() < .6:
        t['picture'] = {'image': photo(rnd), 'blur': rnd.choice([0, 12, 45.5]), 'strength': rnd.randrange(10, 101)}
    elif rnd.random() < .6:
        t['gradient'] = {'type': rnd.choice(gradient.TYPES), 'angle': rnd.randrange(361), **both(rnd), 'from': both(rnd)}
    if rnd.random() < .5:
        t['icon_set'] = rnd.choice(icon_sets.NAMES)
    if rnd.random() < .7:
        t['title'] = {'style': rnd.choice(theme.TITLE_STYLES), **({'color': both(rnd)} if rnd.random() < .5 else {})}
    if rnd.random() < .5:
        t.setdefault('games', {}).update(move=rnd.choice(theme.GAME_MOVES))
    if rnd.random() < .5:
        t.setdefault('bar', {}).update(names=rnd.random() < .5, back=rnd.choice(theme.BAR_BACKS), border_color=both(rnd))
    for k in theme.ICONS:
        if rnd.random() < .5:
            i = t.setdefault('icons', {}).setdefault(k, {})
            if rnd.random() < .6:
                i['image'] = drawing(rnd)
            i.update({k: v for k, v in options(rnd).items() if rnd.random() < .5})
            if not i or rnd.random() < .5:
                i['color'] = both(rnd)
    return t


def cases():
    rnd = random.Random(1)
    lay = [k for s, k in theme.NUMBERS if s == 'layout']
    n = {k: theme.NUMBERS['layout', k] for k in lay}
    yield 'empty', {}
    yield 'turn', {'cursor': {'turn_frames': 123}}
    yield 'colours', {'cursor': {'colors': [colour(rnd) for _ in range(4)]}, 'corners': {'tiles': 0, 'dialog': 28}}
    yield 'low', {'layout': {k: n[k][1] for k in lay}}
    yield 'high', {'layout': {k: n[k][2] for k in lay}, 'corners': {'tiles': 40, 'dialog': 0}}
    yield 'blurred', {'picture': {'image': photo(rnd)}, 'icon_set': 'rounded'}
    yield 'sharp', {'picture': {'image': photo(rnd), 'blur': 0, 'strength': 100}}
    yield 'gradient', {'gradient': {}}
    yield 'gradient-colours', {'gradient': {'type': 'mist', 'angle': 33, **both(rnd)}, 'dark': {'background': colour(rnd)}}
    yield 'gradient-from', {'gradient': {'type': 'glow', **both(rnd), 'from': both(rnd)}}
    yield 'icons', {'icons': {k: {'image': drawing(rnd), 'color': both(rnd)} for k in theme.ICONS}}
    yield 'icon-colours', {'icons': {k: {'color': both(rnd)} for k in theme.ICONS}}
    for style in theme.TITLE_STYLES[1:]:
        yield 'title-' + style, {'title': {'style': style, **({'color': both(rnd)} if style != 'hidden' else {})}, 'layout': {'title_size': 31}}
    for i, move in enumerate(theme.GAME_MOVES):
        yield 'games-' + move, {'games': {'size': 100 - 8 * i, 'opacity': 14 * i,
                                          'tilt': 9 * i - 20, 'move': move}, 'layout': {'tile_size': 220, 'tile_gap': 40, 'row_y': 7}}
    yield 'games-slim', {'games': {'size': 83, 'tilt': 13, 'width': 61.5, 'drop': 11.3, 'move': 'hop'}}
    yield 'games-raised', {'games': {'tilt': -9, 'drop': -40}}
    yield 'games-width', {'games': {'width': 77}}
    yield 'bar-border', {'bar': {'border': 3.5, 'border_color': both(rnd)}}
    yield 'bar-border-thin', {'bar': {'border': 1, 'thickness': 90, 'back': 'screen'}, 'dark': {'line': colour(rnd)}}
    for t in ready.themes():
        if t['label'] != 'Standard':
            yield 'ready-' + re.sub('[^a-z0-9]+', '-', t['label'].lower()), t['theme']
    for back in theme.BAR_BACKS:
        yield 'bar-' + back, {'bar': {'back': back, 'names': back == 'screen', 'thickness': 84 if back == 'screen' else 131},
                              'layout': {'bar_x': 23, 'bar_y': 9, 'bar_spacing': 101, 'bar_opacity': 70}}
    for i, style in enumerate(home_columns.STYLES):
        side, back = ('left', 'right')[i % 2], theme.BAR_BACKS[i % 2]
        yield 'columns-' + style, {'columns': {'style': style, 'side': side}, 'bar': {'back': back, 'thickness': 90 + 8 * i, 'names': i != 3, 'border': i % 3},
                                   'corners': {'tiles': min(4 * i, 40)}, 'title': {'style': theme.TITLE_STYLES[i % 6]},
                                   **({'games': {'size': 80, 'opacity': 60, 'tilt': 4, 'move': 'hop'}} if i % 2 else {})}
    for n in (1, 4, 9):                                    # chosen buttons, in another order; more than fit beside the games
        some = [*theme.ICONS][::-1][:n]
        yield 'buttons-row-%d' % n, {'buttons': some, 'bar': {'back': 'screen', 'names': n != 4}}
        yield 'buttons-side-%d' % n, {'buttons': some, 'columns': {'style': 'hero', 'side': 'right'}}
        yield 'buttons-top-%d' % n, {'buttons': some, 'columns': {'style': 'library', 'bar': 'top'}}
    yield 'columns-size', {'columns': {'style': 'shelf', 'bar': 'top', 'size': 217.5}, 'icon_set': 'modern', 'icons': {k: {'size': 55} for k in theme.ICONS}}
    yield 'columns-12', {'columns': {'count': 4, 'rows': 3}, 'layout': {'bar_opacity': 40, 'top_y': 5}, 'icon_set': 'rounded'}
    # every part at a place the theme chose, with games that stay and with games that scroll
    yield 'free-grid', {'stage': {'style': 'free', 'size': 150, 'games': [[-430, 90], [-250, 90], [-430, -90], [-250, -90]], 'launcher': [-70, -90], 'button': 60, 'title': 'below',
                                  'places': {k: [560, 130 - 80 * i] for i, k in enumerate(('news', 'shop', 'album', 'settings', 'power'))},
                                  'blocks': {'panel': [600, 0, 180, 760]}, 'panel': both(rnd)}, 'buttons': ['news', 'shop', 'album', 'settings', 'power']}
    yield 'free-row', {'stage': {'style': 'free', 'scroll': True, 'size': 210, 'games': [[0, 60]], 'plates': False, 'way': 'left', 'faces_at': [90, 300], 'people': 3,
                                 'blocks': {'band': [0, -280, 1320, 200]}}, 'bar': {'names': False}}
    yield 'icon-options', {'icon_set': 'cute', 'icons': {k: options(rnd) for k in theme.ICONS}}
    yield 'moves', {'icon_set': 'solid', 'icons': {k: {'press': m, 'size': 53.7} for k, m in zip(theme.ICONS, [*custom_icon.MOVES][::-1])}}
    for seed in range(1, 7):
        yield 'random-%d' % seed, anything(seed)


def python_build(job):
    stock, out, data = job
    if not os.path.isdir(out):
        os.environ['OMP_NUM_THREADS'] = '1'
        build.build(stock, None, out + '.part', theme=theme.Theme(data))
        os.rename(out + '.part', out)
    return out


def main():
    stock, tool, work, *names = sys.argv[1:]
    todo = [(n, {'format': 1, 'name': n, **d}) for n, d in cases() if not names or n in names]
    jobs, bad = [], 0
    for n, d in todo:
        with open(os.path.join(work, n + '.json'), 'w') as f:
            json.dump(d, f)
        with open(os.path.join(work, n + device.SUFFIX), 'wb') as f:
            f.write(device.compile_theme(d))
        jobs.append((stock, os.path.join(work, n), d))
    with ProcessPoolExecutor(3) as pool:
        for (n, _), out in zip(todo, pool.map(python_build, jobs)):
            r = subprocess.run([*tool.split(), PACK, stock, os.path.join(out, 'atmosphere', 'contents'),
                                os.path.join(work, n + device.SUFFIX)], capture_output=True, text=True)
            print('%-14s %s' % (n, (r.stdout + r.stderr).strip()), flush=True)
            bad += r.returncode != 0
    return bad != 0


if __name__ == '__main__':
    sys.exit(main())
