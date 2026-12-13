"""
Meow - a floating desktop assistant (PySide6).

No window frame, no rectangle: just Meow standing on your desktop with a
chat bubble above her head. Type into the purple bubble to give her a command.

Run:  python meow.py

Controls
  click Meow ........ show / hide the chat bubbles
  drag Meow ......... move her anywhere on the screen
  double-click ...... pet her
  click the yarn .... throw it, she chases it (home view)
  Ctrl+H ............ show / hide her home (cushion, laptop desk, yarn ball)
  home view buttons . Feed, Pet, Shop and Play (fish-catching game); the bowl feeds her too
  right-click ....... menu (care, shop, outfits, personality, screen awareness, colours, size, quit)
  Esc ............... hide the chat bubbles
  type exit / quit .. close Meow (also Ctrl+Q, or Ctrl+C in the terminal)
"""

import math
import random
import signal
import sys
import threading
import time
from pathlib import Path

from PySide6.QtCore import QPointF, QRect, QRectF, QSettings, Qt, QThread, QTimer, Signal
from PySide6.QtGui import (QAction, QActionGroup, QColor, QFont, QFontMetrics, QIcon, QKeySequence,
                           QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QRadialGradient, QShortcut)
from PySide6.QtWidgets import (QApplication, QDialog, QHBoxLayout, QLabel, QLineEdit, QMenu,
                               QPushButton, QSystemTrayIcon, QTextEdit, QVBoxLayout, QWidget)

import awareness
import chibi
import focus as focusmod
import pet as petmod
import setup_check
import safety
from assistant import MODEL, SYSTEM_PROMPT, run_agent, trim
from home_decor import draw_floor, draw_wall
from minigame import GameDialog
from shop import ShopDialog
from sounds import SOUNDS, Ambient

# ----------------------------------------------------------------------------
# Settings you can change
# ----------------------------------------------------------------------------
BASE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
RIG = BASE / "assets" / "rig"            # the kitten, as separate parts that move
ICON = BASE / "assets" / "icon.png"

WIN_W = 340                 # window width in pixels
SIZES = {"Tiny": 110, "Small": 150, "Medium": 200, "Large": 300}   # cat height in pixels
DEFAULT_SIZE = "Small"      # right-click the cat > Size to change it (it is remembered)
BOB = 5                     # how far she floats up and down
PARTS = ["tail", "body", "collar", "ear_l", "ear_r", "head", "eyes_open", "eyes_focus", "eyes_wide",
         "eyes_happy", "eyes_closed", "mouth_w", "mouth_open", "mouth_o", "glasses", "hearts", "zzz",
         "eyes_sad", "eyes_cry", "eyes_angry", "mouth_frown", "mouth_grr", "tears", "vein",
         "acc_bow", "acc_crown", "acc_flower", "acc_hat", "acc_scarf"]
FRAME_MS, FRAME_IDLE_MS, FRAME_SLEEP_MS, FRAME_HIDDEN_MS = 33, 50, 100, 400   # animation speeds (cheaper when calm)
HOME_CAT = 1.0              # in home view the cat is this fraction of the chosen size
HAPPY_MS = 3500             # how long the pet stays happy after finishing a task
GREETING = "What would you like me to do?"
PLACEHOLDER = "Type here and press Enter (type exit to close)"
EXIT_WORDS = {"exit", "quit", "bye", "goodbye", "close"}
IDLE_HIDE_MS = 30000        # chat bubbles hide after this much quiet time

PERSONA = (
    "\nPersona: you are Meow, a friendly, calm and playful cat who works as "
    "the user's personal assistant. Keep replies brief, but give a complete, well-organised "
    "answer when the user asks you to explain, summarise or answer a question about a document."
)
MENU_STYLE = (
    "QMenu { background: #1c1426; color: #f6ecfa; border: 1px solid #d63384; padding: 4px; }"
    "QMenu::item { padding: 6px 22px; }"
    "QMenu::item:selected { background: #52225a; }"
    "QMenu::item:disabled { color: #8c7aa6; }"
)
MAX_BUBBLE_CHARS = 380      # longer answers are shortened in the bubble; right-click > Show full answer


# ----------------------------------------------------------------------------
# Background worker so the window never freezes while the agent thinks
# ----------------------------------------------------------------------------
class Worker(QThread):
    done = Signal(str)

    def __init__(self, messages):
        super().__init__()
        self.messages = messages

    def run(self):
        try:
            reply = run_agent(self.messages)
        except Exception as e:
            reply = f"I could not reach my brain. Is Ollama running? ({e})"
        self.done.emit(reply or "Done.")


# ----------------------------------------------------------------------------
# A speech bubble drawn by hand (rounded box, optional little tail)
# ----------------------------------------------------------------------------
class Bubble(QWidget):
    PAD = 12

    def __init__(self, width, bg, border, fg, tail=0, tail_x=44):
        super().__init__()
        self.setFixedWidth(width)
        self.bg, self.border, self.fg = QColor(*bg), QColor(*border), QColor(*fg)
        self.tail, self.tail_x = tail, tail_x
        self.full = ""
        self.shown = ""
        self.setFont(QFont("Segoe UI", 10))
        self.setAttribute(Qt.WA_TransparentForMouseEvents)   # lets dragging pass through

    def set_text(self, text, reveal=False):
        self.full = text
        self.shown = "" if reveal else text
        fm = QFontMetrics(self.font())
        box = fm.boundingRect(QRect(0, 0, self.width() - 2 * self.PAD, 10000),
                              Qt.TextWordWrap, text)
        self.setFixedHeight(box.height() + 2 * self.PAD + self.tail + 2)
        self.update()

    def reveal_more(self, n=1):
        """Typing effect. Returns True when the whole text is visible."""
        self.shown = self.full[: len(self.shown) + n]
        self.update()
        return len(self.shown) >= len(self.full)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        body = QRectF(1, 1, self.width() - 2, self.height() - self.tail - 2)
        path = QPainterPath()
        path.addRoundedRect(body, 16, 16)
        if self.tail:
            tail = QPainterPath()
            tail.moveTo(self.tail_x, body.bottom() - 1)
            tail.lineTo(self.tail_x + 9, body.bottom() + self.tail)
            tail.lineTo(self.tail_x + 22, body.bottom() - 1)
            tail.closeSubpath()
            path = path.united(tail)
        p.setPen(QPen(self.border, 1.5))
        p.setBrush(self.bg)
        p.drawPath(path)
        p.setPen(self.fg)
        p.drawText(body.adjusted(self.PAD, self.PAD, -self.PAD, -self.PAD),
                   Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap, self.shown)


# ----------------------------------------------------------------------------
# The character. In compact mode she just floats. In home mode she lives in a
# little room with a cushion, a laptop desk and a ball of yarn (all drawn in code).
# ----------------------------------------------------------------------------
HEAD_PIVOT = (300, 505)         # where her head turns (design coordinates of the 600x720 parts)
TAIL_PIVOT = (410, 680)
EAR_PIVOT = {"ear_l": (175, 235), "ear_r": (425, 235)}

# Choices in the right-click > Home menu (name -> colour)
PALETTE = {
    "cushion": {"Pink": "#ff9fbd", "Lavender": "#b9a6d6", "Mint": "#8fd9b6", "Sky": "#8ec9f2"},
    "furball": {"Yellow": "#ffd45a", "Pink": "#ff7fae", "Blue": "#6fb7ff", "Orange": "#ff9a52"},
    "wall": {"Cream": ("#fff4e6", "#f6e3d3"), "Lavender": ("#efe6fb", "#ddd0f2"),
             "Mint": ("#e6f7ef", "#d0ecdf"), "Night": ("#3b2d5c", "#2a1f45")},
}
DEFAULT_STYLE = {"cushion": "Pink", "furball": "Yellow", "wall": "Cream"}
OUTLINE = QColor("#6b5a8a")


def _clamp(value, low, high):
    return max(low, min(high, value))


