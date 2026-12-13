<p align="center">
  <img src="assets/banner.svg" alt="Meow: a floating desktop AI pet assistant" width="100%">
</p>

<h1 align="center">Meow 🐱 your tiny desktop AI pet</h1>

<p align="center">
  <b>A kitten that lives on your desktop, does your chores, and needs snacks.</b><br>
  Tell her what to do in plain English. She opens apps, plays your music, reads your PDFs and edits your Word and Excel files.
  Then she goes back to napping on her cushion.
</p>

<p align="center">
  <img alt="Platform" src="https://img.shields.io/badge/platform-Windows-7c5cff?style=for-the-badge">
  <img alt="Python" src="https://img.shields.io/badge/python-3.10%2B-ff6fb1?style=for-the-badge">
  <img alt="LLM" src="https://img.shields.io/badge/brain-local%20Ollama-b48cff?style=for-the-badge">
  <img alt="Cloud" src="https://img.shields.io/badge/cloud-none-4cc38a?style=for-the-badge">
  <img alt="License" src="https://img.shields.io/badge/license-MIT-green?style=for-the-badge">
</p>

<p align="center">
  <img src="docs/home.png" alt="Meow in her home: a furnished room with a window, shelf, rug, laptop desk and a yarn ball" width="640">
</p>

---

## ✨ Why Meow?

