"""Send themes to Gen2 Installer over the local network (its side: installer/source/core/lan.h).

The console listens only while its "Receive themes" screen is open. It is found by a broadcast, or by the address
that screen shows. Works on every system, unlike USB (gen2ui.mtp).
"""
import http.client
import ipaddress
import json
import select
import socket
import time

PORT = 47821
ASK = b'GEN2-INSTALLER 1'
PREFIX = 'lan:'                                             # of the ids of consoles found here


class LanError(ValueError):
    pass


def _clean(name):
    return ''.join(c for c in name if c.isprintable()).strip()[:60] or 'Switch'


def _console(address, name):
    return {'id': PREFIX + address, 'name': '%s (network, %s)' % (_clean(name), address), 'ready': False, 'themes': True}


def address_of(text):
    """The checked address: IPv4, on a local network. Nothing is ever sent to another place."""
    try:
        a = ipaddress.IPv4Address(str(text).strip())
    except ValueError:
        raise LanError('That is not an address. It looks like 192.168.1.20 on the console\'s screen.') from None
    if not a.is_private or a.is_unspecified:
        raise LanError('%s is not an address in a local network.' % a)
    return str(a)


def _own_addresses():
    """A search goes out through every network of this computer: the default one can be a virtual one."""
    try:
        found = {a[4][0] for a in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)}
    except OSError:
        found = set()
    return ['', *sorted(a for a in found if not a.startswith('127.'))]


def find(wait=1.5, to='255.255.255.255'):
    """The consoles that answer within `wait` seconds, like mtp.devices()."""
    socks, found = [], {}
    try:
        for own in _own_addresses():
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            socks.append(s)
            try:
                s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                s.setblocking(False)
                s.bind((own, 0))
            except OSError:
                socks.pop().close()
        end, again = time.monotonic() + wait, 0.0
        while (now := time.monotonic()) < end:
            if now >= again:                                # a broadcast can get lost
                again = now + .5
                for s in socks:
                    try:
                        s.sendto(ASK, (to, PORT))
                    except OSError:                         # a network that is down
                        pass
            if not socks:
                break
            for s in select.select(socks, [], [], .1)[0]:
                try:
                    data, (address, _) = s.recvfrom(256)
                    if data.startswith(ASK + b' '):
                        found[address_of(address)] = data[len(ASK) + 1:].decode(errors='replace')
                except (OSError, LanError):
                    pass
    finally:
        for s in socks:
            s.close()
    return [_console(a, n) for a, n in sorted(found.items())]


def _talk(address, method, path, body=None, timeout=20):
    c = http.client.HTTPConnection(address, PORT, timeout=timeout)
    try:
        c.request(method, path, body)
        r = c.getresponse()
        return r.status, json.loads(r.read(4096))
    finally:
        c.close()


def ask(address):
    """The console at an address the person typed, like one of find()."""
    address = address_of(address)
    try:
        status, d = _talk(address, 'GET', '/', timeout=4)
        if status == 200 and d['app'] == 'gen2-installer':
            return _console(address, str(d['name']))
    except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError):
        pass
    raise LanError('Nothing answers at %s. Open "Receive themes" in Gen2 Installer and check the address it shows.' % address)


def send(themes, device, log=print):
    """Send compiled themes, {file name: bytes}, to `device` (an id). True when all arrived; the console checks each."""
    address, done = address_of(device.removeprefix(PREFIX)), 0
    for name, data in themes.items():
        log('[%d/%d] %s' % (done + 1, len(themes), name))
        try:
            status, d = _talk(address, 'PUT', '/themes/' + name, data)
        except (OSError, http.client.HTTPException, ValueError) as e:
            log('The connection was lost (%s). Keep "Receive themes" open on the console and send again.' % e)
            return False
        if status != 200:
            log('The console refused it: %s' % (d.get('error') if isinstance(d, dict) else status))
            return False
        done += 1
    log('Sent: %d theme(s), checked by the console.' % done)
    return True