class Sprite(QWidget):
    changed = Signal()                  # she moved on to a new activity

    def __init__(self):
        super().__init__()
        self.h = SIZES[DEFAULT_SIZE]
        self.home = False
        self.name = None
        self.activity = "idle"
        self.style = dict(DEFAULT_STYLE)
        self.auto = False               # may she choose her own activities?
        self.play_until = 0.0
        self._next_bat = 0.0
        self.t = 0.0
        self.walk_phase = 0.0
        self.walking = False
        self._side = 1
        self.lift = 0.0                 # how far she is raised (sitting on the cushion)
        self.type_pos = 0.0
        self.clock = 0.0                # seconds, drives every little animation
        self._last_tick = time.monotonic()
        self.throttle = False           # True while a big dialog (the game) needs the CPU
        self.thought = None             # 'food' or 'lonely': what the thought bubble shows
        self.thinking = False           # True only while a task is running (that is what tires her out)
        self._cache = {}
        self.rig_ok = True
        self.pet = None                 # set by the window: meters, outfit, what is in the room
        self.bowl_rect = QRectF()
        self.sky_night = False
        self._next_blink, self._blink_t = 2.0, -1.0
        self._next_twitch, self._twitch_t, self._twitch_ear = 3.0, -1.0, "ear_l"
        self.ball = {"x": 0.0, "y": 0.0, "vx": 0.0, "vy": 0.0, "ang": 0.0}
        rng = random.Random(7)
        self._words = [[rng.choice((0.12, 0.2, 0.28, 0.16)) for _ in range(4)] for _ in range(4)]
        self.setAttribute(Qt.WA_TransparentForMouseEvents)

        self.auto_timer = QTimer(self)
        self.auto_timer.setSingleShot(True)
        self.auto_timer.timeout.connect(self._on_timer)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(FRAME_MS)
        self._apply_size()
        self._check_rig()

    # ---- size and layout ---------------------------------------------------
    def _apply_size(self):
        if self.home:
            self.cat_h = int(self.h * HOME_CAT)
            self.cat_w = self.cat_h * 600 / 720
            self.W = int(self.cat_h * 3.3)
            self.H = int(self.cat_h * 1.5)
        else:
            self.cat_h = self.h - 2 * BOB - 4
            self.cat_w = self.cat_h * 600 / 720
            self.W, self.H = WIN_W, self.h
        self.setFixedSize(self.W, self.H)
        self.k = self.cat_h / 200.0                      # scale for speeds and sizes
        self.floor_top = self.H - 0.26 * self.cat_h
        self.feet_y = self.H - 0.08 * self.cat_h
        self.desk_x = 0.80 * self.W
        self.cushion_x = 0.19 * self.W
        self.desk_left = self.desk_x - 0.65 * self.cat_w
        self.ball_r = 0.07 * self.cat_h
        self.ground = self.feet_y - self.ball_r
        self._cache.clear()
        if self.home:
            self.target_x = self.cat_x = self._free_x(0.46 * self.W)
            if self.ball["x"] == 0.0 or self.ball["x"] > self.desk_left:
                self.ball.update(x=0.55 * self.W, y=self.ground, vx=0.0, vy=0.0)
        else:
            self.target_x = self.cat_x = self.W / 2

    def _free_x(self, x):
        """Where she may stand when she is not at the desk."""
        return _clamp(x, self.cat_w / 2 + 6, self.desk_left - self.cat_w * 0.2)

    def set_height(self, h):
        self.h = h
        self._apply_size()
        self._check_rig()

    def set_home(self, on):
        self.home = on
        self._apply_size()
        self._check_rig()
        self.update()

    def set_style(self, key, value):
        self.style[key] = value
        self.update()

    # ---- the kitten's parts ---------------------------------------------------
    def _part(self, name):
        key = (name, self.cat_h)
        if key not in self._cache:
            pix = QPixmap(str(RIG / f"{name}.png"))
            if not pix.isNull():
                pix = pix.scaledToHeight(int(self.cat_h), Qt.SmoothTransformation)
            self._cache[key] = pix
        return self._cache[key]

    def _check_rig(self):
        self.rig_ok = all(not self._part(n).isNull() for n in PARTS)

    def go(self, activity):
        """Switch activity: picks the pose and, at home, where she walks."""
        self.activity = activity
        if self.home:
            if activity == "sleep":
                self.target_x = self.cushion_x
            elif activity == "work":
                self.target_x = self.desk_x
                self.type_pos = 0.0
            elif activity == "idle":
                self.target_x = self._free_x(0.46 * self.W)
            elif activity == "happy":
                self.target_x = self._free_x(self.cat_x) if self.cat_x < self.desk_left else self.cat_x
        self.changed.emit()

    def hold(self):
        """Stop choosing activities on her own (she is busy, or you are talking to her)."""
        self.auto = False
        self.auto_timer.stop()

    def settle(self, awake):
        """Rest state. Awake: sitting up for you. Hidden chat: free time, she picks things to do."""
        self.hold()
        if awake:
            if self.home and self.activity == "play" and time.monotonic() < self.play_until:
                self.auto_timer.start(max(500, int((self.play_until - time.monotonic()) * 1000)))
                return
            self.go("idle")
        elif not self.home:
            self.go("sleep")
        else:
            self.auto = True
            self._auto_pick()

    def _auto_pick(self):
        if not self.auto:
            return
        tired = self.pet is not None and self.pet.energy < 30
        rested = self.pet is not None and self.pet.energy > 90
        options = [("sleep", 0.8 if tired else 0.15 if rested else 0.40, (25000, 50000)),
                   ("play", 0.05 if tired else 0.35, (9000, 15000)), ("idle", 0.25, (6000, 10000))]
        options = [o for o in options if o[0] != self.activity] or options
        kind, _w, (low, high) = random.choices(options, weights=[o[1] for o in options])[0]
        if kind == "play":
            self._kick(random.choice((-1, 1)))
        self.go(kind)
        self.auto_timer.start(random.randint(low, high))

    def _on_timer(self):
        if self.auto:
            self._auto_pick()
        elif self.activity == "play":
            self.go("idle")

    # ---- the ball ------------------------------------------------------------
    def _kick(self, direction):
        b = self.ball
        b["vx"] = direction * random.uniform(3.5, 6.0) * self.k
        b["vy"] = -random.uniform(5.0, 8.0) * self.k

    def poke_ball(self, allow_play):
        """You clicked the ball: it flies, and she chases it for a while if she is free."""
        self._kick(random.choice((-1, 1)))
        if allow_play:
            self.play_until = time.monotonic() + 10
            self.go("play")
            self.auto_timer.start(10000)

    def hit(self, point):
        """What is under this point (in sprite coordinates): 'ball', 'cat' or None."""
        if not self.home:
            return "cat"
        b = self.ball
        if (point.x() - b["x"]) ** 2 + (point.y() - b["y"]) ** 2 <= (self.ball_r * 1.6) ** 2:
            return "ball"
        pw, ph = self.cat_w, self.cat_h
        feet = self.feet_y - self.lift
        if (self.cat_x - pw / 2 <= point.x() <= self.cat_x + pw / 2
                and feet - ph <= point.y() <= feet):
            return "cat"
        if self.pet is not None and self.bowl_rect.contains(point):
            return "bowl"
        return None

    # ---- animation step ------------------------------------------------------
    def _tick(self, dt=None):
        now = time.monotonic()
        if dt is None:
            dt = min(now - self._last_tick, 0.25)
        self._last_tick = now
        self.clock += dt
        if self.pet is not None:
            at_laptop_for_you = self.activity == "work" and self.thinking      # a focus session is just company
            self.pet.tick(dt, self.activity if (self.activity != "work" or at_laptop_for_you) else "idle")
            self.thought = self._thought_kind()
        self._schedule_blinks()
        if self.home:
            self._step_home()
        want = self._frame_ms()
        if want != self._timer.interval():
            self._timer.setInterval(want)
        if self.isVisible():
            self.update()

    def _thought_kind(self):
        if self.pet.hunger < 25:
            return "food"
        if self.pet.happy < 25:
            return "lonely"
        return None

    def _frame_ms(self):
        """Calm poses need far fewer frames: this keeps the CPU (and the battery) nearly idle."""
        if not self.isVisible():
            return FRAME_HIDDEN_MS
        if self.throttle:
            return 120
        if self.activity == "sleep":
            if not self.home:
                return FRAME_SLEEP_MS
            resting = (not self.walking and self.ball["vx"] == 0.0 and self.ball["y"] >= self.ground - 1
                       and abs(self.lift - 0.11 * self.cat_h) < 0.5)
            return FRAME_SLEEP_MS if resting else FRAME_MS
        if self.activity == "idle":
            if not self.home:
                return FRAME_IDLE_MS
            still = (not self.walking and self.ball["vx"] == 0.0 and self.ball["y"] >= self.ground - 1
                     and abs(self.lift) < 0.5)
            return FRAME_IDLE_MS if still else FRAME_MS
        return FRAME_MS

    def _step_home(self):
        k = self.k
        if self.activity == "play":
            gap = self.ball["x"] - self.cat_x
            if abs(gap) > self.cat_w * 0.9:
                self._side = 1 if gap > 0 else -1          # the side she is coming from
            self.target_x = self._free_x(self.ball["x"] - self._side * 0.62 * self.cat_w)
        dx = self.target_x - self.cat_x
        step = self.cat_h * 0.012 * (2.4 if self.activity == "play" else 1.0)
        if abs(dx) > step:
            self.cat_x += step if dx > 0 else -step
            self.walking = True
            self.walk_phase += 0.5
        else:
            self.cat_x = self.target_x
            self.walking = False

        at_desk = self.activity in ("work", "happy") and abs(self.cat_x - self.desk_x) < 6
        on_cushion = self.activity == "sleep" and abs(self.cat_x - self.cushion_x) < 6
        goal = 0.11 * self.cat_h if on_cushion else (0.13 * self.cat_h if at_desk else 0.0)
        self.lift += (goal - self.lift) * 0.2
        if at_desk:
            self.type_pos += 0.22

        # ball physics
        b = self.ball
        b["vy"] += 0.55 * k
        b["x"] += b["vx"]
        b["y"] += b["vy"]
        if b["y"] >= self.ground:
            b["y"] = self.ground
            b["vy"] = -b["vy"] * 0.5 if abs(b["vy"]) > 1.5 * k else 0.0
            b["vx"] *= 0.97
        elif abs(b["vx"]) > 0:
            b["vx"] *= 0.999
        if abs(b["vx"]) < 0.05 * k:
            b["vx"] = 0.0
        low = self.cushion_x + 0.65 * self.cat_w + self.ball_r + 4      # stays off the cushion
        high = self.desk_left - self.ball_r
        if b["x"] < low:
            b["x"], b["vx"] = low, abs(b["vx"]) * 0.7
        elif b["x"] > high:
            b["x"], b["vx"] = high, -abs(b["vx"]) * 0.7
        b["ang"] += b["vx"] / max(self.ball_r, 1)

        # she bats the ball again whenever it has stopped next to her
        if self.activity == "play" and not self.walking:
            still = abs(b["vx"]) < 0.3 * k and b["y"] >= self.ground - 1
            near = abs(b["x"] - self.cat_x) < 0.9 * self.cat_w
            if still and near and time.monotonic() > self._next_bat:
                self._kick(1 if b["x"] > self.cat_x else -1)
                self._next_bat = time.monotonic() + 0.9

    # ---- drawing ----------------------------------------------------------------
    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        if not self.rig_ok:
            p.setPen(QPen(QColor(214, 51, 132), 2))
            p.setBrush(QColor(40, 26, 56, 230))
            p.drawRoundedRect(QRectF(90, 20, self.width() - 180, self.height() - 40), 30, 30)
            p.setPen(QColor(246, 236, 250))
            p.drawText(QRectF(90, 20, self.width() - 180, self.height() - 40),
                       Qt.AlignCenter | Qt.TextWordWrap, "Add the cat parts\nto assets/rig")
            return
        if not self.home:
            bob = math.sin(self.clock * 1.8) * BOB * 0.5
            p.save()
            p.translate(self.W / 2, self.H - BOB - bob - self._bounce())
            self._draw_rig(p, -self.cat_w / 2, -self.cat_h)
            p.restore()
            return
        self._paint_home(p)

    def _paint_home(self, p):
        W, H, ch, cw = self.W, self.H, self.cat_h, self.cat_w
        top, bottom = (QColor(c) for c in PALETTE["wall"][self.style["wall"]])
        night = self.style["wall"] == "Night"
        hour = time.localtime().tm_hour
        self.sky_night = night or hour >= 19 or hour < 6

        # room: wall, floor, skirting board, window
        room = QPainterPath()
        room.addRoundedRect(QRectF(1, 1, W - 2, H - 2), 24, 24)
        p.save()
        p.setClipPath(room)
        wall = QLinearGradient(0, 0, 0, H)
        wall.setColorAt(0, top)
        wall.setColorAt(1, bottom)
        p.fillRect(self.rect(), wall)
        floor = bottom.darker(118) if not night else QColor("#241a3c")
        p.fillRect(QRectF(0, self.floor_top, W, H - self.floor_top), floor)
        p.setPen(QPen(floor.darker(115), 3))
        p.drawLine(0, int(self.floor_top), W, int(self.floor_top))
        p.setPen(QPen(floor.darker(108), 1.5))
        for i in range(1, 7):
            x = W * i / 7
            p.drawLine(int(x - 40), int(self.floor_top + 4), int(x - 80), H)
        p.restore()
        wx, wy, ww, wh = 0.40 * W, 0.10 * H, 0.15 * W, 0.30 * H
        sky = QLinearGradient(0, wy, 0, wy + wh)
        sky.setColorAt(0, QColor("#1b1440") if self.sky_night else QColor("#bfe3ff"))
        sky.setColorAt(1, QColor("#3a2d6a") if self.sky_night else QColor("#e8f5ff"))
        p.setBrush(sky)
        p.setPen(QPen(OUTLINE, 3))
        p.drawRoundedRect(QRectF(wx, wy, ww, wh), 8, 8)
        p.drawLine(int(wx + ww / 2), int(wy), int(wx + ww / 2), int(wy + wh))
        p.drawLine(int(wx), int(wy + wh / 2), int(wx + ww), int(wy + wh / 2))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#fff1a8") if self.sky_night else QColor("#ffffff"))
        if self.sky_night:
            p.drawEllipse(QPointF(wx + ww * 0.28, wy + wh * 0.28), 7, 7)
            p.setBrush(QColor(255, 255, 255, 200))
            for sx, sy in ((0.72, 0.2), (0.7, 0.7), (0.25, 0.72)):
                p.drawEllipse(QPointF(wx + ww * sx, wy + wh * sy), 2, 2)
        else:
            p.drawEllipse(QPointF(wx + ww * 0.3, wy + wh * 0.25), 9, 6)
            p.drawEllipse(QPointF(wx + ww * 0.42, wy + wh * 0.22), 7, 5)
        p.setPen(QPen(QColor(160, 120, 230, 200), 2))
        p.setBrush(Qt.NoBrush)
        p.drawPath(room)

        draw_wall(p, self)
        draw_floor(p, self)
        at_desk = self.activity in ("work", "happy") and abs(self.cat_x - self.desk_x) < 6
        self._draw_cushion(p)
        if not at_desk:
            self._draw_desk(p, False)
        self._draw_cat(p)
        if at_desk:
            self._draw_desk(p, self.activity == "work")
        if self.lift > 1 and self.activity == "sleep":
            self._draw_cushion(p, front_only=True)
        self._draw_ball(p)

    def _draw_cat(self, p):
        ch = self.cat_h
        feet = self.feet_y - self.lift
        # shadow on the floor
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 38))
        p.drawEllipse(QPointF(self.cat_x, self.feet_y + 0.01 * ch), 0.42 * self.cat_w, 0.045 * ch)
        bob = math.sin(self.clock * 1.8) * BOB * 0.5 * (ch / 150.0)
        hop = abs(math.sin(self.walk_phase)) * 0.05 * ch if self.walking else 0.0
        angle = math.sin(self.walk_phase) * 3 if self.walking else 0.0
        p.save()
        p.translate(self.cat_x, feet - bob - hop - self._bounce())
        p.rotate(angle)
        self._draw_rig(p, -self.cat_w / 2, -self.cat_h)
        p.restore()

    # ---- the animated kitten --------------------------------------------------
    def _schedule_blinks(self):
        t = self.clock
        if t >= self._next_blink:
            self._blink_t = t
            self._next_blink = t + random.uniform(2.2, 5.5)
        if t >= self._next_twitch:
            self._twitch_t = t
            self._twitch_ear = random.choice(("ear_l", "ear_r"))
            self._next_twitch = t + random.uniform(2.5, 7.0)

    def _bounce(self):
        """Little jumps for joy."""
        if self.activity == "happy":
            return abs(math.sin(self.clock * 5)) * 0.045 * self.cat_h
        return 0.0

    def _blit(self, p, name, ox, oy, dx=0.0, dy=0.0, rot=0.0, pivot=None, sx=1.0, sy=1.0, opacity=1.0):
        pix = self._part(name)
        if pix.isNull():
            return
        s = self.cat_h / 720.0
        p.save()
        if pivot:
            px, py = pivot[0] * s, pivot[1] * s
            p.translate(ox + px + dx * s, oy + py + dy * s)
            p.rotate(rot)
            p.scale(sx, sy)
            p.translate(-px, -py)
        else:
            p.translate(ox + dx * s, oy + dy * s)
        p.setOpacity(opacity)
        p.drawPixmap(0, 0, pix)
        p.restore()

    def _draw_rig(self, p, ox, oy):
        """Draw the kitten part by part. (ox, oy) is the top-left corner of her 600x720 canvas."""
        t, a = self.clock, self.activity
        breathe = math.sin(t * 2.2)
        tail_rot, head_rot, head_dy = math.sin(t * 1.5) * 7, math.sin(t * 0.8) * 1.8, -breathe * 2
        eyes, mouth, glasses = "open", "w", False
        look = (math.sin(t * 0.7) * 5, math.sin(t * 0.5) * 3)
        body_sy = 1 + breathe * 0.008
        if a == "sleep":
            tail_rot, head_rot, head_dy = math.sin(t * 0.9) * 3, -7 + math.sin(t * 0.6), 12 - math.sin(t * 1.3) * 3
            eyes, look, body_sy = "closed", (0, 0), 1 + math.sin(t * 1.3) * 0.015
        elif a == "work":
            tail_rot, head_rot = math.sin(t * 1.1) * 3, 2
            head_dy = 8 + (math.sin(t * 9) * 2 if self.activity == "work" else 0)
            eyes, glasses = "focus", True
            look = (math.sin(t * 3) * 5, 6)
        elif a == "happy":
            tail_rot, head_rot, head_dy = math.sin(t * 8) * 16, math.sin(t * 5) * 3, -4
            eyes, mouth, look = "happy", "open", (0, 0)
        elif a == "play":
            tail_rot, head_rot = math.sin(t * 5) * 20, 5 + math.sin(t * 3) * 3
            eyes, mouth = "wide", "o"
            look = (_clamp((self.ball["x"] - self.cat_x) / max(self.cat_w, 1) * 14, -9, 9), 4)
        feel = self._feeling() if a in ("idle", "play") else None
        if feel == "grumpy":
            eyes, mouth, look = "angry", "grr", (math.sin(t * 9) * 1.5, 0)
        elif feel == "crying":
            eyes, mouth, look = "cry", "frown", (math.sin(t * 6) * 1.5, 0)
        elif feel == "sad":
            eyes, mouth, look = "sad", "frown", (math.sin(t * 1.3) * 1.5, 0)
        if eyes in ("open", "focus", "wide", "sad") and 0 <= t - self._blink_t < 0.13:
            eyes = "closed"
        twitch = 0.0
        if 0 <= t - self._twitch_t < 0.35:
            twitch = math.sin((t - self._twitch_t) / 0.35 * math.pi) * -14

        self._blit(p, "tail", ox, oy, rot=tail_rot, pivot=TAIL_PIVOT)
        self._blit(p, "body", ox, oy, pivot=(300, 720), sy=body_sy)
        p.save()                                    # everything on her head turns together
        s = self.cat_h / 720.0
        hx, hy = HEAD_PIVOT[0] * s, HEAD_PIVOT[1] * s
        p.translate(ox + hx, oy + hy + head_dy * s)
        p.rotate(head_rot)
        p.translate(-(ox + hx), -(oy + hy))
        for ear, sign in (("ear_l", 1), ("ear_r", -1)):
            extra = twitch * sign if ear == self._twitch_ear else 0.0
            self._blit(p, ear, ox, oy, rot=extra, pivot=EAR_PIVOT[ear])
        self._blit(p, "head", ox, oy)
        self._blit(p, "eyes_" + eyes, ox, oy, dx=look[0], dy=look[1])
        self._blit(p, "mouth_" + mouth, ox, oy)
        if feel == "crying" or feel == "grumpy":
            if feel == "crying":
                phase = (t * 0.9) % 1.0
                self._blit(p, "tears", ox, oy, dy=phase * 26, opacity=0.55 + 0.45 * math.sin(phase * math.pi))
            else:
                pulse = 1.0 + 0.12 * abs(math.sin(t * 4))
                self._blit(p, "vein", ox, oy, pivot=(468, 196), sx=pulse, sy=pulse)
        if glasses:
            self._blit(p, "glasses", ox, oy)
        worn = self.pet.worn if self.pet is not None else None
        if worn in ("bow", "flower", "hat", "crown"):
            self._blit(p, "acc_" + worn, ox, oy)
        p.restore()
        self._blit(p, "collar", ox, oy, dy=head_dy * 0.2)
        if worn == "scarf":
            self._blit(p, "acc_scarf", ox, oy, dy=head_dy * 0.2)
        if a == "sleep":
            phase = (t * 0.45) % 1.0
            self._blit(p, "zzz", ox, oy, dy=-phase * 34, opacity=math.sin(phase * math.pi))
        elif a == "happy":
            phase = (t * 0.9) % 1.0
            self._blit(p, "hearts", ox, oy, dy=-phase * 24, opacity=min(1.0, math.sin(phase * math.pi) * 1.4))
        if self.thought:
            self._draw_thought(p, ox, oy)

    def _feeling(self):
        """How she looks when nothing else is going on: from a little hungry to properly cross."""
        if self.pet is None:
            return None
        if self.pet.hunger < 4:
            return "grumpy"
        if self.pet.hunger < 12:
            return "crying"
        if self.pet.hunger < 25 or self.pet.happy < 25:
            return "sad"
        return None

    def _draw_thought(self, p, ox, oy):
        """A thought cloud with a chibi snack in it (hungry) or a yarn ball and heart (lonely)."""
        s = self.cat_h / 720.0
        r = 0.17 * self.cat_h
        bob = math.sin(self.clock * 2.4) * 0.012 * self.cat_h
        cx, cy = ox + 655 * s, oy + 170 * s + bob
        side = 1
        dx = p.worldTransform().dx()
        limit = (self.W - 3 - r * 1.15) - dx
        if cx > limit:
            cx, side = limit, 1
        p.save()
        cloud_r = r * 0.95
        chibi.cloud(p, cx, cy, cloud_r, (ox + 470 * s) - cx, (oy + 250 * s) - cy)
        if self.thought == "food":
            idx = int(self.clock / 2.6) % len(chibi.FOODS)
            kind = "fish" if self.pet.hunger < 4 else chibi.FOODS[idx]      # hangry cats want fish
            phase = (self.clock % 2.6) / 2.6
            squash = 1.0 + 0.07 * math.sin(self.clock * 5)
            p.translate(cx, cy)
            p.scale(squash, 2.0 - squash)
            chibi.DRAW[kind](p, 0, 0, cloud_r * 0.72 * (0.92 + 0.08 * math.sin(phase * math.pi)))
        else:
            chibi.DRAW["yarn"](p, cx, cy, cloud_r * 0.7)
        p.restore()

    def _draw_ball(self, p):
        b, r = self.ball, self.ball_r
        height = max(0.0, self.ground - b["y"])
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, int(max(10, 40 - height * 0.3))))
        p.drawEllipse(QPointF(b["x"], self.feet_y + 0.01 * self.cat_h), r * 0.9, r * 0.28)
        base = QColor(PALETTE["furball"][self.style["furball"]])
        p.save()
        p.translate(b["x"], b["y"])
        p.rotate(math.degrees(b["ang"]))
        p.setPen(QPen(base.darker(150), 2))
        p.setBrush(base)
        p.drawEllipse(QPointF(0, 0), r, r)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(base.darker(125), 1.8))
        for arc in (QRectF(-r * 0.7, -r * 1.05, r * 1.4, r * 2.1), QRectF(-r * 1.05, -r * 0.55, r * 2.1, r * 1.1)):
            p.drawArc(arc, 20 * 16, 140 * 16)
            p.drawArc(arc, 200 * 16, 120 * 16)
        p.setPen(QPen(base.darker(125), 1.8))
        p.drawArc(QRectF(-r * 0.9, -r * 0.9, r * 1.8, r * 1.8), 230 * 16, 100 * 16)
        p.restore()
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 110))
        p.drawEllipse(QPointF(b["x"] - r * 0.35, b["y"] - r * 0.4), r * 0.22, r * 0.14)

    def _draw_cushion(self, p, front_only=False):
        """A plump, soft floor cushion: pinched corners, stitched seam, a button dimple and little tassels."""
        ch, cw = self.cat_h, self.cat_w
        w, h = 1.3 * cw, 0.23 * ch
        x, y = self.cushion_x - w / 2, self.feet_y - 0.2 * ch
        base = QColor(PALETTE["cushion"][self.style["cushion"]])
        cx, cy = self.cushion_x, y + h * 0.5
        p.save()
        if front_only:                  # redraw the cushion over her feet so she sinks into it
            p.setClipRect(QRectF(0, y + 0.02 * ch, self.W, self.H))
        else:                           # soft contact shadow on the floor
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(60, 30, 70, 40))
            p.drawEllipse(QPointF(cx, y + h * 0.98), w * 0.54, h * 0.2)

        def pillow(inset=0.0):
            """Puffy outline: the top and bottom bulge, the left and right corners are pinched."""
            l, r_, t, b_ = x + inset, x + w - inset, y + inset * 0.6, y + h - inset * 0.6
            mid = (t + b_) / 2
            path = QPainterPath(QPointF(l, mid))
            path.cubicTo(l + w * 0.02, t + h * 0.12, l + w * 0.2, t - h * 0.1, cx, t - h * 0.06)
            path.cubicTo(r_ - w * 0.2, t - h * 0.1, r_ - w * 0.02, t + h * 0.12, r_, mid)
            path.cubicTo(r_ - w * 0.02, b_ - h * 0.1, r_ - w * 0.22, b_ + h * 0.08, cx, b_ + h * 0.04)
            path.cubicTo(l + w * 0.22, b_ + h * 0.08, l + w * 0.02, b_ - h * 0.1, l, mid)
            return path

        body = pillow()
        grad = QLinearGradient(0, y - h * 0.1, 0, y + h * 1.05)
        grad.setColorAt(0.0, base.lighter(125))
        grad.setColorAt(0.5, base)
        grad.setColorAt(1.0, base.darker(120))
        p.setPen(QPen(base.darker(135), 2.0))
        p.setBrush(grad)
        p.drawPath(body)

        p.setClipPath(body, Qt.IntersectClip)
        # fabric shading: darker towards the pinched ends, a soft glow on top
        sides = QRadialGradient(QPointF(cx, cy - h * 0.12), w * 0.56)
        sides.setColorAt(0.0, QColor(255, 255, 255, 70))
        sides.setColorAt(0.62, QColor(255, 255, 255, 0))
        sides.setColorAt(1.0, QColor(90, 40, 90, 70))
        p.setPen(Qt.NoPen)
        p.setBrush(sides)
        p.drawRect(QRectF(x, y - h * 0.2, w, h * 1.5))
        # little polka dots, like a knitted cushion
        p.setBrush(QColor(255, 255, 255, 55))
        for i in range(-3, 4):
            for j, off in ((0, 0.0), (1, 0.5)):
                px_ = cx + (i + off) * w * 0.115
                py_ = y + h * (0.3 + 0.38 * j)
                if abs(px_ - cx) < w * 0.4:
                    p.drawEllipse(QPointF(px_, py_), h * 0.035, h * 0.035)
        # wrinkles running into the pinched ends
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(base.darker(125), 1.3, Qt.SolidLine, Qt.RoundCap))
        for sgn in (-1, 1):
            ex = cx + sgn * w * 0.5
            for k in (-0.2, 0.0, 0.2):
                wr = QPainterPath(QPointF(ex, cy + k * h * 0.5))
                wr.quadTo(ex - sgn * w * 0.07, cy + k * h * 0.8, ex - sgn * w * 0.13, cy + k * h * 1.1)
                p.drawPath(wr)
        # stitched seam just inside the edge
        seam = QPen(base.lighter(150), 1.2)
        seam.setStyle(Qt.CustomDashLine)
        seam.setDashPattern([2.5, 3.0])
        p.setPen(seam)
        p.drawPath(pillow(h * 0.1))
        # button dimple with creases
        p.setPen(QPen(base.darker(125), 1.3, Qt.SolidLine, Qt.RoundCap))
        for ang in (0, 60, 120, 180, 240, 300):
            a_ = math.radians(ang)
            p.drawLine(QPointF(cx + math.cos(a_) * h * 0.1, cy + math.sin(a_) * h * 0.07),
                       QPointF(cx + math.cos(a_) * h * 0.3, cy + math.sin(a_) * h * 0.2))
        p.setPen(QPen(base.darker(150), 1.2))
        p.setBrush(base.darker(118))
        p.drawEllipse(QPointF(cx, cy), h * 0.07, h * 0.06)
        p.setClipping(False)
        if front_only:
            p.setClipRect(QRectF(0, y + 0.02 * ch, self.W, self.H))
        # tassels at both pinched corners
        p.setBrush(base.lighter(112))
        p.setPen(QPen(base.darker(140), 1.2, Qt.SolidLine, Qt.RoundCap))
        for sgn in (-1, 1):
            tx, ty = cx + sgn * w * 0.5, cy + h * 0.02
            p.drawEllipse(QPointF(tx + sgn * h * 0.06, ty), h * 0.08, h * 0.08)
            for k in (-1, 0, 1):
                p.drawLine(QPointF(tx + sgn * h * 0.1, ty + h * 0.05),
                           QPointF(tx + sgn * h * (0.2 + 0.02 * k), ty + h * (0.28 + 0.06 * abs(k))))
        p.restore()

    def _draw_desk(self, p, working):
        ch, cw = self.cat_h, self.cat_w
        dw = 1.3 * cw
        dx = self.desk_x - dw / 2
        top_y = self.feet_y - 0.15 * ch
        wood, wood_edge = QColor("#dcb98f"), QColor("#9a7452")
        p.setPen(QPen(wood_edge, 2))
        p.setBrush(wood.darker(108))
        leg = 0.05 * ch
        for lx in (dx + 0.07 * dw, dx + dw - 0.07 * dw - leg):
            p.drawRect(QRectF(lx, top_y, leg, self.feet_y + 0.03 * ch - top_y))
        p.setBrush(wood)
        p.drawRoundedRect(QRectF(dx, top_y, dw, 0.05 * ch), 6, 6)

        lw = 0.8 * cw
        lx = self.desk_x - lw / 2
        base_y = top_y - 0.03 * ch
        p.setPen(QPen(QColor("#7b6a9e"), 2))
        p.setBrush(QColor("#d9cff0"))
        p.drawRoundedRect(QRectF(lx - 0.03 * lw, base_y, lw * 1.06, 0.03 * ch), 3, 3)
        screen = QRectF(lx + 0.05 * lw, base_y - 0.16 * ch, 0.9 * lw, 0.16 * ch)
        p.setBrush(QColor("#2a1a40"))
        p.drawRoundedRect(screen, 5, 5)
        self._draw_screen(p, screen, working)
        if working:                     # two paws tapping the keys
            for i, offset in enumerate((-0.14, 0.14)):
                lift = abs(math.sin(self.type_pos * 1.4 + i * math.pi / 2)) * 0.022 * ch
                p.setPen(QPen(OUTLINE, 2))
                p.setBrush(QColor("#fff3ec"))
                p.drawEllipse(QPointF(self.desk_x + offset * cw, base_y - 0.004 * ch - lift),
                              0.055 * ch, 0.035 * ch)

    def _draw_screen(self, p, rect, working):
        inner = rect.adjusted(6, 6, -6, -6)
        colors = [QColor(c) for c in ("#ff8fb8", "#8fd9ff", "#ffd45a", "#a6f0c6")]
        rows = len(self._words)
        total = sum(len(r) for r in self._words)
        shown = int(self.type_pos) % (total + 4) if working else total
        row_h = inner.height() / rows
        p.setPen(Qt.NoPen)
        n = 0
        last = None
        for r, words in enumerate(self._words):
            x = inner.left()
            for w in words:
                width = w * inner.width()
                if n < shown:
                    color = QColor(colors[n % 4])
                    color.setAlpha(255 if working else 70)
                    p.setBrush(color)
                    rect_w = QRectF(x, inner.top() + r * row_h + row_h * 0.25, width * 0.85, row_h * 0.5)
                    p.drawRoundedRect(rect_w, 2, 2)
                    last = rect_w
                x += width
                n += 1
        if working and last is not None and int(self.clock * 2) % 2 == 0:
            p.setBrush(QColor("#ffffff"))
            p.drawRect(QRectF(last.right() + 3, last.top(), 3, last.height()))


