"""Theme editor: a page served to this computer only (`python -m gen2ui editor`).

The page (assets/editor/index.html) edits a theme (gen2ui.theme) over a drawn preview, saves and
opens theme files in the browser, keeps the person's own presets as theme files in one folder
(`presets_folder`), and can start a build. Builds run as a separate
`python -m gen2ui build` process, one at a time. A build can go straight to a connected Switch (gen2ui.mtp).
Themes can also be sent as they are (gen2ui.device): Gen2 Installer builds them on the console, without a dump.

Other web sites open in the same browser can also send requests to a local port, so every request
must name this computer as its host (at any port, for a forwarded one) or a name given with `--allow-host`, and every API
call must carry the token given to the page. Whoever can open the page through such a name can use the editor.

A desktop app can run this as its helper process (`--app`, docs/DESKTOP.md): it reads the address from
the first line of output and closes the editor by closing its standard input.
"""
import glob
import hashlib
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
import threading
import webbrowser
import zipfile
from io import BytesIO
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import device as console, icons, lan, mtp, theme

ASSETS = os.path.join(os.path.dirname(__file__), 'assets', 'editor')
FILES = {'allo.woff2': 'font/woff2', 'favicon.ico': 'image/x-icon', 'icon.svg': 'image/svg+xml'}
MAX_BODY = 6 << 20                          # a theme with its picture, three start-up pictures and nine icons stays below
MAX_THEMES = 128 << 20                      # many of them, to send


# ---- what takes long to draw is kept in a cache folder: the icon sets (seconds) and the pictures of the ready-made
# themes (half a minute). The page opens without the latter and asks for them.

def cache_folder():
    base = os.environ.get('LOCALAPPDATA') if os.name == 'nt' else os.environ.get('XDG_CACHE_HOME')
    return os.path.join(base or os.path.join(os.path.expanduser('~'), '.cache'), 'gen2ui', 'cache')


def _version(*sources):
    """Changes with the code that draws: a cache of older code is not used."""
    if getattr(sys, 'frozen', False):
        at = os.stat(sys.executable)
        return '%x-%x' % (at.st_size, at.st_mtime_ns)
    h, here = hashlib.sha1(), os.path.dirname(__file__)
    for path in sorted(p for s in sources for p in glob.glob(os.path.join(here, s))):
        with open(path, 'rb') as f:
            h.update(f.read())
    return h.hexdigest()[:16]


def _write(path, text):
    """All of the file or nothing: a crash or a full disk does not leave half of it."""
    data = text.encode()                                    # raises before a file is touched
    os.makedirs(os.path.dirname(path), exist_ok=True)
    f = tempfile.NamedTemporaryFile(dir=os.path.dirname(path), suffix='.part', delete=False)
    try:
        with f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(f.name, path)
    except BaseException:
        os.unlink(f.name)
        raise


def _cached(name):
    """(path, what it holds or None)"""
    path = os.path.join(cache_folder(), name + '.json')
    try:
        with open(path, encoding='utf-8') as f:
            return path, json.load(f)
    except (OSError, ValueError):
        return path, None


def _cache(path, data):
    try:
        for old in glob.glob(os.path.join(glob.escape(os.path.dirname(path)), os.path.basename(path).split('-')[0] + '-*.json')):
            os.remove(old)
        _write(path, json.dumps(data))
    except OSError:                                         # only slower without it
        pass


class _Drawn:
    """Made once, when it is first asked for."""

    def __init__(self, make):
        self._make, self._lock, self._made = make, threading.Lock(), None

    def __call__(self):
        with self._lock:
            if self._made is None:
                self._made = self._make()
            return self._made


@_Drawn
def schema():
    """theme.schema without the ready-made themes, and the places of every side bar arrangement."""
    path, data = _cached('schema-' + _version('icon*.py', 'rounded.py', 'theme.py', 'splash.py', 'gradient.py', 'patches/custom_icon.py', 'patches/home_layout.py'))
    if data is None:
        data = theme.schema(ready_made=False)
        _cache(path, data)
    from .patches import footer, home_dock
    return {**data, 'columns': columns(), 'dock': dock(), 'stage': stage(), 'footer': {'icon': footer.ICON, 'hints': footer.HINTS, 'move': footer.MOVE},
            'numbers': {**data.get('numbers', {}), **{'dock.' + k: v for k, v in home_dock.NUMBERS.items()}}}


