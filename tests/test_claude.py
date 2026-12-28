"""Offline tests for the Claude page. Nothing is sent to the keyboard."""
import json, os, subprocess, sys, tempfile, time, unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
import support
import azoth, claude_hook, claude_source, pixels

HERE = support.SOURCE


def run(*events):
    record = {}
    for name, extra in events:
        record = claude_hook.apply(record, {'hook_event_name': name, 'cwd': r'C:\work\demo', **extra})
    return record


def shown(record, age=1):
    with tempfile.TemporaryDirectory() as tmp, patch.object(claude_source, 'STATE', Path(tmp)):
        if record:
            (Path(tmp) / 'a.json').write_text(json.dumps(record))
        return claude_source.Claude().read(record['updated'] + age if record else time.time())


BASH = {'tool_name': 'Bash', 'tool_input': {'command': 'x'}}
ASK = {'tool_name': 'AskUserQuestion', 'tool_input': {'questions': []}}


class Tests(unittest.TestCase):
    def test_turn(self):
        prompt = ('UserPromptSubmit', {})
        for events, state in [
            ([prompt], 'work'),
            ([prompt, ('PermissionRequest', BASH)], 'approve'),
            ([prompt, ('PermissionRequest', BASH), ('PostToolBatch', {})], 'work'),
            ([prompt, ('PreToolUse', ASK), ('PermissionRequest', ASK)], 'wait'),
            ([prompt, ('PreToolUse', ASK), ('PostToolBatch', {})], 'work'),
            ([prompt, ('PreToolUse', BASH)], 'work'),
            ([prompt, ('Stop', {})], 'done'),
            ([prompt, ('Stop', {'background_tasks': [{'type': 'subagent'}]})], 'work'),
            ([prompt, ('Stop', {'background_tasks': [{'type': 'shell'}]})], 'done'),
            ([prompt, ('StopFailure', {})], 'error'),
            ([prompt, ('PermissionRequest', BASH), ('Interrupt', {})], 'stop'),
            ([prompt, ('SessionEnd', {})], 'idle'),
        ]:
            with self.subTest(events=events):
                self.assertEqual(shown(run(*events)), state)

    def test_subagent(self):
        sub = {'agent_id': 'a1'}
        start = [('UserPromptSubmit', {}), ('PermissionRequest', {**BASH, **sub})]
        self.assertEqual(shown(run(*start, ('PostToolBatch', {}))), 'approve')
        self.assertEqual(shown(run(*start, ('PostToolBatch', sub))), 'work')
        self.assertEqual(shown(run(('UserPromptSubmit', {}), ('Stop', {}), ('PostToolBatch', sub))), 'done')

    def test_expiry(self):
        done = run(('UserPromptSubmit', {}), ('Stop', {}))
        self.assertEqual(shown(done, 299), 'done')
        self.assertEqual(shown(done, 301), 'idle')

    def test_most_urgent_session(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(claude_source, 'STATE', Path(tmp)):
            for name, events in [('a', [('UserPromptSubmit', {})]),
                                 ('b', [('UserPromptSubmit', {}), ('PermissionRequest', {**BASH, 'cwd': r'C:\work\two'})])]:
                (Path(tmp) / (name + '.json')).write_text(json.dumps(run(*events)))
            self.assertEqual(claude_source.Claude().read(time.time()), 'approve')

    def test_page(self):
        page = claude_source.Page()
        self.assertEqual(page.choose(None, None), 'gpt')
        for front, listing, expected in [
            (None, ['claude', 'gpt'], 'claude'), ('gpt', None, 'gpt'), (None, None, 'gpt'),
            (None, ['claude', 'gpt'], 'gpt'), (None, ['claude'], 'claude'), (None, [], 'claude'),
        ]:
            self.assertEqual(page.choose(front, listing), expected)

    def test_hook_process(self):
        """The real script: silent, exit 0, no lost updates, nothing private stored."""
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / 'claude_hook.py'
            script.write_bytes((HERE / 'claude_hook.py').read_bytes())
            def fire(data):
                pythonw = str(Path(sys.executable).with_name('pythonw.exe'))
                p = subprocess.run([pythonw, '-I', '-S', str(script)], input=data, capture_output=True,
                                   env={**os.environ, 'AZOTH_BOTS_DATA': tmp})
                self.assertEqual((p.returncode, p.stdout, p.stderr), (0, b'', b''))
            def event(**extra):
                return json.dumps({'session_id': 's/../1', 'cwd': r'C:\work\演示', **extra}).encode()
            fire(b'not json')
            fire(event(hook_event_name='UserPromptSubmit', prompt='SECRET'))
            with ThreadPoolExecutor(8) as pool:
                list(pool.map(fire, [event(hook_event_name='PermissionRequest', tool_name='Bash',
                                           tool_input={'command': 'SECRET%d' % i}) for i in range(8)]))
            file, = (Path(tmp) / 'claude-state').glob('*.json')
            text = file.read_text(encoding='utf8')
            self.assertEqual(len(json.loads(text)['pending']), 8)
            self.assertNotIn('SECRET', text)
            self.assertEqual(set(json.loads(text)), {'base', 'pending', 'updated'})
            fire(event(hook_event_name='SessionEnd'))
            self.assertFalse(file.exists())

    def test_pixels(self):
        for state in pixels.SCREEN:
            frames = pixels.claude_frames(state)
            self.assertEqual(len(azoth.encode(frames)), 2 + 6658 * len(frames))


if __name__ == '__main__':
    unittest.main(verbosity=2)