# ----------------------------------------------------------------------------
# The main floating window
# ----------------------------------------------------------------------------
# ----------------------------------------------------------------------------
# The little status bar above her room: mood, tummy, energy, coins and level
# ----------------------------------------------------------------------------
class Hud(QWidget):
    shop_clicked = Signal()

    def __init__(self, pet):
        super().__init__()
        self.pet = pet
        self.setFixedHeight(32)
        self.coin_rect = QRectF()
        self.setFont(QFont("Segoe UI", 8, QFont.Bold))

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self.coin_rect.contains(event.position()):
            self.shop_clicked.emit()
        else:
            event.ignore()              # lets the window be dragged from here

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(160, 120, 230), 1.5))
        p.setBrush(QColor(28, 20, 38, 235))
        p.drawRoundedRect(QRectF(1, 1, self.width() - 2, self.height() - 2), 15, 15)
        pet = self.pet
        bars = (("Mood", pet.happy, QColor("#ff7fae")), ("Tummy", pet.hunger, QColor("#ffb347")),
                ("Energy", pet.energy, QColor("#6fb7ff")))
        slot = (self.width() - 112) / 3
        x = 12
        for label, value, color in bars:
            p.setPen(QColor("#f6ecfa"))
            p.drawText(QRectF(x, 0, 44, self.height()), Qt.AlignVCenter | Qt.AlignLeft, label)
            bar = QRectF(x + 40, self.height() / 2 - 4, slot - 50, 8)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, 38))
            p.drawRoundedRect(bar, 4, 4)
            low = value < 25
            fill = QColor("#ff5c5c") if low and int(time.time() * 2) % 2 == 0 else color
            p.setBrush(fill)
            p.drawRoundedRect(QRectF(bar.left(), bar.top(), max(3.0, bar.width() * value / 100), 8), 4, 4)
            x += slot
        self.coin_rect = QRectF(self.width() - 104, 4, 98, self.height() - 8)
        p.setPen(QPen(QColor("#e0a000"), 1.5))
        p.setBrush(QColor("#ffd54f"))
        p.drawEllipse(QPointF(self.coin_rect.left() + 11, self.height() / 2), 8, 8)
        p.setPen(QColor("#9a6a00"))
        p.drawText(QRectF(self.coin_rect.left() + 3, 0, 16, self.height()), Qt.AlignCenter, "$")
        p.setPen(QColor("#ffe9a8"))
        p.drawText(QRectF(self.coin_rect.left() + 24, 0, 74, self.height()), Qt.AlignVCenter | Qt.AlignLeft,
                   f"{pet.coins}   Lv {pet.level}")


