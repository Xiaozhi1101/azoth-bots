"""ROG Azoth USB and Omni. Protocol: github.com/albzO/OpenAzoth/blob/main/docs/PROTOCOL.md"""
import struct
import time
from contextlib import contextmanager
from dataclasses import dataclass

import hid


@dataclass(frozen=True)
class Endpoint:
    path: bytes
    radio: bool = False

    @property
    def label(self):
        return '2.4G' if self.radio else 'USB'

    @property
    def chunk(self):
        return 59 if self.radio else 60

    @property
    def report_id(self):
        return 2 if self.radio else 0


def select_endpoint():
    """Prefer the keyboard and never open the Omni mouse/standard HID interfaces."""
    for pid, interface, name in ((0x1a83, 1, 'ROG AZOTH'), (0x1ace, 2, 'ROG OMNI RECEIVER')):
        paths = [dev['path'] for dev in hid.enumerate(0x0b05, pid)
                 if dev['usage_page'] == 0xff00 and dev['usage'] == 1
                 and dev['interface_number'] == interface and dev['product_string'] == name]
        if len(paths) > 1:
            raise OSError('More than one matching ' + name)
        if paths:
            return Endpoint(paths[0], pid == 0x1ace)
    return None


def device_path():
    endpoint = select_endpoint()
    if not endpoint:
        raise OSError('No Azoth USB or Omni receiver')
    return endpoint.path


class NoAck(OSError):
    pass


class Link:
    def __init__(self, handle, endpoint):
        self.handle = handle
        self.endpoint = endpoint

    def send(self, data, timeout=None):
        ep = self.endpoint
        payload_size = ep.chunk + 4
        if not 2 <= len(data) <= payload_size:
            raise ValueError('Invalid report length')
        report = bytes([ep.report_id]) + data.ljust(payload_size, b'\0')
        if self.handle.write(report) != len(report):
            raise OSError('HID output failed')
        expect = data[:4] if data[:2] == b'\x61\x02' else data[:2]
        until = time.monotonic() + (timeout or (1.6 if ep.radio else 1.1))
        while time.monotonic() < until:
            reply = bytes(self.handle.read(65, 160))
            if ep.radio:
                if reply[:1] != bytes([ep.report_id]):
                    continue
                reply = reply[1:]
            if reply.startswith(expect):
                return reply
        raise NoAck('No matching %s ACK: %s' % (ep.label, expect.hex()))

    def send_chunk(self, data):
        # An ACK can get lost over the air. The chunk carries its own index, so resend just that one.
        for attempt in range(3):
            try:
                return self.send(data, .6)
            except NoAck:
                if attempt == 2:
                    raise

    def check_keyboard(self):
        # The receiver answers even with no active keyboard. Its own firmware is
        # in ver1, whereas ver2 and the profile count belong to the keyboard.
        info = self.send(b'\x12\0')
        if self.endpoint.radio:
            if len(info) < 15 or not any(info[11:15]):
                raise OSError('Omni online, waiting for 2.4G keyboard')
            if info[8] != 6 or info[13] != 4:
                raise OSError('Unrecognized Omni keyboard profile or firmware')
        return info


@contextmanager
def connection(endpoint=None):
    ep = endpoint or select_endpoint()
    if not ep:
        raise OSError('No Azoth USB or Omni receiver')
    handle = hid.device()
    handle.open_path(ep.path)
    try:
        yield Link(handle, ep)
    finally:
        handle.close()


def send(link, data):
    return link.send(data)


def encode(frames, delay=440):
    if not 1 <= len(frames) <= 4:
        raise ValueError('Invalid frame count')
    result = bytearray(struct.pack('<H', len(frames))+struct.pack('<H', delay)*len(frames))
    for im in frames:
        if im.size != (208,64) or im.mode != 'L':
            raise ValueError('Expected 208 x 64 grayscale')
        buf = im.tobytes()
        result.extend((lo>>4)|(hi&240) for lo,hi in zip(buf[::2],buf[1::2]))
    return bytes(result)


def upload(frames, delay=440, endpoint=None):
    data = encode(frames, delay)
    start = time.monotonic()
    with connection(endpoint) as link:
        if link.endpoint.radio:
            link.check_keyboard()
        chunk = link.endpoint.chunk
        n = (len(data) + chunk - 1) // chunk
        link.send(b'\x61\x01\0\0' + struct.pack('<I', n))
        for i in range(n):
            link.send_chunk(b'\x61\x02' + struct.pack('<H',n-i-1) + data[chunk*i:chunk*(i+1)])
        link.send(b'\x61\x03\0\0')
    return '%s %s ACKs, %.2fs' % (link.endpoint.label, n+2, time.monotonic()-start)


class Battery:
    """Charge as (percent, charging). Read rarely: radio traffic could keep the keyboard awake."""
    def __init__(self):
        self.value = None
        self.endpoint = None
        self.due = 0

    def update(self, endpoint, now, active):
        """Read when due; return True if the value to show changed."""
        fresh = endpoint != self.endpoint
        if fresh:
            self.endpoint, self.due = endpoint, 0
        if now < self.due or (endpoint.radio and self.due and not active):
            return False
        self.due = now + (300 if endpoint.radio else 60)
        try:
            with connection(endpoint) as link:
                reply = link.send(b'\x12\x01')
        except OSError:
            reply = b''
        if len(reply) < 9 or not 1 <= reply[5] <= 100:  # asleep, or the receiver has no keyboard yet
            if fresh or self.value is None:
                self.due, self.endpoint = now + 6, endpoint
            return False
        value = reply[5], reply[8] == 1
        old, self.value = self.value, value
        if old and old[1] == value[1] and old[0] - value[0] == (1 if value[1] else -1):
            self.value = old  # one-point flicker against the direction of charge
        return self.value != old


def preset():
    with connection() as link:
        if link.endpoint.radio:
            link.check_keyboard()
        link.send(b'\x61\x00\x00\x00\x00')


if __name__ == '__main__':
    with connection() as link:
        info = link.check_keyboard()
        print(link.endpoint.label,'FW', (info[11:15] if link.endpoint.radio else info[4:8]).hex(),
              'OLED info',link.send(b'\x21\0')[:12].hex())
