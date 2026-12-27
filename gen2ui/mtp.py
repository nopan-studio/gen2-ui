"""Send themes to a Switch connected over MTP, or install a build on it.

Themes (gen2ui.device) go to the themes folder of Gen2 Installer (installer/), whose "Receive themes" screen
is an MTP server of its own; any other MTP server on the console that shares the SD card works too. A build
needs one that shares the SD card.

The work is done by assets/mtp.ps1 through the Windows shell, so this needs Windows, or WSL on Windows.
Only files that differ are written. Each file that gets replaced is first saved under
%LOCALAPPDATA%\\gen2ui\\backups, then deleted (over MTP, Windows asks before every overwrite), and each written file is read back and compared.
"""
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading

from . import build
from .device import CONSOLE_FOLDER

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'mtp.ps1')
_WSL_POWERSHELL = '/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe'
_lock = threading.Lock()                                    # one MTP conversation at a time


class MtpError(ValueError):
    pass


def _powershell():
    found = shutil.which('powershell.exe')
    return found or (_WSL_POWERSHELL if os.path.exists(_WSL_POWERSHELL) else None)


def _wslpath(flag, path):
    return subprocess.run(['wslpath', flag, path], capture_output=True, text=True, check=True).stdout.strip()


def _windows(path):
    return path if os.name == 'nt' else _wslpath('-w', path)


def local_path(path):
    """A folder as the person gives it; in WSL also a Windows path (as the backup message prints it)."""
    if os.name != 'nt' and re.match(r'[A-Za-z]:\\', path) and shutil.which('wslpath'):
        return _wslpath('-u', path)
    return os.path.abspath(os.path.expanduser(path))


def _start(request):
    exe = _powershell()
    if not exe:
        raise MtpError('Sending over USB needs Windows (or WSL). Copy the files to the SD card instead.')
    p = subprocess.Popen([exe, '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', _windows(SCRIPT)],
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         encoding='utf-8', errors='replace')
    return p, json.dumps(request)                           # ASCII only: safe in any console code page


def devices():
    """The connected Switches: [{'id', 'name', 'ready', 'themes'}]; ready: a build can be installed,
    themes: themes can be sent."""
    if not _lock.acquire(blocking=False):
        raise MtpError('The console is busy: wait until the installation is done.')
    try:
        p, request = _start({'action': 'list'})
        try:
            out, _ = p.communicate(request, timeout=60)
        except subprocess.TimeoutExpired:
            p.kill()
            p.communicate()
            raise MtpError('The console does not answer. Reconnect the cable and restart its MTP server.') from None
    finally:
        _lock.release()
    try:
        found = json.loads(out.strip().lstrip('\ufeff'))
        assert p.returncode == 0 and isinstance(found, list)
    except (ValueError, AssertionError):
        raise MtpError('Could not look for consoles: ' + out.strip()) from None
    seen = {}
    for d in found:                                         # two consoles usually have the same name
        n = seen[d['name']] = seen.get(d['name'], 0) + 1
        if n > 1:
            d['name'] += ' (%d)' % n
    return found


def files(folder):
    """The files of a build in `folder`. Only paths a build can write: the folder may hold other mods."""
    t = build.targets()
    paths = [e['path'] for e in t['archives'] + t['files']]
    paths += sorted({p.split('/')[0] + '/fsmitm.flag' for p in paths})
    return [p for p in ('atmosphere/contents/' + p for p in paths) if os.path.isfile(os.path.join(folder, p))]


def install(folder, device=None, log=print, sd=None):
    """Copy the build in `folder` to `device` (an id from devices()); log gets each line. True when all
    files arrived. sd: a plain folder used in place of a console's SD card (tests)."""
    names = files(folder)
    if not names:
        raise MtpError('There is no build in %s' % folder)
    return _copy('install', folder, names, device, log, sd)


def send(themes, device=None, log=print, sd=None):
    """Send compiled themes, {file name: bytes}, to the themes folder on `device`. A theme already there under
    the same file name is replaced. True when all arrived."""
    with tempfile.TemporaryDirectory(prefix='gen2ui-send-') as folder:
        write_themes(themes, folder)
        return _copy('themes', folder, [CONSOLE_FOLDER + '/' + n for n in themes], device, log, sd)


def write_themes(themes, card):
    """Put compiled themes into the themes folder of an SD card (or of a folder to copy to one)."""
    folder = os.path.join(card, *CONSOLE_FOLDER.split('/'))
    os.makedirs(folder, exist_ok=True)
    for name, data in themes.items():
        with open(os.path.join(folder, name), 'wb') as f:
            f.write(data)
    return folder


def _copy(action, folder, names, device, log, sd):
    request = {'action': action, 'source': _windows(os.path.abspath(folder)), 'files': names}
    request.update({'sd': _windows(sd)} if sd else {'device': device})
    if not _lock.acquire(blocking=False):
        raise MtpError('The console is busy.')
    try:
        p, text = _start(request)
        with p.stdin:
            p.stdin.write(text)
        with p.stdout:
            for line in p.stdout:
                log(line.rstrip('\r\n'))
        return p.wait() == 0
    finally:
        _lock.release()
