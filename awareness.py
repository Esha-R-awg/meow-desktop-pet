"""
Screen awareness, the private way.

Meow only ever looks at the TITLE of the window you are using (like "Lo-fi beats - YouTube").
No screenshots, no window contents, nothing is saved or sent anywhere. It is OFF until you
turn it on (right-click > Screen awareness), and it only works on Windows.
"""

import sys
import time

# keyword in the window title -> (what it is, things she might say)
RULES = [
    ("youtube",   "video",  ["Ooh, YouTube! Can I watch with you?", "Is that a cute cat video? Please say yes."]),
    ("netflix",   "video",  ["Movie time! Snacks?", "Netflix again? I will keep you company."]),
    ("spotify",   "music",  ["Good music taste. I am swaying!", "Spotify is on! My tail is dancing."]),
    ("visual studio code", "code", ["Coding time! I will sit quietly and watch your cursor.", "Bugs, beware. I am ready."]),
    ("pycharm",   "code",   ["Coding time! I will sit quietly and watch your cursor."]),
    ("jupyter",   "code",   ["Notebook time! Go science, go!"]),
    ("- word",     "docs",   ["Writing? I believe in you. Do not forget to save!"]),
    ("- excel",    "docs",   ["So many cells... I will count them for you. Meow."]),
    ("- powerpoint", "docs",  ["Slides! I can be your audience of one."]),
    (".pdf",      "docs",   ["Reading a PDF? Ask me about it, I can search it for you!"]),
    ("whatsapp",  "chat",   ["Someone is chatting with you! Say hi from me."]),
    ("discord",   "chat",   ["Chatting with friends? Say hi from me."]),
    ("github",    "code",   ["GitHub! Is it my repo? Is it? Is it?"]),
    ("chatgpt",   "ai",     ["Is that another AI? I am the cuter one, right?"]),
    ("claude",    "ai",     ["Is that another AI? I am the cuter one, right?"]),
    ("google chrome", "web",    ["Browsing? Let me know if you want me to search something."]),
    ("microsoft edge", "web",    ["Browsing? Let me know if you want me to search something."]),
]
NIGHT_LINE = "It is really late... do you think we should sleep? Even cats need rest."
BREAK_LINE = "You have been at this a long time. Stretch with me?"
BREAK_AFTER_MIN = 50


def foreground_title():
    """The title of the window you are using right now ('' if unknown or not on Windows)."""
    if not sys.platform.startswith("win"):
        return ""
    try:
        import ctypes
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        length = user32.GetWindowTextLengthW(hwnd)
        if not hwnd or length <= 0:
            return ""
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        return buf.value
    except Exception:
        return ""


def classify(title):
    """Returns (kind, [lines]) for a window title, or (None, [])."""
    low = title.lower()
    if not low or "meow" in low:
        return None, []
    for key, kind, lines in RULES:
        if key in low:
            return kind, lines
    return None, []


class Watcher:
    """Decides when she should say something. Call poll() every few seconds."""

    def __init__(self, title_fn=foreground_title, min_gap=120, now_fn=time.time, hour_fn=None):
        self.title_fn = title_fn
        self.min_gap = min_gap
        self.now = now_fn
        self.hour = hour_fn or (lambda: time.localtime().tm_hour)
        self.last_kind = None
        self.last_said = 0.0
        self.same_since = self.now()
        self.night_said = False
        self.break_said = False
        self._pick = 0

    def poll(self):
        """Returns something for her to say, or None."""
        now = self.now()
        kind, lines = classify(self.title_fn())
        h = self.hour()
        late = 1 <= h < 5
        if not late:
            self.night_said = False
        elif not self.night_said:               # it is the middle of the night: that comes first
            self.night_said = True
            self.last_kind, self.same_since, self.last_said = kind, now, now
            return NIGHT_LINE
        if kind != self.last_kind:
            self.last_kind = kind
            self.same_since = now
            self.break_said = False
            if kind and now - self.last_said >= self.min_gap:
                self.last_said = now
                self._pick += 1
                return lines[self._pick % len(lines)]
            return None
        if kind and not self.break_said and now - self.same_since >= BREAK_AFTER_MIN * 60:
            self.break_said = True
            return BREAK_LINE
        return None
