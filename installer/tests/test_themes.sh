#!/bin/bash
# Install, switch and remove themes on a fake SD card, and compare with builds made on this computer.
# usage: test_themes.sh <pack> <stock-romfs> <standard build> <folder with <name>.g2t and builds in <name>/> <tmp> <name> <name>
set -e
PACK=$1 STOCK=$2 STD=$3/atmosphere/contents T=$4 R=$5/sd A=$6 B=$7
BIN=${BIN:-$(dirname "$0")/../build-host}/host_install
export WHOLE=1
bad=0
no() { echo "FAIL: $*"; bad=1; }
same() {   # the build, and stock files only besides it
    ( cd "$1" && find . -type f ! -name '*.cmp' ) | while read -r f; do cmp -s "$1/$f" "$R/atmosphere/contents/$f" || echo "$f"; done > "$W/diff"
    [ -s "$W/diff" ] && { head -3 "$W/diff"; no "not the same as $1"; }
    ( cd "$R/atmosphere/contents" && find . -type f -path '*/romfs/*' ) | while read -r f; do
        [ -e "$1/$f" ] || cmp -s "$STOCK/$f" "$R/atmosphere/contents/$f" || echo "$f"; done > "$W/diff"
    [ -s "$W/diff" ] && { head -3 "$W/diff"; no "unexpected files"; }
    return 0
}
W=$5
do_() { "$BIN" "$PACK" "$STOCK" "$R" "$@" > "$W/log" 2>&1 || { cat "$W/log"; no "$*"; }; }
backups() { ls "$R/switch/gen2/backups" 2>/dev/null | wc -l; }
rm -rf "$R"; mkdir -p "$R/atmosphere/contents/0100000000001000/romfs/lyt"
echo other > "$R/atmosphere/contents/0100000000001000/romfs/lyt/Set.szs"      # another tool's file
do_ store "$T/$A.g2t"; do_ store "$T/$B.g2t"; do_ library; cat "$W/log"
printf 'G2TH broken' > "$W/broken.g2t"
"$BIN" "$PACK" "$STOCK" "$R" store "$W/broken.g2t" > /dev/null && no "a broken theme was taken"
"$BIN" "$PACK" "$STOCK" "$R" store "$T/$A.g2t" "../x.g2t" > /dev/null && no "a bad name was taken"
[ "$(ls "$R/switch/gen2/themes" | wc -l)" = 2 ] || no "library"
STAMP=1-first do_ theme "$A.g2t"; same "$T/$A/atmosphere/contents"; grep "theme now" "$W/log"
[ "$(cat "$R/switch/gen2/backups/1-first/atmosphere/contents/0100000000001000/romfs/lyt/Set.szs")" = other ] || no "first backup"
touch -d '2001-01-01' $(find "$R/atmosphere" -type f)
STAMP=2-switch do_ theme "$B.g2t"; same "$T/$B/atmosphere/contents"; grep "theme now" "$W/log"
[ "$(backups)" = 1 ] || no "a switch made a backup"
echo "files written by the switch: $(find "$R/atmosphere" -type f -newermt 2002-01-01 | wc -l) of $(find "$R/atmosphere" -type f | wc -l)"
STAMP=3-std do_ theme -; same "$STD"; grep "theme now" "$W/log"
echo changed > "$R/atmosphere/contents/0100000000001000/romfs/lyt/Set.szs"
STAMP=4-foreign do_ theme "$A.g2t"; same "$T/$A/atmosphere/contents"
[ "$(backups)" = 2 ] || no "a changed file was not backed up"
STAMP=5-part do_ theme "$A.g2t" 6
[ -e "$R/atmosphere/contents/010000000000100D" ] && no "screens that were not chosen are still there"
do_ restore 1-first
[ "$(find "$R/atmosphere" -type f ! -name fsmitm.flag)" = "$R/atmosphere/contents/0100000000001000/romfs/lyt/Set.szs" ] || no "restore"
# start-up pictures (a ready-made theme has some): only when chosen, and what was there comes back
mkdir -p "$R/bootloader"; logo="$R/bootloader/bootlogo.bmp"; echo mine > "$logo"
STAMP=6 do_ theme "$B.g2t"; [ "$(cat "$logo")" = mine ] || no "start-up pictures nobody chose"
if grep -aq SPLA "$T/$A.g2t"; then
    STAMP=7 do_ theme "$A.g2t" 41ffe; [ "$(head -c 2 "$logo")" = BM ] || no "no start-up pictures"
    STAMP=8 do_ theme "$B.g2t"; [ "$(cat "$logo")" = mine ] || no "the old start-up picture did not come back"
    STAMP=9 do_ theme "$A.g2t" 41ffe
fi
do_ uninstall
[ "$(cat "$logo")" = mine ] || no "a start-up picture is left"
[ -z "$(find "$R/atmosphere/contents" -type f)" ] || no "files left"
[ "$(ls "$R/switch/gen2/themes" | wc -l)" = 2 ] || no "the themes went too"
[ $bad = 0 ] && echo "all good"
exit $bad
