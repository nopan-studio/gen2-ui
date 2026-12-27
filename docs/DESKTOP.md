# Desktop app (Tauri)

A Tauri window (`src-tauri/`) shows the editor's page, served by a bundled helper: `gen2ui` frozen with PyInstaller
(`desktop/helper.spec`). The page is the same file for browser and app, and the build code stays in Python.
Using a console over USB only works on Windows, so Windows is the only target so far.

## Build it (on Windows)

Needs Python 3.11+, Node, Rust (`rustup`) and the Visual Studio C++ build tools, then:

```
powershell -ExecutionPolicy Bypass -File desktop\build.ps1
```

Two files land in `dist\`, neither of them signed, so Windows SmartScreen warns about them on other computers:

- `…-setup.exe` installs for the current user, without administrator rights;
- `…-portable.zip` holds a folder to unpack anywhere and run. The `portable.txt` in it makes the app keep its settings
  and presets in `data` and its builds in `output`, next to the program. Backups of a console's files still go to
  `%LOCALAPPDATA%\gen2ui\backups`. It needs WebView2, which Windows 11 has.

The build also collects the licence texts of everything in the app (`desktop/licences.py`), keeps the builder's folders
out of the program (`--remap-path-prefix`), and stops if the user name is still in it (`desktop/check_private.py`).

Without the Visual Studio tools, Rust's `x86_64-pc-windows-gnu` toolchain works with a MinGW that has `gcc` and
`windres` on PATH. With [w64devkit](https://github.com/skeeto/w64devkit), also put an empty library named
`libgcc_eh.a` (the 8 bytes `!<arch>` and a line feed) in its `lib` folder: its `libgcc.a` already holds that code.

After changing the logo: `npx @tauri-apps/cli icon gen2ui/assets/editor/icon.svg -o src-tauri/icons`, and keep only the
files named in `tauri.conf.json`.

## The helper

`gen2ui-helper editor --app --out <folder>` (from source: `python -m gen2ui editor --app`)

- The first line on stdout is `{"url": "http://127.0.0.1:8421/"}`: the window opens there.
- The port is 8421 when free, otherwise any free one. The page keeps its unsaved theme, folders and look in
  `localStorage`, which belongs to one port, so they are not seen on another port.
- **It is closed by closing its stdin, then waiting for it to exit. Never kill it.** It stops a running build, but lets
  an installation finish: each file on the console is deleted before its new version is written. The page keeps
  answering until then. If the app crashes, stdin closes too, so no helper stays behind.

## The window

- One instance only: starting the app again brings its window to the front.
- The window stays open until the helper has exited, and its title says so when an installation is being finished.
- The page gets no Tauri permissions and cannot leave the helper's address.
- WebView2 shows nothing of a download here, so the window calls the page's `downloaded(file, ok)`, which says where the
  file is. Its "Show in folder" goes to the address `gen2ui:show`, which the window answers itself.
- Installed, the output folder is filled in with `Documents\Gen2 UI`. The page's own storage is in `%LOCALAPPDATA%\gen2ui.desktop`;
  presets are shared with the browser editor (`%APPDATA%\gen2ui\presets`).
