"""Offline tests for cross-app tags, resting the OLED and when to show the battery."""
import unittest
import support
import attention, azoth, pixels
from attention import Rest, other_app


class Tests(unittest.TestCase):
    def test_other_app(self):
        for page, pair, claude, name in [
            ('claude', ('idle', 'wait'), 'work', 'CODEX'), ('claude', ('approve', 'wait'), 'idle', 'CHATGPT'),
            ('claude', ('wait', 'approve'), 'idle', 'CODEX'), ('claude', ('done', 'work'), 'wait', None),
            ('gpt', ('idle', 'wait'), 'work', None), ('gpt', ('idle', 'idle'), 'approve', 'CLAUDE'),
            ('gpt', ('idle', 'idle'), 'done', None),
        ]:
            self.assertEqual(other_app(page, pair, claude), name)

    def test_rest(self):
        rest, away = Rest(), attention.IDLE + 1
        self.assertTrue(rest.lit(0, 0, ('idle', 'work', 'idle')))
        self.assertTrue(rest.lit(1, attention.IDLE - 1, ('idle', 'work', 'idle')))
        self.assertFalse(rest.lit(2, away, ('idle', 'work', 'work')))
        self.assertTrue(rest.lit(10, away, ('idle', 'done', 'work')))
        self.assertTrue(rest.lit(309, away, ('idle', 'done', 'work')))
        self.assertFalse(rest.lit(311, away, ('idle', 'done', 'work')))
        self.assertTrue(rest.lit(312, away, ('idle', 'done', 'approve')))
        self.assertFalse(rest.lit(613, away, ('idle', 'idle', 'approve')))
        self.assertTrue(rest.lit(614, 0, ('idle', 'idle', 'approve')))

    def test_battery_only_when_useful(self):
        for value, visible in [(None, False), ((50, True), True), ((50, False), False), ((100, True), False),
                               ((20, False), True), ((21, False), False), ((5, True), True)]:
            self.assertEqual(pixels.shown(value) is not None, visible)

    def test_frames(self):
        self.assertFalse(any(azoth.encode(pixels.dark())[4:]))
        for battery in (None, (99, True), (9, False)):
            for alert in ('CHATGPT', 'CODEX'):
                images = pixels.claude_frames('idle', battery, alert)
                self.assertEqual(len(images), 2)
                self.assertNotEqual(images[0].tobytes(), images[1].tobytes())
            images = pixels.frames(('idle', 'idle'), battery, 'CLAUDE')
            self.assertEqual(len(images), 2)
            plain = pixels.frames(('idle', 'idle'), battery)[0]
            self.assertEqual(images[0].crop((0, 12, 103, 64)).tobytes(), plain.crop((0, 12, 103, 64)).tobytes())


if __name__ == '__main__':
    unittest.main()
