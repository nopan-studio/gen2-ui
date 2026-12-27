# Gen2 Installer

Homebrew app (NRO) that keeps [Gen2 UI](../README.md) themes on the console and installs the one you choose. It
builds everything on the console from the console's own system files: no dump and no computer are needed to
switch themes. Themes come from the Gen2 UI app over the
local network or USB.

![Themes screen](../docs/screenshots/installer-themes.png)

> **Based on [2on1 Installer](https://github.com/natsumecy/2on1-installer) by natsumecy** (MIT, [LICENSE](LICENSE)).
> This is a modified version under its own name: please do not report its problems there.

> Unofficial fan project, not affiliated with Nintendo. Use at your own risk. **Supports firmware 23.5.0 and
> 23.6.0**: the app checks every system file before it builds anything.

**No system file is changed.** Everything it installs lives on the SD card (in `atmosphere/contents`), and
Atmosphère loads it at boot. Remove Gen2 UI and the console is stock again. Do not mix it with other theme tools
(NXThemes Installer, 2on1 Installer): they replace the same files. Remove one before you use another.

## Use

1. Copy `gen2-installer.nro` to `sdmc:/switch/` and open it from the Homebrew Menu.
2. Open **Receive themes**, on the same network as the computer or with a USB cable, and choose **Send to Switch**
   in the Gen2 UI app (or `python -m gen2ui send my-theme.json`). If the app does not find the console, type the
   address the screen shows.
3. **Themes**: choose one, press A, and restart when asked. Five themes come with the app (Catppuccin, Dracula, Gruvbox,
   Nord, Tokyo Night). Y picks the screens it applies to, X deletes a theme you added; the
   built-in ones stay. "Standard" is Gen2 UI without a theme.

Without either: put `.g2t` files into `sdmc:/switch/gen2/themes/` in any way (the app's download is a ZIP
to unpack on the SD card).

**Restore a backup** and **Remove Gen2 UI** go back. The app speaks English, 简体中文, 日本語, Deutsch and Français.

| In `sdmc:/switch/gen2/` | |
| --- | --- |
| `themes/` | the saved themes (`.g2t`) |
| `backups/` | what was at our paths before an install |
| `installed.txt`, `files.txt` | what is installed now, with the SHA-1 of every file |
| `settings.txt` | language and the like |

A backup is made only when a file at our paths is not one this app installed. Switching from one theme to
another makes none, because the first can be built again, and writes only the files that differ.

## How it works

1. Derives this console's keys in memory (no `prod.keys` needed; `sdmc:/switch/prod.keys` is the fallback), reads
   the system titles' NCAs and decrypts their RomFS.
2. Applies the bundled data pack (layout deltas and texture recipes), then the theme (`source/core/theme.c`), to
   the stock files. The standard look is checked against known SHA-1s; a theme has none, so the tests compare
   its files with a build made by `gen2ui` on a computer: they are the same, byte for byte.
3. Backs up if needed, then installs into `atmosphere/contents`. A chosen screen other than HOME and the quick
   settings gets its other system files as well, copied unchanged: Atmosphère can stop the console when a system
   screen that it only partly replaces closes and opens again within a second.

A `.g2t` file is a theme compiled by [`gen2ui/device.py`](../gen2ui/device.py), which describes the format.

**Network**: while "Receive themes" is open, and only then, the app answers on port 47821 (`source/core/lan.h`
describes it). It takes valid theme files and says its name; it cannot read, list or delete anything. There is no
password, so any device on the same network can send a theme while the screen is open.

**USB**: at the same time the app is a small MTP device (`source/core/mtp.c`, `source/usb_mtp.c`).
It shows the computer the themes folder only, and accepts nothing but valid theme files.

## Build

The data pack is derived from console files, so it is not in the repository. Make it from your own dump:

```sh
python -m gen2ui build --ns1 <dump> --out <standard build>          # from the repository's root, no --theme
cd installer
python tools/mkpack.py .. <dump> <standard build> packs/basic.pack
python tools/zpack.py packs/basic.pack romfs/basic.pack.z
python tools/ready_themes.py .. romfs/themes      # the themes that come with the app
docker run --rm -u $(id -u):$(id -g) -v $PWD:/w -w /w devkitpro/devkita64 make    # or make with switch-dev
```

The pack's deltas carry only bytes not found in the stock files, and textures derived from stock ones are recipes
run on the console, so the pack and the NRO hold no Nintendo content. The version is `APP_VERSION` in the
Makefile; run `make clean` after changing it.

## Tests (on a computer)

`make -C tests <path of the tool>` (default folder `build-host/`), then

| | |
| --- | --- |
| `host_pack` | builds the standard look or one theme and compares it with a `gen2ui` build |
| `theme_check.py` | the same for a set of themes that covers every setting |
| `test_themes.sh`, `test_whole.sh` | install, switch, back up, restore and remove on a folder as SD card |
| `test_mtp.sh` | the USB side against the libmtp tools, through a stand-in for libusb |
| `host_fuzz`, `host_mtp` | damaged themes and USB traffic, for the sanitizers (`SAN=…`) |
| `test_lan.py` | the network side (`host_lan`) against `gen2ui/lan.py`, and damaged requests |
| `host_ui` | draws every screen to PNG in all languages |

## Credits

The installer, its data pack, key derivation and interface are natsumecy's work, as is 2on1 UI. Pillow's
resampling (`source/core/pilimg.c`) is re-implemented from Pillow 13's libImaging (MIT-CMU / HPND licence, text in `source/third_party/pillow/LICENSE`); the ASTC
decoder in `source/third_party/astc` is from texture2ddecoder (MIT). Portions of this software are copyright
© 2026 The FreeType Project (www.freetype.org), all rights reserved: FreeType 2.14.3 under the FreeType License
(`source/third_party/freetype/FTL.TXT`). Text is drawn with [stb_truetype](https://github.com/nothings/stb)
(public domain) from the console's own font. Thanks to 761699368 and haydn213 for testing the original; its German
and French texts were inspired by [tiderunner](https://github.com/tiderunner).
