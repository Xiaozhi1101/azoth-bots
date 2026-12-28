"""Claude Code hook: record this session's state for the keyboard screen.

Reads one hook event on stdin and updates ~/.azoth-bots/claude-state/<session>.json.
Stores only a state name and tool-call hashes, never prompts, replies or paths.
Always exits 0 and prints nothing, so it can never block or steer Claude Code.
"""
import hashlib, json, msvcrt, os, sys, time

# Not under AppData: the Claude desktop app is a packaged app, so Windows would redirect
# what its hooks write there to a private copy that the tray program cannot see.
DATA = os.environ.get('AZOTH_BOTS_DATA') or os.path.join(os.path.expanduser('~'), '.azoth-bots')
STATE = os.path.join(DATA, 'claude-state')
ASKING = ('AskUserQuestion', 'ExitPlanMode')
RESUMES = ('subagent', 'workflow')  # background work that wakes Claude again


def digest(text):
    return hashlib.sha256(text.encode('utf8')).hexdigest()[:16]


def apply(record, event):
    """Return the new record, or None when the session is over."""
    name = event.get('hook_event_name')
    agent = event.get('agent_id') or ''
    base = record.get('base', 'idle')
    pending = list(record.get('pending', []))
    if name == 'SessionEnd':
        return None
    if name == 'UserPromptSubmit':
        base, pending = 'work', [p for p in pending if p['agent']]
    elif name in ('PreToolUse', 'PermissionRequest'):
        tool = event.get('tool_name', '')
        if name == 'PermissionRequest' or tool in ASKING:
            # The answers are added to an asking tool's input, so only its name is a stable key.
            key = tool if tool in ASKING else digest(tool + json.dumps(event.get('tool_input'), sort_keys=True))
            item = {'key': key, 'agent': agent, 'state': 'wait' if tool in ASKING else 'approve'}
            if item not in pending:
                pending.append(item)
    elif name in ('PostToolBatch', 'SubagentStop'):
        pending = [p for p in pending if p['agent'] != agent]
        if not agent:
            base = 'work'
    elif name in ('Stop', 'StopFailure', 'Interrupt'):
        pending = [p for p in pending if p['agent']]
        base = {'Stop': 'done', 'StopFailure': 'error', 'Interrupt': 'stop'}[name]
        if name == 'Stop' and any(t.get('type') in RESUMES for t in event.get('background_tasks') or []):
            base = 'work'
    else:
        return record
    return {'base': base, 'pending': pending, 'updated': time.time()}


def locked(handle):
    until = time.monotonic() + 1.5
    while True:
        try:
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            return True
        except OSError:
            if time.monotonic() > until:
                return False
            time.sleep(.01)


def replace(source, target):
    for attempt in range(20):  # the monitor may be reading the file at this instant
        try:
            return os.replace(source, target)
        except PermissionError:
            time.sleep(.01)


def main():
    event = json.loads(sys.stdin.buffer.read())
    os.makedirs(STATE, exist_ok=True)
    path = os.path.join(STATE, digest(event['session_id']) + '.json')
    with open(os.path.join(STATE, 'lock'), 'a+b') as lock:
        lock.seek(0)
        if not locked(lock):
            return
        try:
            try:
                with open(path, encoding='utf8') as f:
                    record = json.load(f)
            except (OSError, ValueError):
                record = {}
            record = apply(record, event)
            if record is None:
                if os.path.exists(path):
                    os.remove(path)
            elif record:
                with open(path + '.tmp', 'w', encoding='utf8') as f:
                    json.dump(record, f)
                replace(path + '.tmp', path)
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


if __name__ == '__main__':
    try:
        main()
    except Exception:
        pass
    os._exit(0)
