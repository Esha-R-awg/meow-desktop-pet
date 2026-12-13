"""Everything that furnishes Meow's room, drawn in code. Called from Sprite._paint_home."""

import math
import time

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainterPath, QPen, QRadialGradient

INK = QColor("#6b5a8a")


def _shown(s, item):
    return s.pet is not None and item in s.pet.shown


def _leaf(p, bx, by, angle, length, width, color="#7ed6a0"):
    """One leaf on a short stem, growing out of (bx, by). angle 0 = straight up, in degrees."""
    p.save()
    p.translate(bx, by)
    p.rotate(angle)
    dark = QColor(color).darker(140)
    p.setPen(QPen(dark, max(1.2, width * 0.12), Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(0, 0), QPointF(0, -length * 0.35))                 # stem
    leaf = QPainterPath(QPointF(0, -length * 0.3))
    leaf.cubicTo(width, -length * 0.5, width * 0.9, -length * 0.9, 0, -length)
    leaf.cubicTo(-width * 0.9, -length * 0.9, -width, -length * 0.5, 0, -length * 0.3)
    p.setBrush(QColor(color))
    p.drawPath(leaf)
    p.setPen(QPen(dark.lighter(130), max(1.0, width * 0.08), Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(0, -length * 0.32), QPointF(0, -length * 0.92))   # midrib
    p.restore()


def _pot(p, x, top, w, h, sway_leaves, leaf_len, t=0.0):
    """A terracotta pot with a rim and soil. The leaves grow out of the soil, in front of the back rim."""
    rim_h = h * 0.22
    body = QPainterPath(QPointF(x - w * 0.46, top + rim_h))
    body.lineTo(x + w * 0.46, top + rim_h)
    body.lineTo(x + w * 0.34, top + h)
    body.quadTo(x, top + h + h * 0.08, x - w * 0.34, top + h)
    body.closeSubpath()
    soil_y = top + rim_h * 0.5
    # back of the rim and the soil first, so the leaves can stand in the soil
    p.setPen(QPen(QColor("#a45f3b"), 1.5))
    p.setBrush(QColor("#c9784d"))
    p.drawRoundedRect(QRectF(x - w * 0.5, top, w, rim_h), rim_h * 0.4, rim_h * 0.4)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#6b4630"))
    p.drawEllipse(QPointF(x, soil_y), w * 0.4, rim_h * 0.32)
    for ang, ln, wd, col in sway_leaves:
        _leaf(p, x + ang * 0.0, soil_y, ang + math.sin(t * 1.2 + ang) * 1.5, leaf_len * ln, leaf_len * wd, col)
    # then the front of the pot over the bottom of the stems
    grad = QLinearGradient(x - w * 0.5, 0, x + w * 0.5, 0)
    grad.setColorAt(0, QColor("#d98a5e"))
    grad.setColorAt(0.45, QColor("#e9a074"))
    grad.setColorAt(1, QColor("#c4764b"))
    p.setPen(QPen(QColor("#a45f3b"), 1.5))
    p.setBrush(grad)
    p.drawPath(body)
    p.drawRoundedRect(QRectF(x - w * 0.5, top + rim_h * 0.55, w, rim_h * 0.75), rim_h * 0.3, rim_h * 0.3)


LEAVES = ((-42, 0.82, 0.17, "#6fcf97"), (-16, 1.0, 0.18, "#7ed6a0"), (14, 0.96, 0.18, "#86dcaa"),
          (40, 0.78, 0.17, "#6fcf97"), (0, 0.68, 0.15, "#9be5b8"))


def draw_wall(p, s):
    """Curtains, shelf, photo frame and the things you bought for the wall."""
    W, H = s.W, s.H
    night = s.sky_night

    # fairy lights along the top
    if _shown(s, "lights"):
        path = QPainterPath(QPointF(0.02 * W, 0.04 * H))
        path.quadTo(QPointF(0.5 * W, 0.20 * H), QPointF(0.98 * W, 0.04 * H))
        p.setPen(QPen(QColor("#8a7aa8"), 1.6))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)
        colors = ["#ff7fae", "#ffd45a", "#8fd9ff", "#a6f0c6"]
        p.setPen(Qt.NoPen)
        for i in range(13):
            t = (i + 0.5) / 13
            pt = path.pointAtPercent(t)
            glow = 0.55 + 0.45 * math.sin(s.clock * 2.2 + i)
            c = QColor(colors[i % 4])
            halo = QColor(c)
            halo.setAlpha(int(70 * glow))
            p.setBrush(halo)
            p.drawEllipse(pt + QPointF(0, 6), 8, 8)
            c.setAlpha(int(150 + 105 * glow))
            p.setBrush(c)
            p.drawEllipse(pt + QPointF(0, 6), 3.4, 4.2)

    # curtains either side of the window
    wx, wy, ww, wh = 0.40 * W, 0.10 * H, 0.15 * W, 0.30 * H
    p.setPen(QPen(QColor("#b98a5a"), 3))
    p.drawLine(QPointF(wx - 0.035 * W, wy - 5), QPointF(wx + ww + 0.035 * W, wy - 5))
    for side in (-1, 1):
        x0 = wx - 0.03 * W if side < 0 else wx + ww - 0.012 * W
        cw_ = 0.042 * W
        grad = QLinearGradient(x0, 0, x0 + cw_, 0)
        grad.setColorAt(0, QColor("#ff9fbd"))
        grad.setColorAt(0.5, QColor("#ffc6d8"))
        grad.setColorAt(1, QColor("#ff9fbd"))
        p.setPen(QPen(QColor("#d9628f"), 1.5))
        p.setBrush(grad)
        path = QPainterPath()
        path.moveTo(x0, wy - 3)
        path.lineTo(x0 + cw_, wy - 3)
        path.quadTo(x0 + cw_ * (1.15 if side < 0 else 0.85), wy + wh * 0.5, x0 + cw_, wy + wh + 0.06 * H)
        path.lineTo(x0, wy + wh + 0.06 * H)
        path.quadTo(x0 - cw_ * (0.15 if side < 0 else -0.15), wy + wh * 0.5, x0, wy - 3)
        p.drawPath(path)

    # shelf above the cushion: books, a little plant, and the goldfish bowl if you own it
    sx0, sx1, sy = 0.05 * W, 0.31 * W, 0.33 * H
    p.setPen(QPen(QColor("#9a7452"), 2))
    p.setBrush(QColor("#dcb98f"))
    p.drawRoundedRect(QRectF(sx0, sy, sx1 - sx0, 0.025 * H), 4, 4)
    bx = sx0 + 0.012 * W
    for color, bw, bh in (("#ff8fb8", 0.014, 0.10), ("#8fd9ff", 0.012, 0.13), ("#ffd45a", 0.016, 0.09),
                          ("#a6f0c6", 0.012, 0.115)):
        p.setPen(QPen(QColor(color).darker(140), 1.5))
        p.setBrush(QColor(color))
        p.drawRect(QRectF(bx, sy - bh * H, bw * W, bh * H))
        bx += bw * W + 1.5
    px = sx0 + 0.121 * W                    # little plant, standing on the shelf
    _pot(p, px, sy - 0.062 * H, 0.04 * W, 0.062 * H, LEAVES, 0.1 * H, s.clock)
    if _shown(s, "bowl"):
        cx, cy, r = sx1 - 0.045 * W, sy - 0.055 * H, 0.04 * H + 0.012 * W
        p.setPen(QPen(QColor("#8fc7e8"), 2))
        p.setBrush(QColor(190, 230, 255, 120))
        p.drawEllipse(QPointF(cx, cy), r, r * 0.92)
        sway = math.sin(s.clock * 1.5) * r * 0.25
        p.setPen(QPen(QColor("#e08a00"), 1.2))
        p.setBrush(QColor("#ffa726"))
        p.drawEllipse(QPointF(cx + sway, cy + r * 0.1), r * 0.3, r * 0.17)
        tail = QPainterPath(QPointF(cx + sway - r * 0.28, cy + r * 0.1))
        tail.lineTo(cx + sway - r * 0.5, cy - r * 0.05)
        tail.lineTo(cx + sway - r * 0.5, cy + r * 0.25)
        tail.closeSubpath()
        p.drawPath(tail)

    # photo frame (heart picture)
    fx, fy, fw, fh = 0.328 * W, 0.12 * H, 0.05 * W, 0.12 * H
    p.setPen(QPen(QColor("#9a7452"), 3))
    p.setBrush(QColor("#fff7ec"))
    p.drawRoundedRect(QRectF(fx, fy, fw, fh), 3, 3)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#ff7fae"))
    c = QPointF(fx + fw / 2, fy + fh / 2)
    r = fw * 0.2
    p.drawEllipse(c + QPointF(-r * 0.55, -r * 0.3), r * 0.6, r * 0.6)
    p.drawEllipse(c + QPointF(r * 0.55, -r * 0.3), r * 0.6, r * 0.6)
    heart = QPainterPath(QPointF(c.x() - r * 1.1, c.y() - r * 0.1))
    heart.lineTo(c.x(), c.y() + r * 1.2)
    heart.lineTo(c.x() + r * 1.1, c.y() - r * 0.1)
    heart.closeSubpath()
    p.drawPath(heart)

    # things you can buy for the wall
    if _shown(s, "poster"):
        x, y, w, h = 0.855 * W, 0.12 * H, 0.085 * W, 0.34 * H
        p.setPen(QPen(QColor("#5d4a8a"), 3))
        p.setBrush(QColor("#2b2358"))
        p.drawRoundedRect(QRectF(x, y, w, h), 4, 4)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#ffe27a"))
        p.drawEllipse(QPointF(x + w * 0.5, y + h * 0.3), w * 0.2, w * 0.2)
        p.setBrush(QColor("#2b2358"))
        p.drawEllipse(QPointF(x + w * 0.58, y + h * 0.28), w * 0.18, w * 0.18)
        p.setBrush(QColor(255, 255, 255, 220))
        for sx_, sy_ in ((0.2, 0.12), (0.78, 0.5), (0.3, 0.62), (0.65, 0.78), (0.2, 0.85)):
            p.drawEllipse(QPointF(x + w * sx_, y + h * sy_), 2, 2)
    if _shown(s, "clock"):
        cx, cy, r = 0.71 * W, 0.22 * H, 0.07 * H + 4
        p.setPen(QPen(QColor("#9a7452"), 3))
        p.setBrush(QColor("#fff7ec"))
        p.drawEllipse(QPointF(cx, cy), r, r)
        now = time.localtime()
        for ang, length, wd in (((now.tm_hour % 12 + now.tm_min / 60) * 30, 0.5, 2.5), (now.tm_min * 6, 0.78, 1.8)):
            a = math.radians(ang - 90)
            p.setPen(QPen(QColor("#5d4a8a"), wd, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(cx, cy), QPointF(cx + math.cos(a) * r * length, cy + math.sin(a) * r * length))


def draw_floor(p, s):
    """Rug, food bowl, and the lamp and plant if you bought them. Drawn behind the cat."""
    W, H, ch = s.W, s.H, s.cat_h

    # rug under where she normally stands
    rug_c = QPointF(0.46 * W, s.feet_y + 0.012 * ch)
    p.setPen(QPen(QColor("#e8a3be"), 2))
    p.setBrush(QColor("#f7c9db"))
    p.drawEllipse(rug_c, 0.2 * W, 0.062 * ch)
    p.setPen(QPen(QColor("#fff0f6"), 2, Qt.DashLine))
    p.setBrush(Qt.NoBrush)
    p.drawEllipse(rug_c, 0.17 * W, 0.045 * ch)

    # lamp (left of the window)
    if _shown(s, "lamp"):
        x = 0.365 * W
        top = s.floor_top - 0.62 * ch
        base_y = s.feet_y - 0.03 * ch
        if s.sky_night:
            glow = QRadialGradient(QPointF(x, top + 0.12 * ch), 0.34 * ch)
            glow.setColorAt(0, QColor(255, 226, 140, 130))
            glow.setColorAt(1, QColor(255, 226, 140, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(glow)
            p.drawEllipse(QPointF(x, top + 0.12 * ch), 0.34 * ch, 0.34 * ch)
        p.setPen(QPen(QColor("#9a7452"), 3))
        p.drawLine(QPointF(x, top + 0.12 * ch), QPointF(x, base_y))
        p.setBrush(QColor("#c9a37a"))
        p.drawEllipse(QPointF(x, base_y), 0.06 * ch, 0.018 * ch)
        shade = QPainterPath(QPointF(x - 0.055 * ch, top + 0.12 * ch))
        shade.lineTo(x - 0.03 * ch, top)
        shade.lineTo(x + 0.03 * ch, top)
        shade.lineTo(x + 0.055 * ch, top + 0.12 * ch)
        shade.closeSubpath()
        p.setPen(QPen(QColor("#d9a23a"), 2))
        p.setBrush(QColor("#ffe08a"))
        p.drawPath(shade)

    # plant
    if _shown(s, "plant"):
        _pot(p, 0.515 * W, s.feet_y - 0.15 * ch, 0.14 * ch, 0.15 * ch, LEAVES, 0.34 * ch, s.clock)

    # food bowl (click it to feed her). Kibble shows how full her tummy is.
    bx, by = 0.585 * W, s.feet_y + 0.005 * ch
    bw = 0.17 * ch
    p.setPen(QPen(QColor("#d9628f"), 2))
    p.setBrush(QColor("#ff9fbd"))
    bowl = QPainterPath(QPointF(bx - bw / 2, by - 0.07 * ch))
    bowl.lineTo(bx + bw / 2, by - 0.07 * ch)
    bowl.quadTo(bx + bw * 0.45, by + 0.01 * ch, bx, by + 0.012 * ch)
    bowl.quadTo(bx - bw * 0.45, by + 0.01 * ch, bx - bw / 2, by - 0.07 * ch)
    p.drawPath(bowl)
    fill = 0 if s.pet is None else int(max(0, min(5, s.pet.hunger / 18)))
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#c98b5a"))
    for i in range(fill):
        p.drawEllipse(QPointF(bx - bw * 0.3 + i * bw * 0.15, by - 0.082 * ch - (i % 2) * 0.012 * ch), 0.022 * ch, 0.016 * ch)
    p.setBrush(QColor("#fff0f6"))
    p.drawEllipse(QPointF(bx, by - 0.035 * ch), 0.014 * ch, 0.011 * ch)
    s.bowl_rect = QRectF(bx - bw * 0.7, by - 0.14 * ch, bw * 1.4, 0.18 * ch)
