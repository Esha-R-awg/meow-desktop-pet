<p align="center">
  <img src="assets/banner.svg" alt="Meow: a floating desktop AI pet assistant" width="100%">
</p>

<h1 align="center">Meow 🐱 your tiny desktop AI pet</h1>

<p align="center">
  <b>A kitten that lives on your desktop, does your chores, and needs snacks.</b><br>
  Tell it what to do in plain English. It opens apps, plays your music, reads your PDFs and edits your Word and Excel files.
  Then it goes back to napping on its cushion.
</p>

<p align="center">
  <img alt="Platform" src="https://img.shields.io/badge/platform-Windows-7c5cff?style=for-the-badge">
  <img alt="Python" src="https://img.shields.io/badge/python-3.10%2B-ff6fb1?style=for-the-badge">
  <img alt="LLM" src="https://img.shields.io/badge/brain-local%20Ollama-b48cff?style=for-the-badge">
  <img alt="Cloud" src="https://img.shields.io/badge/cloud-none-4cc38a?style=for-the-badge">
  <img alt="License" src="https://img.shields.io/badge/license-MIT-green?style=for-the-badge">
</p>

<p align="center">
  <b>Meow is a local AI desktop pet assistant for Windows</b>, built with Python, PySide6 and Ollama.
  Chat with a kitten that controls your PC, answers questions about your PDFs and plays with you in its own cozy room.
  No cloud, no API keys.
</p>

<p align="center">
  <a href="#-quick-start"><b>Get started</b></a> ·
  <a href="https://github.com/Sadie-R-awg/meow-desktop-pet/releases"><b>Download for Windows</b></a> ·
  <a href="#-what-meow-can-do-for-you"><b>What it can do</b></a>
</p>

<p align="center">
  <img src="docs/demo.gif" alt="Meow the desktop kitten: purring, hungry with a thought bubble, working at the laptop and sleeping on its cushion" width="640">
</p>

<p align="center"><sub>If you like it, a ⭐ on the repo helps other people find it.</sub></p>

---

## ✨ Why Meow?