@_Drawn
def ready_made():
    from . import scenes
    if getattr(sys, 'frozen', False):                       # the desktop app has them
        from . import ready
        return ready.themes()
    path, data = _cached('pictures-' + _version('scene*.py', '*_scenes.py', 'ready_splash.py', 'splash.py', 'gradient.py', 'icon*.py', 'rounded.py', 'theme.py'))
    if isinstance(data, dict):
        for k, v in data.items():
            scenes.DRAWN.setdefault(k, v)
    before = len(scenes.DRAWN)
    from . import ready                                     # draws those that are missing
    made = ready.themes()
    if len(scenes.DRAWN) > before:
        _cache(path, scenes.DRAWN)
    return made


def columns():
    """The arrangements with the button bar at a side, for the page: every style there is in patches.home_columns, with
    the places its preview is drawn from. Places are (x, y, size), px from the middle of the screen, y up."""
    from .patches import home_columns as C
    out = {}
    for style in C.STYLES:
        grid = style in C.GRIDS
        rows = range(C.ROWS[1], C.ROWS[2] + 1) if grid else (C.ROWS[0],)
        for n, count in ((r, c) for r in rows for c in (range(C.COUNT[1], C.MOST[r] + 1) if grid else (C.COUNT[0],))):
            cols = {'style': style, 'count': count, 'rows': n}
            look, sides = C.shape(cols), {}
            for side in ('left', 'right'):
                games, launcher = C.places({**cols, 'side': side})
                sides[side] = {'games': games, 'launcher': launcher}
            for k, d in (('less', -20), ('more', 20)):            # the page works out other sizes from these: places change evenly with the size
                sized = {**cols, 'size': look['size'] + d}
                games, launcher = C.places({**sized, 'side': 'left'})
                sides[k] = {'games': games, 'launcher': launcher, 'high': C.shape(sized)['high'], 'low': C.shape(sized)['low']}
            sides['sizes'] = {bar: C.size_limits({**cols, 'side': 'left', 'bar': bar}) for bar in C.BARS}
            sides['along'] = {}                                # along the top or the bottom: as drawn, with the highest and lowest ends
            for side in ('left', 'right'):
                all_, lo, hi = C.along_raw({**cols, 'side': side})
                sides['along'][side] = {'games': all_[:-1], 'launcher': all_[-1], 'lo': lo, 'hi': hi}
            out.setdefault(style, []).append({
                **({'count': count, 'rows': n} if grid else {}), 'standard': (count, n) == (C.COUNT[0], C.ROWS[0]),
                'size': look['size'], 'font': look['font'], 'title_y': look['title_y'],
                'high': look['high'], 'low': look['low'], 'room': C.room(cols), 'good': C.recommended(cols), **sides})
    return {'styles': out, 'round': ['round'], 'bar_x': C.BAR_X, 'bar_scale': C.BAR_SCALE, 'ends': list(C.ENDS), 'launcher_gap': C.LAUNCHER_GAP, 'step': C.STEP, 'important': C.IMPORTANT, 'button_h': C.BUTTON_H,
            'along': {'step': C.H_STEP, 'scale': C.H_SCALE, 'y': C.H_Y, 'half': C.H_HALF, 'gap': C.H_GAP, 'title': C.H_TITLE, 'most': C.H_MOST, 'screen': C.SCREEN_H, 'long': C.H_HALF_LONG, 'good': C.recommended({'style': 'library', 'bar': 'top'})}, 'bars': list(C.BARS)}


def dock():
    """What the page needs of the dock arrangement (patches.home_dock) besides its settings, in px."""
    from .patches import home_dock as D
    return {'buttons': D.STANDARD, 'launcher': (D.LAUNCHER, D.LAUNCHER_GAP), 'faces': (D.FACE_X, D.FACE_STEP, D.FACE_SCALE), 'presets': D.PRESETS}


