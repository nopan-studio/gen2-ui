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

**No system file is changed.** Everything it installs lives on the SD card (in `atmosphere/contents`, and for a theme
with start-up pictures the three places below), and Atmosphère loads it at boot. Remove Gen2 UI and the console is stock again. Do not mix it with other theme tools
(NXThemes Installer, 2on1 Installer): they replace the same files. Remove one before you use another.

## Use

1. Copy `gen2-installer.nro` to `sdmc:/switch/` and open it from the Homebrew Menu.
2. Open **Receive themes**, on the same network as the computer or with a USB cable, and choose **Send to Switch**
   in the Gen2 UI app (or `python -m gen2ui send my-theme.json`). If the app does not find the console, type the
   address the screen shows.
3. **Themes**: choose one, press A, and restart when asked. "Standard" is Gen2 UI without a theme; your own themes
   come next, then the ones that come with the app.

| In **Themes** | |
| --- | --- |
| A | install |
| Y | **Contents**: what the theme sets, its colours, and sketches of HOME (light and dark), the settings and a dialog; L and R turn the pages |
| − | **Choose parts**: the screens to install; the others stay (or go back to) stock |
| X | delete a theme you added; the built-in ones stay |
| L, R | seven themes up or down |

The touch screen works too: tap a theme to see it, tap it again to install it; the hints at the bottom are buttons.

Without either: put `.g2t` files into `sdmc:/switch/gen2/themes/` in any way (the app's download is a ZIP
to unpack on the SD card).

### Start-up pictures

A theme can also have pictures for what the console shows before HOME (`source/core/splash.c`). They are optional: turn
them on with Y in the install dialog, or under **Choose parts**. The switch is off for every theme, and only on by itself
when you install the same theme again.

| | where | shown |
| --- | --- | --- |
| hekate's boot logo | `bootloader/bootlogo.bmp` | when hekate starts a boot entry by itself; not with `bootwait=0`, and an entry's `logopath` goes before it |
| Atmosphère's splash screen | the picture inside `atmosphere/package3`, nothing else of that file | when `fusee.bin` starts Atmosphère; hekate's `pkg3` / `fss0` entries skip it |
| the Switch logo | a patch in `atmosphere/exefs_patches/gen2ui` for the `vi` sysmodule | on every start |

What was there is kept in `sdmc:/switch/gen2/splash/` and comes back when a theme is installed with the switch off or
has no such picture, with **Restore a backup** and with **Remove Gen2 UI**. Updating Atmosphère replaces `package3`: install the theme again. The
place of the Switch logo depends on the system version; the app knows some and looks for it in others. When it is not
sure, it leaves the logo alone and says so. After a system update, install the theme again. Remove other tools' logo
patches from `atmosphere/exefs_patches` first: with two, either can win.

Atmosphère keeps `package3` open for as long as the console runs, so the app can normally read this file but not write
it. Then its splash screen stays as it is, and the app names it at the end; the other two pictures are not affected. A
picture that cannot be changed never stops an install, a restore or a removal.

**Restore a backup** and **Remove Gen2 UI** go back. The app speaks English, 简体中文, 日本語, Deutsch and Français.

| In `sdmc:/switch/gen2/` | |
| --- | --- |
| `themes/` | the saved themes (`.g2t`) |
| `backups/` | what was at our paths before an install |
| `installed.txt`, `files.txt` | what is installed now, with the SHA-1 of every file |
| `settings.txt` | language and the like |

A backup is made only when a file at our paths is not one this app installed. Switching from one theme to
another makes none, because the first can be built again, and writes only the files that differ. Restoring a backup
makes none either: the files installed at that moment are replaced. While files are being changed, `installed.txt`
and `files.txt` are gone, so an install that stopped halfway is never taken for a finished one: install again.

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
| `home_check.py` | the HOME arrangements and the chosen buttons (`host_home`) against `gen2ui`, on made-up HOME parts: it needs no console files |
| `test_themes.sh`, `test_whole.sh` | install, switch, back up, restore and remove on a folder as SD card |
| `test_mtp.sh` | the USB side against the libmtp tools, through a stand-in for libusb |
| `test_splash.py` | the start-up pictures (`host_splash`) on a folder as SD card, also with a real `package3` |
| `host_fuzz`, `host_mtp` | damaged themes and USB traffic, for the sanitizers (`SAN=…`) |
| `test_lan.py` | the network side (`host_lan`) against `gen2ui/lan.py`, and damaged requests |
| `host_ui` | draws every screen to PNG in all languages |

## Credits

The installer, its data pack, key derivation and interface are natsumecy's work, as is 2on1 UI. Pillow's
resampling (`source/core/pilimg.c`) is re-implemented from Pillow 13's libImaging (MIT-CMU / HPND licence, text in `source/third_party/pillow/LICENSE`); the ASTC
decoder in `source/third_party/astc` is from texture2ddecoder (MIT). Portions of this software are copyright
© 2026 The FreeType Project (www.freetype.org), all rights reserved: FreeType 2.14.3 under the FreeType License
(`source/third_party/freetype/FTL.TXT`). Text is drawn with [stb_truetype](https://github.com/nothings/stb)
(public domain) from the console's own font. The known places of the Switch logo come from
[switch-logo-patcher](https://github.com/friedkeenan/switch-logo-patcher) and its forks. Thanks to 761699368 and haydn213 for testing the original; its German
and French texts were inspired by [tiderunner](https://github.com/tiderunner).
