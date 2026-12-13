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
  right-click ....... menu (home, colours, size, hide, quit)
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
                           QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QShortcut)
from PySide6.QtWidgets import (QApplication, QDialog, QHBoxLayout, QLineEdit, QMenu,
                               QPushButton, QSystemTrayIcon, QTextEdit, QVBoxLayout, QWidget)

import safety
from assistant import SYSTEM_PROMPT, run_agent, trim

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
         "eyes_happy", "eyes_closed", "mouth_w", "mouth_open", "mouth_o", "glasses", "hearts", "zzz"]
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
        self._cache = {}
        self.rig_ok = True
        self._next_blink, self._blink_t = 2.0, -1.0
        self._next_twitch, self._twitch_t, self._twitch_ear = 3.0, -1.0, "ear_l"
        self.ball = {"x": 0.0, "y": 0.0, "vx": 0.0, "vy": 0.0, "ang": 0.0}
        rng = random.Random(7)
        self._words = [[rng.choice((0.12, 0.2, 0.28, 0.16)) for _ in range(4)] for _ in range(4)]
        self.setAttribute(Qt.WA_TransparentForMouseEvents)

        self.auto_timer = QTimer(self)
        self.auto_timer.setSingleShot(True)
        self.auto_timer.timeout.connect(self._on_timer)
        timer = QTimer(self)
        timer.timeout.connect(self._tick)
        timer.start(33)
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
        options = [("sleep", 0.40, (25000, 50000)), ("play", 0.35, (9000, 15000)),
                   ("idle", 0.25, (6000, 10000))]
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
        return None

    # ---- animation step ------------------------------------------------------
    def _tick(self):
        self.clock += 1 / 30
        self._schedule_blinks()
        if self.home:
            self._step_home()
        self.update()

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
        goal = 0.08 * self.cat_h if on_cushion else (0.13 * self.cat_h if at_desk else 0.0)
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
        sky.setColorAt(0, QColor("#1b1440") if night else QColor("#bfe3ff"))
        sky.setColorAt(1, QColor("#3a2d6a") if night else QColor("#e8f5ff"))
        p.setBrush(sky)
        p.setPen(QPen(OUTLINE, 3))
        p.drawRoundedRect(QRectF(wx, wy, ww, wh), 8, 8)
        p.drawLine(int(wx + ww / 2), int(wy), int(wx + ww / 2), int(wy + wh))
        p.drawLine(int(wx), int(wy + wh / 2), int(wx + ww), int(wy + wh / 2))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#fff1a8") if night else QColor("#ffffff"))
        if night:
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
        if eyes in ("open", "focus", "wide") and 0 <= t - self._blink_t < 0.13:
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
        if glasses:
            self._blit(p, "glasses", ox, oy)
        p.restore()
        self._blit(p, "collar", ox, oy, dy=head_dy * 0.2)
        if a == "sleep":
            phase = (t * 0.45) % 1.0
            self._blit(p, "zzz", ox, oy, dy=-phase * 34, opacity=math.sin(phase * math.pi))
        elif a == "happy":
            phase = (t * 0.9) % 1.0
            self._blit(p, "hearts", ox, oy, dy=-phase * 24, opacity=min(1.0, math.sin(phase * math.pi) * 1.4))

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
        ch, cw = self.cat_h, self.cat_w
        w, h = 1.3 * cw, 0.2 * ch
        x, y = self.cushion_x - w / 2, self.feet_y - 0.17 * ch
        base = QColor(PALETTE["cushion"][self.style["cushion"]])
        p.save()
        if front_only:                  # redraw the cushion over her feet so she sinks into it
            p.setClipRect(QRectF(0, y + 0.02 * ch, self.W, self.H))
        p.setPen(QPen(base.darker(140), 2.5))
        p.setBrush(base)
        p.drawRoundedRect(QRectF(x, y, w, h), h * 0.5, h * 0.5)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 70))
        p.drawRoundedRect(QRectF(x + w * 0.12, y + h * 0.14, w * 0.5, h * 0.18), h * 0.09, h * 0.09)
        p.setBrush(base.darker(120))
        p.drawEllipse(QPointF(self.cushion_x, y + h * 0.5), h * 0.09, h * 0.09)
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
class Meow(QWidget):
    confirm_requested = Signal(str)     # lets the worker thread ask a Yes/No question

    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowTitle("Meow")

        self.messages = [{"role": "system", "content": SYSTEM_PROMPT + PERSONA}]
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

        self.sprite = Sprite()
        self.sprite.go("idle")
        self._mood_id = 0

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

        layout.addWidget(self.reply_row)
        layout.addWidget(self.user_bubble, 0, Qt.AlignRight)
        layout.addWidget(self.confirm_row, 0, Qt.AlignHCenter)
        layout.addWidget(self.input, 0, Qt.AlignHCenter)
        layout.addWidget(self.sprite)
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
        self._place_reply()
        self.adjustSize()
        screen = QApplication.primaryScreen().availableGeometry()
        self.move(screen.right() - self.width() - 20, screen.bottom() - self.height() - 10)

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
        self.confirm_row.hide()
        trim(self.messages)
        self.input.setEnabled(True)
        self.input.setPlaceholderText(PLACEHOLDER)
        failed = reply.startswith("I could not reach")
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
        self.sprite.go("idle")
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
        menu.setStyleSheet(
            "QMenu { background: #1c1426; color: #f6ecfa; border: 1px solid #d63384; padding: 4px; }"
            "QMenu::item { padding: 6px 22px; }"
            "QMenu::item:selected { background: #52225a; }"
        )
        if self.last_full:
            menu.addAction("Show full answer", self.show_full_answer)
        menu.addAction("Hide Meow" if self.tray else "Hide chat",
                       self.hide if self.tray else self._hide_chat)
        home = menu.addAction("Home view   (Ctrl+H)", self.toggle_home)
        home.setCheckable(True)
        home.setChecked(self.sprite.home)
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
        menu.addAction("Quit", QApplication.quit)
        menu.exec(event.globalPos())

    def set_size(self, label):
        """Change the cat's size, keeping her feet in the same place, and remember it."""
        bottom = self.y() + self.height()
        self.sprite.set_height(SIZES[label])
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
            self._mood("happy", 2500)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self._hide_chat()

    def closeEvent(self, event):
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