def stage():
    """The arrangements with every part at a place of its own (patches.home_stage), for the page's stageAt."""
    from .patches import home_stage as G
    return {'styles': G.STAGES, 'names': G.NAMES, 'name_w': G.NAME_W, 'parts': G.MOVES, 'pill': (G.PILL_ICON, G.PILL_TEXT, G.PILL_END), 'long': G.PILLS_LONG,
            'free': {'numbers': G.FREE_NUMBERS, 'at': G.FREE_AT, 'ways': G.FREE_WAYS, 'gap': G.FREE_GAP, 'window': G.FREE_WINDOW, 'rim': G.RIM, 'icon': G.ICON_ROOM},
            'below': G.TITLE_ROOM, 'out': G.OUT, 'hud': G.HUD_W, 'rooms': {k: G.room(k) for k in G.STYLES}}


def presets_folder():
    """Where the person's presets are kept: outside the repository, in their settings folder.
    Presets saved under the project's old name (2on1) stay in use where they are."""
    base = os.environ.get('APPDATA') if os.name == 'nt' else os.environ.get('XDG_CONFIG_HOME')
    base = base or os.path.join(os.path.expanduser('~'), '.config')
    new, old = (os.path.join(base, name, 'presets') for name in ('gen2ui', '2on1'))
    return old if os.path.isdir(old) and not os.path.isdir(new) else new


class Presets:
    """The person's presets: one theme file each, so they also work with `build --theme`.

    A preset's id is its file name without '.json'. Ids sent by the page only ever select a file that
    is already in the folder; names for new files are made here."""

    def __init__(self, folder):
        self.folder, self._lock, self._seen = folder, threading.Lock(), {}

    def _load(self, pid):
        """The checked theme object of a file, None if it is none. Checking opens its pictures, so only after a change."""
        try:
            at = os.stat(self._path(pid))
            key = at.st_mtime_ns, at.st_size, at.st_ino
            if self._seen.get(pid, (None,))[0] != key:
                with open(self._path(pid), encoding='utf-8-sig') as f:       # some Windows editors put a mark before the text
                    data = json.load(f)
                theme.Theme(data)
                self._seen[pid] = key, data
            return self._seen[pid][1]
        except (OSError, ValueError, RecursionError):       # not JSON, not a theme
            return None

    def _ids(self):
        try:
            return sorted(f[:-5] for f in os.listdir(self.folder) if f.endswith('.json') and not f.startswith('.'))
        except OSError:                                     # not there yet, or not to be read: the page opens all the same
            return []

    def _path(self, pid):
        return os.path.join(self.folder, pid + '.json')

    def _read(self):
        good, bad = [], []
        for pid in self._ids():
            data = self._load(pid)
            if data is None:
                bad.append(pid + '.json')
            else:
                good.append({'id': pid, 'theme': {'name': '', **data}})
        good.sort(key=lambda p: (p['theme']['name'] or p['id']).casefold())
        return {'folder': self.folder, 'list': good, 'bad': bad}

    def read(self):
        with self._lock:
            return self._read()

    def save(self, pid, data):
        """Write over preset `pid`, or make a new one when there is no such preset."""
        name = theme.Theme(data).name                       # raises ThemeError
        try:
            text = json.dumps(data, indent=2, ensure_ascii=False) + '\n'
            text.encode()
        except UnicodeEncodeError:
            raise theme.ThemeError('The name has a character that cannot be saved. Please type it again.') from None
        with self._lock:
            ids = self._ids()
            if pid not in ids:
                taken = {i.lower() for i in ids}
                stem = re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')[:50] or 'theme'
                if re.fullmatch(r'con|prn|aux|nul|com\d|lpt\d', stem):       # not allowed as file names on Windows
                    stem += '-theme'
                pid, n = stem, 1
                while pid in taken:
                    n += 1
                    pid = '%s-%d' % (stem, n)
            _write(self._path(pid), text)
            return dict(self._read(), id=pid)

    def remove(self, pid):
        with self._lock:
            if pid in self._ids():
                os.remove(self._path(pid))
            return self._read()


def command():
    """How to start this command line again: the frozen helper of the desktop app is its own `gen2ui`."""
    return [sys.executable] if getattr(sys, 'frozen', False) else [sys.executable, '-u', '-m', 'gen2ui']


