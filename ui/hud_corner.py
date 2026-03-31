# ui/hud_corner.py
from PyQt6.QtWidgets import QWidget
from PyQt6.QtGui import QPixmap, QPainter, QColor
from PyQt6.QtCore import Qt, QTimer
import os

class CornerGlowOverlay(QWidget):
    """
    Place this overlay over panels to render the corner_glow.svg with a brighten/fade animation.
    """
    def __init__(self, parent=None, svg_path="assets/hud/corner_glow.svg"):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.svg_path = svg_path
        self._pix = None
        if os.path.exists(self.svg_path):
            from PyQt6.QtSvgWidgets import QSvgWidget
            # We'll rasterize into QPixmap for performance
            try:
                p = QPixmap(self.svg_path)
                if p and not p.isNull():
                    self._pix = p
            except Exception:
                self._pix = None
        self._alpha = 0.9
        self._dir = -1
        self._timer = QTimer(self)
        self._timer.setInterval(180)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def _tick(self):
        if self._dir < 0:
            self._alpha -= 0.05
            if self._alpha <= 0.55:
                self._dir = 1
        else:
            self._alpha += 0.05
            if self._alpha >= 1.0:
                self._dir = -1
        self.update()

    def paintEvent(self, ev):
        if not self._pix:
            # draw simple corners as fallback
            p = QPainter(self)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            pen = QColor(0, 150, 255, int(200 * self._alpha))
            p.setPen(pen)
            w = self.width(); h = self.height()
            L=24; T=24
            # top-left angle
            p.drawLine(8, T, 8, 8)
            p.drawLine(8, 8, T, 8)
            # top-right
            p.drawLine(w-8, T, w-8, 8)
            p.drawLine(w-8, 8, w-T, 8)
            # bottom-left
            p.drawLine(8, h-T, 8, h-8)
            p.drawLine(8, h-8, T, h-8)
            # bottom-right
            p.drawLine(w-8, h-T, w-8, h-8)
            p.drawLine(w-8, h-8, w-T, h-8)
            p.end()
            return
        p = QPainter(self)
        p.setOpacity(self._alpha)
        scaled = self._pix.scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        dx = (self.width() - scaled.width()) // 2
        dy = (self.height() - scaled.height()) // 2
        p.drawPixmap(dx, dy, scaled)
        p.end()
