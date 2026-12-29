"""The start-up pictures (source/core/splash.c) on a folder as SD card: put there, changed, and what was there put back.

usage (in the repository's folder): python installer/tests/test_splash.py <host_splash> [a real package3]
"""
import base64
import hashlib
import io
import os
import random
import shutil
import subprocess
import sys
import tempfile
from struct import pack

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from PIL import Image  # noqa: E402

from gen2ui import device, splash  # noqa: E402

TOOL = os.path.abspath(sys.argv[1])
rnd = random.Random(1)
AT, SIZE, LOGO = 0x400000, 0x3C0000, 308 * 350 * 4


def photo(size):
    im = Image.frombytes('RGB', (16, 9), rnd.randbytes(16 * 9 * 3)).resize(size, Image.Resampling.BICUBIC)
    b = io.BytesIO()
    im.save(b, 'JPEG')
    im = Image.open(b).convert('RGB')                      # as it is after packing
    return im, 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()


def lz4(data):
    """Literals, and long runs of one byte as matches."""
    out, i, start = bytearray(), 0, 0

    def number(n):
        return b'\xff' * (n // 255) + bytes([n % 255])

    def put(lit, match):
        m = 0 if match is None else match - 4
        out.append(min(len(lit), 15) << 4 | min(m, 15))
        out.extend((number(len(lit) - 15) if len(lit) >= 15 else b'') + lit)
        if match is not None:
            out.extend(b'\1\0' + (number(m - 15) if m >= 15 else b''))
    while i < len(data) - 64:
        n = 1
        while i + n < len(data) - 32 and data[i + n] == data[i]:
            n += 1
        if n > 8:
            put(data[start:i + 1], n - 1)
            i += n
            start = i
        else:
            i += n
    put(data[start:], None)
    return bytes(out)


def nso(build_id, logo_at, packed, twice=False):
    """(file, the image as the loader maps it) of a program with a white logo at `logo_at` of its read-only data."""
    drawing = Image.new('RGBA', (308, 350), (0, 0, 0, 255))
    drawing.paste((255, 255, 255, 255), (60, 60, 250, 290))
    ro = bytearray(rnd.randbytes(logo_at) + drawing.tobytes() + rnd.randbytes(9000))
    if twice:
        ro += b'\7' * (-len(ro) % 4096) + drawing.tobytes() + rnd.randbytes(5000)
    segs, mem, head, body = [rnd.randbytes(0x3000), bytes(ro), rnd.randbytes(0x800)], 0, b'', b''
    image, sizes = bytearray(), []
    for s in segs:
        mem = len(image)
        stored = lz4(s) if packed else s
        head += pack('<4I', 0x100 + len(body), mem, len(s), 0)
        body += stored
        sizes.append(len(stored))
        image += s + bytes(-len(s) % 4096)
    h = b'NSO0' + bytes(8) + pack('<I', 7 if packed else 0) + head + build_id.ljust(32, b'\0') + pack('<3I', *sizes)
    return h.ljust(0x100, b'\0') + body, bytes(image), 0x3000 + logo_at


def patched(image, ips):
    """What Atmosphere's loader makes of the image (patcher_api.cpp)."""
    out, o = bytearray(image), 5
    assert ips[:5] == b'PATCH'
    while ips[o:o + 3] != b'EOF':
        to, n = int.from_bytes(ips[o:o + 3], 'big') - 0x100, int.from_bytes(ips[o + 3:o + 5], 'big')
        assert n and 0 <= to and to + n <= len(out)
        out[to:to + n] = ips[o + 5:o + 5 + n]
        o += 5 + n
    assert o + 3 == len(ips)
    return bytes(out)


class Card:
    def __init__(self, root):
        self.root = root

    def path(self, rel):
        return os.path.join(self.root, rel)

    def read(self, rel):
        with open(self.path(rel), 'rb') as f:
            return f.read()

    def write(self, rel, data):
        os.makedirs(os.path.dirname(self.path(rel)), exist_ok=True)
        with open(self.path(rel), 'wb') as f:
            f.write(data)

    def files(self):
        return {os.path.relpath(os.path.join(d, f), self.root): self.read(os.path.relpath(os.path.join(d, f), self.root))
                for d, _, names in os.walk(self.root) for f in names}

    def run(self, theme='-', *more):
        return int(subprocess.run([TOOL, self.root, theme, *more], check=True, capture_output=True, text=True).stdout)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        def theme(name, **pics):
            path = os.path.join(tmp, name + '.g2t')
            with open(path, 'wb') as f:
                f.write(device.compile_theme({'name': name, 'splash': {k: p[1] for k, p in pics.items()}}))
            return path

        def program(name, *args, **kw):
            data, image, at = nso(*args, **kw)
            path = os.path.join(tmp, name)
            with open(path, 'wb') as f:
                f.write(data)
            return path, image, at
        big, big2, logo = photo((1280, 720)), photo((1280, 720)), photo((308, 350))
        a, b = theme('a', hekate=big, atmosphere=big, logo=logo), theme('b', hekate=big2, atmosphere=big2)
        only = theme('only', hekate=big2)
        new_id = bytes(range(1, 21))
        vi, image, at = program('vi', new_id, 0x5000, True)
        if len(sys.argv) > 2:
            with open(sys.argv[2], 'rb') as f:
                package = f.read()
        else:
            package = b'PK31' + rnd.randbytes(0x800000 - 4)

        def check(card, pic, head=package):
            im = Image.open(io.BytesIO(card.read('bootloader/bootlogo.bmp')))
            assert im.size == (720, 1280) and im.convert('RGB').transpose(Image.Transpose.ROTATE_270).tobytes() == pic.tobytes()
            raw = card.read('bootloader/bootlogo.bmp')
            assert raw[28] == 32 and int.from_bytes(raw[2:6], 'little') == len(raw) and len(raw) - raw[10] < 4 << 20      # as hekate reads it
            got = card.read('atmosphere/package3')
            assert got[:AT] == head[:AT] and got[AT + SIZE:] == head[AT + SIZE:] and len(got) == 0x800000
            shown = Image.frombuffer('RGBA', (768, 1280), got[AT:AT + SIZE], 'raw', 'BGRA', 0, 1).crop((0, 0, 720, 1280))
            assert shown.convert('RGB').transpose(Image.Transpose.ROTATE_270).tobytes() == pic.tobytes()

        def card(name, own_logo=True):
            c = Card(os.path.join(tmp, name))
            c.write('atmosphere/package3', package)
            c.write('bootloader/hekate_ipl.ini', b'[config]\n')
            c.write('atmosphere/exefs_patches/other/x.ips', b'other')
            if own_logo:
                c.write('bootloader/bootlogo.bmp', b'BM the one the person had')
            return c

        for own in (True, False):                          # from one theme to the next and back to what was there
            c = card('switch%d' % own, own)
            before = c.files()
            assert c.run() == 0 and c.files() == before
            assert c.run(a, vi) == 0
            check(c, big[0])
            ips = c.read('atmosphere/exefs_patches/gen2ui/%s.ips' % new_id.hex().upper())
            want = image[:at] + logo[0].convert('RGBA').tobytes() + image[at + LOGO:]
            assert patched(image, ips) == want
            assert c.run(a, vi) == 0 and c.run(b, vi) == 0
            check(c, big2[0])
            assert not os.path.exists(c.path('atmosphere/exefs_patches/gen2ui'))
            assert c.run(only) == 0 and c.read('atmosphere/package3') == package
            assert c.run() == 0 and c.files() == before, set(c.files()) ^ set(before)

        c = card('update')                                 # a new Atmosphere and a new picture of the person's: they stay
        c.run(a, vi)
        new = b'PK31' + rnd.randbytes(0x800000 - 4)
        c.write('atmosphere/package3', new)
        c.write('bootloader/bootlogo.bmp', b'BM another')
        after = dict(c.files())
        assert c.run() == 0
        left = c.files()
        assert left == {k: v for k, v in after.items() if '/splash/' not in k and 'gen2ui' not in k}
        c.run(a, vi)
        c.run(b, vi)
        check(c, big2[0], new)
        assert c.run() == 0 and c.files() == left

        c = card('power')                                  # the power went while package3 was written
        c.run(a, vi)
        note = c.read('switch/gen2/splash/atmosphere.bin')
        half = bytearray(c.read('atmosphere/package3'))
        half[AT + 5000:AT + SIZE] = package[AT + 5000:AT + SIZE]
        c.write('atmosphere/package3', bytes(half))
        c.write('switch/gen2/splash/atmosphere.bin', note[:40] + b'\1')
        assert c.run(b, vi) == 0
        check(c, big2[0])
        assert c.run() == 0 and c.read('atmosphere/package3') == package

        kept, note = 'switch/gen2/splash/package3-splash.bin', 'switch/gen2/splash/atmosphere.bin'
        for bad in (None, b'', b'short', package[:-1], b'PK32' + package[4:]):       # package3 cannot be read: what is kept stays
            c = card('unread')
            before = c.files()
            assert c.run(a, vi) == 0
            ours, old, noted = (c.read(f) for f in ('atmosphere/package3', kept, note))
            assert old == package[AT:AT + SIZE]
            if bad is None:
                os.remove(c.path('atmosphere/package3'))
            else:
                c.write('atmosphere/package3', bad)
            now = c.files().get('atmosphere/package3')
            for th in ('-', only, b, '-'):                 # a removal, no such picture, a new one: told each time
                assert c.run(th) == 2, (bad and bad[:9], th)
                assert c.read(kept) == old and c.read(note) == noted and c.files().get('atmosphere/package3') == now
            c.write('atmosphere/package3', ours)           # it can be read again
            assert c.run() == 0 and c.files() == before
            shutil.rmtree(c.root)
        c = card('unread-new')                             # and a new Atmosphere after that keeps its own picture
        c.run(a, vi)
        os.remove(c.path('atmosphere/package3'))
        assert c.run() == 2
        c.write('atmosphere/package3', new)
        assert c.run() == 0 and c.read('atmosphere/package3') == new and not os.path.exists(c.path('switch/gen2/splash'))
        os.remove(c.path('atmosphere/package3'))           # nothing kept: no package3 is no failure
        assert c.run() == 0

        for rel, bit in ((note, 2), ('switch/gen2/splash/hekate.bin', 1), ('bootloader/bootlogo.bmp', 1)):
            c = card('unread-' + os.path.basename(rel))    # the same for the notes and for hekate's picture
            before = c.files()
            assert c.run(a, vi) == 0
            mine = c.read(rel)
            os.truncate(c.path(rel), (64 << 20) + 1)       # more than is ever loaded: it is there and cannot be read
            old = kept if bit == 2 else 'switch/gen2/splash/bootlogo.bmp'
            had = c.read(old)
            for th in (b, '-'):
                assert c.run(th) == bit, (rel, th)
                assert c.read(old) == had and os.path.getsize(c.path(rel)) == (64 << 20) + 1, rel
            c.write(rel, mine)
            assert c.run() == 0 and c.files() == before, rel

        c = card('locked')                                 # as on the console: package3 is held open, so it can only be read
        before = c.files()
        os.chmod(c.path('atmosphere/package3'), 0o444)
        assert c.run(a, vi) == 2 and c.read('atmosphere/package3') == package
        assert not os.path.exists(c.path(note)) and not os.path.exists(c.path(kept))        # nothing is left to put back
        assert c.run() == 0 and c.files() == before
        head = hashlib.sha1(package[:0x800]).digest()      # what the installers up to 1.9.0 left there: never finished
        c.write(kept, package[AT:AT + SIZE])
        c.write(note, head + rnd.randbytes(20) + b'\1')
        assert c.run() == 0 and c.files() == before
        os.chmod(c.path('atmosphere/package3'), 0o644)     # ours really is there and it is locked: told, kept for later
        assert c.run(a, vi) == 0
        os.chmod(c.path('atmosphere/package3'), 0o444)
        assert c.run() == 2 and c.read(kept) == package[AT:AT + SIZE]
        os.chmod(c.path('atmosphere/package3'), 0o644)
        assert c.run() == 0 and c.files() == before

        c = Card(os.path.join(tmp, 'bare'))                # nothing to change: told, and nothing written
        c.write('atmosphere/package3', b'short')
        before = c.files()
        assert c.run(a) == 7 and c.files() == before

        for name, args, ok in (('plain', (new_id, 0x5000, False), True), ('start', (new_id, 0, True), True),
                               ('uneven', (new_id, 0x5010, True), False), ('two', (new_id, 0x5000, True, True), False)):
            path, img, where = program(name, *args)
            c = card('find-' + name)
            assert c.run(a, path) == (0 if ok else 4), name
            if ok:
                ips = c.read('atmosphere/exefs_patches/gen2ui/%s.ips' % new_id.hex().upper())
                assert patched(img, ips)[where:where + LOGO] == logo[0].convert('RGBA').tobytes()
        known = bytes.fromhex('B259CAB3BE7CD0DDEFB2B50150EB4AA818B4AE72')
        c = card('known')
        assert c.run(a, program('k', known, 0x5010, True)[0]) == 0
        assert int.from_bytes(c.read('atmosphere/exefs_patches/gen2ui/%s.ips' % known.hex().upper())[5:8], 'big') == 1974528

        with open(vi, 'rb') as f:                          # a damaged program is refused, not followed
            good = f.read()
        c = card('damaged')
        for i in range(60):
            bad = bytearray(good[:rnd.randrange(64, len(good))] if i % 3 == 0 else good)
            for _ in range(4):
                bad[rnd.randrange(0x10, min(len(bad), 0x6C if i % 2 else len(bad)))] = rnd.randrange(256)
            path = os.path.join(tmp, 'bad')
            with open(path, 'wb') as f:
                f.write(bad)
            assert c.run(a, path) in (0, 4)
        shutil.rmtree(c.root)
    assert splash.NAMES == ('hekate', 'atmosphere', 'logo')      # SPLASH_* in theme.h
    print('all good')


main()
