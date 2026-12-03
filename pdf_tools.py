"""
PDF tools for Meow.

Features:
- Index local PDF paths for filename discovery.
- Read selected pages.
- Search the text of a selected PDF across all pages.
- Retrieve relevant passages for a natural-language question.

The index and extracted text stay local. Only the returned passages are sent
to the Ollama model as part of its tool-call conversation.
"""

import difflib
import json
import os
import re
import string
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from collections import Counter

from pypdf import PdfReader

BASE_DIR = Path(__file__).resolve().parent
INDEX_FILE = BASE_DIR / "pdf_index.json"
INDEX_MAX_AGE_HOURS = 12
MAX_PDF_BYTES = 150 * 1024 * 1024

SKIP_DIRS = {
    "windows", "program files", "program files (x86)", "programdata",
    "appdata", "$recycle.bin", "system volume information", "node_modules",
    ".git", "site-packages", "__pycache__", "recovery", "msocache",
    "venv", ".venv", "windowsapps",
}

STOP_WORDS = {
    "about", "after", "again", "also", "and", "are", "because", "been",
    "before", "being", "between", "both", "can", "could", "does", "doing",
    "explain", "find", "from", "give", "have", "help", "into", "just",
    "more", "most", "much", "need", "only", "please", "same", "some",
    "such", "tell", "than", "that", "the", "their", "them", "there",
    "these", "they", "this", "those", "through", "what", "when", "where",
    "which", "while", "with", "would", "your", "document", "pdf", "file",
    "according", "describe", "discuss", "define", "mention", "state",
    "write", "summarise", "summarize", "briefly", "page", "pages",
}


def _drives():
    """Return existing Windows drive roots."""
    if os.name == "nt":
        return [f"{letter}:\\" for letter in string.ascii_uppercase
                if os.path.exists(f"{letter}:\\")]
    return ["/"]


def _build_index():
    """Build a filename/path index. Does not extract PDF contents."""
    entries = []
    for drive in _drives():
        for root, dirs, files in os.walk(
            drive, topdown=True, onerror=lambda _error: None
        ):
            dirs[:] = [
                d for d in dirs
                if d.lower() not in SKIP_DIRS and not d.startswith(".")
            ]
            for filename in files:
                if not filename.lower().endswith(".pdf"):
                    continue
                path = os.path.join(root, filename)
                try:
                    stat = os.stat(path)
                    if stat.st_size <= MAX_PDF_BYTES:
                        entries.append({
                            "path": path,
                            "size": stat.st_size,
                            "mtime": stat.st_mtime,
                        })
                except OSError:
                    continue

    INDEX_FILE.write_text(
        json.dumps({"built": time.time(), "files": entries}, ensure_ascii=False),
        encoding="utf-8",
    )
    return entries


def _get_index(refresh=False):
    if not refresh and INDEX_FILE.exists():
        try:
            data = json.loads(INDEX_FILE.read_text(encoding="utf-8"))
            if time.time() - data["built"] < INDEX_MAX_AGE_HOURS * 3600:
                return data["files"]
        except (OSError, ValueError, KeyError, TypeError):
            pass

    print("   [PDF] Building local filename index. First run may take a while...")
    return _build_index()


def _tokens(text):
    return [
        token for token in re.findall(r"[a-z0-9]{2,}", str(text).lower())
        if token not in STOP_WORDS
    ]


def _score_path(query_tokens, path):
    low = path.lower()
    filename = os.path.basename(low)
    filename_hits = sum(1 for token in query_tokens if token in filename)
    path_hits = sum(1 for token in query_tokens if token in low)
    fuzzy = difflib.SequenceMatcher(
        None, " ".join(query_tokens), filename
    ).ratio()
    return filename_hits * 3 + path_hits + fuzzy


