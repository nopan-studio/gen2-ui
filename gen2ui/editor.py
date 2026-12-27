"""Theme editor: a page served to this computer only (`python -m gen2ui editor`).

The page (assets/editor/index.html) edits a theme (gen2ui.theme) over a drawn preview, saves and
opens theme files in the browser, keeps the person's own presets as theme files in one folder
(`presets_folder`), and can start a build. Builds run as a separate
`python -m gen2ui build` process, one at a time. A build can go straight to a connected Switch (gen2ui.mtp).
Themes can also be sent as they are (gen2ui.device): Gen2 Installer builds them on the console, without a dump.

Other web sites open in the same browser can also send requests to a local port, so every request
must name this address as its host and every API call must carry the token given to the page.

A desktop app can run this as its helper process (`--app`, docs/DESKTOP.md): it reads the address from
the first line of output and closes the editor by closing its standard input.
"""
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
MAX_BODY = 4 << 20                          # a theme with a picture and nine icons stays below
MAX_THEMES = 128 << 20                      # many of them, to send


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
        self.folder, self._lock = folder, threading.Lock()

    def _ids(self):
        try:
            return sorted(f[:-5] for f in os.listdir(self.folder) if f.endswith('.json') and not f.startswith('.'))
        except FileNotFoundError:
            return []

    def _path(self, pid):
        return os.path.join(self.folder, pid + '.json')

    def _read(self):
        good, bad = [], []
        for pid in self._ids():
            try:
                with open(self._path(pid), encoding='utf-8') as f:
                    data = json.load(f)
                theme.Theme(data)
                good.append({'id': pid, 'theme': {'name': '', **data}})
            except (OSError, ValueError):                   # not JSON, not a theme
                bad.append(pid + '.json')
        good.sort(key=lambda p: (p['theme']['name'] or p['id']).casefold())
        return {'folder': self.folder, 'list': good, 'bad': bad}

    def read(self):
        with self._lock:
            return self._read()

    def save(self, pid, data):
        """Write over preset `pid`, or make a new one when there is no such preset."""
        name = theme.Theme(data).name                       # raises ThemeError
        with self._lock:
            os.makedirs(self.folder, exist_ok=True)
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
            part = self._path(pid) + '.part'
            with open(part, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
                f.write('\n')
            os.replace(part, self._path(pid))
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
    return os.path.abspath(os.path.expanduser(v.strip())) if isinstance(v, str) and v.strip() else None


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = os.name != 'nt'                   # on Windows it would let two editors share one port


def make_server(port=0, folder=None, ns1=None, out=None):
    """The editor's server on 127.0.0.1 (port 0: any free one); .token is the page's API token.

    `folder` holds the presets (default: `presets_folder()`); `ns1` and `out` fill in the dump and
    output folders."""
    token, builder, presets = secrets.token_urlsafe(24), Builder(), Presets(folder or presets_folder())

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _send(self, code, body, kind='application/json; charset=utf-8'):
            if not isinstance(body, bytes):
                body = json.dumps(body).encode()
            self.send_response(code)
            self.send_header('Content-Type', kind)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Frame-Options', 'DENY')
            self.end_headers()
            self.wfile.write(body)

        def _allowed(self, api):
            p = self.server.server_address[1]
            if self.headers.get('Host') not in ('127.0.0.1:%d' % p, 'localhost:%d' % p):
                self._send(403, {'error': 'wrong host'})
            elif api and not secrets.compare_digest((self.headers.get('X-Token') or '').encode(), token.encode()):
                self._send(403, {'error': 'Reload this page: the editor was restarted.'})
            else:
                return True
            return False

        def do_GET(self):
            if self.path == '/':
                if self._allowed(False):
                    with open(os.path.join(ASSETS, 'index.html'), encoding='utf-8') as f:
                        page = f.read()
                    boot = json.dumps({'token': token, 'schema': theme.schema(), 'out': _folder(out) or os.path.abspath('build'),
                                       'ns1': _folder(ns1) or '',
                                       'presets': presets.read()})
                    self._send(200, page.replace('/*BOOT*/null', boot.replace('<', '\\u003c')).encode(),
                               'text/html; charset=utf-8')
            elif self.path[1:] in FILES:
                if self._allowed(False):
                    with open(os.path.join(ASSETS, self.path[1:]), 'rb') as f:
                        self._send(200, f.read(), FILES[self.path[1:]])
            elif self.path == '/api/build':
                if self._allowed(True):
                    self._send(200, builder.status())
            else:
                self._send(404, {'error': 'not found'})

        def do_POST(self):
            if not self._allowed(True):
                return
            try:
                size = int(self.headers.get('Content-Length') or 0)
                if not 0 < size <= (MAX_THEMES if self.path.startswith('/api/send') else MAX_BODY):
                    raise theme.ThemeError('The theme is empty or too large.')
                data = json.loads(self.rfile.read(size))
                if not isinstance(data, dict):
                    raise theme.ThemeError('expected an object')
                answer = {'ok': True}
                if self.path == '/api/check':
                    theme.Theme(data.get('theme'))
                elif self.path == '/api/build':
                    device = _device(data['device']) if data.get('device') is not None else None
                    builder.start(data.get('theme'), _folder(data.get('ns1')), _folder(data.get('ns2')),
                                  _folder(data.get('out')), device)
                elif self.path == '/api/send':
                    builder.send(data.get('themes'), _device(data.get('device')))
                elif self.path == '/api/send/zip':
                    self._send(200, card_zip(_themes(data.get('themes'))), 'application/zip')
                    return
                elif self.path == '/api/devices':
                    if data.get('address'):
                        answer = {'list': [lan.ask(data['address'])], 'why': None}
                    else:
                        answer = dict(zip(('list', 'why'), devices()))
                elif self.path == '/api/icons':
                    answer = icons.read(_folder(data.get('ns1')) or '')
                elif self.path == '/api/icons/ns2':
                    answer = icons.read_ns2(_folder(data.get('ns2')) or '')
                elif self.path == '/api/presets':
                    answer = presets.save(data.get('id'), data.get('theme'))
                elif self.path == '/api/presets/remove':
                    answer = presets.remove(data.get('id'))
                else:
                    self._send(404, {'error': 'not found'})
                    return
            except ValueError as e:                         # ThemeError, IconError, MtpError, LanError, bad JSON
                self._send(400, {'error': str(e)})
                return
            except OSError as e:
                self._send(500, {'error': 'Could not change the presets folder: %s' % e})
                return
            self._send(200, answer)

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


def serve(port, browser=True, ns1=None, out=None, folder=None):
    try:
        server = make_server(port, folder, ns1, out)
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
