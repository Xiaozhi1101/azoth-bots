"""Offline battery tests. Nothing is sent to the keyboard."""
import unittest
from unittest.mock import patch
import support
import azoth, pixels

USB, RADIO = azoth.Endpoint(b'usb'), azoth.Endpoint(b'omni', True)


class Tests(unittest.TestCase):
    def setUp(self):
        self.battery, self.reads, self.reply = azoth.Battery(), 0, (48, 1)
        test = self
        class HID:
            def open_path(self, path): pass
            def close(self): pass
            def write(self, data):
                self.radio = data[0] == 2
                test.reads += 1
                return len(data)
            def read(self, length, timeout):
                percent, charging = test.reply
                body = bytes([0x12, 1, 0, 0, 0, percent, 2, 1, charging, 20])
                return (b'\x02' if self.radio else b'') + body
        patcher = patch.object(azoth.hid, 'device', HID)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_wired(self):
        self.assertTrue(self.battery.update(USB, 100, False))
        self.assertEqual(self.battery.value, (48, True))
        self.assertFalse(self.battery.update(USB, 159, True))
        self.assertEqual(self.reads, 1)
        self.reply = (49, 1)
        self.assertTrue(self.battery.update(USB, 161, False))

    def test_wireless_is_quiet_when_away(self):
        self.reply = (47, 0)
        self.assertTrue(self.battery.update(RADIO, 100, False))
        self.reply = (46, 0)
        self.assertFalse(self.battery.update(RADIO, 390, True))
        self.assertFalse(self.battery.update(RADIO, 900, False))
        self.assertEqual(self.reads, 1)
        self.assertTrue(self.battery.update(RADIO, 901, True))
        self.assertEqual(self.battery.value, (46, False))

    def test_link_change_reads_at_once(self):
        self.battery.update(USB, 100, True)
        self.reply = (48, 0)
        self.assertTrue(self.battery.update(RADIO, 101, False))
        self.assertEqual(self.battery.value, (48, False))

    def test_no_keyboard_keeps_last_value_and_retries(self):
        self.battery.update(USB, 100, True)
        self.reply = (0, 0)
        self.assertFalse(self.battery.update(RADIO, 101, True))
        self.assertEqual(self.battery.value, (48, True))
        self.reply = (48, 0)
        self.assertFalse(self.battery.update(RADIO, 105, True))
        self.assertTrue(self.battery.update(RADIO, 108, True))

    def test_flicker(self):
        self.battery.update(USB, 100, True)
        self.reply = (47, 1)
        self.assertFalse(self.battery.update(USB, 161, True))
        self.assertEqual(self.battery.value, (48, True))

    def test_header_does_not_overlap(self):
        for percent in (1, 48, 100):
            for charging in (False, True):
                value = (percent, charging)
                plain, shown = pixels.screen(('idle', 'idle'), 0), pixels.screen(('idle', 'idle'), 0, value)
                left = 207 - 6 * len('%d%%' % percent if percent < 100 else '100') - 16
                self.assertGreater(left, 108 + 12 * 5)
                self.assertEqual(plain.crop((0, 11, 208, 64)).tobytes(), shown.crop((0, 11, 208, 64)).tobytes())
                self.assertEqual(pixels.claude_screen('work', 0).crop((0, 11, 208, 64)).tobytes(),
                                 pixels.claude_screen('work', 0, value).crop((0, 11, 208, 64)).tobytes())


if __name__ == '__main__':
    unittest.main()
