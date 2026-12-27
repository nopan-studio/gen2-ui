"""Collect the licence texts of everything the desktop app is made of into dist/licences (desktop/build.ps1).

Run with the Python that freezes the helper, on Windows. It stops when a part has no licence text: put that text in
desktop/licences and name it in OWN_TEXTS.
"""
import json
import re
import shutil
import subprocess
import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXTS = Path(__file__).resolve().parent / 'licences'
NAMES = re.compile(r'(licen[cs]e|copying|copyright|notice|unlicense)', re.I)
# Crates published without their licence file: the text is from the crate's own repository.
OWN_TEXTS = {'alloc-stdlib': 'alloc-stdlib.txt', 'webview2-com': 'webview2-com.txt',
             'webview2-com-macros': 'webview2-com.txt', 'webview2-com-sys': 'webview2-com.txt'}


def output(*cmd):
    return subprocess.run(cmd, cwd=ROOT / 'src-tauri', check=True, stdout=subprocess.PIPE, encoding='utf-8').stdout


def read(path):
    return path.read_text(encoding='utf-8', errors='replace').replace('\r\n', '\n').strip('\n')


def crates(host):
    """The crates the program is built with, without those only build scripts use."""
    data = json.loads(output('cargo', 'metadata', '--locked', '--format-version', '1', '--filter-platform', host))
    nodes = {n['id']: n for n in data['resolve']['nodes']}
    seen, todo = set(), [data['resolve']['root']]
    while todo:
        node = todo.pop()
        if node not in seen:
            seen.add(node)
            todo += [d['pkg'] for d in nodes[node]['deps'] if any(k['kind'] is None for k in d['dep_kinds'])]
    seen.remove(data['resolve']['root'])
    return sorted((p for p in data['packages'] if p['id'] in seen), key=lambda p: (p['name'], p['version']))


def crate_texts(packages):
    found, missing = {}, []
    for p in packages:
        folder = Path(p['manifest_path']).parent
        files = [f for f in sorted(folder.iterdir())
                 if NAMES.search(f.name) and f.is_file() and f.suffix not in ('.rs', '.toml')]
        files += [f for d in sorted(folder.iterdir()) if d.is_dir() and NAMES.match(d.name)
                  for f in sorted(d.rglob('*')) if f.is_file()]
        if not files and p['name'] in OWN_TEXTS:
            files = [TEXTS / OWN_TEXTS[p['name']]]
        found[p['id']] = [read(f) for f in files]
    # MPL-2.0 is one fixed text without names: a crate that leaves it out gets it from one that has it.
    mpl = next((t for p in packages if p['license'] == 'MPL-2.0' for t in found[p['id']]
                if 'Mozilla Public License Version 2.0' in t), None)
    for p in packages:
        if not found[p['id']] and p['license'] == 'MPL-2.0' and mpl:
            found[p['id']] = [mpl]
        if not found[p['id']]:
            missing.append('%s %s (%s)' % (p['name'], p['version'], p['license']))
    if missing:
        sys.exit('no licence text for: ' + ', '.join(missing))
    return found


def write_crates(packages, out):
    texts, users = crate_texts(packages), {}
    lines = ['The Rust crates in gen2ui.exe, then their licence texts.', '',
             'The source of every crate, unmodified, is at the address beside it (MPL-2.0 section 3.2).', '']
    for p in packages:
        name = '%s %s' % (p['name'], p['version'])
        lines.append('%s  |  %s  |  https://crates.io/api/v1/crates/%s/%s/download'
                     % (name, p['license'] or 'see its text', p['name'], p['version']))
        for text in dict.fromkeys(texts[p['id']]):
            users.setdefault(text, []).append(name)
    for text, names in users.items():
        lines += ['', '=' * 100, 'Used by: ' + ', '.join(names), '=' * 100, '', text]
    (out / 'rust-crates.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8')


def main():
    out = ROOT / 'dist' / 'licences'
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    host = re.search(r'^host: (.+)$', output('rustc', '-vV'), re.M).group(1)
    packages = crates(host)
    write_crates(packages, out)

    docs = Path(output('rustc', '--print', 'sysroot').strip()) / 'share' / 'doc'
    files = {'rust-standard-library.html': docs / 'rust' / 'COPYRIGHT-library.html',
             'python.txt': Path(sys.base_prefix) / 'LICENSE.txt',
             'python-libraries.txt': TEXTS / 'python-libraries.txt',        # OpenSSL, libffi, bzip2 and the like
             'nsis.txt': TEXTS / 'nsis.txt', 'nsis-tauri-utils.txt': TEXTS / 'nsis-tauri-utils.txt',
             'webview2-loader.txt': TEXTS / 'webview2-loader.txt'}
    if host.endswith('-gnu'):                               # what a MinGW links into the program
        gcc = Path(shutil.which('gcc')).resolve().parent.parent
        files |= {'gcc-runtime-exception.txt': docs / 'COPYING.RUNTIME', 'gpl-3.0.txt': docs / 'COPYING3',
                  'mingw-w64-runtime.txt': gcc / 'COPYING.MinGW-w64-runtime.txt'}
    for name, source in files.items():
        shutil.copyfile(source, out / name)
    pyinstaller = [f for f in metadata.files('pyinstaller') if f.name == 'COPYING.txt']
    shutil.copyfile(pyinstaller[0].locate(), out / 'pyinstaller.txt')
    print('licence texts: %d crates and %d other files in %s' % (len(packages), len(files) + 1, out))


if __name__ == '__main__':
    main()
