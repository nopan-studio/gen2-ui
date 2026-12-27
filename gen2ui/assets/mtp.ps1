# Lists the Switches connected over MTP, or copies a build to one, through the Windows shell (the only MTP
# client every Windows has). Run by gen2ui/mtp.py with a JSON request on stdin; prints progress lines.
#   {"action": "list"}                                    -> one line of JSON
#   {"action": "install", "device": <id from the list>, "source": <folder>, "files": [<relative path>, ...]}
#   {"action": "themes", ...the same...}                  -> the files are themes for Gen2 Installer: no copy of
#                                                            a replaced one is kept, nothing to reboot for
# "sd" in place of "device" names a plain folder that stands in for the SD card (tests).
# "ready" in the list: a build can be installed. "themes": themes can be sent, to Gen2 Installer's own USB
# screen (which shares its themes folder only) or to any MTP server that shares the whole card.
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Console]::OutputEncoding = New-Object Text.UTF8Encoding $false
$QUIET = 0x614                                            # no progress window, yes to all, no error window
$sh = New-Object -ComObject Shell.Application

function Child($folder, $name) { foreach ($i in $folder.Items()) { if ($i.Name -eq $name) { return $i } } }

function Test-Themes($folder) {
  foreach ($p in 'switch', 'gen2', 'themes') {
    $item = Child $folder $p
    if (-not $item) { return $false }
    $folder = $item.GetFolder
  }
  $true
}

# The storage with an "atmosphere" folder: MTP servers also offer the album, saves, install targets...
function Find-Card($device, [bool]$themes) {
  $cards = @(foreach ($s in $device.GetFolder.Items()) { if ($s.IsFolder -and $s.Name -match 'sd') { $s } })
  foreach ($s in $cards) { if (Child $s.GetFolder 'atmosphere') { return $s } }
  if ($themes) { foreach ($s in $cards) { if (Test-Themes $s.GetFolder) { return $s } } }
}

function Get-Portable { foreach ($i in $sh.NameSpace(17).Items()) { if ($i.IsFolder -and -not $i.IsFileSystem) { $i } } }

# Always walked from the card: a folder object kept from before a write can show old contents.
function Get-At($path) {
  $folder = $card; $item = $null
  foreach ($p in $path.Split('/')) {
    if (-not $folder) { return $null }
    $item = Child $folder $p
    if (-not $item) { return $null }
    $folder = if ($item.IsFolder) { $item.GetFolder } else { $null }
  }
  $item
}

function Get-Dir($path) {                                 # makes the folders that are missing
  $folder = $card; $at = ''
  foreach ($p in $path.Split('/')) {
    $at = ($at + '/' + $p).TrimStart('/')
    $item = Child $folder $p
    if (-not $item) {
      $folder.NewFolder($p)
      for ($t = 0; $t -lt 40 -and -not $item; $t++) { Start-Sleep -Milliseconds 250; $item = Get-At $at }
      if (-not $item) { throw "Could not make the folder $at on the SD card." }
    }
    $folder = $item.GetFolder
  }
  $folder
}

function Get-Sha($path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash }

function Test-Closed($path) {                             # false while the shell is still writing it
  try { [IO.File]::Open($path, 'Open', 'Read', 'None').Close(); $true } catch { $false }
}

function Start-Fetch($item, $dest) {
  $dir = Split-Path $dest
  New-Item -ItemType Directory -Force $dir | Out-Null
  if (Test-Path -LiteralPath $dest) { Remove-Item -LiteralPath $dest -Force }
  $sh.NameSpace([string]$dir).CopyHere($item, $QUIET)
}

function Save-Copy($item, $dest) {                        # a complete copy, or an error
  $size = 0
  try { $size = [int64]$item.ExtendedProperty('System.Size') } catch { }
  Start-Fetch $item $dest
  $last = -1; $still = 0
  for ($t = 0; $t -lt 300; $t++) {
    if ((Test-Path -LiteralPath $dest) -and (Test-Closed $dest)) {
      $now = (Get-Item -LiteralPath $dest).Length
      if ($size -gt 0) { if ($now -eq $size) { return } }
      elseif ($now -eq $last) { if (++$still -ge 5) { return } }
      else { $last = $now; $still = 0 }
    }
    Start-Sleep -Milliseconds 200
  }
  throw "Could not read $($item.Name) from the SD card."
}

function Test-Written($rel, $want, $dest) {               # reads the file back until it is the one sent
  for ($try = 0; $try -lt 10; $try++) {
    Start-Sleep -Milliseconds 500
    $item = Get-At $rel
    if (-not $item) { continue }
    if (-not $want) { return $true }                      # an empty file: there is nothing to compare
    Start-Fetch $item $dest
    for ($t = 0; $t -lt 25; $t++) {
      if ((Test-Path -LiteralPath $dest) -and (Test-Closed $dest) -and (Get-Sha $dest) -eq $want) { return $true }
      Start-Sleep -Milliseconds 200
    }
  }
  $false
}

