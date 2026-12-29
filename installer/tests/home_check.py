"""The console's HOME arrangements against those of a build on this computer: same bytes, on parts made up here, so
without a console dump (theme_check.py does the same with everything, on the console's own files).

usage (in the repository's folder):
    make -C installer/tests ../build-host/host_home
    python installer/tests/home_check.py [host_home] [how many themes]
"""
import os
import random
import subprocess
import sys
import tempfile
from struct import pack

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from gen2ui import device, theme  # noqa: E402
from gen2ui.formats import flan, sarc, usd  # noqa: E402
from gen2ui.patches import custom_icon, footer, home_columns, home_dock, home_layout, home_stage  # noqa: E402


def pane(rnd, tag, name, h=None):
    """A part at a random place; the text parts are as long as the console's."""
    p = bytearray(pack('<4B24s8x', 3, 0, 255, 0, name.encode()))
    p += pack('<10f', *(round(rnd.uniform(-300, 300), 1) for _ in range(6)), 0, 1, 1, 1)[:32]
    p += pack('<2f', round(rnd.uniform(40, 300), 1), h or round(rnd.uniform(40, 300), 1))
    return tag, bytes(p) + (bytes(16) + pack('<HH', 1, 1) + bytes(32) if tag == 'pic1' else bytes(80 if tag == 'txt1' else 0))


NAMES, TEXTURES = ('P_Other', 'P_NavPill'), ('Other^s', 'White^s')


def looks():
    """Two textures and two materials; the parts made by `pane` have the second, which shows the second texture."""
    names, table = b'', b''
    for t in TEXTURES:
        table += pack('<I', 4 * len(TEXTURES) + len(names))
        names += t.encode() + b'\0'
    names += bytes(-len(names) % 4)
    entries = b''.join(n.encode().ljust(28, b'\0') + pack('<I8xI2H', 0x15, 0, i, 0) + bytes(16) for i, n in enumerate(NAMES))
    size = len(entries) // len(NAMES)
    return [('txl1', pack('<HH', len(TEXTURES), 0) + table + names),
            ('mat1', pack('<HH', len(NAMES), 0) + b''.join(pack('<I', 8 + 4 + 4 * len(NAMES) + i * size) for i in range(len(NAMES))) + entries)]


def layout(parts):
    body = b''.join(t.encode() + pack('<I', len(p) + 8) + p for t, p in parts)
    return b'FLYT' + pack('<HHIIHH', 0xfeff, 20, 0, 20 + len(body), len(parts), 0) + body


def animation(*entries):
    pat = b'pat1' + pack('<I', 0x20) + bytes(0x18)
    head = b'FLAN' + pack('<HHIIHH', 0xfeff, 20, 0, 0, 2, 0) + pat
    d = head + b'pai1' + pack('<IHBBHHI', 0, 8, 0, 0, 0, 0, 24) + bytes(4)
    return flan.with_entries(d, len(head), 24, list(entries))