class Builder:
    """Runs one build (and installation) at a time and keeps its output."""

    def __init__(self):
        self._lock = threading.Lock()
        self._running, self._ok, self._log, self._step = False, None, [], ''
        self._closing, self._process, self._thread = False, None, None

    def close(self):
        """Stop a build, but let an installation finish: stopping one can leave the console without a file
        that was deleted and not yet written again. Nothing starts after this."""
        with self._lock:
            self._closing = True
            if self._process:
                self._process.terminate()
            thread = self._thread
        if thread:
            thread.join()

    def status(self):
        with self._lock:
            return {'running': self._running, 'ok': self._ok, 'step': self._step, 'log': ''.join(self._log[-400:])}

    def _say(self, text):
        with self._lock:
            self._log.append(text)

    def start(self, data, ns1, ns2, out, device=None):
        """Build into the folder `out`, or build and install on `device` (an id from mtp.devices())."""
        theme.Theme(data)                                   # raises ThemeError
        for label, path in (('first-generation dump', ns1), ('Switch 2 dump', ns2)):
            if path and not os.path.isdir(path):
                raise theme.ThemeError('%s: no such folder: %s' % (label, path))
        if not ns1 or not (out or device):
            raise theme.ThemeError('Give the dump folder%s.' % ('' if device else ' and the output folder'))
        self._start('build', self._run, data, ns1, ns2, out, device)

    def send(self, themes, device):
        """Compile the theme objects and send them to Gen2 Installer's themes folder on `device`."""
        _themes(themes)
        self._start('send', self._send, themes, device)

    def _start(self, step, target, *args):
        with self._lock:
            if self._running or self._closing:
                raise theme.ThemeError('The last job is still running.' if self._running else 'The editor is closing.')
            self._running, self._ok, self._log, self._step = True, None, [], step
            self._thread = threading.Thread(target=target, args=args, daemon=True)
            self._thread.start()

    def _send(self, themes, device):
        ok = False
        try:
            files = console.compile_all(themes, lambda name: self._say('Preparing %s\n' % name))
            ok = not self._closing and transfer(files, device, log=lambda line: self._say(line + '\n'))
        except Exception as e:                              # shown in the page: the thread has no other reader
            self._say('%s\n' % e if isinstance(e, ValueError) else '%s: %s\n' % (type(e).__name__, e))
        finally:
            with self._lock:
                self._running, self._ok = False, ok

    def _run(self, data, ns1, ns2, out, device):
        ok = False
        try:
            with tempfile.TemporaryDirectory(prefix='gen2ui-theme-') as d:
                if device:                                  # a new folder: no files left from other builds
                    out = os.path.join(d, 'out')
                path = os.path.join(d, 'theme.json')
                with open(path, 'w', encoding='utf-8') as f:
                    json.dump(data, f)
                cmd = command() + ['build', '--ns1=' + ns1, '--out=' + out, '--theme=' + path]
                if ns2:
                    cmd.append('--ns2=' + ns2)
                root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                env = dict(os.environ, PYTHONPATH=os.pathsep.join(filter(None, [root, os.environ.get('PYTHONPATH')])))
                with self._lock:
                    if self._closing:
                        return
                    # its own stdin: the desktop app's pipe is being read by this process
                    p = self._process = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                                         stderr=subprocess.STDOUT, text=True, encoding='utf-8',
                                                         errors='replace', env=env)
                with p.stdout:
                    for line in p.stdout:
                        self._say(line)
                ok = p.wait() == 0
                with self._lock:
                    self._process = None
                    if ok and device:
                        ok = False
                        if self._closing:
                            return
                        self._step = 'install'
                if self._step == 'install':
                    ok = mtp.install(out, device, log=lambda line: self._say(line + '\n'))
        except Exception as e:                              # shown in the page: the thread has no other reader
            self._say('%s: %s\n' % (type(e).__name__, e))
        finally:
            with self._lock:
                self._running, self._ok = False, ok


def _themes(v):
    if not isinstance(v, list) or not v:
        raise theme.ThemeError('Choose a theme to send.')
    for data in v:
        theme.Theme(data)                                   # raises ThemeError
    return v


