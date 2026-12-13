"""Cute chibi food (and a lonely little yarn ball) drawn in code, for Meow's thought bubble.

Every function paints into a square of side ~2*r centred on (cx, cy). No images are needed.
"""

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QPainterPath, QPen

INK = QColor("#5b3a4c")
BLUSH = QColor(255, 140, 160, 150)
FOODS = ("onigiri", "fish", "milk", "cookie")


def _face(p, cx, cy, r, mouth=True):
    """Two shiny dot eyes, blush and a tiny smile."""
    p.setPen(Qt.NoPen)
    p.setBrush(INK)
    for sx in (-1, 1):
        p.drawEllipse(QPointF(cx + sx * r * 0.34, cy), r * 0.1, r * 0.13)
    p.setBrush(QColor("#ffffff"))
    for sx in (-1, 1):
        p.drawEllipse(QPointF(cx + sx * r * 0.34 - r * 0.03, cy - r * 0.04), r * 0.035, r * 0.035)
    p.setBrush(BLUSH)
    for sx in (-1, 1):
        p.drawEllipse(QPointF(cx + sx * r * 0.58, cy + r * 0.16), r * 0.14, r * 0.09)
    if mouth:
        p.setPen(QPen(INK, max(1.0, r * 0.06), Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        path = QPainterPath(QPointF(cx - r * 0.1, cy + r * 0.14))
        path.quadTo(cx, cy + r * 0.26, cx + r * 0.1, cy + r * 0.14)
        p.drawPath(path)


def _outline(color, r):
    return QPen(QColor(color).darker(150), max(1.2, r * 0.07), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)


def onigiri(p, cx, cy, r):
    rice = QPainterPath()
    rice.moveTo(cx, cy - r * 0.95)
    rice.cubicTo(cx + r * 0.25, cy - r * 0.95, cx + r * 1.0, cy + r * 0.4, cx + r * 0.9, cy + r * 0.72)
    rice.quadTo(cx + r * 0.85, cy + r * 0.92, cx + r * 0.6, cy + r * 0.92)
    rice.lineTo(cx - r * 0.6, cy + r * 0.92)
    rice.quadTo(cx - r * 0.85, cy + r * 0.92, cx - r * 0.9, cy + r * 0.72)
    rice.cubicTo(cx - r * 1.0, cy + r * 0.4, cx - r * 0.25, cy - r * 0.95, cx, cy - r * 0.95)
    p.setPen(_outline("#f4f0ea", r))
    p.setBrush(QColor("#fffdf8"))
    p.drawPath(rice)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#2f4a3c"))
    p.drawRoundedRect(QRectF(cx - r * 0.5, cy + r * 0.42, r * 1.0, r * 0.5), r * 0.1, r * 0.1)
    _face(p, cx, cy + r * 0.0, r * 0.9)


def fish(p, cx, cy, r):
    p.setPen(_outline("#ff9a5c", r))
    p.setBrush(QColor("#ffb27a"))
    tail = QPainterPath(QPointF(cx + r * 0.62, cy))
    tail.lineTo(cx + r * 1.1, cy - r * 0.45)
    tail.quadTo(cx + r * 0.95, cy, cx + r * 1.1, cy + r * 0.45)
    tail.closeSubpath()
    p.drawPath(tail)
    p.drawEllipse(QPointF(cx - r * 0.1, cy), r * 0.8, r * 0.62)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(255, 255, 255, 120))
    p.drawEllipse(QPointF(cx - r * 0.28, cy - r * 0.3), r * 0.28, r * 0.1)
    _face(p, cx - r * 0.25, cy + r * 0.02, r * 0.75)


def milk(p, cx, cy, r):
    body = QPainterPath()
    body.moveTo(cx - r * 0.55, cy - r * 0.45)
    body.lineTo(cx - r * 0.2, cy - r * 0.95)
    body.lineTo(cx + r * 0.2, cy - r * 0.95)
    body.lineTo(cx + r * 0.55, cy - r * 0.45)
    body.lineTo(cx + r * 0.55, cy + r * 0.9)
    body.lineTo(cx - r * 0.55, cy + r * 0.9)
    body.closeSubpath()
    p.setPen(_outline("#cfe3f7", r))
    p.setBrush(QColor("#ffffff"))
    p.drawPath(body)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#9fd0f5"))
    p.drawRect(QRectF(cx - r * 0.55, cy + r * 0.52, r * 1.1, r * 0.38))
    p.setBrush(QColor("#ffb3c8"))
    p.drawEllipse(QPointF(cx, cy + r * 0.71), r * 0.12, r * 0.12)
    _face(p, cx, cy - r * 0.05, r * 0.9)


def cookie(p, cx, cy, r):
    p.setPen(_outline("#d9a066", r))
    p.setBrush(QColor("#f1c27f"))
    p.drawEllipse(QPointF(cx, cy), r * 0.9, r * 0.9)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#7a4a35"))
    for dx, dy in ((-0.55, -0.45), (0.5, -0.55), (0.62, 0.3), (-0.6, 0.35), (0.05, 0.62)):
        p.drawEllipse(QPointF(cx + dx * r, cy + dy * r), r * 0.1, r * 0.08)
    _face(p, cx, cy - r * 0.08, r * 0.9)


def yarn_heart(p, cx, cy, r):
    """For when she is lonely: a yarn ball with a little heart."""
    p.setPen(_outline("#ffd45a", r))
    p.setBrush(QColor("#ffe27a"))
    p.drawEllipse(QPointF(cx, cy + r * 0.1), r * 0.8, r * 0.8)
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor("#e0a92a"), max(1.0, r * 0.06)))
    for k in (-0.4, 0.0, 0.4):
        path = QPainterPath(QPointF(cx - r * 0.7, cy + r * (0.1 + k * 0.5)))
        path.quadTo(cx, cy + r * (0.1 + k * 0.5 + 0.35), cx + r * 0.7, cy + r * (0.1 + k * 0.5))
        p.drawPath(path)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#ff6fa5"))
    heart = QPainterPath(QPointF(cx + r * 0.55, cy - r * 0.45))
    heart.cubicTo(cx + r * 0.1, cy - r * 0.95, cx + r * 0.2, cy - r * 1.25, cx + r * 0.55, cy - r * 0.95)
    heart.cubicTo(cx + r * 0.9, cy - r * 1.25, cx + r * 1.0, cy - r * 0.95, cx + r * 0.55, cy - r * 0.45)
    p.drawPath(heart)