def archive(files):
    names, at, table, body = b'', [], b'', b''
    for n in files:
        at.append(len(names) // 4)
        names += n.encode() + bytes(4 - len(n) % 4)
    for i, (n, d) in enumerate(files.items()):
        body += bytes(-len(body) % 256)
        table += pack('<4I', i, 0x1000000 | at[i], len(body), len(body) + len(d))
        body += d
    head = b'SFAT' + pack('<HHI', 12, len(files), 0x65) + table + b'SFNT' + pack('<HH', 8, 0) + names
    start = (20 + len(head) + 255) // 256 * 256
    return (b'SARC' + pack('<HHIII', 20, 0xfeff, start + len(body), start, 0x100) + head).ljust(start, b'\0') + body


def files():
    """Every part of HOME the arrangements change, at made-up places."""
    rnd = random.Random(5)

    def p(*names, tag='pan1', h=None):
        return [pane(rnd, tag, n, h) for n in names]
    base = p(*('N_Icon_%02d' % i for i in range(13)), 'N_ScrollArea', 'N_ScrollWindow', 'T_Blank', 'N_GameRoot', 'N_Game', 'L_BtnFlc', 'L_BtnChangeUser',
             'N_System', 'N_MyPage', 'L_ChildLock', 'L_Hud', *('L_BtnAccount_%02d' % i for i in range(8)), *(b[1] for b in custom_icon.BUTTONS.values()))
    plain = ('usd1', bytes(usd.shape(31, 50.0)))
    out = {'blyt/RdtBase.bflyt': layout([*looks(), *base, *p('P_NavPill', tag='pic1'), plain, *p('P_Last', tag='pic1'),
                                         ('grp1', b'G_Root'.ljust(34, b'\0') + pack('<H', 1) + b'N_Root'.ljust(24, b'\0'))]),
           'blyt/BgNml.bflyt': layout([*looks()[:1], *looks()[1:], *p('P_Bg_00', tag='pic1'), plain, *p('N_Last')])}
    for n, _, _ in custom_icon.BUTTONS.values():
        out['blyt/%s.bflyt' % n] = layout([*p('N_Tip', 'N_BtnFocusKey'), *p('P_NavMask', 'P_NavRing', tag='pic1'), *p('B_Hit', tag='bnd1')])
    game = ('P_BtnBase', 'P_PresentBack', 'P_IconGame', 'P_Blank', 'P_BtnDecideKey', 'P_BtnTouch', 'P_InnerCursor')
    out['blyt/RdtBtnIconGame.bflyt'] = layout([*p('N_Root', 'N_Tip', 'N_Delete', 'N_BtnFocusKey'), *p(*game, tag='pic1'), *p('B_Hit', tag='bnd1'),
                                              ('grp1', b'G_BtnKey'.ljust(36, b'\0'))])
    out['blyt/RdtBtnFullLauncher.bflyt'] = layout([*p('N_Root', 'N_Tip'), *p('P_PictBase', tag='pic1'), *p('B_Hit', tag='bnd1')])
    out['blyt/RdtBtnMyPage.bflyt'] = layout([*p('N_Tip'), *p('B_Hit', tag='bnd1')])
    out['blyt/RdtBalloonSystemApplet.bflyt'] = layout(p('N_Root', 'T_Main'))
    for n, ways in (('In', (0.0, 255.0)), ('Out', (255.0, 0.0))):
        fade = flan.hermite_curve(flan.ALPHA, [(0.0, ways[0], 3.0), (6.0, ways[1], 0.0)])
        out['anim/RdtBalloonSystemApplet_%s.bflan' % n] = animation(flan.entry('N_Root', [flan.tag(b'FLPA', [flan.hermite_curve(flan.TY, [(0.0, 1.0, 0.0), (6.0, 2.0, 0.0)])]),
                                                                                          flan.tag(b'FLVC', [fade])]), flan.flpa('N_Other', [(flan.TX, [(0.0, 3.0, 0.0)])]))
    out['blyt/Hud.bflyt'] = layout(p('L_Time'))
    out['blyt/RdtBalloon.bflyt'] = layout([*p('T_Main', 'T_Sub', tag='txt1', h=42.0), *p('N_Size', 'N_Scissor', 'N_Offset', 'N_Scroll', h=42.0),
                                          *p('P_Reset', 'P_Color', tag='pic1', h=42.0), *p('W_Fade', tag='wnd1')])
    out['blyt/FooterAll.bflyt'] = layout([*p('N_Root_00', 'N_Right'), *p('L_Ctrl', tag='prt1')])      # really in the common archive
    keys = [(0.0, -270.0, 0.0), (8.0, 270.0, 0.0)]
    out['anim/RdtBase_BtnChangeUserPos.bflan'] = animation(flan.flpa('N_BtnChangeUser', [(flan.TX, keys)]))
    out['anim/RdtBase_MyPage.bflan'] = animation(flan.flpa('L_ChildLock', [(flan.TX, keys)]))
    for i, n in enumerate(home_stage.ROOT_ANIMS):            # as many keys as on the console, or fewer
        fade, back = ([(4.0 * k, round(rnd.uniform(0, 255), 1), 2.0) for k in range(c)] for c in (1 + i, 1 + i % 3))
        out['anim/RdtBase_%s.bflan' % n] = animation(
            flan.entry('N_Root', [flan.tag(b'FLPA', [flan.hermite_curve(t, [(0.0, 0.97, 0.004), (9.0, 1.0, 0.0)]) for t in (flan.SX, flan.SY)]),
                                  flan.tag(b'FLVC', [flan.hermite_curve(flan.ALPHA, fade)])]),
            flan.entry('L_BgNml', [flan.tag(b'FLVC', [flan.hermite_curve(flan.ALPHA, back)])]))
    for n in ('FocusKey', 'UnfocusKey'):
        out['anim/RdtBtnIconGame_%s.bflan' % n] = animation(flan.flpa('N_Root', [(flan.SX, keys)]))
    return out


def themes(count):
    rnd = random.Random(9)
    layouts = {k: v[1:] for (s, k), v in theme.NUMBERS.items() if s == 'layout'}
    styles = [{'style': s} for s in home_columns.STYLES if s not in home_columns.GRIDS]
    styles += [{'style': g, 'count': n, 'rows': r} for g in home_columns.GRIDS for r in home_columns.MOST for n in range(1, home_columns.MOST[r] + 1)]
    for i in range(count):
        t = {'name': 'Arrangement %d' % i}
        if rnd.random() < .5:
            t['bar'] = {'thickness': rnd.uniform(100, theme.NUMBERS['bar', 'thickness'][2]), 'back': rnd.choice(theme.BAR_BACKS), 'names': rnd.random() < .5}
        if rnd.random() < .6:
            t['layout'] = {k: round(rnd.uniform(*v), 1) for k, v in layouts.items() if rnd.random() < .5}
        own = rnd.sample(list(theme.ICONS), rnd.randint(1, 9))
        kind = i % 7
        if kind > 4:
            style = rnd.choice(tuple(home_stage.STAGES))
            s = home_stage.STAGES[style]
            t['stage'] = {'style': style, 'size': rnd.uniform(*s['size'][1:]), 'names': rnd.uniform(*home_stage.NAMES[1:]), 'faces': rnd.random() < .7,
                          'move': {k: [rnd.uniform(*m[:2]), rnd.uniform(*m[2:])] for k, m in s['move'].items()}}
            if s['games']:
                t['stage']['games'] = rnd.randint(*s['games'][1:])
        if kind == 4:
            t['dock'] = {k: rnd.uniform(*v[1:]) if isinstance(v[0], float) else rnd.randint(*v[1:]) for k, v in home_dock.NUMBERS.items()}
            t['dock']['buttons'] = own
        elif rnd.random() < .8:
            t['buttons'] = own
        if kind < 3:
            t['columns'] = {**styles[(i // 7 * 3 + kind) % len(styles)], 'side': rnd.choice(('left', 'right')), 'bar': home_columns.BARS[kind if rnd.random() < .5 else 0],
                            'bar_y': round(rnd.uniform(-60, 60), 1), **({'size': round(rnd.uniform(90, 270), 1)} if rnd.random() < .6 else {})}
        if rnd.random() < .4:
            t['footer'] = {'icon': [rnd.uniform(*footer.MOVE[:2]), rnd.uniform(*footer.MOVE[2:])], 'shown': rnd.random() < .6}
        if kind == 3:
            t = free(rnd, {k: v for k, v in t.items() if k not in ('dock', 'buttons', 'footer')})
        yield t


def free(rnd, t):
    """The theme with every part at a place of its own choice that the console can use."""
    S = home_stage
    while True:
        size, games, spread = rnd.uniform(90, 170), rnd.randint(1, 12), rnd.uniform(1.05, 1.3)
        cols = max(1, min(games + 1, int(1000 / size / spread)))
        cells = [[round((c % cols - (cols - 1) / 2) * size * spread, 1), round(170 - c // cols * size * spread, 1)] for c in range(games + 1)]
        own = rnd.sample(list(theme.ICONS), rnd.randint(1, 9))
        s = {'style': S.FREE, 'size': size, 'scroll': rnd.random() < .3, 'games': cells[:-1], 'launcher': cells[-1], 'plates': rnd.random() < .6,
             'title': rnd.choice(S.FREE_TITLES), 'faces': rnd.random() < .7, 'way': rnd.choice(tuple(S.FREE_WAYS)), 'people': rnd.randint(1, 4),
             'faces_at': [rnd.uniform(-600, 600), rnd.uniform(-320, 320)], 'hud': [rnd.uniform(-350, 630), rnd.choice((300.0, -270.0))],
             'button': rnd.uniform(44, 70), 'places': {n: [-400 + 95 * i, rnd.choice((-230.0, -240.0))] for i, n in enumerate(own)},
             'blocks': {k: [rnd.uniform(-600, 600), rnd.uniform(-300, 300), rnd.uniform(20, 1300), rnd.uniform(20, 700)] for k in S.FREE_BLOCKS if rnd.random() < .5}}
        out = {**t, 'stage': s, 'buttons': own}
        try:
            theme.Theme(out)
            return out
        except theme.ThemeError:
            continue


def main():
    tool = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', 'build-host', 'host_home')
    stock, bad = files(), 0
    whole = archive(stock)
    assert sarc.read(whole) == stock
    with tempfile.TemporaryDirectory() as tmp:
        want, names = [], []
        for n, data in enumerate(themes(int(sys.argv[2]) if len(sys.argv) > 2 else 600)):
            th, f = theme.Theme(data), dict(stock)
            if th.layout:                                    # as recipe/home.py does it
                home_layout.arrange(f, th.layout, None, th.bar, None if th.columns or th.dock or th.stage else th.buttons)
            if th.columns:
                home_columns.arrange(f, th.columns, th.bar)
            if th.dock:
                home_dock.arrange(f, th.dock, None, th.bar)
            if th.stage:
                home_stage.arrange(f, home_stage.resolve(th.stage))
            if th.footer:
                footer.arrange(f, th.footer)
            want.append((data, f))
            names.append(os.path.join(tmp, '%d.g2t' % n))
            with open(names[-1], 'wb') as out:
                out.write(device.compile_theme(data))
        os.mkdir(os.path.join(tmp, 'out'))
        with open(os.path.join(tmp, 'home'), 'wb') as out:
            out.write(whole)
        subprocess.run([tool, os.path.join(tmp, 'home'), os.path.join(tmp, 'out'), *names])
        for n, (data, f) in enumerate(want):
            path = os.path.join(tmp, 'out', str(n))
            got = sarc.read(open(path, 'rb').read()) if os.path.exists(path) else {}
            wrong = [k for k in f if got.get(k) != f[k]]
            if wrong:
                bad += 1
                print('FAIL', data, wrong)
    print('%d themes, %d differ' % (len(want), bad))
    return bad > 0


if __name__ == '__main__':
    sys.exit(main())
