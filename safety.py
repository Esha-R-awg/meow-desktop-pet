"""
Safety checks for Meow's tools.

Two rules:
1. Editing an EXISTING Word/Excel file always asks the user first.
2. Once Meow has read the CONTENT of a file in this session (PDF, Word, Excel),
   any tool that reaches outside (websites, searches, apps) asks first. A malicious
   document could otherwise try to talk the model into opening a link that leaks text.

The window (meow.py) or the classic UI plugs in its own Yes/No dialog with
set_confirm_handler(). In the plain command line, it asks in the terminal.
"""

from pathlib import Path

# tools that read file content: after any of these runs, the session is "tainted"
READ_TOOLS = {
    "read_pdf_preview", "read_pdf_pages", "retrieve_pdf_context", "search_pdf_content",
    "read_word", "read_excel",
}
CONFIRM_ALWAYS = {"append_to_word", "append_excel_rows", "update_excel_cell"}
CONFIRM_IF_TAINTED = {"open_website", "google_search", "play_youtube", "play_spotify", "open_app"}

TAINTED = False


def _cli_confirm(question):
    answer = input(f"\n   [confirm] {question} (y/n): ").strip().lower()
    return answer in {"y", "yes"}


_handler = _cli_confirm


def set_confirm_handler(function):
    """function(question: str) -> bool. May block until the user answers."""
    global _handler
    _handler = function


def _name(path):
    return Path(str(path or "?")).name


def describe(name, args):
    a = args or {}
    if name == "open_website":
        what = f"open the website {a.get('url', '?')}"
    elif name == "google_search":
        what = f"search Google for \"{a.get('query', '?')}\""
    elif name == "play_youtube":
        what = f"search YouTube for \"{a.get('query', '?')}\""
    elif name == "play_spotify":
        what = f"look up \"{a.get('song', '?')}\" for Spotify"
    elif name == "open_app":
        what = f"open the app \"{a.get('name', '?')}\""
    elif name == "append_to_word":
        what = f"add text to {_name(a.get('path'))} (a backup is made first)"
    elif name == "append_excel_rows":
        what = f"add rows to {_name(a.get('path'))} (a backup is made first)"
    elif name == "update_excel_cell":
        what = f"change cell {a.get('cell', '?')} in {_name(a.get('path'))} (a backup is made first)"
    else:
        what = f"run {name}"
    question = f"Shall I {what}?"
    if TAINTED and name in CONFIRM_IF_TAINTED:
        question += " I read a file earlier, so I am double-checking."
    return question


def allow(name, args):
    needs_confirm = name in CONFIRM_ALWAYS or (TAINTED and name in CONFIRM_IF_TAINTED)
    if not needs_confirm:
        return True
    try:
        return bool(_handler(describe(name, args)))
    except Exception:
        return False


def after_tool(name):
    global TAINTED
    if name in READ_TOOLS:
        TAINTED = True
