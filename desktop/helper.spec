# PyInstaller recipe for the desktop app's helper: `pyinstaller desktop/helper.spec` writes dist/gen2ui-helper/.
# A folder, not a single file: a single file unpacks itself on every start (each build is one) and runs as
# two processes, so stopping a build would stop only the outer one.
import json
import os
import sys

from PyInstaller.utils.hooks import collect_data_files, copy_metadata

root = os.path.dirname(SPECPATH)
datas = collect_data_files('gen2ui') + [(os.path.join(root, f), '.') for f in ('LICENSE', 'THIRD-PARTY-NOTICES.md')]
sys.path.insert(0, root)
from gen2ui import ready, scenes                            # noqa: E402  (draws the pictures of the ready-made themes)

made = ready.themes()                                       # and their start-up pictures

os.makedirs(workpath, exist_ok=True)
with open(os.path.join(workpath, 'pictures.json'), 'w', encoding='ascii') as f:
    json.dump(scenes.DRAWN, f)
print(len(scenes.DRAWN), 'pictures for', len(made), 'themes')
datas.append((f.name, 'gen2ui'))
for package in 'numpy', 'Pillow', 'texture2ddecoder', 'zstandard':     # their licence texts travel with the app
    datas += copy_metadata(package)
a = Analysis([os.path.join(SPECPATH, 'helper.py')], pathex=[root], datas=datas,
             excludes=['tkinter', 'pytest'])
exe = EXE(PYZ(a.pure), a.scripts, exclude_binaries=True, name='gen2ui-helper',
          console=True)                                     # it needs stdin / stdout; the app hides the window
COLLECT(exe, a.binaries, a.datas, name='gen2ui-helper')
