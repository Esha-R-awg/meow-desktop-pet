"""
Tools available to Meow. Keep the PDF tool descriptions explicit:
finding a file, retrieving its contents, and opening it are different actions.
"""

import os
import re
import subprocess
import urllib.parse
import urllib.request
import webbrowser

import pyautogui

from pdf_tools import (
    find_pdfs,
    open_pdf,
    read_pdf_preview,
    read_pdf_pages,
    search_pdf_content,
    retrieve_pdf_context,
)

from office_tools import (
    append_excel_rows,
    append_to_word,
    create_excel,
    create_word,
    find_files,
    open_file,
    open_output_folder,
    read_excel,
    read_word,
    save_note,
    update_excel_cell,
)

pyautogui.FAILSAFE = True

APP_ALIASES = {
    "spotify": "spotify:",
    "notepad": "notepad",
    "calculator": "calc",
    "paint": "mspaint",
    "chrome": "chrome",
    "edge": "msedge",
    "vscode": "code",
    "file explorer": "explorer",
    "word": "winword",
    "excel": "excel",
    "powerpoint": "powerpnt",
}


def open_app(name):
    key = name.strip().lower()
    target = APP_ALIASES.get(key, key)
    if not re.fullmatch(r"[\w .:\-]+", target):
        return {"error": "app name has invalid characters"}
    try:
        if target.endswith(":"):
            os.startfile(target)
        else:
            subprocess.Popen(["cmd", "/c", "start", "", target])
        return {"status": "launch requested", "app": name}
    except Exception as exc:
        return {"error": str(exc)}


_TRACK_RE = re.compile(
    r"open\.spotify\.com(?:/|%2[Ff])"
    r"(?:intl-[a-z\-]+(?:/|%2[Ff]))?track(?:/|%2[Ff])([A-Za-z0-9]{22})"
)


def _find_spotify_track_id(song):
    query = urllib.parse.quote("site:open.spotify.com/track " + song)
    urls = [
        "https://html.duckduckgo.com/html/?q=" + query,
        "https://www.bing.com/search?q=" + query,
    ]
    for url in urls:
        try:
            request = urllib.request.Request(
                url, headers={"User-Agent": "Mozilla/5.0"}
            )
            html = urllib.request.urlopen(request, timeout=10).read().decode(
                "utf-8", "ignore"
            )
            match = _TRACK_RE.search(html)
            if match:
                return match.group(1)
        except Exception:
            continue
    return None


def play_spotify(song):
    try:
        import spotify_ctl
        track_id = _find_spotify_track_id(song)
        if track_id:
            # Spotify only auto-plays a track link when nothing else is playing, so pause first
            spotify_ctl.prepare()
            os.startfile("spotify:track:" + track_id)
            playing, title = spotify_ctl.confirm_playing()
            if playing:
                return {"status": "playing", "now_playing": title, "song": song}
            return {
                "status": "attempted",
                "note": "Opened the track in Spotify but could not confirm it is playing.",
                "song": song,
            }
        os.startfile("spotify:search:" + urllib.parse.quote(song))
        return {
            "status": "opened search only",
            "note": "Exact track ID was not found; opened Spotify search instead.",
            "song": song,
        }
    except Exception as exc:
        return {"error": str(exc)}


def play_youtube(query):
    search_url = (
        "https://www.youtube.com/results?search_query="
        + urllib.parse.quote(query)
    )
    try:
        request = urllib.request.Request(
            search_url,
            headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "en"},
        )
        html = urllib.request.urlopen(request, timeout=10).read().decode(
            "utf-8", "ignore"
        )
        ids = re.findall(r'"videoId":"([\w-]{11})"', html)
        if ids:
            url = "https://www.youtube.com/watch?v=" + ids[0]
            webbrowser.open(url)
            return {"status": "opened first result", "url": url}
    except Exception:
        pass
    webbrowser.open(search_url)
    return {
        "status": "opened search page",
        "note": "Could not automatically select a video.",
        "url": search_url,
    }


def open_website(url):
    if not url.lower().startswith(("http://", "https://")):
        url = "https://" + url
    webbrowser.open(url)
    return {"status": "opened", "url": url}


def google_search(query):
    url = "https://www.google.com/search?q=" + urllib.parse.quote(query)
    webbrowser.open(url)
    return {"status": "opened", "url": url}


def media_control(action):
    keys = {
        "play_pause": "playpause",
        "next": "nexttrack",
        "previous": "prevtrack",
        "mute": "volumemute",
    }
    if action not in keys:
        return {"error": f"action must be one of {list(keys)}"}
    pyautogui.press(keys[action])
    return {"status": "sent", "action": action}


def change_volume(direction, steps=5):
    if direction not in ("up", "down"):
        return {"error": "direction must be 'up' or 'down'"}
    steps = max(1, min(int(steps), 25))
    pyautogui.press("volume" + direction, presses=steps)
    return {"status": "sent", "direction": direction, "steps": steps}


