"""Check what the Spotify desktop app is really doing (Windows only), so Meow can say if music started.

The Spotify window title is 'Artist - Song' while something plays, and 'Spotify Premium' / 'Spotify Free'
when nothing does. That is all this reads. Nothing is sent anywhere.
"""

import ctypes
import sys
import time

VK_MEDIA_PLAY_PAUSE = 0xB3
KEYEVENTF_KEYUP = 0x0002
_SKIP = ("gdi+", "ime", "msctf", "default")


def window_title():
    """Title of Spotify's main window, or '' when Spotify is not running (or not on Windows)."""
    if sys.platform != "win32":
        return ""
    try:
        user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
        found = []
        proc_type = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

        def visit(hwnd, _lparam):
            length = user32.GetWindowTextLengthW(hwnd)
            if length <= 0:
                return True
            buf = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buf, length + 1)
            title = buf.value
            if any(s in title.lower() for s in _SKIP):
                return True
            pid = ctypes.c_ulong()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            handle = kernel32.OpenProcess(0x1000, False, pid.value)
            if not handle:
                return True
            try:
                size = ctypes.c_ulong(520)
                path = ctypes.create_unicode_buffer(520)
                if kernel32.QueryFullProcessImageNameW(handle, 0, path, ctypes.byref(size)):
                    if path.value.lower().endswith("spotify.exe"):
                        found.append(title)
            finally:
                kernel32.CloseHandle(handle)
            return True

        user32.EnumWindows(proc_type(visit), 0)
        return found[0] if found else ""
    except Exception:
        return ""


def is_playing(title):
    return bool(title) and " - " in title and not title.lower().startswith("spotify")


def press_play_pause():
    if sys.platform != "win32":
        return
    user32 = ctypes.windll.user32
    user32.keybd_event(VK_MEDIA_PLAY_PAUSE, 0, 0, 0)
    user32.keybd_event(VK_MEDIA_PLAY_PAUSE, 0, KEYEVENTF_KEYUP, 0)


def prepare():
    """Spotify only auto-plays a track link when nothing is playing, so pause whatever is on first."""
    if is_playing(window_title()):
        press_play_pause()
        time.sleep(0.8)


def confirm_playing(wait=9.0, sleep=time.sleep, title=window_title, press=press_play_pause):
    """Wait for Spotify to start; if it only opened the page, press play once. Returns (playing, title)."""
    pressed = False
    start = time.monotonic()
    while time.monotonic() - start < wait:
        sleep(0.5)
        now = title()
        if is_playing(now):
            return True, now
        if now and not pressed and time.monotonic() - start > 3.5:    # window is up but silent
            press()
            pressed = True
    return False, title()