def devices():
    """(the consoles found on the network and over USB, why USB could not be used or None)"""
    near = []
    t = threading.Thread(target=lambda: near.extend(lan.find()))
    t.start()
    try:
        wired, why = mtp.devices(), None
    except mtp.MtpError as e:
        wired, why = [], str(e)
    t.join()
    return near + wired, why


def transfer(files, device, log):
    """Send compiled themes to a console from devices(), whichever way it was found."""
    return (lan if device.startswith(lan.PREFIX) else mtp).send(files, device, log=log)


def _device(v):
    if not isinstance(v, str) or not v:
        raise theme.ThemeError('Choose a console.')
    return v


def card_zip(themes):
    """A ZIP file with the compiled themes, to unpack on the SD card."""
    out = BytesIO()
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, data in console.compile_all(themes).items():
            z.writestr(console.CONSOLE_FOLDER + '/' + name, data)
    return out.getvalue()


def _folder(v):
    v = v.strip().strip('"').strip() if isinstance(v, str) else ''       # Windows copies paths with quotes around them
    return os.path.abspath(os.path.expanduser(v)) if v else None


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = os.name != 'nt'                   # on Windows it would let two editors share one port

    def handle_error(self, request, client_address):
        if not isinstance(sys.exc_info()[1], ConnectionError):               # the page was closed or loaded again meanwhile
            super().handle_error(request, client_address)


_HERE = re.compile(r'(127\.0\.0\.1|localhost|\[::1\])(:\d{1,5})?\Z', re.I)


