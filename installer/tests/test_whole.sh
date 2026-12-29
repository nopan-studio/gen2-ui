#!/bin/bash
# Whole titles (install.h, whole_title): a title that gets a file gets all its stock files, backups
# leave the unchanged stock copies out, uninstall removes them, restore puts them back.
# usage: test_whole.sh <pack> <stock-romfs> <tmp>
set -e
PACK=$1 T=$3 R=$3/sd ST=$3/stock
B=${BIN:-$(dirname "$0")/../build-host}/host_install
rm -rf $T; mkdir -p $T $ST $R/atmosphere/contents
cp -R $2/. $ST/
P=0100000000001007/romfs/extra/Fake.bin H=0100000000001000/romfs/extra/Fake.bin
mkdir -p "$(dirname "$ST/$P")" "$(dirname "$ST/$H")"
head -c 4096 /dev/urandom > $ST/$P; cp $ST/$P $ST/$H
export WHOLE=1
$B $PACK $ST $R install > /dev/null
C=$R/atmosphere/contents
cmp -s $ST/$P $C/$P && echo "playerSelect: other stock file copied"
[ ! -e $C/$H ] && echo "HOME: not written whole"
echo x >> $C/0100000000001007/romfs/lyt/Psl.szs        # no longer ours: the next install backs up
$B $PACK $ST $R install > /dev/null
K=$R/switch/gen2/backups/20261205-000001/atmosphere/contents
[ ! -e $K/$P ] && echo "backup: stock copy left out"
[ -e $K/0100000000001007/romfs/lyt/Psl.szs ] && echo "backup: changed file kept"
$B $PACK $ST $R uninstall > /dev/null
[ ! -e $C/0100000000001007 ] && echo "uninstall: playerSelect folder removed"
$B $PACK $ST $R restore 20261205-000001 > /dev/null
cmp -s $ST/$P $C/$P && echo "restore: stock copy back"
cmp -s $K/0100000000001007/romfs/lyt/Psl.szs $C/0100000000001007/romfs/lyt/Psl.szs && echo "restore: changed file back"
$B $PACK $ST $R uninstall > /dev/null
$B $PACK $ST $R parts 6 > /dev/null                    # HOME + lock screen only
[ -e $C/010000000000081E/romfs/lyt/ColorTable ] && [ -e $C/0100000000001000/romfs/lyt/ResidentMenu.szs ] && [ ! -e $C/0100000000001000/romfs/lyt/Set.szs ] && \
    [ ! -e $C/0100000000001007 ] && echo "parts: HOME, lock screen and palette only"
# A start-up picture that cannot be put back is told and does not stop the removal; what is kept of it stays
mkdir -p $R/switch/gen2/splash; echo note > $R/switch/gen2/splash/atmosphere.bin; echo old > $R/switch/gen2/splash/package3-splash.bin
$B $PACK $ST $R uninstall > /dev/null && [ ! -e $C/0100000000001000 ] && [ -e $R/switch/gen2/splash/package3-splash.bin ] && \
    echo "uninstall: not stopped by a start-up picture"