# Deletes the old file, so that the shell has nothing to ask about, and waits until the shell knows it is gone.
function Remove-Old($rel) {
  if (-not (Get-At $rel)) { return }
  if ($portable) { [void]$portable.Delete($storage, $rel) }
  else { Remove-Item -LiteralPath (Join-Path $ask.sd $rel.Replace('/', '\')) -Force }
  $script:writing = $true
  for ($t = 0; $t -lt 60; $t++) {
    if (-not (Get-At $rel)) { return }
    Start-Sleep -Milliseconds 250
  }
  throw "Could not remove the old $rel from the SD card."
}

$portable = $null; $work = $null; $backup = $null; $writing = $false
try {
  $ask = [Console]::In.ReadToEnd() | ConvertFrom-Json

  if ($ask.action -eq 'list') {
    $found = @(foreach ($d in Get-Portable) {
      $ready = $false; $themes = $false
      try { $ready = [bool](Find-Card $d $false); $themes = $ready -or [bool](Find-Card $d $true) } catch { }
      if ($themes -or $d.Name -match 'switch') { @{ id = $d.Path; name = $d.Name; ready = $ready; themes = $themes } }
    })
    ConvertTo-Json -InputObject $found -Compress
    exit 0
  }

  $sending = $ask.action -eq 'themes'
  if ($ask.sd) { $card = $sh.NameSpace([string]$ask.sd) }
  else {
    $device = Get-Portable | Where-Object { $_.Path -eq $ask.device } | Select-Object -First 1
    if (-not $device) { throw 'The console is not connected any more.' }
    $found = Find-Card $device $sending
    if ($found) { $card = $found.GetFolder; $storage = $found.Name }
  }
  if (-not $card -and $sending) { throw 'The console shares no SD card. Open "Receive themes" in Gen2 Installer.' }
  if (-not $card) { throw 'The SD card (with its "atmosphere" folder) is not shared by the console.' }

  if (-not $ask.sd) {
    Add-Type -TypeDefinition ([IO.File]::ReadAllText((Join-Path $PSScriptRoot 'wpd.cs')))
    # the shell's path of the device ends with the id Windows Portable Devices uses
    $portable = New-Object Gen2Ui.Portable $device.Path.Substring($device.Path.IndexOf('\\?\'))
  }

  $home_ = Join-Path $env:LOCALAPPDATA 'gen2ui'
  $work = Join-Path $home_ ('work-' + [guid]::NewGuid().ToString('N'))
  $saved = Join-Path $home_ ('backups\' + (Get-Date -Format 'yyyyMMdd-HHmmss'))

  Write-Output $(if ($sending) { 'Looking at the themes on the console...' } else { 'Reading the files on the SD card...' })
  $todo = @()
  foreach ($rel in $ask.files) {
    $win = $rel.Replace('/', '\')
    $new = Join-Path "$work\new" $win
    New-Item -ItemType Directory -Force (Split-Path $new) | Out-Null
    Copy-Item -LiteralPath (Join-Path $ask.source $win) -Destination $new
    $size = (Get-Item -LiteralPath $new).Length
    $want = if ($size) { Get-Sha $new } else { $null }
    $item = Get-At $rel
    if ($item -and -not $want) { continue }
    if ($item) {
      $old = Join-Path $(if ($sending) { "$work\old" } else { $backup = $saved; $saved }) $win
      Save-Copy $item $old
      if ((Get-Sha $old) -eq $want) { Remove-Item -LiteralPath $old -Force; continue }
    }
    $todo += [pscustomobject]@{ rel = $rel; new = $new; want = $want; size = $size; back = (Join-Path "$work\back" $win) }
  }
  if ($backup -and -not (Get-ChildItem -LiteralPath $backup -Recurse -File)) {
    Remove-Item -LiteralPath $backup -Recurse -Force; $backup = $null
  }
  if (-not $todo -and $sending) { Write-Output 'The console already has these themes: nothing to copy.'; exit 0 }
  if (-not $todo) { Write-Output 'The console already has this build: nothing to copy.'; exit 0 }
  if ($backup) { Write-Output "The files that will be replaced are saved in $backup" }

  # Small files first, so that a connection that cannot write fails early; the empty flags last.
  $n = 0
  foreach ($f in @($todo | Sort-Object @{ e = { $_.size -eq 0 } }, size)) {
    $n++
    Write-Output "[$n/$($todo.Count)] $($f.rel)"
    $cut = $f.rel.LastIndexOf('/')
    $dir = Get-Dir $f.rel.Substring(0, $cut)
    Remove-Old $f.rel
    $writing = $true
    $dir.CopyHere([string]$f.new, $QUIET)
    if (-not (Test-Written $f.rel $f.want $f.back)) { throw "$($f.rel) did not arrive intact." }
  }
  if ($sending) { Write-Output "Sent: $n theme(s) copied and checked, $($ask.files.Count - $n) already there."; exit 0 }
  Write-Output "Installed: $n file(s) copied and checked, $($ask.files.Count - $n) already up to date. Reboot the console now."
  exit 0
} catch {
  Write-Output "$($_.Exception.Message)"
  if (-not $writing) { Write-Output 'Nothing was changed on the SD card.' }
  elseif ($sending) { Write-Output 'Not every theme was sent. Send them again; what is installed on the console did not change.' }
  else {
    Write-Output 'The SD card now has only part of this build. Do not reboot the console yet: install again first.'
    if ($backup) { Write-Output "To go back instead: python -m gen2ui install --from `"$backup`"" }
  }
  exit 1
} finally {
  if ($portable) { try { $portable.Dispose() } catch { } }
  if ($work -and (Test-Path -LiteralPath $work)) { Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue }
}
