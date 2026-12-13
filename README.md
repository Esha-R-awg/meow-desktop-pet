<p align="center">
  <img src="assets/banner.svg" alt="Meow: a floating desktop AI pet assistant" width="100%">
</p>

<p align="center">
  <img alt="Platform" src="https://img.shields.io/badge/platform-Windows-7c5cff?style=flat-square">
  <img alt="Python" src="https://img.shields.io/badge/python-3.10%2B-ff6fb1?style=flat-square">
  <img alt="LLM" src="https://img.shields.io/badge/LLM-local%20via%20Ollama-b48cff?style=flat-square">
  <img alt="License" src="https://img.shields.io/badge/license-MIT-green?style=flat-square">
  <img alt="Status" src="https://img.shields.io/badge/status-work%20in%20progress-orange?style=flat-square">
</p>

# Meow - a virtual pet assistant

A floating desktop assistant for Windows. A cat sits on your desktop with a chat
bubble above its head. You type what you want, and a **local language model**
(Ollama) decides which tool to use on your computer.

> Everything runs on your own machine. No cloud API is needed.

## Home view

Press **Ctrl+H** (or right-click the cat > Home view) to open her home: a cushion,
a little laptop desk, a window and a ball of yarn.

- **Working:** when you give her a task she walks to the desk, puts on her glasses and types.
- **Free time:** when the chat is hidden she chooses her own activity: napping on the
  cushion, chasing the yarn, or just sitting.
- **Play:** click the yarn to throw it. She runs after it and bats it around.
- **Decorate:** right-click > Decorate home to change the cushion, the yarn and the walls.
  Your choices are remembered.

All the artwork is original and drawn in code: the kitten in `art/art.py` (run `python art/build_assets.py` to
rebuild it) and the home scene in `meow.py`. She is built from separate parts, so she blinks, swishes her tail
and twitches her ears.

## What it can do

- **Answer questions about your PDFs.** It finds the file on any drive, searches
  its pages and answers with page numbers.
- **Work with Word and Excel.** Read, create and (after you confirm) edit files.
  Edits always make a backup first.
- **Play music and videos.** Spotify (desktop app) and YouTube.
- **Open apps and websites**, pause or skip media, change the volume.
- **Ask before risky actions.** Editing files, or opening websites after reading a
  document, needs a Yes/No from you.

## Pet moods

The cat reacts to what the assistant is doing.

| Mood | When |
|------|------|
| Awake | waiting for your next request |
| Working (glasses on) | the model is thinking or a tool is running |
| Happy | a task just finished, or you double-click the pet |
| Asleep | the chat bubbles are hidden |

## How it works

```
You type  ->  local model picks a tool  ->  Python runs it on your PC
                      ^                              |
                      +------ result goes back ------+
```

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
| Double-click | pet the cat (it gets happy) |
| Drag | move it around the screen |
| Right-click | menu (full answer, hide, quit) |
| Type `exit` | close the app (also Ctrl+Q) |

## Pet art

The kitten, icon and banner are original artwork, drawn as vector shapes in
code (see `art/`) and covered by the same MIT license as the code. The kitten is
saved as separate parts in `assets/rig/` (ears, head, eyes, tail and so on), which
the app moves to make her blink, swish her tail and twitch her ears. To rebuild
them: `pip install cairosvg pillow` then `python art/build_assets.py`.

Custom pets are on the roadmap. Please only ever use images you have the right to use.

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
| `art/` | vector source for the kitten parts, icon and banner |

## Known limits

- Windows only.
- PDF search uses keyword relevance, not embeddings, and scanned PDFs need OCR.
- Spotify playback is not verified: the app sends the track to Spotify and cannot confirm it started.
- Small local models sometimes pick the wrong tool, and replies are slow on a CPU-only laptop.
- File contents are untrusted input. Do not point it at documents you do not trust.

## Roadmap

- [x] Original animated kitten, pet moods and a home with a play area
- [ ] Bring your own pet: turn a photo into a sprite
- [ ] Voice input (push-to-talk) and spoken replies
- [ ] Test-set benchmark comparing models
- [ ] Windows installer (`.exe`) in GitHub Releases

## License

MIT, see [LICENSE](LICENSE).