| | |
|---|---|
| 🧠 **Private brain** | Runs on a local model through [Ollama](https://ollama.com). Your files and chats never leave your computer. |
| 🛠️ **Real tools** | PDFs with page numbers, Word and Excel, Spotify, YouTube, apps, volume. She does things, not just chat. |
| 🐾 **A real pet** | Mood, tummy and energy bars. Feed her, play with her, buy her a crown. |
| 🎮 **A game inside** | Catch falling fish in *Fish Catch* to earn coins for the shop. |
| 🏠 **A home to decorate** | Fairy lights, a goldfish bowl, a lamp, a clock, a plant, a star poster. |
| 🔒 **Asks before risky things** | Editing a file or opening a site after reading a document needs your Yes. |

---

## 🏠 Her home

Press **Ctrl+H** (or right-click her > *Home view*) to open her home.

<table>
<tr>
<td align="center"><img src="docs/working.png" width="300"><br><b>Working</b><br>She walks to the laptop, puts on her specs and types while the model thinks.</td>
<td align="center"><img src="docs/sleep.png" width="300"><br><b>Napping</b><br>Hide the chat and she does her own thing: sleep, play with the yarn, or just sit.</td>
</tr>
</table>

- **Click the yarn** and she chases it. Sometimes she finds a coin underneath.
- **Click the food bowl** to feed her. The kibble level shows how full her tummy is.
- **Day and night**: the window shows the real time of day, and the lamp glows after dark.
- She naps more when her energy is low and plays less. Nothing bad ever happens if you are away: she just gets a little hungry.

## 🍣 Taking care of her

| Bar | Goes up when | Goes down when |
|-----|--------------|----------------|
| ❤️ **Mood** | you pet her, play, feed her, win games | time passes, or she is very hungry |
| 🍖 **Tummy** | you feed her | time passes |
| ⚡ **Energy** | she sleeps | she is awake |

**Earning coins 🪙**

- Finish a task for her: **+2**
- A daily gift the first time you start her each day: **+5**
- Win **Fish Catch**: coins equal to half your score
- Play with the yarn, and now and then she finds one
- Levelling up (she gains XP from everything above): **+5 bonus**

## 🛍️ The shop

Click **Shop**, the coin counter, or right-click > *Care and games*.

| Food | Home | Outfits |
|------|------|---------|
| Warm milk · Tasty fish · Strawberry cake | Fairy lights · Potted plant · Floor lamp · Goldfish bowl · Wall clock · Star poster | Pink bow · Flower clip · Red scarf · Party hat · Golden crown |

<p align="center">
  <img src="docs/outfits.png" alt="Meow wearing the bow, crown, flower clip and party hat" width="640">
</p>

## 🎣 Fish Catch

<table>
<tr>
<td width="55%">

Press **Play**. You have 30 seconds.

- Move the mouse (or use ← →) to catch fish.
- 🟡 gold fish are worth **3**.
- 🟢 green fish are rotten: **-2** and she makes a face.
- Catch fish in a row to build a **combo** (up to x3).
- It gets faster as time runs out.

</td>
<td><img src="docs/fishcatch.png" width="300"></td>
</tr>
</table>

---

## 💬 What she can do for you

Type any of these into her chat bubble:

```text
play Fake Love on Spotify
search YouTube for lo-fi study music
open notepad
what does chapter 3 of my networks pdf say about TCP? (she cites page numbers)
summarise the file report.docx
add a row to budget.xlsx: Rent, 5000
pause the music / volume up
```

<details>
<summary><b>Everything she can do</b></summary>

- **PDF Q&A.** Finds the file on any drive, searches its pages and answers with page numbers.
- **Word and Excel.** Read, create and (after you confirm) edit files. Edits always make a backup first.
- **Spotify and YouTube.** Play a song or search a video, pause, skip, change the volume.
- **Apps and websites.** Open programs and sites.
- **Notes and files.** Find files, keep quick notes.
- **Every action is logged** in `actions.log` so you can see what she did.

</details>

## 🧠 She remembers you

- Say **"my name is Esha"** or **"call me Esha"** and she will use it.
- Say **"remember that my exam is on Friday"** and she keeps it.
- Say **"forget everything"** and it is gone.
- Pick a **personality** in the right-click menu: *Sweet, Sassy, Calm* or *Hyper*.

Her memory lives in a small file on your computer (`~/.meow/pet.json`). Nothing is uploaded.

## 👀 Screen awareness (optional, off by default)

Turn it on from the right-click menu. She will comment on what you are doing:
a happy swish when you open YouTube, a cheer when you start coding, a reminder to stretch after
50 minutes in the same app, and a sleepy "it is really late" in the middle of the night.

**How it works, and why it is private:** she only reads the **title of the window you are using**,
for example "Lo-fi beats - YouTube". No screenshots. No window contents. Nothing is saved or sent anywhere.
Turn it off in the same menu at any time.

---

## 🚀 Quick start

> You need Windows, [Python 3.10+](https://www.python.org/downloads/) and [Ollama](https://ollama.com/download).

```powershell
# 1. get the code
git clone https://github.com/Esha-R-awg/meow-assistant.git
cd meow-assistant

# 2. install
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 3. download her brain (one time, about 2 GB)
ollama pull qwen2.5:3b

# 4. run!
python meow.py
```

Press **Ctrl+H** for her home. If she says *"I could not reach my brain"*, start Ollama first.
For smarter tool choices on a stronger laptop try `$env:ASSISTANT_MODEL="qwen2.5:7b"`.

<details>
<summary><b>Other ways to run it</b></summary>

- `python classic_ui.py` is a normal dark-mode window.
- `python assistant.py` is the command line version.

</details>

## 🎮 Controls

| Do this | And she will |
|---------|--------------|
| Click her | show or hide the chat |
| Double-click her | purr (pets her, +mood) |
| Drag her | move around your screen |
| Click the yarn | chase it |
| Click the bowl | open the food menu |
| **Ctrl+H** | open or close her home |
| Right-click | care, shop, outfit, personality, screen awareness, colours, size, quit |
| Esc | hide the chat |
| `exit` or **Ctrl+Q** | quit |

**Sizes:** Tiny, Small, Medium and Large from the right-click menu. Your choice is remembered.
**Colours:** right-click > *Decorate home* for the cushion, the yarn and the walls.

---

## 🧩 How it works

```text
You type  ->  local model picks a tool  ->  Python runs it on your PC
                    ^                               |
                    +------- result goes back ------+
```

Each ability is a plain Python function in `tools.py`. To add a skill, write a function and register it.
Risky actions go through `safety.py`, which asks you first.

<details>
<summary><b>Project layout</b></summary>

| File | What it does |
|------|--------------|
| `meow.py` | the floating pet, her home and the status bar |
| `pet.py` | mood, coins, shop items, memory and personalities |
| `shop.py` | the shop window |
| `minigame.py` | Fish Catch |
| `home_decor.py` | everything that furnishes the room |
| `awareness.py` | optional window-title reactions |
| `assistant.py` | the agent loop and system prompt |
| `tools.py` | the tools she can use |
| `pdf_tools.py` | PDF index, search and answers |
| `office_tools.py` | Word, Excel, file finder, notes |
| `safety.py` | Yes/No confirmations for risky actions |
| `classic_ui.py` | the plain dark window version |
| `art/` | vector source of the kitten, icon and banner |
| `assets/rig/` | the kitten as separate moving parts |

</details>

## 🎨 The art

Meow, her outfits, her home and the banner are **original artwork drawn in code** (see `art/`) and covered by the
same MIT license as the code. The kitten is saved as separate parts in `assets/rig/`, which the app moves
so she blinks, swishes her tail and twitches her ears. To rebuild the images:
`pip install cairosvg pillow` then `python art/build_assets.py`.

## ⚠️ Known limits

- Windows only for now.
- PDF search uses keyword relevance rather than embeddings, and scanned PDFs need OCR.
- Spotify playback cannot be verified: she sends the track to Spotify but cannot confirm it started.
- Small local models sometimes pick the wrong tool, and replies are slow on a CPU-only laptop.
- File contents are untrusted input. Do not point her at documents you do not trust.

## 🗺️ Roadmap

- [x] Local tool-using assistant (PDF, Word, Excel, Spotify, YouTube)
- [x] Original animated kitten with moods
- [x] Home view with a play area
- [x] Care meters, coins, shop, outfits and a mini-game
- [x] Memory, personalities and optional screen awareness
- [ ] Voice input and spoken replies
- [ ] Reminders
- [ ] More mini-games
- [ ] One-click Windows installer

## 📄 License

MIT. See [LICENSE](LICENSE). Made with love, and a lot of cat snacks. 🐟
