"""First-run brain check: is Ollama installed and running, and has the model been downloaded?

Meow thinks with a small model that runs on this computer through Ollama. This window finds out what is
missing and fixes what it can (it downloads the model with a progress bar). Nothing leaves this computer
except the download itself, which comes from ollama.com.
"""

import json
import urllib.request
import webbrowser

from PySide6.QtCore import QThread, Qt, QTimer, Signal
from PySide6.QtWidgets import (QDialog, QLabel, QProgressBar, QPushButton, QHBoxLayout, QVBoxLayout)

HOST = "http://localhost:11434"
DOWNLOAD_URL = "https://ollama.com/download"
READY, NO_OLLAMA, NO_MODEL = "ready", "no_ollama", "no_model"


def installed_models(timeout=2.0):
    """Names of the downloaded models, or None when Ollama cannot be reached."""
    try:
        with urllib.request.urlopen(HOST + "/api/tags", timeout=timeout) as resp:
            return [m.get("name", "") for m in json.load(resp).get("models", [])]
    except Exception:
        return None


def status(model):
    models = installed_models()
    if models is None:
        return NO_OLLAMA
    wanted = {model, model + ":latest"} if ":" not in model else {model}
    return READY if any(m in wanted for m in models) else NO_MODEL


class PullWorker(QThread):
    """Downloads a model through Ollama and reports progress."""
    progress = Signal(str, int)         # message, percent (-1 when unknown)
    finished_ok = Signal(bool, str)

    def __init__(self, model):
        super().__init__()
        self.model = model

    def run(self):
        try:
            body = json.dumps({"model": self.model, "stream": True}).encode()
            req = urllib.request.Request(HOST + "/api/pull", data=body, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                for raw in resp:
                    if not raw.strip():
                        continue
                    msg = json.loads(raw)
                    if msg.get("error"):
                        self.finished_ok.emit(False, msg["error"])
                        return
                    total, done = msg.get("total"), msg.get("completed")
                    pct = int(done * 100 / total) if total and done is not None else -1
                    self.progress.emit(msg.get("status", "working"), pct)
            self.finished_ok.emit(True, "")
        except Exception as exc:
            self.finished_ok.emit(False, str(exc))


STYLE = """
QDialog { background: #1d1428; }
QLabel { color: #f6ecfa; font-size: 13px; }
QLabel#title { font-size: 17px; font-weight: bold; color: #ffd9ec; }
QLabel#small { color: #bfaed6; font-size: 11px; }
QPushButton { background: #3d2a5c; color: #f6ecfa; border: 2px solid #a078e6; border-radius: 14px; padding: 7px 16px; }
QPushButton:hover { background: #5a3d86; }
QPushButton:disabled { color: #8a7aa3; border-color: #5b4a7a; }
QProgressBar { border: 2px solid #a078e6; border-radius: 9px; background: #2a1d3b; text-align: center; color: #f6ecfa; height: 18px; }
QProgressBar::chunk { background: #ff7fae; border-radius: 7px; }
"""


class SetupDialog(QDialog):
    """Shows what Meow's brain still needs and offers the one button that fixes it."""
    ready = Signal()

    def __init__(self, model, parent=None):
        super().__init__(parent)
        self.model = model
        self.worker = None
        self.setWindowTitle("Meow's brain")
        self.setStyleSheet(STYLE)
        self.setMinimumWidth(420)
        box = QVBoxLayout(self)
        box.setSpacing(10)
        self.title = QLabel()
        self.title.setObjectName("title")
        self.text = QLabel()
        self.text.setWordWrap(True)
        self.bar = QProgressBar()
        self.bar.hide()
        self.note = QLabel()
        self.note.setObjectName("small")
        self.note.setWordWrap(True)
        row = QHBoxLayout()
        self.main_btn = QPushButton()
        self.retry_btn = QPushButton("Check again")
        self.close_btn = QPushButton("Later")
        row.addWidget(self.main_btn)
        row.addWidget(self.retry_btn)
        row.addStretch(1)
        row.addWidget(self.close_btn)
        for w in (self.title, self.text, self.bar, self.note):
            box.addWidget(w)
        box.addLayout(row)
        self.main_btn.clicked.connect(self._main)
        self.retry_btn.clicked.connect(self.refresh)
        self.close_btn.clicked.connect(self.close)
        self.state = None
        self.refresh()

    def refresh(self):
        self.state = status(self.model)
        self.bar.hide()
        self.retry_btn.setEnabled(True)
        self.main_btn.setEnabled(True)
        if self.state == READY:
            self.title.setText("Meow's brain is ready ✨")
            self.text.setText("Everything is set up. You can start asking Meow to do things.")
            self.note.setText("")
            self.main_btn.hide()
            self.retry_btn.hide()
            self.close_btn.setText("Let's go")
            self.ready.emit()
        elif self.state == NO_OLLAMA:
            self.title.setText("Meow needs Ollama")
            self.text.setText("Meow thinks on your own computer using a free program called Ollama. "
                              "It isn't installed or running yet.")
            self.note.setText("1) Click the button and install Ollama (about 1 minute).  2) Open Ollama once so it keeps "
                              "running in the tray.  3) Come back and click 'Check again'.")
            self.main_btn.setText("Download Ollama")
            self.main_btn.show()
            self.retry_btn.show()
            self.close_btn.setText("Later")
        else:
            self.title.setText("One more step: download the brain")
            self.text.setText(f"Ollama is running. Meow just needs its small model ({self.model}, about 2 GB). "
                              "It downloads once and works offline afterwards.")
            self.note.setText("You can keep using your computer while it downloads.")
            self.main_btn.setText("Download the brain")
            self.main_btn.show()
            self.retry_btn.show()
            self.close_btn.setText("Later")

    def _main(self):
        if self.state == NO_OLLAMA:
            webbrowser.open(DOWNLOAD_URL)
            return
        self.main_btn.setEnabled(False)
        self.retry_btn.setEnabled(False)
        self.bar.setRange(0, 0)
        self.bar.show()
        self.text.setText("Downloading... please keep this window open.")
        self.worker = PullWorker(self.model)
        self.worker.progress.connect(self._progress)
        self.worker.finished_ok.connect(self._done)
        self.worker.start()

    def _progress(self, message, pct):
        if pct >= 0:
            self.bar.setRange(0, 100)
            self.bar.setValue(pct)
            self.bar.setFormat(f"{pct}%")
        else:
            self.bar.setRange(0, 0)
        self.note.setText(message)

    def _done(self, ok, error):
        if ok:
            self.refresh()
        else:
            self.bar.hide()
            self.main_btn.setEnabled(True)
            self.retry_btn.setEnabled(True)
            self.text.setText("The download did not finish.")
            self.note.setText(f"{error}\nCheck your internet and try again.")

    def closeEvent(self, event):
        if self.worker is not None and self.worker.isRunning():
            self.worker.requestInterruption()
        super().closeEvent(event)