class Meow(QWidget):
    confirm_requested = Signal(str)     # lets the worker thread ask a Yes/No question

    def __init__(self):
        super().__init__()
        self.focus = focusmod.FocusTimer()
        self.ambient = Ambient(BASE / "assets" / "sounds")
        self._brain_dialog = None
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowTitle("Meow")

        self.messages = [{"role": "system", "content": SYSTEM_PROMPT + PERSONA}]
        self._base_prompt = SYSTEM_PROMPT + PERSONA
        self.outfit = 0
        self.busy = False
        self.worker = None
        self.last_full = ""
        self._dialog = None
        self._confirm_event = None
        self._confirm_result = False
        self._drag_offset = None
        self._dragged = False
        self._skip_release = False
        self._click_timer = QTimer(self)
        self._click_timer.setSingleShot(True)
        self._click_timer.setInterval(260)
        self._click_timer.timeout.connect(self._toggle_chat)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 6)
        layout.setSpacing(6)

        # Meow's bubble (pink border) sits above her head
        self.reply = Bubble(WIN_W - 20, (28, 20, 38, 242), (214, 51, 132), (246, 236, 250),
                            tail=10)
        # your last message (purple, right side)
        self.user_bubble = Bubble(WIN_W - 80, (52, 34, 82, 242), (160, 120, 230), (255, 255, 255))
        # where you type
        self.input = QLineEdit()
        self.input.setPlaceholderText(PLACEHOLDER)
        self.input.setFixedHeight(42)
        self.input.setFont(QFont("Segoe UI", 10))
        self.input.setStyleSheet(
            "QLineEdit { background: rgba(52,34,82,242); color: white;"
            " border: 1.5px solid #a078e6; border-radius: 18px; padding: 6px 14px; }"
        )
        self.input.returnPressed.connect(self._submit)
        self.input.textChanged.connect(lambda _t: self.idle.start())

        self.pet = petmod.Pet()
        QApplication.instance().aboutToQuit.connect(self.pet.save)
        self.sprite = Sprite()
        self.sprite.pet = self.pet
        self.sprite.go("idle")
        self._mood_id = 0
        self._remark_id = 0
        self._last_hungry_note = 0.0
        self._poke_coin_at = 0.0
        self._game = None
        self._shop = None
        self.hud = Hud(self.pet)
        self.hud.shop_clicked.connect(self.open_shop)
        self.care_row = QWidget()
        care = QHBoxLayout(self.care_row)
        care.setContentsMargins(0, 0, 0, 0)
        care.setSpacing(6)
        for text, handler in (("Feed", self.feed_menu), ("Pet", self.pet_her), ("Shop", self.open_shop),
                              ("Play", self.open_game)):
            button = QPushButton(text)
            button.setFixedHeight(30)
            button.setCursor(Qt.PointingHandCursor)
            button.setFont(QFont("Segoe UI", 9))
            button.setStyleSheet(
                "QPushButton { background: rgba(52,34,82,242); color: white; border: 1.5px solid #a078e6;"
                " border-radius: 15px; padding: 2px 10px; }"
                "QPushButton:hover { background: #7a2f7e; border-color: #ff4f9a; }")
            button.clicked.connect(lambda _=False, h=handler: h())
            care.addWidget(button)

        # Yes / No buttons, shown only when Meow asks for permission
        self.confirm_row = QWidget()
        row = QHBoxLayout(self.confirm_row)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        self.yes_btn = QPushButton("Yes, go ahead")
        self.no_btn = QPushButton("No")
        for button, bg, border, hover in (
            (self.yes_btn, "rgba(214,51,132,230)", "#ff4f9a", "#e8409a"),
            (self.no_btn, "rgba(52,34,82,242)", "#a078e6", "#4a3270"),
        ):
            button.setFixedHeight(36)
            button.setCursor(Qt.PointingHandCursor)
            button.setFont(QFont("Segoe UI", 10))
            button.setStyleSheet(
                f"QPushButton {{ background: {bg}; color: white; border: 1.5px solid {border};"
                f" border-radius: 18px; padding: 4px 18px; }}"
                f"QPushButton:hover {{ background: {hover}; }}"
            )
            row.addWidget(button)
        self.yes_btn.clicked.connect(lambda: self._answer(True))
        self.no_btn.clicked.connect(lambda: self._answer(False))
        self.confirm_row.hide()
        self.confirm_requested.connect(self._show_confirm)
        safety.set_confirm_handler(self._ask_from_worker)

        self.reply_row = QWidget()              # lets the bubble sit above wherever she is
        reply_layout = QHBoxLayout(self.reply_row)
        reply_layout.setContentsMargins(0, 0, 0, 0)
        reply_layout.addWidget(self.reply, 0, Qt.AlignLeft)
        reply_layout.addStretch()
        self.input.setFixedWidth(WIN_W)
        self.confirm_row.setFixedWidth(WIN_W)

        self.focus_label = QLabel()
        self.focus_label.setFont(QFont("Segoe UI", 10, QFont.Bold))
        self.focus_label.setStyleSheet("background: rgba(28,20,38,235); color: #ffd9ec; border: 1.5px solid #a078e6;"
                                       " border-radius: 14px; padding: 4px 14px;")
        self.focus_label.hide()
        layout.addWidget(self.focus_label, 0, Qt.AlignHCenter)
        layout.addWidget(self.reply_row)
        layout.addWidget(self.user_bubble, 0, Qt.AlignRight)
        layout.addWidget(self.confirm_row, 0, Qt.AlignHCenter)
        layout.addWidget(self.input, 0, Qt.AlignHCenter)
        layout.addWidget(self.hud)
        layout.addWidget(self.sprite)
        layout.addWidget(self.care_row)
        self.hud.hide()
        self.care_row.hide()
        self.user_bubble.hide()

        self.type_timer = QTimer(self)
        self.type_timer.timeout.connect(self._type_tick)
        self.idle = QTimer(self)
        self.idle.setSingleShot(True)
        self.idle.setInterval(IDLE_HIDE_MS)
        self.idle.timeout.connect(self._hide_chat)

        QShortcut(QKeySequence("Ctrl+Q"), self, activated=QApplication.quit)
        QShortcut(QKeySequence("Ctrl+H"), self, activated=self.toggle_home)
        self.sprite.changed.connect(self._place_reply)
        self._build_tray()
        self.say(GREETING)

        settings = QSettings("MeowAssistant", "Meow")
        saved = settings.value("size", DEFAULT_SIZE)
        if saved in SIZES:
            self.sprite.set_height(SIZES[saved])
        for key in PALETTE:
            choice = settings.value("home_" + key, DEFAULT_STYLE[key])
            if choice in PALETTE[key]:
                self.sprite.set_style(key, choice)
        if str(settings.value("home", "0")) == "1":
            self.sprite.set_home(True)
            self.sprite.go("idle")
        self.awareness_on = str(settings.value("awareness", "0")) == "1"
        self.ambient.set_volume(float(settings.value("ambient_volume", 0.4)))
        if str(settings.value("ambient", "")) in SOUNDS:
            self.ambient.play(str(settings.value("ambient")))
        self.watcher = awareness.Watcher()
        self._focus_timer = QTimer(self)
        self._focus_timer.timeout.connect(self._focus_tick)
        QApplication.instance().aboutToQuit.connect(self.ambient.stop)
        QTimer.singleShot(3000, self._brain_check)
        for interval, handler in ((30000, self.pet.save), (20000, self._care_check),
                                  (5000, self._awareness_poll)):
            timer = QTimer(self)
            timer.timeout.connect(handler)
            timer.start(interval)
        self._sync_panels()
        self._place_reply()
        self.adjustSize()
        screen = QApplication.primaryScreen().availableGeometry()
        self.move(screen.right() - self.width() - 20, screen.bottom() - self.height() - 10)
        QTimer.singleShot(1800, self._daily)

    # ---- first-run brain check -------------------------------------------------------------
    def _brain_check(self):
        """If Ollama or the model is missing, open the setup window instead of leaving a blank error."""
        if setup_check.status(MODEL) != setup_check.READY:
            self.open_brain_setup()

    def open_brain_setup(self):
        if self._brain_dialog is None or not self._brain_dialog.isVisible():
            self._brain_dialog = setup_check.SetupDialog(MODEL)
            self._brain_dialog.ready.connect(lambda: self.remark("My brain is ready! Ask me anything.", 5000))
        self._brain_dialog.show()
        self._brain_dialog.raise_()
        self._brain_dialog.activateWindow()

    # ---- ambient sound -----------------------------------------------------------------------
    def set_ambient(self, name):
        settings = QSettings("MeowAssistant", "Meow")
        if name is None:
            self.ambient.stop()
            settings.setValue("ambient", "")
        elif self.ambient.play(name):
            settings.setValue("ambient", name)
        else:
            self.remark("I could not play that sound here.", 4000)

    def set_ambient_volume(self, value):
        self.ambient.set_volume(value)
        QSettings("MeowAssistant", "Meow").setValue("ambient_volume", value)

    # ---- focus timer -----------------------------------------------------------------------------
    def start_focus(self, minutes):
        self.focus.start(minutes)
        self.sprite.hold()
        self.sprite.go("work")
        self._focus_timer.start(1000)
        self._focus_tick()
        self.remark(f"Focus time! I will sit at the laptop with you for {minutes} minutes.", 5000)

    def stop_focus(self, quiet=False):
        self.focus.stop()
        self._focus_timer.stop()
        self.focus_label.hide()
        self.adjustSize()
        if not quiet:
            self.remark("Okay, focus stopped. No coins this time, but that is fine.", 4000)
        self._settle()

    def _focus_tick(self):
        if not self.focus.running:
            return
        if self.focus.done():
            coins, xp = self.focus.finish()
            self._focus_timer.stop()
            self.focus_label.hide()
            self.pet.coins += coins
            self.pet.happy = min(100.0, self.pet.happy + 8)
            self._levelled(self.pet.add_xp(xp))
            self.pet.save()
            self.remark(f"Focus session done! Great job! +{coins} coins", 7000)
            self._mood("happy", 4000)
            self.adjustSize()
            return
        self.focus_label.setText(f"Focus  {self.focus.label()}")
        if not self.focus_label.isVisible():
            self.focus_label.show()
            self.adjustSize()
        if not self.busy and self.sprite.activity not in ("work", "happy"):
            self.sprite.hold()
            self.sprite.go("work")

    # ---- care, shop, game, memory --------------------------------------------------------
    def _sync_panels(self):
        """Show the status bar and buttons only in the home view, sized to the room."""
        home = self.sprite.home
        self.hud.setFixedWidth(self.sprite.W)
        self.care_row.setFixedWidth(self.sprite.W)
        self.hud.setVisible(home)
        self.care_row.setVisible(home)

    def remark(self, text, ms=7000):
        """She says something on her own. It goes away by itself if the chat is closed."""
        if self.busy or self.confirm_row.isVisible():
            return
        chat_open = self.input.isVisible()
        self.reply.set_text(text, reveal=True)
        self._place_reply()
        self.reply.show()
        self._relayout()
        self.type_timer.start(14)
        if not chat_open:
            self._remark_id += 1
            remark_id = self._remark_id
            QTimer.singleShot(ms, lambda: self._end_remark(remark_id))

    def _end_remark(self, remark_id):
        if remark_id == self._remark_id and not self.input.isVisible() and not self.busy:
            self.reply.hide()
            self._relayout()

    def _levelled(self, up):
        if up:
            self.remark(f"I reached level {self.pet.level}! Here are 5 bonus coins!", 6000)
            self._mood("happy", 3000)

    def _daily(self):
        coins = self.pet.daily_gift()
        if coins:
            hello = f"Welcome back, {self.pet.owner}!" if self.pet.owner else "Welcome back!"
            self.remark(f"{hello} Here are {coins} coins for visiting today.", 7000)
            self._mood("happy", 3000)
            self.pet.save()

    def _care_check(self):
        """Hunger and loneliness show up on her face and in a thought bubble (no text), so just refresh it."""
        self.sprite.thought = self.sprite._thought_kind()

    def feed_menu(self, pos=None):
        menu = QMenu(self)
        menu.setStyleSheet(MENU_STYLE)
        for fid, (label, price, _gain) in petmod.FOODS.items():
            action = menu.addAction(f"{label}   ({price} coins)", lambda f=fid: self.feed(f))
            action.setEnabled(self.pet.coins >= price)
        menu.exec(pos or self.care_row.mapToGlobal(self.care_row.rect().topLeft()))

    def feed(self, fid):
        ok, message = self.pet.feed(fid)
        self.pet.save()
        self.remark(message, 4000)
        if ok:
            self._mood("happy", 2500)

    def pet_her(self):
        if self.busy:
            return
        self._levelled(self.pet.pet_her())
        self._mood("happy", 2500)

    def open_shop(self):
        if self._shop is None or not self._shop.isVisible():
            self._shop = ShopDialog(self.pet, RIG)
            self._shop.changed.connect(self._shop_changed)
        self._shop.refresh()
        self._shop.show()
        self._shop.raise_()
        self._shop.activateWindow()

    def _shop_changed(self, message):
        self.sprite.update()
        self.hud.update()
        if message:
            self.remark(message, 4000)
            self._mood("happy", 2500)

    def open_game(self):
        self._game = GameDialog(RIG)
        self._game.finished_with.connect(self._game_done)
        self.sprite.throttle = True                     # keep the game smooth: she animates slowly meanwhile
        self._game.finished.connect(lambda *_: setattr(self.sprite, "throttle", False))
        self._game.show()
        self._game.field.setFocus()

    def _game_done(self, score):
        coins = self.pet.game_reward(score)
        self.pet.save()
        self.hud.update()
        self.remark(f"{score} points! You won {coins} coins.", 6000)
        self._mood("happy", 3000)

    def _awareness_poll(self):
        if not self.awareness_on or self.busy or self.input.isVisible():
            return
        line = self.watcher.poll()
        if line:
            self.remark(line, 8000)

    def toggle_awareness(self):
        self.awareness_on = not self.awareness_on
        QSettings("MeowAssistant", "Meow").setValue("awareness", "1" if self.awareness_on else "0")
        if self.awareness_on:
            self.remark("Screen awareness is on. I only read the title of the window you are using. "
                        "Nothing is saved or sent anywhere.", 10000)
        else:
            self.remark("Screen awareness is off.", 4000)

    def set_personality(self, name):
        self.pet.personality = name
        self.pet.save()
        self.remark({"Sweet": "I will be gentle and sweet.", "Sassy": "Hmph. Fine. But only because I like you.",
                     "Calm": "I will keep things calm and simple.",
                     "Hyper": "YES!! Let's go let's go let's go!"}[name], 5000)

    def wear(self, outfit):
        self.pet.wear(outfit)
        self.pet.save()
        self.sprite.update()

    # ---- chat ------------------------------------------------------------
    def say(self, text):
        self.reply.set_text(text, reveal=True)
        self._place_reply()
        self.reply.show()
        self.input.show()
        self._relayout()
        self.type_timer.start(14)
        self.idle.start()

    def _type_tick(self):
        if self.reply.reveal_more(1):
            self.type_timer.stop()

    def _submit(self):
        text = self.input.text().strip()
        if not text or self.busy:
            return
        self.input.clear()
        self.user_bubble.set_text(text)
        self.user_bubble.show()
        if text.lower().strip(" .!") in EXIT_WORDS:
            self.say("Goodbye. Call me whenever you need me.")
            QTimer.singleShot(1400, QApplication.quit)
            return
        learned = self.pet.learn_from(text)
        if learned:
            self.pet.save()
            self.say(learned)
            self._mood("happy", 2500)
            return
        self.messages[0]["content"] = self._base_prompt + self.pet.memory_prompt()
        self.busy = True
        self.input.setEnabled(False)
        self.input.setPlaceholderText("Meow is working...")
        self.sprite.hold()
        self.sprite.go("work")
        self.say("One moment...")

        self.messages.append({"role": "user", "content": text})
        self.worker = Worker(self.messages)
        self.worker.done.connect(self._on_done)
        self.worker.start()

    def _on_done(self, reply):
        self.busy = False
        self.sprite.thinking = False
        self.confirm_row.hide()
        trim(self.messages)
        self.input.setEnabled(True)
        self.input.setPlaceholderText(PLACEHOLDER)
        failed = reply.startswith("I could not reach")
        if not failed:
            self._levelled(self.pet.task_reward())
            self.pet.save()
        self._mood("idle" if failed else "happy", HAPPY_MS)
        self.last_full = reply
        if len(reply) > MAX_BUBBLE_CHARS:
            short = reply[:MAX_BUBBLE_CHARS].rsplit(" ", 1)[0]
            reply = short + " ...\n(right-click me > Show full answer)"
        self.say(reply)
        self.input.setFocus()

    # ---- permission questions (called by safety.py from the worker thread) ----
    def _ask_from_worker(self, question):
        event = threading.Event()
        self._confirm_event = event
        self._confirm_result = False
        self.confirm_requested.emit(question)
        event.wait(timeout=180)             # no answer for 3 minutes counts as "No"
        return self._confirm_result

    def _show_confirm(self, question):
        self.say(question)
        self.input.hide()
        self.confirm_row.show()
        self._relayout()
        self.activateWindow()

    def _answer(self, yes):
        self._confirm_result = yes
        self.confirm_row.hide()
        self.input.show()
        self._relayout()
        if self._confirm_event is not None:
            self._confirm_event.set()

    def _hide_chat(self):
        if self.busy:
            self.idle.start()
            return
        self.reply.hide()
        self.user_bubble.hide()
        self.input.hide()
        self._relayout()
        self._settle()

    def _show_chat(self):
        if not self.reply.full:
            self.reply.set_text(GREETING)
        self.reply.shown = self.reply.full
        self.reply.show()
        self.input.show()
        self._relayout()
        self.activateWindow()
        self.input.setFocus()
        self.idle.start()
        self._settle()

    def show_full_answer(self):
        if not self.last_full:
            return
        dialog = QDialog()
        dialog.setWindowTitle("Meow's answer")
        dialog.resize(580, 520)
        dialog.setStyleSheet(
            "QDialog { background: #1c1426; }"
            "QTextEdit { background: #241a30; color: #f6ecfa; border: 1px solid #d63384;"
            " border-radius: 8px; padding: 8px; font-size: 11pt; }"
        )
        layout = QVBoxLayout(dialog)
        box = QTextEdit()
        box.setReadOnly(True)
        box.setPlainText(self.last_full)
        layout.addWidget(box)
        self._dialog = dialog           # keep a reference so it is not garbage collected
        dialog.show()

    def _relayout(self):
        """Resize to fit the visible bubbles while keeping her feet in the same place."""
        bottom = self.y() + self.height()
        self.layout().activate()
        self.adjustSize()
        self.move(self.x(), bottom - self.height())

    # ---- outfits, tray, menu -----------------------------------------------
    def _settle(self):
        """Resting state: sitting up when the chat is open, free time (sleep, play) when hidden."""
        if self.busy:
            return
        if self.focus.running:
            self.sprite.hold()
            self.sprite.go("work")
            return
        awake = self.input.isVisible() or self.confirm_row.isVisible()
        self.sprite.settle(awake)

    def _mood(self, kind, ms):
        """Show a mood for a short time, then go back to the resting state."""
        self.sprite.hold()
        self.sprite.go(kind)
        self._mood_id += 1
        mood_id = self._mood_id
        QTimer.singleShot(ms, lambda: self._settle() if mood_id == self._mood_id else None)

    def _place_reply(self):
        """Put the speech bubble (and its little tail) above the cat."""
        layout = self.reply_row.layout()
        if self.sprite.home:
            width = self.reply.width()
            cx = self.sprite.target_x
            left = int(_clamp(cx - width / 2, 0, max(0, self.sprite.W - width)))
            layout.setContentsMargins(left, 0, 0, 0)
            self.reply.tail_x = int(_clamp(cx - left - 11, 16, width - 40))
        else:
            layout.setContentsMargins(0, 0, 0, 0)
            self.reply.tail_x = 44
        self.reply.update()

    def toggle_home(self):
        """Switch between the plain floating cat and the cat's home."""
        on = not self.sprite.home
        right, bottom = self.x() + self.width(), self.y() + self.height()
        self.sprite.set_home(on)
        self.sprite.go("work" if self.busy else "idle")
        self._sync_panels()
        self._place_reply()
        self.layout().activate()
        self.adjustSize()
        screen = QApplication.primaryScreen().availableGeometry()
        x = int(_clamp(right - self.width(), screen.left(), max(screen.left(), screen.right() - self.width())))
        self.move(x, bottom - self.height())
        QSettings("MeowAssistant", "Meow").setValue("home", "1" if on else "0")
        self._settle()

    def set_style(self, key, choice):
        self.sprite.set_style(key, choice)
        QSettings("MeowAssistant", "Meow").setValue("home_" + key, choice)

    def _build_tray(self):
        self.tray = None
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = QSystemTrayIcon(QIcon(str(ICON)), self)
        menu = QMenu()
        show = QAction("Show Meow", self)
        show.triggered.connect(self._show_from_tray)
        quit_ = QAction("Quit", self)
        quit_.triggered.connect(QApplication.quit)
        menu.addAction(show)
        menu.addAction(quit_)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(
            lambda reason: self._show_from_tray() if reason == QSystemTrayIcon.Trigger else None)
        self.tray.show()
        self._tray_menu = menu

    def _show_from_tray(self):
        self.show()
        self.raise_()
        self.activateWindow()

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        menu.setStyleSheet(MENU_STYLE)
        if self.last_full:
            menu.addAction("Show full answer", self.show_full_answer)
        menu.addAction("Hide Meow" if self.tray else "Hide chat",
                       self.hide if self.tray else self._hide_chat)
        home = menu.addAction("Home view   (Ctrl+H)", self.toggle_home)
        home.setCheckable(True)
        home.setChecked(self.sprite.home)
        care = menu.addMenu("Care and games")
        care.addAction("Feed...", lambda: self.feed_menu(event.globalPos()))
        care.addAction("Pet Meow", self.pet_her)
        care.addAction("Shop", self.open_shop)
        care.addAction("Play Fish Catch", self.open_game)
        outfit = menu.addMenu("Outfit")
        outfit.addAction("None", lambda: self.wear(None))
        for oid in sorted(self.pet.outfits):
            action = outfit.addAction(petmod.OUTFITS[oid][0], lambda o=oid: self.wear(o))
            action.setCheckable(True)
            action.setChecked(self.pet.worn == oid)
        if not self.pet.outfits:
            outfit.addAction("(buy outfits in the shop)").setEnabled(False)
        mood = menu.addMenu("Personality")
        group = QActionGroup(mood)
        for name in petmod.PERSONALITIES:
            action = mood.addAction(name, lambda n=name: self.set_personality(n))
            action.setCheckable(True)
            action.setChecked(self.pet.personality == name)
            group.addAction(action)
        focus_menu = menu.addMenu("Focus timer")
        if self.focus.running:
            focus_menu.addAction(f"Stop ({self.focus.label()} left)", self.stop_focus)
        else:
            for minutes in focusmod.PRESETS:
                coins, _xp = focusmod.reward_for(minutes)
                focus_menu.addAction(f"{minutes} minutes  (+{coins} coins)", lambda mn=minutes: self.start_focus(mn))
        sound_menu = menu.addMenu("Ambient sound")
        group_s = QActionGroup(self)
        for key, label in (("", "Off"),) + tuple(SOUNDS.items()):
            action = sound_menu.addAction(label, lambda k=key: self.set_ambient(k or None))
            action.setCheckable(True)
            action.setChecked((self.ambient.current or "") == key)
            group_s.addAction(action)
        sound_menu.addSeparator()
        vol_group = QActionGroup(self)
        for label, vol in (("Quiet", 0.2), ("Medium", 0.4), ("Loud", 0.7)):
            action = sound_menu.addAction("Volume: " + label, lambda v=vol: self.set_ambient_volume(v))
            action.setCheckable(True)
            action.setChecked(abs(self.ambient.volume - vol) < 0.05)
            vol_group.addAction(action)
        aware = menu.addAction("Screen awareness (window titles only)", self.toggle_awareness)
        aware.setCheckable(True)
        aware.setChecked(self.awareness_on)
        decor = menu.addMenu("Decorate home")
        for key, title in (("cushion", "Cushion"), ("furball", "Ball of yarn"), ("wall", "Walls")):
            sub = decor.addMenu(title)
            group = QActionGroup(sub)
            for choice in PALETTE[key]:
                action = sub.addAction(choice, lambda k=key, c=choice: self.set_style(k, c))
                action.setCheckable(True)
                action.setChecked(self.sprite.style[key] == choice)
                group.addAction(action)
        size_menu = menu.addMenu("Size")
        for label in SIZES:
            action = size_menu.addAction(label, lambda l=label: self.set_size(l))
            action.setCheckable(True)
            action.setChecked(SIZES[label] == self.sprite.h)
        menu.addSeparator()
        menu.addAction("Brain setup (Ollama)...", self.open_brain_setup)
        menu.addAction("Quit", QApplication.quit)
        menu.exec(event.globalPos())

    def set_size(self, label):
        """Change the cat's size, keeping her feet in the same place, and remember it."""
        bottom = self.y() + self.height()
        self.sprite.set_height(SIZES[label])
        self._sync_panels()
        self._place_reply()
        self.layout().activate()
        self.adjustSize()
        self.move(self.x(), bottom - self.height())
        QSettings("MeowAssistant", "Meow").setValue("size", label)

    # ---- mouse: drag to move, click to toggle chat -------------------------
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            self._dragged = False

    def mouseMoveEvent(self, event):
        if self._drag_offset is not None and event.buttons() & Qt.LeftButton:
            self._dragged = True
            self.move(event.globalPosition().toPoint() - self._drag_offset)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and not self._dragged:
            pos = event.position().toPoint()
            if self.sprite.geometry().contains(pos):
                target = self.sprite.hit(pos - self.sprite.pos())
                if target == "ball":
                    self.sprite.poke_ball(allow_play=not self.busy)
                    self._levelled(self.pet.play_reward())
                    if time.time() - self._poke_coin_at > 45:          # now and then she finds a coin
                        self._poke_coin_at = time.time()
                        self.pet.coins += 1
                        self.remark("I found a coin under the yarn!", 3500)
                elif target == "bowl":
                    self.feed_menu(event.globalPosition().toPoint())
                elif target == "cat":
                    if self._skip_release:
                        self._skip_release = False
                    else:
                        self._click_timer.start()
        self._drag_offset = None

    def _toggle_chat(self):
        if self.input.isVisible():
            self._hide_chat()
        else:
            self._show_chat()

    def mouseDoubleClickEvent(self, event):
        """Double-click pets the cat."""
        pos = event.position().toPoint()
        if self.sprite.geometry().contains(pos) and self.sprite.hit(pos - self.sprite.pos()) != "cat":
            return                      # a double-click on the yarn or the room is not a pet
        self._click_timer.stop()
        self._skip_release = True
        if not self.busy:
            self._levelled(self.pet.pet_her())
            self._mood("happy", 2500)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self._hide_chat()

    def closeEvent(self, event):
        self.pet.save()
        QApplication.quit()
        event.accept()


def main():
    if sys.platform.startswith("win"):
        try:                                    # gives the taskbar our icon instead of Python's
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("meow.assistant")
        except Exception:
            pass
    signal.signal(signal.SIGINT, signal.SIG_DFL)     # makes Ctrl+C in the terminal close her
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon(str(ICON)))
    app.setQuitOnLastWindowClosed(False)
    window = Meow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
