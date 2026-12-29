"""Gen2 UI command line.

    python -m gen2ui send my-theme.json [more.json ...] [--device <name> | --address <ip> | --to <SD card>]
    python -m gen2ui build --ns1 <stock dir> [--ns2 <Switch 2 dump>] --out <folder> [--theme my-theme.json]
    python -m gen2ui inputs --ns2 <Switch 2 dump> --out <inputs folder>
    python -m gen2ui check --ns1 <stock dir>
    python -m gen2ui editor
    python -m gen2ui install --from <folder> [--device <name>]

send    needs no dump: Gen2 Installer (installer/) on the console builds the themes from its own system files
--address send: the network address the console's "Receive themes" screen shows (else it is searched for)
--to    send: write the theme files to an SD card (or a folder to copy to one) instead of sending them over USB
--ns1   the user's own first-gen system files, laid out as <title id>/romfs/<path on the console>
        (see targets.json for the list)
--ns2   optional, advanced: the user's own dump of the Switch 2's system applets (extracted RomFS
        folders; searched recursively for the files gen2ui.ns2inputs needs). It adds the
        successor's nav / header icons and their press animations, HUD digits and sounds; without
        it those stay the console's own.
--theme a theme file made with the editor (gen2ui.theme)
--out   build: the folder to write atmosphere/contents/... into (copy it to the SD card root)
--from  install: a build's output folder; it is copied to the Switch connected over MTP (gen2ui.mtp)
"""
import argparse
import os
import sys
import tempfile

from . import build, device, editor, lan, mtp, ns2inputs, theme


def console(name, can, need):
    """The console to use: the only one that `can` ('ready' or 'themes'), or the one named."""
    found, why = editor.devices() if can == 'themes' else (mtp.devices(), None)
    if why:
        print(why, file=sys.stderr)
    fit = [d for d in found if d[can] and name in (None, d['name'])]
    if len(fit) != 1:
        for d in found:
            print('%s: %s' % (d['name'], 'ready' if d[can] else 'its SD card is not shared'), file=sys.stderr)
        raise mtp.MtpError('Several consoles are connected: choose one with --device.' if fit else
                           'No console found: ' + need)
    return fit[0]


def install(folder, name):
    d = console(name, 'ready', 'connect it by USB and start an MTP server that shares the SD card.')
    print('installing on ' + d['name'], flush=True)
    return 0 if mtp.install(mtp.local_path(folder), d['id'], log=lambda line: print(line, flush=True)) else 1


def send(files, name, address, to):
    themes = []
    for f in files:
        themes.append(theme.read(f))
        if not theme.Theme(themes[-1]).name.strip():        # the console's list needs one
            themes[-1]['name'] = os.path.splitext(os.path.basename(f))[0][:60]
    d = None if to else lan.ask(address) if address else console(
        name, 'themes', 'open "Receive themes" in Gen2 Installer, on the same network or with a USB cable.')
    packed = device.compile_all(themes, lambda n: print('preparing ' + n, flush=True))
    if to:
        print('wrote %d theme(s) to %s' % (len(packed), mtp.write_themes(packed, mtp.local_path(to))))
        return 0
    print('sending to ' + d['name'], flush=True)
    return 0 if editor.transfer(packed, d['id'], log=lambda line: print(line, flush=True)) else 1


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m gen2ui', description='Gen2 UI')
    sub = ap.add_subparsers(dest='cmd', required=True)
    b = sub.add_parser('build', help='build the atmosphere folder')
    b.add_argument('--ns1', required=True)
    b.add_argument('--ns2', help='optional, advanced: your own Switch 2 dump')
    b.add_argument('--out', required=True)
    b.add_argument('--theme', help='a theme file (JSON), e.g. made with the editor')
    i = sub.add_parser('inputs', help='only extract the Switch 2 inputs')
    i.add_argument('--ns2', required=True)
    i.add_argument('--out', required=True)
    c = sub.add_parser('check', help='compare the stock files with the tested firmware (%s)' % build.TESTED_FIRMWARE)
    c.add_argument('--ns1', required=True)
    e = sub.add_parser('editor', help='make a theme in the browser')
    e.add_argument('--port', type=int, default=8421)
    e.add_argument('--ns1', help='your dump folder: the preview shows its icons, and it is filled in for builds')
    e.add_argument('--no-browser', action='store_true', help='only print the address')
    e.add_argument('--out', help='the output folder to fill in for builds (default: build)')
    e.add_argument('--presets', help='the folder of your presets (default: in your settings folder)')
    e.add_argument('--allow-host', action='append', default=[], metavar='NAME',
                   help='also answer when opened by this name, for your own forwarding or tunnel; everyone who can open it there can use the editor')
    e.add_argument('--app', action='store_true', help='run as the helper of a desktop app (docs/DESKTOP.md)')
    m = sub.add_parser('install', help='copy a build to a Switch connected over MTP (Windows or WSL)')
    m.add_argument('--from', dest='folder', required=True, help='the output folder of a build, or a backup')
    m.add_argument('--device', help='the name of the console, when several are connected')
    s = sub.add_parser('send', help='send themes to Gen2 Installer on a Switch (network; USB on Windows or WSL), or put them on an SD card')
    s.add_argument('themes', nargs='+', help='theme files (JSON), e.g. made with the editor')
    where = s.add_mutually_exclusive_group()
    where.add_argument('--device', help='the name of the console, when several are connected')
    where.add_argument('--address', help='the address its "Receive themes" screen shows, when it is not found')
    where.add_argument('--to', help='write the files to this SD card or folder instead')
    a = ap.parse_args(argv)

    if a.cmd == 'editor':
        if a.app:
            return editor.serve_app(a.port, a.ns1, a.out, a.presets)
        return editor.serve(a.port, not a.no_browser, a.ns1, a.out, a.presets, a.allow_host)
    if a.cmd in ('install', 'send'):
        try:
            return install(a.folder, a.device) if a.cmd == 'install' else send(a.themes, a.device, a.address, a.to)
        except (mtp.MtpError, lan.LanError, theme.ThemeError, OSError) as err:
            print(err, file=sys.stderr)
            return 1
    if a.cmd == 'inputs':
        for p in ns2inputs.extract(a.ns2, a.out):
            print(p)
        return 0
    if a.cmd == 'check':
        odd = build.check_stock(a.ns1)
        print('all stock files match firmware %s' % build.TESTED_FIRMWARE if not odd else
              '%d file(s) differ from firmware %s or are missing: untested, build at your own risk' % (len(odd), build.TESTED_FIRMWARE))
        return 1 if odd else 0
    try:
        look = theme.load(a.theme) if a.theme else None
    except theme.ThemeError as err:
        print(err, file=sys.stderr)
        return 1
    missing = [p for p in build.check_stock(a.ns1, warn=lambda m: print(m, file=sys.stderr))
               if not os.path.exists(os.path.join(a.ns1, p)) and p not in build.OPTIONAL_STOCK]
    if missing:
        print('stock files missing, nothing built', file=sys.stderr)
        return 1
    if a.ns2:
        with tempfile.TemporaryDirectory(prefix='gen2ui-inputs-') as inputs:
            ns2inputs.extract(a.ns2, inputs)
            written = build.build(a.ns1, inputs + os.sep, a.out, theme=look)
    else:
        print('building Gen2 UI (nav icons, HUD digits and sounds stay the console\'s own; --ns2 adds them)')
        written = build.build(a.ns1, None, a.out, theme=look)
    print('wrote %d files under %s' % (len(written), os.path.join(a.out, 'atmosphere')))
    return 0


if __name__ == '__main__':
    sys.exit(main())