DRAW = {"onigiri": onigiri, "fish": fish, "milk": milk, "cookie": cookie, "yarn": yarn_heart}


def cloud(p, cx, cy, r, tail_dx, tail_dy):
    """A soft thought cloud centred on (cx, cy) with two small bubbles trailing towards (tail_dx, tail_dy)."""
    path = QPainterPath()
    path.addEllipse(QPointF(cx, cy), r * 1.0, r * 0.84)
    for ang in range(0, 360, 45):
        a = math.radians(ang)
        bump = QPainterPath()
        bump.addEllipse(QPointF(cx + math.cos(a) * r * 0.9, cy + math.sin(a) * r * 0.72), r * 0.3, r * 0.3)
        path = path.united(bump)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(182, 160, 222, 90))                      # soft shadow
    p.save()
    p.translate(1.5, 2.5)
    p.drawPath(path)
    p.restore()
    p.setPen(QPen(QColor("#c3b2e6"), max(1.2, r * 0.05)))
    p.setBrush(QColor(255, 255, 255, 240))
    p.drawPath(path)
    n = (tail_dx * tail_dx + tail_dy * tail_dy) ** 0.5 or 1.0
    ux, uy = tail_dx / n, tail_dy / n
    for dist, rad in ((1.35, 0.17), (1.7, 0.1)):
        p.drawEllipse(QPointF(cx + ux * r * dist, cy + uy * r * dist), r * rad, r * rad)
