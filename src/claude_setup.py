"""Add or remove the Azoth Bots hooks in Claude Code's settings.json; other settings are kept.

python claude_setup.py connect | disconnect | state
"""
import json, os, shutil, sys
from pathlib import Path

MARK = '--azoth-bots'
# event: (matcher, run in the background)
EVENTS = {
    'UserPromptSubmit': (None, False),
    'PreToolUse': ('AskUserQuestion|ExitPlanMode', False),
    'PermissionRequest': (None, False),
    'PostToolBatch': (None, True),
    'SubagentStop': (None, True),
    'Stop': (None, False),
    'StopFailure': (None, False),
    'Interrupt': (None, False),
    'SessionEnd': (None, False),
}


def settings_file():
    return Path(os.environ.get('CLAUDE_CONFIG_DIR') or Path.home() / '.claude') / 'settings.json'


def command():
    """The hook program and its arguments, packaged or from source."""
    if getattr(sys, 'frozen', False):
        return str(Path(sys.executable).with_name('AzothBotsHook.exe')), [MARK]
    script = str(Path(__file__).resolve().with_name('claude_hook.py'))
    return str(Path(sys.executable).with_name('pythonw.exe')), ['-I', '-S', script, MARK]


def ours(hook):
    return isinstance(hook, dict) and MARK in (hook.get('args') or [])


def update(settings, connect):
    hooks = settings.get('hooks', {})
    for event in list(hooks):
        groups = []
        for group in hooks[event]:
            kept = [h for h in group.get('hooks', []) if not ours(h)]
            if kept or not group.get('hooks'):
                groups.append({**group, 'hooks': kept} if kept else group)
        if groups:
            hooks[event] = groups
        else:
            del hooks[event]
    if connect:
        program, args = command()
        for event, (matcher, background) in EVENTS.items():
            hook = {'type': 'command', 'command': program, 'args': args, 'timeout': 5}
            if background:
                hook['async'] = True
            hooks.setdefault(event, []).append({**({'matcher': matcher} if matcher else {}), 'hooks': [hook]})
    settings.pop('hooks', None)
    if hooks:
        settings['hooks'] = hooks
    return settings


def load():
    file = settings_file()
    text = file.read_text(encoding='utf-8-sig') if file.exists() else ''
    settings = json.loads(text) if text.strip() else {}
    if not isinstance(settings, dict) or not isinstance(settings.get('hooks', {}), dict):
        raise ValueError('%s has an unexpected format' % file)
    return settings


def state():
    """'on', 'off', or 'moved' when the hooks point to another copy of this program."""
    try:
        found = [h for groups in load().get('hooks', {}).values() for g in groups for h in g.get('hooks', []) if ours(h)]
    except (OSError, ValueError, AttributeError, TypeError):
        return 'off'
    if not found:
        return 'off'
    return 'on' if all((h.get('command'), h.get('args')) == command() for h in found) else 'moved'


def write(connect):
    settings = load()
    file = settings_file()
    file.parent.mkdir(parents=True, exist_ok=True)
    file = file.resolve()  # keep a linked settings file linked
    backup = file.with_name(file.name + '.before-azoth-bots')
    if connect and file.exists() and not backup.exists():
        shutil.copy2(file, backup)
    temp = file.with_name(file.name + '.azoth-tmp')
    temp.write_text(json.dumps(update(settings, connect), indent=2, ensure_ascii=False) + '\n', encoding='utf8')
    os.replace(temp, file)


if __name__ == '__main__':
    if sys.argv[1:] == ['state']:
        print(state())
    elif sys.argv[1:] in (['connect'], ['disconnect']):
        write(sys.argv[1] == 'connect')
        print(sys.argv[1] + 'ed:', settings_file())
    else:
        sys.exit(__doc__)
