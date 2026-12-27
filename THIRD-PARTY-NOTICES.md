# Third-party notices

Gen2 UI is under the MIT License ([LICENSE](LICENSE)). It is a modified version of other MIT-licensed work and
includes, or is built with, the parts below. Keep this file and the licence texts it names with every copy.

## What Gen2 UI is based on

| Work | Author | Licence | Used in |
| --- | --- | --- | --- |
| [2on1 UI](https://github.com/natsumecy/2on1-ui) | Natsume (natsumecy) | MIT, [LICENSE](LICENSE) | the whole toolkit (`gen2ui/`, was `twoonone/`) |
| [2on1 Installer](https://github.com/natsumecy/2on1-installer) | Natsume (natsumecy) | MIT, [installer/LICENSE](installer/LICENSE) | `installer/` |

## Included in this repository

| Part | Copyright | Licence and its text |
| --- | --- | --- |
| Allo typeface, `gen2ui/assets/editor/allo.woff2` | 2026 Josh Puckett; 2016 The Inter Project Authors | SIL Open Font License 1.1, [Allo-OFL.txt](gen2ui/assets/editor/Allo-OFL.txt) |
| FreeType 2.14.3, `installer/source/third_party/freetype` | 1996-2026 David Turner, Robert Wilhelm, Werner Lemberg and others | FreeType License (chosen over GPLv2), [FTL.TXT](installer/source/third_party/freetype/FTL.TXT). Some files carry their own notice: HarfBuzz ("Old MIT"), MD5 by Alexander Peslyak (public domain), dlg by nyorain (Boost 1.0) |
| Zstandard 1.5.6, decompression only, `installer/source/third_party/zstd` | Meta Platforms, Inc. and affiliates | BSD 3-Clause (chosen over GPLv2), [LICENSE](installer/source/third_party/zstd/LICENSE) |
| ASTC decoder of [texture2ddecoder](https://github.com/K0lb3/texture2ddecoder), `installer/source/third_party/astc` | 2020 K0lb3; from Ishotihadus/mikunyan | MIT, [LICENSE](installer/source/third_party/astc/LICENSE); FP16 (Facebook, Georgia Tech, Google) and endianness.h, MIT, in the files |
| Pillow 13.0.0 resampling, ported to C in `installer/source/core/pilimg.c` | Secret Labs AB, Fredrik Lundh, Jeffrey A. Clark and contributors | MIT-CMU (HPND), [LICENSE](installer/source/third_party/pillow/LICENSE) |
| stb_truetype, `installer/source/third_party/stb_truetype.h` | 2017 Sean Barrett | MIT or public domain, at the end of the file |

Portions of this software are copyright © 2026 The FreeType Project (https://freetype.org). All rights reserved.

Changes to these parts: FreeType's own files are unmodified; `installer/source/third_party/ftbuild/ftoption_2on1.h` is
a copy of its `ftoption.h` with LZW, zlib and the two Mac font options switched off, and `ftmodule_2on1.h` lists fewer
modules. The changes to the ASTC decoder are in its [README](installer/source/third_party/astc/README.md).

The anchor colours of the cursor gradient follow [libultrahand](https://github.com/ppkantorski/libultrahand) by
ppkantorski: colour values only, no code.

## Used, not included

Installed by you, or packed into a program when you build one:

| Part | Licence |
| --- | --- |
| Python | PSF License |
| NumPy | BSD 3-Clause, with parts under other permissive licences |
| Pillow | MIT-CMU |
| texture2ddecoder | MIT |
| python-zstandard | BSD 3-Clause |
| PyInstaller | GPLv2 or later, with an exception that lets the programs it packs have any licence |
| Tauri and its plugins | MIT or Apache-2.0 |
| the other Rust crates in `src-tauri/Cargo.lock` | mostly MIT or Apache-2.0; a few under MPL-2.0 and other licences, stated in each crate |
| WebView2 loader | Microsoft's BSD-style licence |
| OpenSSL, libffi, expat, zlib, bzip2 and other libraries inside Python | Apache-2.0, MIT, zlib, BSD-style |
| NSIS (the Windows installer) and its Tauri plugin | zlib and others; MIT |
| MinGW-w64 and GCC runtimes, when built with a GNU toolchain | permissive; GPLv3 with the GCC Runtime Library Exception |
| libnx (the console app) | ISC, [LICENSE](installer/source/third_party/libnx/LICENSE) |
| newlib (the console app) | BSD-style, [COPYING.NEWLIB](installer/source/third_party/newlib/COPYING.NEWLIB) |
| zlib (the console app) | zlib, [LICENSE](installer/source/third_party/zlib/LICENSE) |
| GCC runtime (the console app) | GPLv3 with the [GCC Runtime Library Exception](installer/source/third_party/gcc/COPYING.RUNTIME) |

**If you publish a built program**, its licence texts must go with it, and both builds see to that:

- the desktop app has them in its `licences` folder (written by `desktop/licences.py`, which stops when one is missing;
  `rust-crates.txt` there also links the source of every crate), and the Python packages' in `helper/_internal`;
- `gen2-installer.nro` carries them inside, as `romfs:/licences.txt` (written by `installer/Makefile`).

A new library in either program needs its text added there.

## Nintendo

No Nintendo files are included. Nintendo Switch is a trademark of Nintendo. This project is not affiliated with,
endorsed by or sponsored by Nintendo.