| | |
|---|---|
| 🧠 **Private brain** | Runs on a local model through [Ollama](https://ollama.com). Your files and chats never leave your computer. |
| 🛠️ **Real tools** | PDFs with page numbers, Word and Excel, Spotify, YouTube, apps, volume. It does things, not just chat. |
| 🐾 **A real pet** | Mood, tummy and energy bars. Feed it, play with it, buy it a crown. |
| 🎮 **A game inside** | Catch falling fish in *Fish Catch* to earn coins for the shop. |
| 🏠 **A home to decorate** | Fairy lights, a goldfish bowl, a lamp, a clock, a plant, a star poster. |
| 🔒 **Asks before risky things** | Editing a file or opening a site after reading a document needs your Yes. |

---

## 🏠 Meow's home

Press **Ctrl+H** (or right-click it > *Home view*) to open its home.

<table>
<tr>
<td align="center"><img src="docs/working.png" width="300"><br><b>Working</b><br>It walks to the laptop, puts on its specs and types while the model thinks.</td>
<td align="center"><img src="docs/sleep.png" width="300"><br><b>Napping</b><br>Hide the chat and it does its own thing: sleep, play with the yarn, or just sit.</td>
</tr>
</table>

- **Click the yarn** and it chases it. Each click can turn up a coin, but at most one every 45 seconds.
- **Click the food bowl** to feed it. The kibble level shows how full its tummy is.
- **Day and night**: the window shows the real time of day, and the lamp glows after dark.
- **What it does on its own:** after 30 seconds without you touching anything the chat hides. In the floating view Meow then
  falls asleep until you click it. In the home view it picks something every few seconds: a nap (25 to 50 seconds at a time),
  playing with the yarn (9 to 15 seconds) or just sitting (6 to 10 seconds). It naps more when its energy is low, and
  sleeping restores about 6 energy per minute.
- Nothing bad ever happens if you are away: it just gets a little hungry.
- The speech bubble always sits above wherever Meow is standing, so it moves when Meow walks around the room.

## 🍣 Taking care of Meow

| Bar | Goes up when | Goes down when |
|-----|--------------|----------------|
| ❤️ **Mood** | you pet it, play, feed it, win games | time passes, or it is very hungry |
| 🍖 **Tummy** | you feed it | time passes |
| ⚡ **Energy** | it sleeps | it is awake (about twice as fast while it is running a task for you, and each finished task costs 3) |

**Hungry? You will see it, not read it.** There are four steps:

| Tummy | What you see |
|-------|--------------|
| below 25 | worried brows, watery eyes, and a thought bubble that cycles through chibi snacks (rice ball, fish, milk, cookie) |
| below 12 | tears run down its cheeks |
| below 4 | *hangry*: angry brows and a red anger mark, and the bubble only shows fish |
| mood below 25 | sad face and a yarn ball with a heart in the bubble |

Feed it and the smile comes back. Nothing bad ever happens, it is only a cute nudge. The snacks cycle every few seconds, they
are not tied to a particular mood (except fish when hangry).

<p align="center"><img src="docs/moods.png" alt="Meow happy, hungry, very hungry and hangry" width="760"></p>

**Earning coins 🪙**

- Finish a task for it: **+2**
- A daily gift the first time you start it each day: **+5**
- Win **Fish Catch**: coins equal to half your score
- Play with the yarn, and now and then it finds one
- Levelling up (it gains XP from everything above): **+5 bonus**

## 🛍️ The shop

Click **Shop**, the coin counter, or right-click > *Care and games*.

| Food | Home | Outfits |
|------|------|---------|
| Warm milk · Tasty fish · Strawberry cake | Fairy lights · Potted plant · Floor lamp · Goldfish bowl · Wall clock · Star poster | Pink bow · Flower clip · Red scarf · Party hat · Golden crown (one at a time) |

<p align="center">
  <img src="docs/outfits.png" alt="Meow with no outfit, then wearing the bow, flower clip, scarf, party hat and crown, one at a time" width="640">
</p>

## 🎣 Fish Catch

<table>
<tr>
<td width="55%">

Press **Play**. You have 30 seconds.

- Move the mouse (or use ← →) to catch fish.
- 🟡 gold fish are worth **3**.
- 🟢 green fish are rotten: **-2** and it makes a face.
- Catch fish in a row to build a **combo** (up to x3).
- It gets faster as time runs out.

</td>
<td><img src="docs/fishcatch.png" width="300"></td>
</tr>
</table>

---

## 🎧 Focus timer and cozy sounds

- **Focus timer:** right-click Meow > *Focus timer* and pick 10, 25 or 50 minutes. Meow sits at the laptop with you and a
  countdown appears. Finish the session for coins and XP (one coin per 5 minutes). Stop early and nothing is lost, you just
  earn nothing. A focus session only keeps Meow company, so it tires at the normal awake rate. It only drains faster while it
  is actually answering one of your requests. You can run rain or purring in the background, or ask Meow to play music.
- **Ambient sound:** right-click > *Ambient sound* for soft rain, purring or cozy chords. They are loops made from scratch
  by `art/build_sounds.py`, so there is no copyrighted music in this repo. For real lofi, ask Meow: *"play lofi beats on Spotify"*.
- **First-run setup:** if Ollama is missing, Meow opens a small window that links you to the download and fetches the model
  with a progress bar, so you never get stuck on an error.

## 💬 What Meow can do for you

Type any of these into its chat bubble:

```text
play Fake Love on Spotify
search YouTube for lo-fi study music
open notepad
what does chapter 3 of my networks pdf say about TCP? (it cites page numbers)
summarise the file report.docx
add a row to budget.xlsx: Rent, 5000
pause the music / volume up
```

<details>
<summary><b>Everything Meow can do</b></summary>

- **PDF Q&A.** Finds the file on any drive, searches its pages and answers with page numbers.
- **Word and Excel.** Read, create and (after you confirm) edit files. Edits always make a backup first.
- **Spotify and YouTube.** Play a song or search a video, pause, skip, change the volume.
- **Apps and websites.** Open programs and sites.
- **Notes and files.** Find files, keep quick notes.
- **Every action is logged** in `actions.log` so you can see what it did.

</details>

## 🧠 Meow remembers you

- Say **"my name is Sadie"** or **"call me Sadie"** and it will use it.
- Say **"remember that my exam is on Friday"** and it keeps it.
- Say **"forget everything"** and it is gone.
- Pick a **personality** in the right-click menu: *Sweet, Sassy, Calm* or *Hyper*.

Its memory lives in a small file on your computer (`~/.meow/pet.json`). Nothing is uploaded.

## 👀 Screen awareness (optional, off by default)

Turn it on from the right-click menu. It will comment on what you are doing:
a happy swish when you open YouTube, a cheer when you start coding, a reminder to stretch after
50 minutes in the same app, and a sleepy "it is really late" in the middle of the night.

**How it works, and why it is private:** it only reads the **title of the window you are using**,
for example "Lo-fi beats - YouTube". No screenshots. No window contents. Nothing is saved or sent anywhere.
Turn it off in the same menu at any time.

---

## 🚀 Quick start

> **Just want to use it?** Download `Meow-windows.zip` from [Releases](https://github.com/Esha-R-awg/meow-desktop-pet/releases), unzip it, install [Ollama](https://ollama.com/download) and open `Meow.exe`. Meow will offer to download its brain.
>
> **Want to run from source?** You need Windows, [Python 3.10+](https://www.python.org/downloads/) and [Ollama](https://ollama.com/download).

```powershell
# 1. get the code
git clone https://github.com/Esha-R-awg/meow-desktop-pet.git
cd meow-desktop-pet

# 2. install
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 3. download its brain (one time, about 2 GB)
ollama pull qwen2.5:3b

# 4. run!
python meow.py
```

Press **Ctrl+H** for its home. If it says *"I could not reach my brain"*, start Ollama first.
For smarter tool choices on a stronger laptop try `$env:ASSISTANT_MODEL="qwen2.5:7b"`.

<details>
<summary><b>Other ways to run it</b></summary>

- `python classic_ui.py` is a normal dark-mode window.
- `python assistant.py` is the command line version.

</details>

## 🎮 Controls

| Do this | And Meow will |
|---------|--------------|
| Click it | show or hide the chat |
| Double-click it | purr (pets it, +mood) |
| Drag it | move around your screen |
| Click the yarn | chase it |
| Click the bowl | open the food menu |
| **Ctrl+H** | open or close its home |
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
| `meow.py` | the floating pet, its home and the status bar |
| `pet.py` | mood, coins, shop items, memory and personalities |
| `shop.py` | the shop window |
| `minigame.py` | Fish Catch |
| `home_decor.py` | everything that furnishes the room |
| `awareness.py` | optional window-title reactions |
| `setup_check.py` | first-run Ollama and model check, with a download progress bar |
| `focus.py`, `sounds.py` | the focus timer and the ambient sound player |
| `spotify_ctl.py` | checks that Spotify really started playing (Windows) |
| `chibi.py` | the chibi snacks in Meow's thought bubble |
| `assistant.py` | the agent loop and system prompt |
| `tools.py` | the tools it can use |
| `pdf_tools.py` | PDF index, search and answers |
| `office_tools.py` | Word, Excel, file finder, notes |
| `safety.py` | Yes/No confirmations for risky actions |
| `classic_ui.py` | the plain dark window version |
| `art/` | vector source of the kitten, icon and banner |
| `assets/rig/` | the kitten as separate moving parts |

</details>

## 🎨 The art

Meow, its outfits, its home and the banner are **original artwork drawn in code** (see `art/`) and covered by the
same MIT license as the code. The kitten is saved as separate parts in `assets/rig/`, which the app moves
so it blinks, swishes its tail and twitches its ears. To rebuild the images:
`pip install cairosvg pillow` then `python art/build_assets.py`.

## ⚠️ Known limits

- Windows only for now.
- PDF search uses keyword relevance rather than embeddings, and scanned PDFs need OCR.
- Spotify playback cannot be verified: it sends the track to Spotify but cannot confirm it started.
- Small local models sometimes pick the wrong tool, and replies are slow on a CPU-only laptop.
- File contents are untrusted input. Do not point it at documents you do not trust.

## 🗺️ Roadmap

- [x] Local tool-using assistant (PDF, Word, Excel, Spotify, YouTube)
- [x] Original animated kitten with moods
- [x] Home view with a play area
- [x] Care meters, coins, shop, outfits and a mini-game
- [x] Memory, personalities and optional screen awareness
- [ ] Voice input and spoken replies
- [x] First-run Ollama setup, focus timer and ambient sounds
- [ ] Reminders
- [ ] More mini-games
- [ ] One-click Windows installer

## 📄 License

MIT. See [LICENSE](LICENSE). Made with love, and a lot of cat snacks. 🐟