def find_pdfs(query, max_results=8, refresh_index=False):
    """Find PDFs by words in their filename or parent-folder path."""
    query_tokens = _tokens(query)
    if not query_tokens:
        return {"error": "Please provide one or more search words."}

    max_results = max(1, min(int(max_results), 15))
    index = _get_index(refresh_index)
    ranked = sorted(
        index,
        key=lambda entry: _score_path(query_tokens, entry["path"]),
        reverse=True,
    )

    matches = []
    for entry in ranked[:max_results]:
        matches.append({
            "path": entry["path"],
            "filename": os.path.basename(entry["path"]),
            "size_kb": round(entry["size"] / 1024),
            "modified": datetime.fromtimestamp(
                entry["mtime"]
            ).strftime("%Y-%m-%d"),
        })

    return {
        "indexed_pdfs": len(index),
        "matches": matches,
        "instruction": (
            "If several matches look plausible, ask the user which document "
            "they mean. Use the exact returned path for PDF reading tools."
        ),
    }


def _open_reader(path):
    """Validate and open a PDF, returning a PdfReader or an error string."""
    try:
        resolved = Path(path).expanduser().resolve(strict=True)
        if resolved.suffix.lower() != ".pdf" or not resolved.is_file():
            return None, "The supplied path is not an existing PDF file."
        if resolved.stat().st_size > MAX_PDF_BYTES:
            return None, "This PDF is larger than the 150 MB safety limit."
        return PdfReader(str(resolved)), None
    except Exception as exc:
        return None, f"Could not open PDF: {exc}"


def read_pdf_preview(path, pages=2, max_chars=5000):
    """Read the opening pages to identify a PDF."""
    reader, error = _open_reader(path)
    if error:
        return {"error": error}

    page_count = len(reader.pages)
    pages = max(1, min(int(pages), 5, page_count))
    pieces = []
    for index in range(pages):
        text = reader.pages[index].extract_text() or ""
        pieces.append(f"[PAGE {index + 1}]\n{text}")

    return {
        "filename": Path(path).name,
        "total_pages": page_count,
        "preview": "\n\n".join(pieces)[:max_chars],
    }


def read_pdf_pages(path, start_page=1, end_page=5, max_chars=12000):
    """Read a specific page range. Page numbers start at 1; maximum 20 pages."""
    reader, error = _open_reader(path)
    if error:
        return {"error": error}

    total = len(reader.pages)
    start_page = max(1, int(start_page))
    end_page = max(start_page, int(end_page))
    end_page = min(end_page, total, start_page + 19)

    if start_page > total:
        return {"error": f"This PDF has only {total} pages."}

    output = []
    for page_number in range(start_page, end_page + 1):
        text = reader.pages[page_number - 1].extract_text() or ""
        output.append(f"[PAGE {page_number}]\n{text.strip()}")

    result = "\n\n".join(output)
    return {
        "filename": Path(path).name,
        "total_pages": total,
        "pages_read": f"{start_page}-{end_page}",
        "text": result[:max_chars],
        "truncated": len(result) > max_chars,
    }


def _page_chunks(path, reader, max_chars_per_chunk=1100):
    """Split each page into readable paragraph-sized chunks."""
    chunks = []
    for page_index, page in enumerate(reader.pages):
        page_text = (page.extract_text() or "").replace("\x00", " ").strip()
        if not page_text:
            continue

        paragraphs = [
            re.sub(r"\s+", " ", part).strip()
            for part in re.split(r"\n\s*\n|\r\n", page_text)
            if part.strip()
        ]

        if not paragraphs:
            paragraphs = [re.sub(r"\s+", " ", page_text)]

        current = ""
        for paragraph in paragraphs:
            while len(paragraph) > max_chars_per_chunk:
                if current:
                    chunks.append({
                        "page": page_index + 1,
                        "text": current,
                    })
                    current = ""
                chunks.append({
                    "page": page_index + 1,
                    "text": paragraph[:max_chars_per_chunk],
                })
                paragraph = paragraph[max_chars_per_chunk:]

            if len(current) + len(paragraph) + 1 > max_chars_per_chunk:
                if current:
                    chunks.append({
                        "page": page_index + 1,
                        "text": current,
                    })
                current = paragraph
            else:
                current = (current + " " + paragraph).strip()

        if current:
            chunks.append({"page": page_index + 1, "text": current})

    return chunks


