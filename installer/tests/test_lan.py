"""The app's network side (gen2ui/lan.py) against the console's (core/lan.c, run by host_lan).
usage, in the repository's folder: python installer/tests/test_lan.py <host_lan> <empty folder> <a theme.g2t> [rounds]"""
import os
import random
import socket
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
from gen2ui import lan  # noqa: E402

tool, sd, path, *more = sys.argv[1:]
with open(path, 'rb') as f:
    theme = f.read()
themes = os.path.join(sd, 'switch', 'gen2', 'themes')


def raw(data, close=True):
    """Bytes as they are; the first line of the answer."""
    with socket.create_connection(('127.0.0.1', lan.PORT), 5) as s:
        try:
            s.sendall(data)
            if close:
                s.shutdown(socket.SHUT_WR)
            return s.recv(4096).split(b'\r\n')[0]
        except OSError:
            return b''


p = subprocess.Popen([*tool.split(), sd], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
assert p.stdout.readline() == 'up\n'
log = []
assert lan.find(1, '127.0.0.1')[0]['name'] == 'Test "Switch" (network, 127.0.0.1)'
assert lan.ask('127.0.0.1')['name'] == 'Test Switch (network, 127.0.0.1)'       # quotes are left out of JSON
assert lan.send({'one.g2t': theme, 'two (2).g2t': theme}, 'lan:127.0.0.1', log.append) is False   # a space needs no escape here
assert lan.send({'one.g2t': theme, 'two.g2t': theme}, 'lan:127.0.0.1', log.append), log
assert sorted(os.listdir(themes)) == ['one.g2t', 'two.g2t']
assert open(os.path.join(themes, 'two.g2t'), 'rb').read() == theme
assert not lan.send({'bad.g2t': theme[:-9]}, 'lan:127.0.0.1', log.append)
print(log[-1])
for name in ('../../x.g2t', '..%2fx.g2t', 'x.txt', '.g2t', '/etc/x.g2t', 'a/b.g2t'):
    assert b' 400 ' in raw(b'PUT /themes/%s HTTP/1.1\r\nContent-Length: %d\r\n\r\n' % (name.encode(), len(theme)) + theme), name
assert b' 413 ' in raw(b'PUT /themes/a.g2t HTTP/1.1\r\nContent-Length: 99999999999\r\n\r\n')
assert b' 411 ' in raw(b'PUT /themes/a.g2t HTTP/1.1\r\n\r\n')
assert b' 411 ' in raw(b'PUT /themes/a.g2t HTTP/1.1\r\nContent-Length: -5\r\n\r\n')
for r in (b'GET /themes/one.g2t HTTP/1.1\r\n\r\n', b'DELETE /themes/one.g2t HTTP/1.1\r\n\r\n', b'OPTIONS / HTTP/1.1\r\n\r\n'):
    assert b' 404 ' in raw(r), r
assert raw(b'PUT /themes/cut.g2t HTTP/1.1\r\nContent-Length: %d\r\n\r\n' % len(theme) + theme[:500]) == b''
rnd, good = random.Random(5), b'PUT /themes/f.g2t HTTP/1.1\r\nHost: x\r\nContent-Length: 40\r\n\r\n' + theme[:40]
for _ in range(int(more[0]) if more else 300):                                  # damaged requests
    d = bytearray(good)
    for _ in range(rnd.randrange(1, 6)):
        k = rnd.randrange(len(d))
        d[k:k + rnd.randrange(3)] = rnd.randbytes(rnd.randrange(3))
    raw(bytes(d[:rnd.randrange(len(d) + 1)] if rnd.random() < .3 else d) + b'A' * rnd.choice((0, 0, 3000)))
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as u:
        u.sendto(rnd.randbytes(rnd.randrange(200)), ('127.0.0.1', lan.PORT))
t = time.time()                                                                 # a silent connection does not block for long
quiet = socket.create_connection(('127.0.0.1', lan.PORT))
quiet.sendall(b'PUT /th')
assert lan.send({'one.g2t': theme}, 'lan:127.0.0.1', log.append) and time.time() - t < 12
quiet.close()
assert sorted(os.listdir(themes)) == ['one.g2t', 'two.g2t'], os.listdir(themes)
p.stdin.close()
assert p.wait(5) == 0
print('all good')
