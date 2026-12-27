# Builds the Windows app: freezes the helper, then runs Tauri. The installer and the portable zip land in dist\.
# Needs Python 3.11+, Node and Rust on PATH (docs/DESKTOP.md). Everything it writes stays in ignored folders.
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot)

function Run($exe) {
    $ErrorActionPreference = 'Continue'                  # redirected progress output on stderr is not an error
    & $exe @args
    if ($LASTEXITCODE) { throw "$exe failed ($LASTEXITCODE)" }
}

if (-not (Test-Path .venv\Scripts\python.exe)) { Run python -m venv .venv }
$py = '.venv\Scripts\python.exe'
Run $py -m pip install --quiet --disable-pip-version-check numpy Pillow texture2ddecoder zstandard 'pyinstaller>=6.16'
Run $py -m PyInstaller --noconfirm --log-level WARN desktop\helper.spec
Run $py desktop\licences.py

# Rust writes source paths into the program: keep the builder's folders, and so their user name, out of it.
$cargo = if ($env:CARGO_HOME) { $env:CARGO_HOME } else { "$env:USERPROFILE\.cargo" }
$rustup = if ($env:RUSTUP_HOME) { $env:RUSTUP_HOME } else { "$env:USERPROFILE\.rustup" }
$env:CARGO_ENCODED_RUSTFLAGS = @("--remap-path-prefix=$env:USERPROFILE=home", "--remap-path-prefix=$PWD=gen2ui",
    "--remap-path-prefix=$rustup=rustup", "--remap-path-prefix=$cargo=cargo") -join [char]0x1f     # the last match wins
Run npx.cmd --yes '@tauri-apps/cli@2.13.1' build
Run $py desktop\check_private.py src-tauri\target\release\gen2ui.exe dist\gen2ui-helper dist\licences
Copy-Item src-tauri\target\release\bundle\nsis\*-setup.exe dist\ -Force

# The portable version: the same program in a plain folder, marked by portable.txt (src-tauri\src\main.rs)
$release = 'src-tauri\target\release'
$version = (Get-Content src-tauri\Cargo.toml | Select-String '^version = "(.+)"').Matches[0].Groups[1].Value
# Put together away from dist: a copy unpacked there can hold someone's presets.
$parts = 'src-tauri\target\portable'
$folder = "$parts\Gen2 UI Portable"
if (Test-Path $folder) { Remove-Item $folder -Recurse -Force }
New-Item $folder -ItemType Directory | Out-Null
Copy-Item "$release\gen2ui.exe", LICENSE, THIRD-PARTY-NOTICES.md $folder
Copy-Item dist\gen2ui-helper "$folder\helper" -Recurse
Copy-Item dist\licences "$folder\licences" -Recurse
if (Test-Path "$release\WebView2Loader.dll") { Copy-Item "$release\WebView2Loader.dll" $folder }    # GNU toolchain only
@'
Gen2 UI, portable version. Start gen2ui.exe.

Keep this file: it makes the program store its settings and presets in the "data" folder here, and fill in
"output" here for builds. To move everything to another place or computer, move the whole folder.
Backups of files replaced on a console are still kept in %LOCALAPPDATA%\gen2ui\backups.
'@ | Set-Content "$folder\portable.txt" -Encoding ASCII
Run "$env:SystemRoot\System32\tar.exe" -a -c -f "dist\Gen2 UI_${version}_x64-portable.zip" -C $parts 'Gen2 UI Portable'
Get-ChildItem dist\*-setup.exe, dist\*-portable.zip
