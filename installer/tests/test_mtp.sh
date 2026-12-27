#!/bin/bash
# The responder against the libmtp tools (mtp-tools): list, send, read back, refuse, remove.
# usage: test_mtp.sh <folder with libusb-1.0.so.0 from fake_libusb.c> <tmp> <a theme> <another theme>
LIB=$1 T=$2 A=$3 B=$4; bad=0
no() { echo "FAIL: $*"; bad=1; }
export LD_LIBRARY_PATH=$LIB GEN2_SD=$T/card
rm -rf "$T"; mkdir -p "$GEN2_SD/atmosphere" "$T/back"; echo secret > "$GEN2_SD/atmosphere/x"
mtp-detect > "$T/detect" 2>&1; grep -E "Manufacturer|Model|StorageDescription|MaxCapacity|SD Card" "$T/detect" | sort -u
mtp-folders > "$T/folders" 2>&1; grep -E "^[0-9]" "$T/folders"
grep -q "themes" "$T/folders" || { no folders; cat "$T/folders"; }
mtp-sendfile "$A" 3 > "$T/send" 2>&1 || no "send"; grep console "$T/send"
cmp "$A" "$GEN2_SD/switch/gen2/themes/$(basename "$A")" || no "the file on the card differs"
mtp-sendfile "$B" 3 > "$T/send2" 2>&1; grep console "$T/send2"
cmp "$B" "$GEN2_SD/switch/gen2/themes/$(basename "$B")" || no "the second file on the card differs"
mtp-files > "$T/files" 2>&1; grep -E "File ID|Filename|File size|Parent" "$T/files"
grep -q secret -r "$T/files" "$T/folders"; grep -q atmosphere "$T/files" "$T/folders" && no "other files are visible"
id=$(grep -B1 "$(basename "$A")" "$T/files" | sed -n 's/File ID: //p')
mtp-getfile "$id" "$T/back/a" > /dev/null 2>&1; cmp "$A" "$T/back/a" || no "read back"
head -c 5000 "$A" > "$T/cut.g2t"; mtp-sendfile "$T/cut.g2t" 3 > "$T/send3" 2>&1; grep console "$T/send3"
[ -e "$GEN2_SD/switch/gen2/themes/cut.g2t" ] && no "a damaged theme was kept"
echo hi > "$T/other.txt"; mtp-sendfile "$T/other.txt" 3 > "$T/send4" 2>&1; [ -e "$GEN2_SD/switch/gen2/themes/other.txt" ] && no "a foreign file was kept"
mtp-delfile -n "$id" 2>&1 | grep console
[ -e "$GEN2_SD/switch/gen2/themes/$(basename "$A")" ] && no "not removed"
ls "$GEN2_SD/switch/gen2/themes"
[ $bad = 0 ] && echo "all good"; exit $bad
