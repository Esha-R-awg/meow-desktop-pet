"""The shop: food, things for the room, and outfits. Spend the coins you earn."""

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QPainter, QPixmap
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QLabel, QPushButton, QScrollArea, QTabWidget,
                               QVBoxLayout, QWidget)

import pet as petmod

STYLE = """
QDialog { background: #1c1426; }
QLabel { color: #f6ecfa; }
QTabWidget::pane { border: 1px solid #a078e6; border-radius: 10px; background: #241a30; }
QTabBar::tab { background: #34224f; color: #f6ecfa; padding: 7px 18px; border-top-left-radius: 10px;
               border-top-right-radius: 10px; margin-right: 3px; }
QTabBar::tab:selected { background: #d63384; }
QPushButton { background: #52225a; color: white; border: 1.5px solid #d63384; border-radius: 14px;
              padding: 5px 16px; }
QPushButton:hover { background: #7a2f7e; }
QPushButton:disabled { background: #34224f; border-color: #5a4a78; color: #a99bc4; }
QScrollArea { border: none; background: transparent; }
QScrollArea > QWidget > QWidget { background: transparent; }
"""

BASE_PARTS = ["tail", "body", "ear_l", "ear_r", "head", "eyes_open", "mouth_w", "collar"]


def preview(rig, outfit, height=72):
    """The kitten wearing one outfit, as a small picture."""
    full = QPixmap(600, 720)
    full.fill(Qt.transparent)
    p = QPainter(full)
    for name in BASE_PARTS + ([f"acc_{outfit}"] if outfit else []):
        pix = QPixmap(str(Path(rig) / f"{name}.png"))
        if not pix.isNull():
            p.drawPixmap(0, 0, pix)
    p.end()
    return full.scaledToHeight(height, Qt.SmoothTransformation)


class ShopDialog(QDialog):
    changed = Signal(str)                # something happened: a short message for Meow to say

    def __init__(self, pet, rig, parent=None):
        super().__init__(parent)
        self.pet, self.rig = pet, rig
        self.setWindowTitle("Meow's shop")
        self.setStyleSheet(STYLE)
        self.resize(430, 520)
        outer = QVBoxLayout(self)
        top = QHBoxLayout()
        self.coin_label = QLabel()
        self.coin_label.setFont(QFont("Segoe UI", 13, QFont.Bold))
        self.note = QLabel("")
        self.note.setStyleSheet("color: #ffd45a;")
        top.addWidget(self.coin_label)
        top.addStretch()
        top.addWidget(self.note)
        outer.addLayout(top)
        self.tabs = QTabWidget()
        outer.addWidget(self.tabs)
        self.refresh()

    # ---- building the lists -----------------------------------------------------------
    def _row(self, title, sub, button_text, action, enabled=True, pix=None):
        row = QWidget()
        lay = QHBoxLayout(row)
        lay.setContentsMargins(6, 4, 6, 4)
        if pix is not None:
            pic = QLabel()
            pic.setPixmap(pix)
            pic.setFixedWidth(60)
            lay.addWidget(pic)
        text = QVBoxLayout()
        name = QLabel(title)
        name.setFont(QFont("Segoe UI", 11, QFont.Bold))
        detail = QLabel(sub)
        detail.setStyleSheet("color: #c9b8e6;")
        text.addWidget(name)
        text.addWidget(detail)
        lay.addLayout(text, 1)
        button = QPushButton(button_text)
        button.setEnabled(enabled)
        button.setCursor(Qt.PointingHandCursor)
        button.clicked.connect(action)
        lay.addWidget(button)
        return row

    def _page(self, rows):
        body = QWidget()
        lay = QVBoxLayout(body)
        lay.setContentsMargins(4, 4, 4, 4)
        for r in rows:
            lay.addWidget(r)
        lay.addStretch()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(body)
        scroll.viewport().setStyleSheet("background: transparent;")
        body.setStyleSheet("background: transparent;")
        return scroll

    def refresh(self):
        pet = self.pet
        keep = self.tabs.currentIndex()
        self.coin_label.setText(f"Coins: {pet.coins}     Level {pet.level}")
        self.tabs.clear()

        food = []
        for fid, (label, price, gain) in petmod.FOODS.items():
            perks = f"tummy +{gain['hunger']}, mood +{gain['happy']}"
            food.append(self._row(label, f"{price} coins   ({perks})", "Feed", lambda _=False, f=fid: self._feed(f),
                                  pet.coins >= price))
        self.tabs.addTab(self._page(food), "Food")

        decor = []
        for did, (label, price) in petmod.DECOR.items():
            if did in pet.bought:
                on = did in pet.shown
                decor.append(self._row(label, "In your room" if on else "Hidden",
                                       "Hide" if on else "Show", lambda _=False, d=did: self._toggle(d)))
            else:
                decor.append(self._row(label, f"{price} coins", "Buy", lambda _=False, d=did: self._buy_decor(d),
                                       pet.coins >= price))
        self.tabs.addTab(self._page(decor), "Home")

        outfits = []
        for oid, (label, price) in petmod.OUTFITS.items():
            pic = preview(self.rig, oid)
            if oid in pet.outfits:
                worn = pet.worn == oid
                outfits.append(self._row(label, "Wearing it" if worn else "You own this",
                                         "Take off" if worn else "Wear",
                                         lambda _=False, o=oid, w=worn: self._wear(None if w else o), pix=pic))
            else:
                outfits.append(self._row(label, f"{price} coins", "Buy", lambda _=False, o=oid: self._buy_outfit(o),
                                         pet.coins >= price, pix=pic))
        self.tabs.addTab(self._page(outfits), "Outfits")
        self.tabs.setCurrentIndex(max(0, keep))

    # ---- actions ---------------------------------------------------------------------------
    def _done(self, ok, message):
        self.note.setText(message)
        self.pet.save()
        self.refresh()
        if ok:
            self.changed.emit(message)

    def _feed(self, fid):
        self._done(*self.pet.feed(fid))

    def _buy_decor(self, did):
        self._done(*self.pet.buy_decor(did))

    def _toggle(self, did):
        self.pet.toggle_decor(did)
        self._done(False, "")
        self.changed.emit("")

    def _buy_outfit(self, oid):
        self._done(*self.pet.buy_outfit(oid))

    def _wear(self, oid):
        self.pet.wear(oid)
        self._done(False, "")
        self.changed.emit("")
