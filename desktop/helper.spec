# PyInstaller recipe for the desktop app's helper: `pyinstaller desktop/helper.spec` writes dist/gen2ui-helper/.
# A folder, not a single file: a single file unpacks itself on every start (each build is one) and runs as
# two processes, so stopping a build would stop only the outer one.
import os

from PyInstaller.utils.hooks import collect_data_files, copy_metadata

root = os.path.dirname(SPECPATH)
datas = collect_data_files('gen2ui') + [(os.path.join(root, f), '.') for f in ('LICENSE', 'THIRD-PARTY-NOTICES.md')]
for package in 'numpy', 'Pillow', 'texture2ddecoder', 'zstandard':     # their licence texts travel with the app
    datas += copy_metadata(package)
a = Analysis([os.path.join(SPECPATH, 'helper.py')], pathex=[root], datas=datas,
             excludes=['tkinter', 'pytest'])
exe = EXE(PYZ(a.pure), a.scripts, exclude_binaries=True, name='gen2ui-helper',
          console=True)                                     # it needs stdin / stdout; the app hides the window
COLLECT(exe, a.binaries, a.datas, name='gen2ui-helper')