def make_server(port=0, folder=None, ns1=None, out=None, hosts=()):
    """The editor's server on 127.0.0.1 (port 0: any free one); .token is the page's API token.

    `folder` holds the presets (default: `presets_folder()`); `ns1` and `out` fill in the dump and
    output folders. `hosts` are the names, besides this computer's own, it may be opened by."""
    hosts, refused = {h.lower() for h in hosts}, set()
    token, builder, presets = secrets.token_urlsafe(24), Builder(), Presets(folder or presets_folder())

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _send(self, code, body, kind='application/json; charset=utf-8', keep='no-store'):
            if not isinstance(body, bytes):
                body = json.dumps(body).encode()
            self.send_response(code)
            self.send_header('Content-Type', kind)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', keep)
            self.send_header('X-Frame-Options', 'DENY')
            self.end_headers()
            self.wfile.write(body)

        def _allowed(self, api):
            host = (self.headers.get('Host') or '').lower()
            if not _HERE.match(host) and host not in hosts and host.rpartition(':')[0] not in hosts:
                if host not in refused and len(refused) < 20:
                    refused.add(host)
                    print('refused: opened as %r. If that is your own forwarding, start the editor with --allow-host NAME' % host[:200], file=sys.stderr, flush=True)
                self._send(403, {'error': 'The editor was opened as "%s", a name it does not know. If you forward it there yourself, '
                                          'start it with: --allow-host %s' % (host[:200], host[:200].partition(':')[0] or 'NAME')})
            elif api and not secrets.compare_digest((self.headers.get('X-Token') or '').encode(), token.encode()):
                self._send(403, {'error': 'Reload this page: the editor was restarted.'})
            else:
                return True
            return False

        def do_GET(self):
            self.path = self.path.partition('?')[0]
            if self.path == '/':
                if self._allowed(False):
                    with open(os.path.join(ASSETS, 'index.html'), encoding='utf-8') as f:
                        page = f.read()
                    boot = json.dumps({'token': token, 'schema': schema(), 'out': _folder(out) or os.path.abspath('build'),
                                       'ns1': _folder(ns1) or '',
                                       'presets': presets.read()})
                    self._send(200, page.replace('/*BOOT*/null', boot.replace('<', '\\u003c')).encode(),
                               'text/html; charset=utf-8')
            elif self.path[1:] in FILES:
                if self._allowed(False):
                    with open(os.path.join(ASSETS, self.path[1:]), 'rb') as f:
                        self._send(200, f.read(), FILES[self.path[1:]], 'private, max-age=86400')
            elif self.path == '/api/build':
                if self._allowed(True):
                    self._send(200, builder.status())
            elif self.path == '/api/ready':                 # drawing them the first time takes long
                if self._allowed(True):
                    self._send(200, ready_made())
            else:
                self._send(404, {'error': 'not found'})

        def _body(self):
            size = self.headers.get('Content-Length') or ''
            size, most = int(size) if size.isdecimal() else 0, MAX_THEMES if self.path.startswith('/api/send') else MAX_BODY
            if size > most:                                 # read all the same: a browser that is still sending shows no answer
                while size > 0 and (got := len(self.rfile.read(min(size, 1 << 20)))):
                    size -= got
                raise theme.ThemeError('This is too large. Themes with smaller pictures fit.')
            try:
                data = json.loads(self.rfile.read(size))
            except (ValueError, RecursionError):
                raise theme.ThemeError('The editor did not understand the request.') from None
            if not isinstance(data, dict):
                raise theme.ThemeError('expected an object')
            return data

        def do_POST(self):
            if not self._allowed(True):
                return
            jobs = {'/api/check': self._check, '/api/build': self._build, '/api/devices': self._devices,
                    '/api/send': lambda d: builder.send(d.get('themes'), _device(d.get('device'))),
                    '/api/send/zip': lambda d: card_zip(_themes(d.get('themes'))),
                    '/api/icons': lambda d: icons.read(_folder(d.get('ns1')) or ''),
                    '/api/icons/ns2': lambda d: icons.read_ns2(_folder(d.get('ns2')) or ''),
                    '/api/presets': lambda d: presets.save(d.get('id'), d.get('theme')),
                    '/api/presets/remove': lambda d: presets.remove(d.get('id'))}
            code = 200
            try:
                body = self._body()
                if self.path in jobs:
                    answer = jobs[self.path](body) or {'ok': True}
                else:
                    code, answer = 404, {'error': 'not found'}
            except ConnectionError:
                raise
            except ValueError as e:                         # ThemeError, IconError, MtpError, LanError
                code, answer = 400, {'error': str(e)}
            except OSError as e:
                code, answer = 500, {'error': ('Could not change the presets folder: %s' if self.path.startswith('/api/presets') else '%s') % e}
            except Exception as e:                          # shown in the page: without an answer it says that the editor is closed
                code, answer = 500, {'error': 'Something went wrong in the editor (%s: %s).' % (type(e).__name__, e)}
            self._send(code, answer, *(['application/zip'] if isinstance(answer, bytes) else []))

        def _check(self, d):
            theme.Theme(d.get('theme'))

        def _build(self, d):
            builder.start(d.get('theme'), _folder(d.get('ns1')), _folder(d.get('ns2')), _folder(d.get('out')),
                          _device(d['device']) if d.get('device') is not None else None)

        def _devices(self, d):
            return {'list': [lan.ask(d['address'])], 'why': None} if d.get('address') else dict(zip(('list', 'why'), devices()))

    server = Server(('127.0.0.1', port), Handler)
    server.token, server.builder = token, builder
    return server


def serve_app(port, ns1=None, out=None, folder=None):
    """Serve a desktop app's window: one line of JSON with the address, then run until stdin closes."""
    try:
        server = make_server(port, folder, ns1, out)
    except OSError:                                         # taken, or reserved by Windows
        server = make_server(0, folder, ns1, out)
    print(json.dumps({'url': 'http://127.0.0.1:%d/' % server.server_address[1]}), flush=True)

    def wait():
        while os.read(0, 4096):                             # not sys.stdin: its lock would block the exit
            pass
        server.builder.close()                              # the page still shows how the installation goes
        server.shutdown()
    threading.Thread(target=wait, daemon=True).start()
    try:
        server.serve_forever()
    finally:
        server.server_close()
    return 0


def serve(port, browser=True, ns1=None, out=None, folder=None, hosts=()):
    try:
        server = make_server(port, folder, ns1, out, hosts)
    except OSError as e:
        print('cannot use port %d (%s); try --port with another number' % (port, e.strerror), file=sys.stderr)
        return 1
    url = 'http://127.0.0.1:%d/' % server.server_address[1]
    print('theme editor: %s  (Ctrl+C to stop)' % url, flush=True)
    if browser:
        threading.Thread(target=webbrowser.open, args=(url,), daemon=True).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()
    finally:
        server.server_close()
    return 0
