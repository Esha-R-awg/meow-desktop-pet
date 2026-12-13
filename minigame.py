"""
Fish Catch: a 30-second mini-game. Move the mouse (or use the left/right arrow keys) so
Meow catches the falling fish. Golden fish are worth 3, the green ones are rotten (-2),
and catching fish in a row builds a combo. Coins you win are spent in the shop.
"""

import math
import random
from pathlib import Path

from PySide6.QtCore import QElapsedTimer, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QDialog, QHBoxLayout, QPushButton, QVBoxLayout, QWidget

GAME_SECONDS = 30
W, H = 420, 480
CAT_PARTS_HAPPY = ["tail", "body", "collar", "ear_l", "ear_r", "head", "eyes_happy", "mouth_open"]
CAT_PARTS_NORMAL = ["tail", "body", "collar", "ear_l", "ear_r", "head", "eyes_wide", "mouth_o"]
CAT_PARTS_YUCK = ["tail", "body", "collar", "ear_l", "ear_r", "head", "eyes_closed", "mouth_o"]


def _compose(rig, names, height):
    full = QPixmap(600, 720)
    full.fill(Qt.transparent)
    p = QPainter(full)
    for n in names:
        pix = QPixmap(str(Path(rig) / f"{n}.png"))
        if not pix.isNull():
            p.drawPixmap(0, 0, pix)
    p.end()
    return full.scaledToHeight(height, Qt.SmoothTransformation)


