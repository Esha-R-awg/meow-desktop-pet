# Meow - a virtual pet assistant

![Platform](https://img.shields.io/badge/platform-Windows-7c5cff?style=flat-square)
![Python](https://img.shields.io/badge/python-3.10%2B-ff6fb1?style=flat-square)
![LLM](https://img.shields.io/badge/LLM-local%20via%20Ollama-b48cff?style=flat-square)
![License](https://img.shields.io/badge/license-MIT-green?style=flat-square)
![Status](https://img.shields.io/badge/status-work%20in%20progress-orange?style=flat-square)

A floating desktop assistant for Windows. A pet stands on your desktop with a
chat bubble above its head. You type what you want, and a **local language model**
(Ollama) decides which tool to use on your computer.

> Everything runs on your own machine. No cloud API is needed.

## What it can do

- **Answer questions about your PDFs.** It finds the file on any drive, searches
  its pages and answers with page numbers.
- **Work with Word and Excel.** Read, create and (after you confirm) edit files.
  Edits always make a backup first.
- **Play music and videos.** Spotify (desktop app) and YouTube.
- **Open apps and websites**, pause or skip media, change the volume.
- **Ask before risky actions.** Editing files, or opening websites after reading a
  document, needs a Yes/No from you.

## How it works

Each ability is a plain Python function in `tools.py`. Adding a new skill means
writing a function and registering it. Every action is recorded in `actions.log`.

## Quick start

1. Install [Python](https://www.python.org/downloads/) and [Ollama](https://ollama.com/download).
2. Download a model: `ollama pull qwen2.5:3b`
3. Install and run:

```powershell
pip install -r requirements.txt
python meow.py
```

Other ways to run it: `python classic_ui.py` (normal dark window) or
`python assistant.py` (command line). For better tool choices try a bigger model:
`$env:ASSISTANT_MODEL="qwen2.5:7b"`

## Controls

| Action | What it does |
|--------|--------------|
| Click the pet | show or hide the chat bubbles |
| Drag | move it around the screen |
| Double-click | change look |
| Right-click | menu (full answer, hide, quit) |
| Type `exit` | close the app (also Ctrl+Q) |

## Pet art

This repository ships only original artwork. The sprite names are listed in
`OUTFITS` at the top of `meow.py`, and the images go in `assets/sprites/` as
transparent PNGs. Without sprites a placeholder box is shown, so everything
still runs. You can use your own pictures, for example a photo of your own pet.
Please only use images you have the right to use.

## Project structure

| File | Purpose |
|------|---------|
| `meow.py` | floating pet interface (PySide6) |
| `classic_ui.py` | classic dark-mode window (CustomTkinter) |
| `assistant.py` | agent loop and system prompt |
| `tools.py` | tools and their schemas |
| `pdf_tools.py` | PDF index, search and question answering |
| `office_tools.py` | Word, Excel, file finder and notes |
| `safety.py` | confirmation prompts for risky actions |

## Known limits

- Windows only.
- PDF search uses keyword relevance, not embeddings, and scanned PDFs need OCR.
- Spotify playback is not verified: the app sends the track to Spotify and cannot confirm it started.
- Small local models sometimes pick the wrong tool, and replies are slow on a CPU-only laptop.
- File contents are untrusted input. Do not point it at documents you do not trust.

## Roadmap

- [ ] Original cat sprites and pet moods (sleeping, working, happy)
- [ ] Bring your own pet: turn a photo into a sprite
- [ ] Voice input (push-to-talk) and spoken replies
- [ ] Test-set benchmark comparing models
- [ ] Windows installer (`.exe`) in GitHub Releases

## License

MIT, see [LICENSE](LICENSE).