def _tool(name, description, properties, required):
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required,
            },
        },
    }


TOOLS = [
    _tool(
        "find_pdfs",
        "Find local PDF files by filename or folder words. Use this first when "
        "the user refers to a document without giving its full path. If several "
        "matches are plausible, ask the user to choose.",
        {
            "query": {
                "type": "string",
                "description": "Words likely to appear in the PDF filename or folder.",
            },
            "max_results": {"type": "integer"},
        },
        ["query"],
    ),
    _tool(
        "read_pdf_preview",
        "Read the first few pages of a selected PDF to identify it. This is "
        "only a preview, not enough to answer detailed questions about the whole document.",
        {
            "path": {"type": "string"},
            "pages": {"type": "integer"},
        },
        ["path"],
    ),
    _tool(
        "read_pdf_pages",
        "Read actual text from a specified page range in a selected PDF. "
        "Use when the user asks what a particular page or section says.",
        {
            "path": {"type": "string"},
            "start_page": {"type": "integer"},
            "end_page": {"type": "integer"},
        },
        ["path"],
    ),
    _tool(
        "retrieve_pdf_context",
        "IMPORTANT: Use this tool to answer a question about the CONTENT of a PDF. "
        "After identifying the correct PDF with find_pdfs, pass its exact path and "
        "the user's natural-language question. It searches across ALL text pages "
        "and returns the most relevant passages with page numbers. Do not rely "
        "only on the title or first-page preview.",
        {
            "path": {"type": "string"},
            "question": {"type": "string"},
            "max_chunks": {"type": "integer"},
        },
        ["path", "question"],
    ),
    _tool(
        "search_pdf_content",
        "Search inside PDF page text for a topic or phrase. If a document path "
        "is known, provide it to search all pages of that document. This searches "
        "document contents, not filenames.",
        {
            "query": {"type": "string"},
            "path": {"type": "string"},
            "max_results": {"type": "integer"},
        },
        ["query"],
    ),
    _tool(
        "open_pdf",
        "Open a PDF in the default PDF viewer. Only use a full path returned "
        "by find_pdfs or supplied by the user.",
        {"path": {"type": "string"}},
        ["path"],
    ),
    _tool(
        "open_app",
        "Open an installed app, e.g. spotify, notepad, calculator, chrome, edge, vscode.",
        {"name": {"type": "string"}},
        ["name"],
    ),
    _tool(
        "play_spotify",
        "Find a song and play it in the Spotify desktop app. The result says "
        "\"playing\" (with the title) when playback was confirmed.",
        {"song": {"type": "string"}},
        ["song"],
    ),
    _tool(
        "play_youtube",
        "Find and open a YouTube video.",
        {"query": {"type": "string"}},
        ["query"],
    ),
    _tool(
        "open_website",
        "Open a website in the browser.",
        {"url": {"type": "string"}},
        ["url"],
    ),
    _tool(
        "google_search",
        "Open a Google search in the browser.",
        {"query": {"type": "string"}},
        ["query"],
    ),
    _tool(
        "media_control",
        "Control current media: play_pause, next, previous, or mute.",
        {"action": {
            "type": "string",
            "enum": ["play_pause", "next", "previous", "mute"],
        }},
        ["action"],
    ),
    _tool(
        "change_volume",
        "Turn system volume up or down.",
        {
            "direction": {"type": "string", "enum": ["up", "down"]},
            "steps": {"type": "integer"},
        },
        ["direction"],
    ),
]

DISPATCH = {
    "find_pdfs": find_pdfs,
    "read_pdf_preview": read_pdf_preview,
    "read_pdf_pages": read_pdf_pages,
    "retrieve_pdf_context": retrieve_pdf_context,
    "search_pdf_content": search_pdf_content,
    "open_pdf": open_pdf,
    "open_app": open_app,
    "play_spotify": play_spotify,
    "play_youtube": play_youtube,
    "open_website": open_website,
    "google_search": google_search,
    "media_control": media_control,
    "change_volume": change_volume,
}


# ----------------------------------------------------------------------------
# Office and file tools
# ----------------------------------------------------------------------------

_ROWS = {
    "type": "array",
    "items": {"type": "array", "items": {"type": "string"}},
    "description": "A list of rows. Each row is a list of cell values. Example: [[\"Name\",\"Mark\"],[\"Asha\",\"90\"]]",
}

