"""Stop a build that carries the builder's user name (desktop/build.ps1): python check_private.py <file or folder>..."""
import getpass
import re
import sys
import zipfile
import zlib
from pathlib import Path


def parts(data):
    """The data itself, and what is inside its zlib streams (the modules PyInstaller packs)."""
    yield data
    for m in re.finditer(rb'\x78[\x01\x5e\x9c\xda]', data):
        try:
            yield zlib.decompressobj().decompress(data[m.start():])
        except zlib.error:
            pass


def main(paths):
    user = getpass.getuser()
    # only as a folder: a short user name can be part of any word
    folder = r'[\\/]+%s(?![\w-])' % re.escape(user)
    look = re.compile(folder.encode() + b'|' + br'[\\/]\0' + re.escape(user.encode('utf-16-le')), re.I)
    bad = []
    for root in map(Path, paths):
        for f in [root] if root.is_file() else [p for p in root.rglob('*') if p.is_file()]:
            data = f.read_bytes()
            inner = [z.read(n) for z in [zipfile.ZipFile(f)] for n in z.namelist()] if zipfile.is_zipfile(f) else []
            if any(look.search(part) for part in (*parts(data), *inner)):
                bad.append(str(f))
    if bad:
        sys.exit('the user name of this computer is in: ' + ', '.join(bad))
    print('no user name in the build')


if __name__ == '__main__':
    main(sys.argv[1:])
