"""Puts the ready-made themes of gen2ui.ready.BUILT_IN into the app's RomFS, compiled as the editor would send them.

usage: ready_themes.py <repository> <out folder>          (the out folder's old .g2t files are removed)
"""
import glob
import os
import sys

if __name__ == '__main__':
    repo, out = sys.argv[1:]
    sys.path.insert(0, repo)
    from gen2ui import device, ready
    os.makedirs(out, exist_ok=True)
    for p in glob.glob(os.path.join(out, '*' + device.SUFFIX)):
        os.remove(p)
    for name, data in device.compile_all(ready.built_in(), print).items():
        with open(os.path.join(out, name), 'wb') as f:
            f.write(data)
