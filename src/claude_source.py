"""Claude Code status from the hook records, and which app's page to show."""
import ctypes, json, os
from ctypes import wintypes
from pathlib import Path
import win32api, win32con as wc, win32gui as gui, win32process
from claude_hook import STATE as STATE_FOLDER
from desktop_status import DISPLAY
from sources import PRIORITY

STATE = Path(STATE_FOLDER)
# Seconds without any event before a state is no longer believed.
LIMIT = {'work': 3600, 'wait': 43200, 'approve': 43200, 'done': DISPLAY, 'error': DISPLAY, 'stop': 60}
APPS = {'chatgpt.exe': 'gpt', 'codex.exe': 'gpt', 'claude.exe': 'claude'}


class Claude:
    def read(self, now):
        """Return the state of the session that most needs attention."""
        states = []
        for file in STATE.glob('*.json'):
            try:
                record = json.loads(file.read_text(encoding='utf8'))
                state = min([p['state'] for p in record['pending']] + [record['base']], key=PRIORITY.index)
                age = now - record['updated']
                if age > 86400:
                    file.unlink()
                elif age < LIMIT.get(state, 0):
                    states.append(state)
            except (OSError, ValueError, KeyError, TypeError):
                continue
        return min(states, key=PRIORITY.index, default='idle')


def owner(hwnd):
    """The page belonging to the window's program, or None."""
    try:
        pid = win32process.GetWindowThreadProcessId(hwnd)[1]
        process = win32api.OpenProcess(wc.PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        try:
            path = ctypes.create_unicode_buffer(1024)
            size = wintypes.DWORD(1024)
            ctypes.windll.kernel32.QueryFullProcessImageNameW(wintypes.HANDLE(int(process)), 0, path, ctypes.byref(size))
            return APPS.get(os.path.basename(path.value).lower())
        finally:
            process.Close()
    except Exception:  # window just closed, or a protected process
        return None


def open_pages():
    """Pages with a normal window open, most recently used first."""
    found = []
    def visit(hwnd, _):
        if gui.IsWindowVisible(hwnd) and gui.GetWindowText(hwnd):
            style = gui.GetWindowLong(hwnd, wc.GWL_EXSTYLE)
            if not style & (wc.WS_EX_TOOLWINDOW | wc.WS_EX_TOPMOST):
                page = owner(hwnd)
                if page and page not in found:
                    found.append(page)
        return True
    gui.EnumWindows(visit, None)
    return found


class Page:
    """Follow the app in front. Other windows leave the page as it is."""
    def __init__(self):
        self.page = None
        self.checked = 0
    def choose(self, front, listing):
        if front:
            self.page = front
        elif listing is not None and listing and self.page not in listing:
            self.page = listing[0]
        return self.page or 'gpt'
    def read(self, now):
        front = owner(gui.GetForegroundWindow())
        listing = None
        if not front and now - self.checked >= 3:
            self.checked = now
            listing = open_pages()
        return self.choose(front, listing)