class Field(QWidget):
    scored = Signal(int)            # final score, emitted once when time runs out

    def __init__(self, rig, rng=None):
        super().__init__()
        self.setFixedSize(W, H)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.rng = rng or random.Random()
        self.cat_h = 130
        self.pix = {k: _compose(rig, names, self.cat_h)
                    for k, names in (("happy", CAT_PARTS_HAPPY), ("normal", CAT_PARTS_NORMAL),
                                     ("yuck", CAT_PARTS_YUCK))}
        self.cat_w = self.pix["normal"].width() * 0.55         # catching width (the body)
        self.setAttribute(Qt.WA_OpaquePaintEvent)
        self._bg = None
        self.reset()
        self._clock = QElapsedTimer()
        self._clock.start()
        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.timeout.connect(self._frame)
        self.timer.start(16)

    def _frame(self):
        """Real elapsed time, so the game never runs in slow motion if a frame is late."""
        dt = min(0.05, self._clock.restart() / 1000.0)
        self.step(dt)

    def _background(self):
        if self._bg is None:
            bg = QPixmap(W, H)
            q = QPainter(bg)
            q.fillRect(bg.rect(), QColor("#2a1f45"))
            q.setPen(Qt.NoPen)
            q.setBrush(QColor(255, 255, 255, 120))
            for i in range(26):
                r = random.Random(i)
                q.drawEllipse(QPointF(r.uniform(5, W - 5), r.uniform(5, H - 90)), 1.5, 1.5)
            q.setBrush(QColor("#3b2d5c"))
            q.drawRect(QRectF(0, H - 36, W, 36))
            q.end()
            self._bg = bg
        return self._bg

    # ---- state --------------------------------------------------------------
    def reset(self):
        self.state = "ready"            # ready, playing, over
        self.x = W / 2
        self.keys = 0                   # -1 left, +1 right
        self.items = []
        self.score = 0
        self.combo = 0
        self.best_combo = 0
        self.time_left = float(GAME_SECONDS)
        self.spawn_in = 0.4
        self.face, self.face_t = "normal", 0.0
        self.popups = []                # floating "+1" texts
        self._sent = False

    def start(self):
        self.reset()
        self.state = "playing"
        self.setFocus()

    # ---- one step of the game (dt in seconds) -------------------------------------
    def step(self, dt):
        self.face_t = max(0.0, self.face_t - dt)
        if self.face_t == 0.0:
            self.face = "normal"
        for pop in self.popups:
            pop[2] += dt
        self.popups = [p for p in self.popups if p[2] < 0.8]
        if self.state != "playing":
            self.update()
            return
        self.x = max(self.cat_w / 2, min(W - self.cat_w / 2, self.x + self.keys * 330 * dt))
        self.time_left -= dt
        speed_up = 1 + (GAME_SECONDS - self.time_left) / GAME_SECONDS * 0.9
        self.spawn_in -= dt
        if self.spawn_in <= 0:
            roll = self.rng.random()
            kind = "golden" if roll < 0.12 else "rotten" if roll < 0.30 else "fish"
            self.items.append({"kind": kind, "x": self.rng.uniform(30, W - 30), "y": -20.0,
                               "vy": self.rng.uniform(130, 190) * speed_up * (1.25 if kind == "golden" else 1.0),
                               "spin": self.rng.uniform(-1, 1)})
            self.spawn_in = self.rng.uniform(0.45, 0.85) / speed_up
        mouth_y = H - self.cat_h * 0.78
        keep = []
        for it in self.items:
            it["y"] += it["vy"] * dt
            caught = (abs(it["x"] - self.x) < self.cat_w * 0.6 and mouth_y - 22 < it["y"] < mouth_y + 34)
            if caught:
                self._catch(it)
            elif it["y"] < H + 30:
                keep.append(it)
            elif it["kind"] in ("fish", "golden"):
                self.combo = 0
        self.items = keep
        if self.time_left <= 0:
            self.time_left = 0.0
            self.state = "over"
            if not self._sent:
                self._sent = True
                self.scored.emit(self.score)
        self.update()

    def _catch(self, it):
        if it["kind"] == "rotten":
            self.score = max(0, self.score - 2)
            self.combo = 0
            self.face, self.face_t = "yuck", 0.6
            self.popups.append([it["x"], it["y"], 0.0, "-2"])
            return
        base = 3 if it["kind"] == "golden" else 1
        self.combo += 1
        self.best_combo = max(self.best_combo, self.combo)
        mult = 1 + min(2, self.combo // 5)
        self.score += base * mult
        self.face, self.face_t = "happy", 0.35
        self.popups.append([it["x"], it["y"], 0.0, f"+{base * mult}"])

    # ---- input ------------------------------------------------------------------------
    def mouseMoveEvent(self, e):
        if self.state == "playing":
            self.x = max(self.cat_w / 2, min(W - self.cat_w / 2, e.position().x()))

    def mousePressEvent(self, e):
        if self.state in ("ready", "over"):
            self.start()

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key_Left, Qt.Key_A):
            self.keys = -1
        elif e.key() in (Qt.Key_Right, Qt.Key_D):
            self.keys = 1
        elif e.key() in (Qt.Key_Space, Qt.Key_Return) and self.state != "playing":
            self.start()
        else:
            super().keyPressEvent(e)

    def keyReleaseEvent(self, e):
        if e.key() in (Qt.Key_Left, Qt.Key_A, Qt.Key_Right, Qt.Key_D) and not e.isAutoRepeat():
            self.keys = 0

    # ---- drawing ----------------------------------------------------------------------
    def _fish(self, p, it):
        colors = {"fish": ("#5ec8ff", "#2b8fd0"), "golden": ("#ffd54f", "#e0a000"), "rotten": ("#9cc46a", "#5f8a35")}
        body, edge = (QColor(c) for c in colors[it["kind"]])
        p.save()
        p.translate(it["x"], it["y"])
        p.rotate(math.sin(it["y"] / 25 + it["spin"]) * 14 + 90)
        p.setPen(QPen(edge, 2))
        p.setBrush(body)
        p.drawEllipse(QPointF(0, 0), 16, 9)
        tail = QPainterPath()
        tail.moveTo(-13, 0)
        tail.lineTo(-25, -9)
        tail.lineTo(-25, 9)
        tail.closeSubpath()
        p.drawPath(tail)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#fff"))
        p.drawEllipse(QPointF(8, -2), 3.2, 3.2)
        p.setBrush(QColor("#2a1a40"))
        p.drawEllipse(QPointF(9, -2), 1.6, 1.6)
        if it["kind"] == "golden":
            p.setBrush(QColor(255, 255, 255, 150))
            p.drawEllipse(QPointF(-3, -4), 5, 2)
        p.restore()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.drawPixmap(0, 0, self._background())          # night sky and floor (drawn once, then reused)
        for it in self.items:
            self._fish(p, it)
        pix = self.pix[self.face]
        p.drawPixmap(int(self.x - pix.width() / 2), H - pix.height() - 6, pix)
        # heads-up display
        p.setPen(QColor("#f6ecfa"))
        p.setFont(QFont("Segoe UI", 12, QFont.Bold))
        p.drawText(QRectF(12, 8, 160, 26), Qt.AlignLeft, f"Score  {self.score}")
        p.drawText(QRectF(W - 172, 8, 160, 26), Qt.AlignRight, f"Time  {int(math.ceil(self.time_left))}")
        if self.combo >= 2:
            p.setPen(QColor("#ffd45a"))
            p.drawText(QRectF(0, 8, W, 26), Qt.AlignCenter, f"Combo x{1 + min(2, self.combo // 5)}  ({self.combo})")
        for x, y, t, text in self.popups:
            p.setPen(QColor(255, 212, 90, int(255 * (1 - t / 0.8))))
            p.setFont(QFont("Segoe UI", 13, QFont.Bold))
            p.drawText(QPointF(x - 10, y - t * 60), text)
        if self.state != "playing":
            p.setBrush(QColor(20, 12, 34, 190))
            p.setPen(Qt.NoPen)
            p.drawRoundedRect(QRectF(50, 150, W - 100, 170), 22, 22)
            p.setPen(QColor("#f6ecfa"))
            p.setFont(QFont("Segoe UI", 16, QFont.Bold))
            if self.state == "ready":
                p.drawText(QRectF(50, 165, W - 100, 40), Qt.AlignCenter, "Fish Catch")
                p.setFont(QFont("Segoe UI", 10))
                p.drawText(QRectF(70, 205, W - 140, 100), Qt.AlignCenter | Qt.TextWordWrap,
                           "Move the mouse (or use the arrow keys) to catch fish.\n"
                           "Gold fish = 3 points. Green fish are rotten (-2).\n\nClick to start!")
            else:
                p.drawText(QRectF(50, 165, W - 100, 40), Qt.AlignCenter, f"Score {self.score}")
                p.setFont(QFont("Segoe UI", 10))
                p.drawText(QRectF(70, 205, W - 140, 100), Qt.AlignCenter | Qt.TextWordWrap,
                           f"Best combo: {self.best_combo}\nYou earned {max(1, self.score // 2)} coins!\n\n"
                           "Click to play again")


class GameDialog(QDialog):
    finished_with = Signal(int)

    def __init__(self, rig, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Fish Catch")
        self.setStyleSheet("QDialog { background: #1c1426; }")
        self.field = Field(rig)
        self.field.scored.connect(self.finished_with.emit)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.addWidget(self.field)
