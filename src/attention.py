"""When to flag the app that is off screen, and when to rest the OLED."""
IDLE = 600     # seconds without keyboard or mouse input before the screen goes dark
ALERT = 300    # seconds a new event lights it again while nobody is there
NEEDS = ('approve', 'wait')
NOTABLE = NEEDS + ('done', 'error')


def other_app(page, pair, claude):
    """Name of an app that needs the user but is not on the current page, or None."""
    if page != 'claude':
        return 'CLAUDE' if claude in NEEDS else None
    waiting = [(NEEDS.index(state), name) for name, state in zip(('CHATGPT', 'CODEX'), pair) if state in NEEDS]
    return min(waiting)[1] if waiting else None


class Rest:
    def __init__(self):
        self.events = None
        self.until = 0

    def lit(self, now, idle, states):
        """False when the screen should be dark. A state that needs a look lights it for a while."""
        events = tuple(s if s in NOTABLE else None for s in states)
        old = self.events or (None,) * len(events)
        if any(new and new != before for new, before in zip(events, old)):
            self.until = now + ALERT
        self.events = events
        return idle < IDLE or now < self.until