def _relevance_score(query_tokens, chunk_text, query_phrase):
    words = _tokens(chunk_text)
    counts = Counter(words)
    if not words:
        return 0.0

    unique_query = set(query_tokens)
    matched = sum(1 for token in unique_query if token in counts)
    if not matched:
        return 0.0

    # Reward coverage of the question terms, with a small frequency bonus.
    coverage = matched / max(1, len(unique_query))
    frequency = sum(min(counts[token], 3) for token in unique_query)
    phrase_bonus = 2.0 if query_phrase and query_phrase in chunk_text.lower() else 0.0
    return coverage * 10 + frequency * 0.35 + phrase_bonus


def retrieve_pdf_context(path, question, max_chunks=6):
    """
    Retrieve the most relevant passages from all text-extractable pages of
    one PDF for a natural-language question. Returns page numbers and excerpts.
    """
    reader, error = _open_reader(path)
    if error:
        return {"error": error}

    query_tokens = _tokens(question)
    if not query_tokens:
        return {"error": "Please ask a more specific question about the PDF."}

    chunks = _page_chunks(path, reader)
    if not chunks:
        return {
            "filename": Path(path).name,
            "total_pages": len(reader.pages),
            "matches": [],
            "note": (
                "No selectable text was extracted. This may be a scanned PDF "
                "and will need OCR."
            ),
        }

    query_phrase = re.sub(r"\s+", " ", question.lower()).strip()
    scored = []
    for chunk in chunks:
        score = _relevance_score(
            query_tokens, chunk["text"], query_phrase
        )
        if score > 0:
            scored.append((score, chunk))

    scored.sort(key=lambda item: item[0], reverse=True)
    max_chunks = max(1, min(int(max_chunks), 8))
    selected = []
    used_page_text = set()

    for score, chunk in scored:
        # Avoid returning multiple near-identical chunks from one page.
        key = (chunk["page"], chunk["text"][:180])
        if key in used_page_text:
            continue
        used_page_text.add(key)
        selected.append({
            "page": chunk["page"],
            "relevance_score": round(score, 2),
            "text": chunk["text"],
        })
        if len(selected) >= max_chunks:
            break

    return {
        "filename": Path(path).name,
        "total_pages": len(reader.pages),
        "question": question,
        "matches": selected,
        "note": (
            "Use only these passages as evidence. Cite their page numbers. "
            "If they do not contain the answer, say the PDF passages retrieved "
            "do not establish it; do not invent an answer."
        ),
    }


def search_pdf_content(query, path=None, max_results=8, time_budget_sec=35):
    """
    Search inside a PDF. If path is provided, search that PDF across all pages.
    If path is omitted, search indexed PDFs until the time budget is reached.
    """
    query_tokens = _tokens(query)
    if not query_tokens:
        return {"error": "Please provide a search phrase or topic."}

    if path:
        paths = [path]
    else:
        index = _get_index()
        paths = [entry["path"] for entry in index]

    started = time.time()
    results = []

    for pdf_path in paths:
        if time.time() - started > max(5, int(time_budget_sec)):
            break

        reader, error = _open_reader(pdf_path)
        if error:
            continue

        for page_index, page in enumerate(reader.pages):
            if time.time() - started > max(5, int(time_budget_sec)):
                break

            page_text = re.sub(
                r"\s+", " ", page.extract_text() or ""
            ).strip()
            if not page_text:
                continue

            score = _relevance_score(
                query_tokens, page_text, query.lower().strip()
            )
            if score > 0:
                results.append({
                    "path": str(pdf_path),
                    "filename": Path(pdf_path).name,
                    "page": page_index + 1,
                    "relevance_score": round(score, 2),
                    "excerpt": page_text[:900],
                })

        if len(results) >= max_results * 3:
            break

    results.sort(key=lambda item: item["relevance_score"], reverse=True)
    return {
        "query": query,
        "matches": results[:max(1, min(int(max_results), 15))],
        "seconds_used": round(time.time() - started, 1),
        "note": "Matches include the source PDF path and page number.",
    }


def open_pdf(path):
    """Open a PDF in the operating system's default PDF viewer."""
    reader, error = _open_reader(path)
    if error:
        return {"error": error}
    try:
        resolved = str(Path(path).expanduser().resolve())
        if sys.platform.startswith("win"):
            os.startfile(resolved)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", resolved])
        else:
            subprocess.Popen(["xdg-open", resolved])
        return {"status": "opened", "path": resolved}
    except Exception as exc:
        return {"error": str(exc)}
