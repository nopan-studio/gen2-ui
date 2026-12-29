# Gen2 UI

![Gen2 UI](docs/cover.png)

Next-gen system UI, running on first-gen hardware: a theme editor and toolkit that give the first Nintendo Switch the
look of its successor, in your own colours, icons and HOME layout.

让一代主机用上二代的系统界面，并可自定义颜色、图标和主页布局。

[Screenshots](#screenshots) · [Installation](#installation) · [How to use](#how-to-use) ·
[Go back to the stock look](#go-back-to-the-stock-look) · [License](#license)

> **Based on [2on1 UI](https://github.com/natsumecy/2on1-ui) by Natsume.** Gen2 UI is a modified version of
> that project, under its own name, with a theme editor, icon sets and HOME layout options added. It is not the official
> 2on1 UI: please do not report Gen2 UI problems there.
>
> 本项目基于 Natsume 的 [2on1 UI](https://github.com/natsumecy/2on1-ui) 修改而来，并非官方 2on1 UI；使用中遇到的问题请勿向原项目反馈。

> **Free and open source.** If you paid for Gen2 UI, or got it in a paid pack or subscription, you were scammed.
>
> 本项目完全免费、开源。如果你是花钱买到的（包括付费整合包、付费订阅），说明你被骗了。

## Screenshots

**The theme editor**: 100 ready-made themes, 57 of them with a picture (six in pixel art), or change every colour yourself.

![Theme editor with the Catppuccin theme](docs/screenshots/editor.png)

| Start: a colour, then a design | Check: every screen, light and dark |
| --- | --- |
| ![Start, with designs made from one colour](docs/screenshots/editor-start.png) | ![Check, with every screen in both console themes](docs/screenshots/editor-check.png) |
| **Ready-made themes** | **Send to Switch** |
| ![Ready-made themes](docs/screenshots/gallery.png) | ![Send to Switch window](docs/screenshots/send.png) |

**Gen2 Installer**, the app on the console:

| Themes | Receive themes |
| --- | --- |
| ![Installer, themes](docs/screenshots/installer-themes.png) | ![Installer, receive themes](docs/screenshots/installer-receive.png) |

The editor's preview is a drawing with made-up games. The two installer pictures were drawn on a computer by its screen
test, with another font than the console's.

## What it does

- Rebuilds the system screens in the newer style: focus rings, cards, toggles, dialogs, notifications, the lock screen,
  settings and more. The light and the dark system theme both work.
- Changes colours, cursor ring, corners, tile size and spacing, the button bar, and the HOME background: one colour, a
  gradient or your own picture.
- Replaces the HOME icons: twenty icon sets, seven styles of the classic icons, or your own pictures. Each moves
  in its button's own way when you press it: the gear turns, the shop swings, the controller shakes. For every button
  you can choose another icon, movement and size.
- Gives the game titles another style (bold, slanted, wide, narrow, spaced or hidden) and colour.
- Games you have not selected can be smaller, narrower, fainter, lower, tilted or hidden,
  and a game can flip, spin, hop or swing when you select it. The button bar can be thicker, span the whole width, have
  a border, or go without its button names.
- Draw your own HOME background in the editor, with a mouse, a finger or a pen, or take all colours from your picture.
- The button bar at a side, along the top or along the bottom, and the first games at fixed places: seven
  arrangements, such as a grid, circles, a shelf or one game over a row. The other games are in All Software. The games are in
  the middle of the screen. A slider makes them all larger or smaller, and ends where they would meet a title, the bar or the
  edge of the screen; the console gives no single game a size of its own. The first and the last button of a side bar always
  have a game or All Software beside them, so the D-pad reaches them. A bar along the top or the bottom moves up and down, and
  stops where the games or the edge of the screen would meet it. The editor holds
  back what would make the cursor fight with the bar, and says so under the picture. It needs Gen2 Installer 1.8.0.
- Choose the HOME buttons and their order, in every arrangement. The standard row has all nine. A bar at a side has room for
  six to nine, depending on the arrangement, and starts with the five to seven recommended ones. Your own choice stays when
  you change the arrangement. If too many are chosen, the least important ones are left out, and the editor names them.
- Four layouts with every part in a place of its own (Layout, Arrangement): “Named buttons” (buttons with their name in
  them, and a second, smaller group), “Side panel” (a coloured panel with the profiles and buttons; the games go under it from Gen2 Installer 1.9.1 on, and it stands still while HOME opens from 1.9.2 on), “Bottom band” (a few
  games on a coloured band, the clock in it) and “Diamonds” (games turned by 45 degrees). You can drag the
  games, each group of buttons, the profiles and the clock, and choose the colours of the band and the panel. It needs
  Gen2 Installer 1.9.0.
- The “Free” layout (Layout, Arrangement): put every game, every button, the profiles and the clock where you want them, starting
  from the arrangement you have now. Drag a part, or hold Shift to move all games or all buttons; parts line up with each other.
  Choose 1 to 12 games at fixed places or a row that scrolls, their size, and up to two coloured blocks behind them. The editor
  does not let a part cover another one, leave the screen or get out of the D-pad's reach. It needs Gen2 Installer 1.9.0.
- The controller icon at the bottom left can be dragged to any place, in every layout, or hidden together with the
  button hints. The console has one footer for HOME and System Settings, so both change. It needs Gen2 Installer 1.9.0.
- The “Dock” layout: a row of small games, and a bar with only the buttons you choose. The bar goes over the
  games or under them. The games, the bar, the profiles, the clock and the battery each have a place of their own, which you
  set with sliders or by dragging; whatever would cover another touch area, or put one out of the D-pad's reach, moves out
  of the way. Eleven ready arrangements (Dock, Bar below, Compact, Deck, Cinema and more) are a start for the
  sliders. It needs Gen2 Installer 1.7.1.
- Forty-four of the ready-made themes use arrangements of this kind (side bar, dock or own places).
- Can change the start-up pictures: hekate's boot logo, Atmosphère's splash screen and the Switch logo. Every ready-made
  theme but the standard look brings its own. They are optional: Gen2 Installer 1.6.0 uses them only when you turn them on while installing, keeps
  the old ones and [puts them back](installer/README.md#start-up-pictures).
- Changes **no system file**. Everything goes on the SD card, all but the start-up pictures in `atmosphere/contents`, and Atmosphère loads it at boot.

> Status: early development. **For firmware 23.5.0 and 23.6.0** (their system files are identical). Other versions are
> not supported. Many themes and layout options have only been tested on a computer so far. Use it at your own risk and
> keep a backup of your SD card.

## Installation

You need a first-generation Switch that runs Atmosphère, and a computer with [Python](https://www.python.org/) 3.11 or
newer and [Git](https://git-scm.com/).

### 1. The theme editor, on the computer

Windows (PowerShell):

```powershell
git clone https://github.com/nopan-studio/gen2-ui.git
cd gen2-ui
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install ".[decode]"
python -m gen2ui editor
```

Linux or macOS:

```sh
git clone https://github.com/nopan-studio/gen2-ui.git
cd gen2-ui
python3 -m venv .venv
. .venv/bin/activate
pip install ".[decode]"
python -m gen2ui editor
```

The editor opens in your browser and runs on your computer only. Next time, activate `.venv` again and run the last line.
On Windows you can use the desktop app instead: get the portable zip or the setup from the [releases](https://github.com/nopan-studio/gen2-ui/releases),
or [build it](docs/DESKTOP.md). It is not signed, so Windows SmartScreen warns about it.

### 2. A way to put themes on the console

Choose one.

| | Gen2 Installer | Build on the computer |
| --- | --- | --- |
| What it is | an app on the console that keeps your themes and builds them there | the computer builds the files and you copy them |
| [Dump](#your-consoles-files) needed | no | for every build |
| Switch theme later | on the console, without a computer | build and copy again |

**Gen2 Installer.** Download `gen2-installer.nro` from the [releases](https://github.com/nopan-studio/gen2-ui/releases)
(or [build it](installer/README.md#build)), copy it to `sdmc:/switch/` and open it from the Homebrew Menu.

**Build on the computer.** Nothing more to install.

> **Before you install:** remove other themes first (NXThemes Installer, 2on1 UI and so on). They replace the same files.

## How to use

### Make a theme

The steps are on the left, from **Start** to **Check**. You can take them in any order; a dot marks the ones your theme changes.

1. **Start**. *New*: pick a colour, then one of ten designs made from it, or start from a picture. *Themes*: the ready-made
   ones and your own presets. *Remix*: a random theme that can be read (you choose what it keeps), minimalist looks for the
   theme you are editing, or one part of another theme, such as only its icons.
2. **Colours**. One hue and a strength colour the whole palette, light and dark. Then change single colours, there or in the
   palette under the preview, which is always at hand. **Match** makes the light theme from the dark one, or the other way round.
3. The rest of the design: **Background**, **Layout** (the arrangement, and every size and place), **Buttons** (the buttons,
   their icon set and the bar behind them), **Games** (the tiles and the title), **Cursor, dialogs** and **Start-up** (the
   pictures shown while the console starts). Or click a part of the preview to open its settings. While **Layout** is open
   you can also drag the parts of HOME. **Buttons** also hides buttons and puts them in another order: drag a row, or an icon
   in the preview.
4. **Check** shows every screen in light and dark at once, and lists what is left to do: colours that are hard to read, a
   theme that has only one of its two sides, parts the D-pad cannot reach, and the Gen2 Installer version it needs.
5. **Save preset** keeps the theme in the editor. The download button saves a theme file you can share; drop such a file, or a
   picture for the background, on the page to open it. Hold the eye button to compare with the theme you started from.
   Press `?` for the keyboard shortcuts.

The first start draws the pictures of the ready-made themes, which takes about half a minute. You can already work meanwhile.

### Put it on the console with Gen2 Installer

1. On the console, open Gen2 Installer and choose **Receive themes**. Use the same network as the computer, or a USB cable
   (USB: Windows or WSL).
2. In the editor, press **Send to Switch**, choose the themes, press **Find**, then **Send**. If the console is not found, type
   the address its screen shows.
3. On the console, open **Themes**, choose one, press A, and restart when asked.

No connection? "Download the chosen themes" gives a ZIP to unpack on the SD card. From the command line:

```sh
python -m gen2ui send my-theme.json another.json       # --address <address>, or --to <SD card>
```

### Or build it on the computer

In the editor, open **Send to Switch** > **Build on this computer instead**, or use the command line:

```sh
python -m gen2ui check --ns1 path/to/ns1-dump                                  # is this the tested firmware?
python -m gen2ui build --ns1 path/to/ns1-dump --theme my-theme.json --out build    # without --theme: the standard look
```

Then copy `build/atmosphere` to the root of the SD card and **reboot**. Replacing the files while HOME is running can freeze it.

On Windows or WSL, a build can also go over USB while the console runs an MTP server that shares the SD card:

```sh
python -m gen2ui install --from build                  # --device "<name>" when several are connected
```

Only files that differ are copied, and each is read back and compared. The files they replace are saved first in
`%LOCALAPPDATA%\gen2ui\backups`; `install --from` that folder puts them back. Reboot afterwards.

The built files are for your own console: do not share them. Share the theme file instead.

### Go back to the stock look

- Installed with Gen2 Installer: choose **Remove Gen2 UI**, or **Restore a backup**.
- Copied by hand: delete from the SD card the files that your build's `atmosphere/contents` folder holds, then reboot. Leave
  other files in `atmosphere/contents` alone.

## Your console's files

Dump the stock files from your own console (for example with nxdumptool), laid out as `<title id>/romfs/<path on the console>`:

| Title | Program | Files |
| --- | --- | --- |
| `0100000000001000` | HOME menu (qlaunch) | `romfs/lyt/*.szs`, `romfs/sound/qlaunch.bfsar` |
| `0100000000001002` `…1003` `…1004` `…1005` `…1006` `…1007` `…1008` `…1009` `…100D` `…1012` `…1013` | system applets (controllers, data management, settings, user select, keyboard, album, My Page …) | `romfs/lyt/*.szs` and a few sound files |
| `010000000000100C` | overlay (notifications, quick settings) | `romfs/lyt/*.szs`, `romfs/sound/*.raw` |
| `010000000000081E` | system data | `romfs/lyt/ColorTable` |

The exact list, with the SHA-1 of the tested firmware, is
[`gen2ui/targets.json`](gen2ui/targets.json).


### Optional: your own Switch 2 files

If you also own a Switch 2 and dump its system titles yourself, the build
can use four of its files for further customisation: the Switch 2's navigation and
screen-header icons with their press animations, the physical game card icon beside
the game title, the clock / battery digits, and the system sounds. They are Nintendo's
files and this project does not provide them. Give the extracted RomFS folders with
`--ns2` (any folder structure; it is searched; the files are used as they are, still
`.zs` compressed, about 2.3 MB):

| Title | Program | File (in its RomFS) | Used for |
| --- | --- | --- | --- |
| `0400000000001000` | System (HOME) | `Font2/Font.Nin_Ounce_NVN2.bfarc.zs` | clock / battery digits |
| `0400000000001000` | System (HOME) | `UI/Layout2Archive/Boot.SystemApplet.500.Nin_Ounce_NVN2.blarc.zs` | navigation and game card icons |
| `0400000000001000` | System (HOME) | `Sound/Resource/Static.SystemApplet.500.bars.zs` | HOME / My Page sounds |
| `040000000000100C` | Overlay | `Sound/Resource/Static.OverlayApplet.500.bars.zs` | notification / quick settings sounds |

`python -m gen2ui inputs --ns2 … --out …` only extracts the files the build uses, if you want to look at them.

## Good to know

> **Not related to NXThemes Installer.** Gen2 UI is an independent project. It has
> nothing to do with NXThemes Installer or any other theme tool, and it is not built
> on them. Because they all write the same system files (the original 2on1 UI does too), **do not mix
> them**: remove other themes before installing Gen2 UI, and remove Gen2 UI before applying a theme with
> another tool.
>
> 本项目与 NXThemes Installer 及其他主题工具无关，也不基于它们制作。它们（包括原版 2on1 UI）会改写同一批系统文件，
> **请勿混用**：安装 Gen2 UI 前先移除其他主题；要用其他工具装主题，请先移除 Gen2 UI。

> **Scope: the interface only.** Gen2 UI changes how the system screens look, and nothing else. It
> does not touch online services, accounts, network settings or the eShop, and it will not add
> support for, integrate with or ship branding of any third-party online service or replacement
> network. Pull requests that do so will be closed; forks are welcome to do it under their own name.
>
> Gen2 UI 只改系统界面的外观，不涉及联网服务、账号、网络设置或 eShop，也不会支持、集成任何第三方联网服务或替代网络，
> 或加入它们的标志。此类 PR 会被关闭；如有需要，请以 fork 的名义自行发布。

## Development

```sh
pip install ".[decode,dev]"
ruff check . && python -m pytest tests
```

`tests/test_units.py` needs nothing else. `tests/test_with_dumps.py` runs on your dumps when `GEN2UI_NS1` and `GEN2UI_NS2` are
set, and is skipped otherwise. GitHub Actions runs the same, and fails if any file in a console format is ever committed. The
theme file format is described in [`gen2ui/theme.py`](gen2ui/theme.py).

| Path | Contents |
| --- | --- |
| `gen2ui/formats/` | Readers and writers for the archive, layout, animation, texture and audio formats the patches touch |
| `gen2ui/patches/` | UI patches, one module per feature |
| `gen2ui/recipe/` | The look as an ordered list of steps over all archives |
| `gen2ui/ns2inputs.py` | Finds and decodes the successor files the build uses |
| `gen2ui/theme.py`, `gen2ui/editor.py` | Custom theme files and the browser editor for them (`gen2ui/icons.py`: the console's icons for its preview) |
| `gen2ui/rounded.py`, `gen2ui/icon_sets.py`, `gen2ui/icon_looks.py`, `gen2ui/icon_themes.py`, `gen2ui/icon_worlds.py`, `gen2ui/icon_grids.py`, `gen2ui/icon_art.py` | Our own classic icons in seven styles; the other icon sets, all drawn from code |
| `gen2ui/lan.py` | Finds Gen2 Installer on the local network and sends themes to it |
| `gen2ui/ready.py` | The ready-made themes, and which of them are inside Gen2 Installer |
| `gen2ui/scenes.py`, `gen2ui/rice_scenes.py`, `gen2ui/pixel_scenes.py`, `gen2ui/scene_art.py` | The pictures of the ready-made themes, drawn from code |
| `gen2ui/gradient.py` | The gradients for the HOME background |
| `gen2ui/splash.py`, `gen2ui/ready_splash.py` | The start-up pictures, in the form the console stores them; those of the ready-made themes, drawn from code |
| `gen2ui/device.py` | Compiles a theme for Gen2 Installer (`.g2t`) |
| `gen2ui/mtp.py`, `gen2ui/assets/mtp.ps1`, `gen2ui/assets/wpd.cs` | Sends themes to, or installs a build on, a Switch connected over MTP |
| `installer/` | [Gen2 Installer](installer/README.md), the homebrew app (C) |
| `gen2ui/assets/` | Original artwork (battery, toast atlas, cursor ring, digit corrections) and the editor's page |
| `src-tauri/`, `desktop/` | The Windows app |
| `docs/` | Technical notes: [architecture](docs/ARCHITECTURE.md), [measurements of the successor's UI](docs/NS2-LAYOUT.md) |

## Copyright and content

- This repository contains **only original code and original artwork** created
  for this project and for 2on1 UI, on which it is based, under the MIT License. The exceptions are the
  open-source parts listed in [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md): the editor's typeface and the libraries
  inside Gen2 Installer.
- It does **not** contain, and must never contain, any firmware, system files,
  fonts, textures, layouts, sounds or other content owned by Nintendo or by
  third-party theme authors. The icon sets are our own drawings. The successor's HUD digits are drawn at build time from the
  successor font in your dump; the repository keeps only our per-pixel
  adjustments to them.
- The tools read files you supply from devices you own and write the patched
  result locally for your own use. Generated output must not be redistributed.
- This project is not affiliated with, endorsed by or sponsored by Nintendo.
  All trademarks belong to their respective owners.

## Credits

- **Thank you to [Natsume](https://github.com/natsumecy), the creator of
  [2on1 UI](https://github.com/natsumecy/2on1-ui).** Gen2 UI exists because of that work: the file format
  code, the patches, the original artwork and the measurements it is built on all come from 2on1 UI,
  shared under the MIT License.
- The layouts with every part in a place of its own follow ideas from the
  [Themezer layouts](https://github.com/ThemezerNX/Layouts) Careful Layout and JAG Layout (Migush), Chainsaw Layout
  (KKerim) and Diamond (Akai). The numbers and the code are our own.
- The ready-made themes use the colours of Catppuccin, Dracula, Nord, Gruvbox, Tokyo Night, Rosé Pine, Everforest,
  Solarized, One Dark, GitHub, Monokai, Night Owl, SynthWave '84, Kanagawa, Flexoki, Ayu, Palenight, Cobalt2, Horizon,
  Oxocarbon, Poimandres, Iceberg, Zenburn, Shades of Purple, Andromeda, Vesper, Everblush, Osaka Jade, Miasma, Monokai
  Pro Ristretto, Omarchy's Ethereal, Hackerman and Matte Black, Nightfox, Carbonfox, Eldritch, Cyberdream, Melange,
  Challenger Deep, Fairyfloss, Firewatch, Decay and Aura, of Google's Material Design 3 ("Material You") and of Apple's
  iOS; `gen2ui/ready.py` links to each. Ten of the themes (Broadsheet, Paperwhite, Transit, Herbarium, Two Ink, Unstyled, Ceramic, Large Print, Selvedge, Citrus) are our own designs and borrow no colours. The pictures are our own drawings. Google, Apple and Nothing have no part in
  this project.
- Thanks to 761699368 (moderator, tekqart forum) and haydn213 for their help
  with testing 2on1 UI.
- The anchor colours of the rotating cursor gradient follow the Switch 2 cursor
  colours of [Ultrahand / libultrahand](https://github.com/ppkantorski/libultrahand)
  by ppkantorski (colour values only; no code is used).

## License

[MIT](LICENSE), the same license as 2on1 UI. The file keeps the original copyright notice (Natsume), as the license
requires: keep it with every copy you share, including modified ones. Parts by others, with their licenses, are listed in
[THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
