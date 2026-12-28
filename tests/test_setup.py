"""Connecting to and disconnecting from Claude Code, in a temporary settings folder."""
import json, os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import support
import claude_setup as setup, texts

OTHER = {'type': 'command', 'command': 'other-tool', 'args': ['x']}


class Tests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        env = patch.dict(os.environ, {'CLAUDE_CONFIG_DIR': folder.name})
        env.start()
        self.addCleanup(env.stop)
        self.file = Path(folder.name) / 'settings.json'

    def save(self, value):
        self.file.write_text(json.dumps(value, ensure_ascii=False), encoding='utf8')

    def load(self):
        return json.loads(self.file.read_text(encoding='utf8'))

    def test_round_trip_keeps_other_settings(self):
        before = {'model': '模型', 'hooks': {'Stop': [{'hooks': [OTHER]}], 'Notification': [{'hooks': [OTHER]}]}}
        self.save(before)
        self.assertEqual(setup.state(), 'off')
        setup.write(True)
        self.assertEqual(setup.state(), 'on')
        once = self.load()
        self.assertEqual(set(setup.EVENTS) | {'Notification'}, set(once['hooks']))
        setup.write(True)
        self.assertEqual(self.load(), once)
        setup.write(False)
        self.assertEqual(self.load(), before)
        self.assertEqual(json.loads((self.file.parent / 'settings.json.before-azoth-bots').read_text(encoding='utf8')), before)

    def test_no_settings_yet(self):
        setup.write(True)
        self.assertEqual(setup.state(), 'on')
        setup.write(False)
        self.assertEqual(self.load(), {})

    def test_moved_folder(self):
        with patch.object(setup, 'command', return_value=(r'D:\\old\\AzothBotsHook.exe', [setup.MARK])):
            setup.write(True)
        self.assertEqual(setup.state(), 'moved')
        setup.write(True)
        self.assertEqual(setup.state(), 'on')
        self.assertNotIn('old', self.file.read_text(encoding='utf8'))

    def test_unreadable_settings_are_left_alone(self):
        for text in ('{"model": ', '[]', '{"hooks": []}'):
            self.file.write_text(text, encoding='utf8')
            self.assertRaises(ValueError, setup.write, True)
            self.assertEqual(self.file.read_text(encoding='utf8'), text)

    def test_both_languages_are_complete(self):
        self.assertEqual(set(texts.EN), set(texts.ZH))
        self.assertEqual(set(texts.LABELS_EN), set(texts.LABELS_ZH))
        for words in (texts.EN, texts.ZH):
            self.assertIn('%s', words['claude_failed'])


if __name__ == '__main__':
    unittest.main()
