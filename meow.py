"""
Meow - a floating desktop assistant (PySide6).

No window frame, no rectangle: just Meow standing on your desktop with a
chat bubble above her head. Type into the purple bubble to give her a command.

Run:  python meow.py

Controls
  click Meow ........ show / hide the chat bubbles
  drag Meow ......... move her anywhere on the screen
  double-click .......... change outfit
  right-click ........... menu (outfit, hide, quit)
  Esc ................... hide the chat bubbles
  type exit / quit ...... close Meow (also Ctrl+Q, or Ctrl+C in the terminal)
"""

import math
import signal
import sys
import threading
from pathlib import Path

from PySide6.QtCore import QRect, QRectF, Qt, QThread, QTimer, Signal
from PySide6.QtGui import (QAction, QColor, QFont, QFontMetrics, QIcon, QKeySequence,
                           QPainter, QPainterPath, QPen, QPixmap, QShortcut)
from PySide6.QtWidgets import (QApplication, QDialog, QHBoxLayout, QLineEdit, QMenu,
                               QPushButton, QSystemTrayIcon, QTextEdit, QVBoxLayout, QWidget)

import safety
from assistant import SYSTEM_PROMPT, run_agent, trim

# ----------------------------------------------------------------------------
# Settings you can change
# ----------------------------------------------------------------------------
BASE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
SPRITES = BASE / "assets" / "sprites"
ICON = BASE / "assets" / "icon.png"

WIN_W = 340                 # window width in pixels
SPRITE_H = 430              # height of the character area
BOB = 5                     # how far she floats up and down
OUTFITS = ["cat_idle", "cat_working", "cat_happy", "cat_sleep"]
WORKING_OUTFIT = "cat_working"                     # outfit she wears while working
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
# The character, gently floating up and down
# ----------------------------------------------------------------------------
class Sprite(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(WIN_W, SPRITE_H)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.pix = QPixmap()
        self.t = 0.0
        self.speed = 0.07
        timer = QTimer(self)
        timer.timeout.connect(self._tick)
        timer.start(33)

    def set_sprite(self, name):
        pix = QPixmap(str(SPRITES / f"{name}.png"))
        if pix.isNull():
            return
        pix = pix.scaledToHeight(SPRITE_H - 2 * BOB - 4, Qt.SmoothTransformation)
        if pix.width() > WIN_W - 10:
            pix = pix.scaledToWidth(WIN_W - 10, Qt.SmoothTransformation)
        self.pix = pix
        self.update()

    def _tick(self):
        self.t += self.speed
        self.update()

    def paintEvent(self, _event):
        if self.pix.isNull():
            p = QPainter(self)
            p.setRenderHint(QPainter.Antialiasing)
            p.setPen(QPen(QColor(214, 51, 132), 2))
            p.setBrush(QColor(40, 26, 56, 230))
            p.drawRoundedRect(QRectF(90, 20, self.width() - 180, self.height() - 40), 30, 30)
            p.setPen(QColor(246, 236, 250))
            p.drawText(QRectF(90, 20, self.width() - 180, self.height() - 40),
                       Qt.AlignCenter | Qt.TextWordWrap,
                       "Add your sprites\nto assets/sprites")
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        sway = math.sin(self.t * 0.5) * 3 if self.speed > 0.1 else 0
        x = (self.width() - self.pix.width()) / 2 + sway
        y = self.height() - self.pix.height() - BOB + math.sin(self.t) * BOB
        p.drawPixmap(int(x), int(y), self.pix)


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
        self.sprite.set_sprite(OUTFITS[self.outfit])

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

        layout.addWidget(self.reply, 0, Qt.AlignLeft)
        layout.addWidget(self.user_bubble, 0, Qt.AlignRight)
        layout.addWidget(self.confirm_row)
        layout.addWidget(self.input)
        layout.addWidget(self.sprite)
        self.user_bubble.hide()

        self.type_timer = QTimer(self)
        self.type_timer.timeout.connect(self._type_tick)
        self.idle = QTimer(self)
        self.idle.setSingleShot(True)
        self.idle.setInterval(IDLE_HIDE_MS)
        self.idle.timeout.connect(self._hide_chat)

        QShortcut(QKeySequence("Ctrl+Q"), self, activated=QApplication.quit)
        self._build_tray()
        self.say(GREETING)

        self.adjustSize()
        screen = QApplication.primaryScreen().availableGeometry()
        self.move(screen.right() - self.width() - 20, screen.bottom() - self.height() - 10)

    # ---- chat ------------------------------------------------------------
    def say(self, text):
        self.reply.set_text(text, reveal=True)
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
        self.sprite.set_sprite(WORKING_OUTFIT)
        self.sprite.speed = 0.25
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
        self.sprite.set_sprite(OUTFITS[self.outfit])
        self.sprite.speed = 0.07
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
    def next_outfit(self):
        self.outfit = (self.outfit + 1) % len(OUTFITS)
        self.sprite.set_sprite(OUTFITS[self.outfit])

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
        menu.addAction("Change outfit", self.next_outfit)
        menu.addAction("Hide Meow" if self.tray else "Hide chat",
                       self.hide if self.tray else self._hide_chat)
        menu.addSeparator()
        menu.addAction("Quit", QApplication.quit)
        menu.exec(event.globalPos())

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
            if self.sprite.geometry().contains(event.position().toPoint()):
                if self.input.isVisible():
                    self._hide_chat()
                else:
                    self._show_chat()
        self._drag_offset = None

    def mouseDoubleClickEvent(self, event):
        self.next_outfit()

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