TOOLS += [
    _tool(
        "find_files",
        "Find Word, Excel, PowerPoint or text files on the user's drives by filename or "
        "folder words. Use this first when the user mentions such a file without a full path. "
        "If several matches are plausible, ask the user which one.",
        {
            "query": {"type": "string", "description": "Words likely in the file name."},
            "kind": {"type": "string", "enum": ["any", "word", "excel", "powerpoint", "text"]},
            "max_results": {"type": "integer"},
        },
        ["query"],
    ),
    _tool(
        "read_word",
        "Read the text of a Word (.docx) file. Use the exact path from find_files.",
        {"path": {"type": "string"}},
        ["path"],
    ),
    _tool(
        "create_word",
        "Create a NEW Word document in Meow's own folder. In content, start a line with "
        "'# ' for a heading or '- ' for a bullet. Tell the user the saved path.",
        {
            "filename": {"type": "string", "description": "File name without a folder."},
            "title": {"type": "string"},
            "content": {"type": "string", "description": "The document text, one paragraph or bullet per line."},
        },
        ["filename", "content"],
    ),
    _tool(
        "append_to_word",
        "Add text to the end of an EXISTING Word file. The user is asked to confirm and a backup is made.",
        {"path": {"type": "string"}, "text": {"type": "string"}},
        ["path", "text"],
    ),
    _tool(
        "read_excel",
        "Read the first rows of an Excel (.xlsx) or CSV file. Use the exact path from find_files.",
        {
            "path": {"type": "string"},
            "sheet": {"type": "string"},
            "max_rows": {"type": "integer"},
        },
        ["path"],
    ),
    _tool(
        "create_excel",
        "Create a NEW Excel spreadsheet in Meow's own folder. The first row is the header. "
        "Tell the user the saved path.",
        {
            "filename": {"type": "string", "description": "File name without a folder."},
            "rows": _ROWS,
            "sheet_name": {"type": "string"},
        },
        ["filename", "rows"],
    ),
    _tool(
        "append_excel_rows",
        "Add rows to the end of an EXISTING Excel file. The user is asked to confirm and a backup is made.",
        {"path": {"type": "string"}, "rows": _ROWS, "sheet": {"type": "string"}},
        ["path", "rows"],
    ),
    _tool(
        "update_excel_cell",
        "Change one cell, for example B2, in an EXISTING Excel file. The user is asked to confirm "
        "and a backup is made.",
        {
            "path": {"type": "string"},
            "cell": {"type": "string", "description": "Cell address like B2."},
            "value": {"type": "string"},
            "sheet": {"type": "string"},
        },
        ["path", "cell", "value"],
    ),
    _tool(
        "open_file",
        "Open a Word, Excel, PowerPoint, text or PDF file in its default program. "
        "Only use a full path returned by find_files or supplied by the user.",
        {"path": {"type": "string"}},
        ["path"],
    ),
    _tool(
        "save_note",
        "Save a quick text note in Meow's notes folder.",
        {"title": {"type": "string"}, "text": {"type": "string"}},
        ["title", "text"],
    ),
    _tool(
        "open_output_folder",
        "Open the folder where Meow saves the files she creates.",
        {},
        [],
    ),
]

DISPATCH.update({
    "find_files": find_files,
    "read_word": read_word,
    "create_word": create_word,
    "append_to_word": append_to_word,
    "read_excel": read_excel,
    "create_excel": create_excel,
    "append_excel_rows": append_excel_rows,
    "update_excel_cell": update_excel_cell,
    "open_file": open_file,
    "save_note": save_note,
    "open_output_folder": open_output_folder,
})


# ----------------------------------------------------------------------------
# Tool routing: a small model chooses better when it only sees the tools that
# matter. The core tools are always offered; PDF and office tools are added when
# the user's words suggest them, and stay available for the rest of the session.
# ----------------------------------------------------------------------------

TOOL_GROUPS = {
    "pdf": [
        "find_pdfs", "read_pdf_preview", "read_pdf_pages", "retrieve_pdf_context",
        "search_pdf_content", "open_pdf",
    ],
    "office": [
        "find_files", "read_word", "create_word", "append_to_word", "read_excel",
        "create_excel", "append_excel_rows", "update_excel_cell", "open_file",
        "save_note", "open_output_folder",
    ],
}

GROUP_KEYWORDS = {
    "pdf": {
        "pdf", "paper", "book", "lecture", "slides", "chapter", "page", "pages", "document",
        "assignment", "report", "article", "textbook", "material", "materials", "notes",
        "file", "files",
    },
    "office": {
        "word", "docx", "excel", "xlsx", "spreadsheet", "sheet", "csv", "table", "document",
        "doc", "notes", "note", "summary", "summarise", "summarize", "report", "write", "draft",
        "save", "file", "files", "folder", "cell", "rows", "column", "presentation", "pptx",
    },
}


def detect_groups(text):
    words = set(re.findall(r"[a-z0-9]+", str(text).lower()))
    return {group for group, keywords in GROUP_KEYWORDS.items() if words & keywords}


def tools_for(groups):
    grouped = {name for names in TOOL_GROUPS.values() for name in names}
    wanted = {name for group in groups for name in TOOL_GROUPS.get(group, [])}
    return [
        tool for tool in TOOLS
        if tool["function"]["name"] not in grouped or tool["function"]["name"] in wanted
    ]